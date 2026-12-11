"""Synth-time checks of the data and app stacks: security settings that must hold."""

from functools import lru_cache

import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from stacks.app import AppStack
from stacks.data import DataStack
from stacks.network import NetworkStack


@lru_cache(maxsize=1)
def _templates() -> tuple[Template, Template]:
    app = cdk.App()
    env = cdk.Environment(account="111111111111", region="ap-southeast-2")
    net = NetworkStack(app, "N", env=env)
    data = DataStack(app, "D", network=net, alarm_email="ops@example.com", env=env)
    app_stack = AppStack(app, "A", network=net, data=data, env=env)
    return Template.from_stack(data), Template.from_stack(app_stack)


def test_opensearch_in_vpc_https_encrypted():
    data, _ = _templates()
    data.has_resource_properties(
        "AWS::OpenSearchService::Domain",
        {
            "VPCOptions": Match.object_like({"SubnetIds": Match.any_value()}),
            "DomainEndpointOptions": Match.object_like({"EnforceHTTPS": True}),
            "EncryptionAtRestOptions": {"Enabled": True},
            "NodeToNodeEncryptionOptions": {"Enabled": True},
        },
    )


def test_upload_queue_gives_one_delivery_past_the_workers_tries():
    # worker/main.py MAX_TRIES = 3: the 4th delivery marks a job whose task kept dying
    data, _ = _templates()
    data.has_resource_properties(
        "AWS::SQS::Queue", {"RedrivePolicy": Match.object_like({"maxReceiveCount": 4})}
    )


def test_first_dead_letter_message_raises_an_alarm_that_mails():
    data, _ = _templates()
    data.has_resource_properties(
        "AWS::CloudWatch::Alarm",
        {
            "MetricName": "ApproximateNumberOfMessagesVisible",
            "Threshold": 1,
            "ComparisonOperator": "GreaterThanOrEqualToThreshold",
            "TreatMissingData": "notBreaching",
            "AlarmActions": [Match.any_value()],
        },
    )
    data.has_resource_properties("AWS::SNS::Subscription", {"Protocol": "email"})
    # no resource is named after the address: deploy logs print logical ids unmasked
    assert not [k for k in data.to_json()["Resources"] if "example" in k.lower()]
    # the topic's own policy (enforce_ssl) must let the alarm publish: the 12/1 rehearsal
    # alarm fired and its mail was refused
    policy = next(iter(data.find_resources("AWS::SNS::TopicPolicy").values()))
    allow = [
        s for s in policy["Properties"]["PolicyDocument"]["Statement"] if s["Effect"] == "Allow"
    ]
    assert [s["Principal"] for s in allow] == [{"Service": "cloudwatch.amazonaws.com"}]
    assert allow[0]["Action"] == "sns:Publish" and "aws:SourceArn" in str(allow[0]["Condition"])


def test_alarm_without_an_address_has_no_subscription():
    app = cdk.App()
    env = cdk.Environment(account="111111111111", region="ap-southeast-2")
    data = DataStack(app, "D", network=NetworkStack(app, "N", env=env), env=env)
    t = Template.from_stack(data)
    t.resource_count_is("AWS::CloudWatch::Alarm", 1)
    t.resource_count_is("AWS::SNS::Subscription", 0)


def test_no_self_sign_up():
    data, _ = _templates()
    data.has_resource_properties(
        "AWS::Cognito::UserPool", {"AdminCreateUserConfig": {"AllowAdminCreateUserOnly": True}}
    )


def test_buckets_block_public_access():
    data, app = _templates()
    for t in (data, app):
        for b in t.find_resources("AWS::S3::Bucket").values():
            assert b["Properties"]["PublicAccessBlockConfiguration"]["BlockPublicPolicy"] is True


def test_alb_refuses_requests_without_the_cloudfront_header():
    _, app = _templates()
    app.has_resource_properties(
        "AWS::ElasticLoadBalancingV2::Listener",
        {"DefaultActions": [Match.object_like({"Type": "fixed-response"})]},
    )
    app.has_resource_properties(
        "AWS::ElasticLoadBalancingV2::ListenerRule",
        {"Conditions": [Match.object_like({"Field": "http-header"})]},
    )


def test_bedrock_access_is_limited_to_named_models_and_allows_streaming():
    _, app = _templates()
    found = 0
    for p in app.find_resources("AWS::IAM::Policy").values():
        for st in p["Properties"]["PolicyDocument"]["Statement"]:
            actions = st["Action"] if isinstance(st["Action"], list) else [st["Action"]]
            if "bedrock:InvokeModel" in actions:
                found += 1
                assert all("foundation-model/" in str(r) for r in st["Resource"])
                # the streamed answer (ConverseStream) needs its own action
                assert "bedrock:InvokeModelWithResponseStream" in actions
    assert found == 3  # API, worker, corpus ingest


def test_textract_only_for_the_tasks_that_ocr():
    _, app = _templates()
    found = []
    for p in app.find_resources("AWS::IAM::Policy").values():
        for st in p["Properties"]["PolicyDocument"]["Statement"]:
            actions = st["Action"] if isinstance(st["Action"], list) else [st["Action"]]
            if any(a.startswith("textract:") for a in actions):
                assert actions == ["textract:AnalyzeDocument"]  # read a page, nothing else
                found.append(str(p["Properties"]["Roles"]))
    assert len(found) == 2 and not any("Api" in r for r in found)  # worker, corpus ingest


def test_worker_scales_to_zero():
    _, app = _templates()
    app.has_resource_properties(
        "AWS::ApplicationAutoScaling::ScalableTarget", {"MinCapacity": 0, "MaxCapacity": 2}
    )


def test_api_runs_two_tasks_and_deploys_without_dropping_below_them():
    _, app = _templates()
    app.has_resource_properties(
        "AWS::ECS::Service",
        {
            "DesiredCount": 2,
            "DeploymentConfiguration": Match.object_like({"MinimumHealthyPercent": 100}),
        },
    )


def test_tasks_get_the_region_from_the_stack():
    _, app = _templates()
    for td in app.find_resources("AWS::ECS::TaskDefinition").values():
        env = td["Properties"]["ContainerDefinitions"][0]["Environment"]
        assert {"Name": "SDRAG_AWS_REGION", "Value": "ap-southeast-2"} in env


def test_site_sends_security_headers_and_entry_files_are_not_cached():
    _, app = _templates()
    dist = next(iter(app.find_resources("AWS::CloudFront::Distribution").values()))
    assert (
        "ResponseHeadersPolicyId"
        in dist["Properties"]["DistributionConfig"]["DefaultCacheBehavior"]
    )
    app.has_resource_properties(
        "AWS::CloudFront::ResponseHeadersPolicy",
        {
            "ResponseHeadersPolicyConfig": Match.object_like(
                {
                    "SecurityHeadersConfig": Match.object_like(
                        {"FrameOptions": {"FrameOption": "DENY", "Override": True}}
                    )
                }
            )
        },
    )
    app.has_resource_properties(
        "Custom::CDKBucketDeployment",
        {"Include": ["index.html", "config.json"], "SystemMetadata": {"cache-control": "no-cache"}},
    )


def test_cicd_deploy_role_trusts_only_the_protected_environment():
    from stacks.cicd import CiCdStack

    app = cdk.App()
    env = cdk.Environment(account="111111111111", region="ap-southeast-2")
    t = Template.from_stack(CiCdStack(app, "C", bucket_name="b", env=env))
    subs = []
    for r in t.find_resources("AWS::IAM::Role").values():
        for st in r["Properties"]["AssumeRolePolicyDocument"]["Statement"]:
            like = st.get("Condition", {}).get("StringLike", {})  # skip CDK's helper roles
            if like:
                subs.append(like["token.actions.githubusercontent.com:sub"])
    deploy = [s for s in subs if any("environment:aws" in x for x in s)]
    assert len(deploy) == 1 and len(deploy[0]) == 1  # no ref:refs/heads/main subject
    actions = [
        st["Action"]
        for p in t.find_resources("AWS::IAM::Policy").values()
        for st in p["Properties"]["PolicyDocument"]["Statement"]
    ]
    assert "textract:AnalyzeDocument" in actions  # eval indexes with the OCR check on
