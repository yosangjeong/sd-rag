"""The running service: API and worker on ECS Fargate, the web app on CloudFront.

    browser --HTTPS--> CloudFront --/api/*--> ALB --> API tasks --> OpenSearch, Bedrock,
                           |                                       DynamoDB, S3, SQS
                           +--/*--> S3 (React build)               worker tasks <-- SQS

- One container image (backend/Dockerfile). CDK builds it from the repository at
  deploy time. The API and the worker run the same image with different commands.
- API: 2 tasks (0.5 vCPU and 1 GB each, one in each AZ), behind a public ALB. The ALB
  answers only requests that carry a header CloudFront adds (X-Origin-Verify), so the
  ALB cannot be used directly. CloudFront gives HTTPS without a domain of our own.
- Worker: it scales on the number of messages in the upload queue. It has 0 tasks when
  the queue is empty and up to 2 while files wait. This gives throughput for a batch of
  50+ files without paying for tasks that do nothing.
- IAM: each task role gets only what it uses (the grant_* calls). Bedrock is limited to
  invoking models in this Region. Only the roles that run OCR get Textract (the OCR
  check).
- Logs: both services write JSON lines to CloudWatch Logs, kept for 14 days.
- OpenSearch access: the task roles' identity policies (grant_read_write) and the
  security group. The domain's own policy leaves the decision to IAM in this account
  (data.py).
- The web app's /config.json (the Cognito settings) is written at deploy time.
"""

import os
from pathlib import Path

from aws_cdk import CfnOutput, DockerBuildSecret, Duration, Fn, RemovalPolicy, Stack
from aws_cdk import aws_applicationautoscaling as appscaling
from aws_cdk import aws_cloudfront as cf
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ecs as ecs
from aws_cdk import aws_ecs_patterns as patterns
from aws_cdk import aws_elasticloadbalancingv2 as elbv2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from aws_cdk.aws_ecr_assets import Platform
from constructs import Construct

from stacks.data import DataStack
from stacks.network import API_PORT, NetworkStack

ROOT = Path(__file__).resolve().parents[2]
MODELS = ["amazon.titan-embed-text-v2:0", "zai.glm-4.7", "qwen.qwen3-vl-235b-a22b"]


class AppStack(Stack):
    def __init__(
        self, scope: Construct, construct_id: str, network: NetworkStack, data: DataStack, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        cluster = ecs.Cluster(
            self, "Cluster", vpc=network.vpc, container_insights_v2=ecs.ContainerInsights.DISABLED
        )
        # SDRAG_BUILD_CA: a CA certificate to trust during the image build only. It is for
        # a network that re-signs TLS traffic. It is passed as a BuildKit secret and is
        # not copied into the image. It is not set in CI.
        ca = os.environ.get("SDRAG_BUILD_CA")
        secrets = None
        if ca:
            secrets = {"extra_ca": DockerBuildSecret.from_src(ca)}
        image = ecs.ContainerImage.from_asset(
            str(ROOT / "backend"), platform=Platform.LINUX_AMD64, build_secrets=secrets
        )

        # Log groups are kept when the stack is deleted or rolled back, because the logs
        # of a failed start are what explain the failure.
        def log_group(name: str) -> logs.LogGroup:
            return logs.LogGroup(
                self,
                name,
                retention=logs.RetentionDays.TWO_WEEKS,
                removal_policy=RemovalPolicy.RETAIN,
            )

        api_logs = log_group("ApiLogs")
        worker_logs = log_group("WorkerLogs")
        # A value that only CloudFront and the ALB know. It comes from this stack's UUID,
        # which is not in the repository.
        origin_secret = Fn.select(2, Fn.split("/", self.stack_id))

        site_bucket = s3.Bucket(
            self,
            "Site",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        env = {
            "SDRAG_ENV": "aws",
            # The stack's Region (app.py REGION), so the backend does not rely on the
            # default written in its code (common/config.py aws_region).
            "SDRAG_AWS_REGION": self.region,
            "SDRAG_AUTH_MODE": "cognito",
            "SDRAG_OPENSEARCH_URL": f"https://{data.search.domain_endpoint}",
            "SDRAG_TABLE": data.records_table.table_name,
            "SDRAG_UPLOAD_BUCKET": data.files_bucket.bucket_name,
            "SDRAG_UPLOAD_QUEUE_URL": data.queue.queue_url,
            "SDRAG_COGNITO_USER_POOL_ID": data.user_pool.user_pool_id,
        }

        # ---- API ----
        # The ALB uses the network stack's security groups. So the rules between the
        # layers stay in one place (network.py), and no other stack refers to this one.
        lb = elbv2.ApplicationLoadBalancer(
            self,
            "Lb",
            vpc=network.vpc,
            internet_facing=True,
            security_group=network.alb_sg,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
            # Longer than CloudFront's origin read timeout of 60 s. So CloudFront, not the
            # ALB, ends a slow request, and the user gets CloudFront's error message
            # instead of a cut connection.
            idle_timeout=Duration.seconds(65),
        )
        api = patterns.ApplicationLoadBalancedFargateService(
            self,
            "Api",
            cluster=cluster,
            load_balancer=lb,
            cpu=512,
            memory_limit_mib=1024,
            # Two tasks, which ECS spreads over the two AZs. One can fail or be replaced
            # while the other one serves. The service must stay reachable during the
            # whole evaluation.
            desired_count=2,
            assign_public_ip=True,  # public subnets, no NAT gateway (network.py)
            task_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
            security_groups=[network.app_sg],
            task_image_options=patterns.ApplicationLoadBalancedTaskImageOptions(
                image=image,
                container_port=API_PORT,
                command=[
                    "uvicorn",
                    "sdrag.api.main:app",
                    "--host",
                    "0.0.0.0",
                    "--port",
                    str(API_PORT),
                    # the app logs each request itself, as JSON with personal data masked
                    "--no-access-log",
                ],
                environment=env,
                log_driver=ecs.LogDrivers.aws_logs(stream_prefix="api", log_group=api_logs),
            ),
            circuit_breaker=ecs.DeploymentCircuitBreaker(rollback=True),
            # a deploy starts the new tasks before it stops the old ones
            min_healthy_percent=100,
            open_listener=False,
        )
        api.target_group.configure_health_check(path="/health", healthy_http_codes="200")
        # requests without CloudFront's header get the answer 403 (Forbidden)
        api.listener.add_action(
            "FromCloudFront",
            priority=1,
            conditions=[elbv2.ListenerCondition.http_header("X-Origin-Verify", [origin_secret])],
            action=elbv2.ListenerAction.forward([api.target_group]),
        )
        cfn_listener = api.listener.node.default_child
        cfn_listener.add_property_override(
            "DefaultActions",
            [
                {
                    "Type": "fixed-response",
                    "FixedResponseConfig": {
                        "StatusCode": "403",
                        "ContentType": "text/plain",
                        "MessageBody": "forbidden",
                    },
                }
            ],
        )

        # ---- worker ----
        worker = patterns.QueueProcessingFargateService(
            self,
            "Worker",
            cluster=cluster,
            cpu=1024,
            memory_limit_mib=4096,  # for PDF parsing and the page images for OCR
            image=image,
            command=["python", "-m", "sdrag.worker.main"],
            queue=data.queue,
            environment=env,
            min_scaling_capacity=0,
            # Scale on the queue only. OCR mostly waits for Bedrock, so the CPU use stays
            # low. A CPU target would keep removing tasks while files are still waiting.
            disable_cpu_based_scaling=True,
            min_healthy_percent=0,
            circuit_breaker=ecs.DeploymentCircuitBreaker(rollback=True),
            # a t3.small search node can take two tasks writing to it at once
            max_scaling_capacity=2,
            scaling_steps=[
                # An empty queue removes every task: any step of at least the maximum
                # (2) does, and the capacity stops at the minimum (0).
                appscaling.ScalingInterval(upper=0, change=-4),
                appscaling.ScalingInterval(lower=1, change=+1),
                # A long queue starts both tasks at once (the maximum is 2), instead of one
                # task per alarm.
                appscaling.ScalingInterval(lower=20, change=+2),
            ],
            assign_public_ip=True,
            task_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
            security_groups=[network.app_sg],
            log_driver=ecs.LogDrivers.aws_logs(stream_prefix="worker", log_group=worker_logs),
        )

        # ---- a one-time bulk index of the public corpus (ingest/from_s3.py) ----
        # To run it: aws ecs run-task --cluster <cluster> --task-definition <IngestTask> ...
        self.ingest_task = ecs.FargateTaskDefinition(
            self, "IngestTask", cpu=2048, memory_limit_mib=8192
        )
        self.ingest_task.add_container(
            "ingest",
            image=image,
            command=["python", "-m", "sdrag.ingest.from_s3"],
            environment=env,
            logging=ecs.LogDrivers.aws_logs(stream_prefix="ingest", log_group=worker_logs),
        )
        data.files_bucket.grant_read_write(self.ingest_task.task_role, "corpus/*")

        # A worker marks itself as protected from scale-in while it holds a job
        # (worker/main.py).
        worker.task_definition.task_role.add_to_principal_policy(
            iam.PolicyStatement(
                actions=["ecs:UpdateTaskProtection", "ecs:GetTaskProtection"],
                resources=[
                    f"arn:aws:ecs:{self.region}:{self.account}:task/{cluster.cluster_name}/*"
                ],
            )
        )

        # After an upload, the API starts a worker task if none is running (worker/sqs.py).
        api.task_definition.default_container.add_environment(
            "SDRAG_WORKER_CLUSTER", cluster.cluster_name
        )
        api.task_definition.default_container.add_environment(
            "SDRAG_WORKER_SERVICE", worker.service.service_name
        )
        api.task_definition.task_role.add_to_principal_policy(
            iam.PolicyStatement(
                actions=["ecs:DescribeServices", "ecs:UpdateService"],
                resources=[worker.service.service_arn],
            )
        )

        # The log viewer (api/logs_api.py) runs Logs Insights queries on both log groups.
        api.task_definition.default_container.add_environment(
            "SDRAG_LOG_GROUPS", f"{api_logs.log_group_name},{worker_logs.log_group_name}"
        )
        api.task_definition.task_role.add_to_principal_policy(
            iam.PolicyStatement(
                actions=["logs:StartQuery"],
                resources=[api_logs.log_group_arn, worker_logs.log_group_arn],
            )
        )
        api.task_definition.task_role.add_to_principal_policy(
            iam.PolicyStatement(actions=["logs:GetQueryResults"], resources=["*"])
        )  # this action takes no resource, so "*"

        # ---- permissions ----
        bedrock = iam.PolicyStatement(
            # Converse is allowed by InvokeModel. ConverseStream (the streamed answer,
            # /api/chat/stream) is allowed by InvokeModelWithResponseStream. Without the
            # second one, every streamed answer failed with AccessDenied (found in the
            # 11/26 rehearsal deploy).
            actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
            resources=[f"arn:aws:bedrock:{self.region}::foundation-model/{m}" for m in MODELS],
        )
        roles = (
            api.task_definition.task_role,
            worker.task_definition.task_role,
            self.ingest_task.task_role,
        )
        for role in roles:
            role.add_to_principal_policy(bedrock)
            data.search.grant_read_write(role)
        # the first two roles only: the corpus ingest task keeps no per-user records
        for role in roles[:2]:
            data.records_table.grant_read_write_data(role)
        data.files_bucket.grant_put(api.task_definition.task_role, "uploads/*")
        data.queue.grant_send_messages(api.task_definition.task_role)
        data.files_bucket.grant_read(worker.task_definition.task_role, "uploads/*")
        # The OCR check (ingest/ocr.py CheckedOcr) also reads scanned pages with Textract.
        # The API only puts uploads in the queue, so it does not run OCR in AWS. Textract
        # has no resource-level permissions: "*" is the only resource it accepts.
        textract = iam.PolicyStatement(actions=["textract:AnalyzeDocument"], resources=["*"])
        for role in (worker.task_definition.task_role, self.ingest_task.task_role):
            role.add_to_principal_policy(textract)

        # ---- web ----
        # Security headers: HSTS, nosniff, X-Frame-Options DENY (the managed
        # SECURITY_HEADERS policy sends SAMEORIGIN instead), and Referrer-Policy.
        # There is no CSP. A CSP strict enough to matter could block the Cognito login
        # redirect or the API calls, and it would need its own testing.
        headers = cf.ResponseHeadersPolicy(
            self,
            "SecurityHeaders",
            security_headers_behavior=cf.ResponseSecurityHeadersBehavior(
                strict_transport_security=cf.ResponseHeadersStrictTransportSecurity(
                    access_control_max_age=Duration.days(365), override=True
                ),
                content_type_options=cf.ResponseHeadersContentTypeOptions(override=True),
                frame_options=cf.ResponseHeadersFrameOptions(
                    frame_option=cf.HeadersFrameOption.DENY, override=True
                ),
                referrer_policy=cf.ResponseHeadersReferrerPolicy(
                    referrer_policy=cf.HeadersReferrerPolicy.STRICT_ORIGIN_WHEN_CROSS_ORIGIN,
                    override=True,
                ),
            ),
        )
        distribution = cf.Distribution(
            self,
            "Web",
            default_root_object="index.html",
            default_behavior=cf.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(site_bucket),
                viewer_protocol_policy=cf.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                response_headers_policy=headers,
            ),
            additional_behaviors={
                "/api/*": cf.BehaviorOptions(
                    origin=origins.LoadBalancerV2Origin(
                        api.load_balancer,
                        protocol_policy=cf.OriginProtocolPolicy.HTTP_ONLY,
                        custom_headers={"X-Origin-Verify": origin_secret},
                        read_timeout=Duration.seconds(60),
                    ),
                    viewer_protocol_policy=cf.ViewerProtocolPolicy.HTTPS_ONLY,
                    allowed_methods=cf.AllowedMethods.ALLOW_ALL,
                    cache_policy=cf.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cf.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
                    response_headers_policy=headers,
                )
            },
        )
        url = f"https://{distribution.distribution_domain_name}"

        client = cognito.UserPoolClient(
            self,
            "WebClient",
            user_pool=data.user_pool,
            # A browser app cannot keep a secret, so it uses PKCE instead.
            generate_secret=False,
            # Admin password sign-in needs AWS credentials. It is used by scripted checks
            # (eval/upload_bench.py). The browser signs in on the managed login page.
            auth_flows=cognito.AuthFlow(admin_user_password=True, user_srp=True),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=[cognito.OAuthScope.OPENID, cognito.OAuthScope.EMAIL],
                callback_urls=[f"{url}/"],
                logout_urls=[f"{url}/"],
            ),
            id_token_validity=Duration.hours(1),
        )
        cognito.CfnManagedLoginBranding(
            self,
            "LoginBranding",
            user_pool_id=data.user_pool.user_pool_id,
            client_id=client.user_pool_client_id,
            use_cognito_provided_values=True,
        )
        # Only the API checks sign-in tokens (api/auth.py); the worker does not.
        api.task_definition.default_container.add_environment(
            "SDRAG_COGNITO_CLIENT_ID", client.user_pool_client_id
        )

        # The deployments' helper Lambda logs here (kept 14 days), instead of in a log
        # group that never expires.
        deploy_logs = logs.LogGroup(
            self,
            "SiteDeployLogs",
            retention=logs.RetentionDays.TWO_WEEKS,
            removal_policy=RemovalPolicy.DESTROY,
        )
        dist_files = s3deploy.Source.asset(str(ROOT / "frontend" / "dist"))
        # The asset files with a hash in their name (default caching). Old ones are kept
        # (prune=False below).
        site_files = s3deploy.BucketDeployment(
            self,
            "SiteFiles",
            destination_bucket=site_bucket,
            sources=[dist_files],
            # These two belong to SiteEntry below: this deployment neither uploads nor
            # deletes them.
            exclude=["index.html", "config.json"],
            # Old asset files are kept. With pruning, they were deleted before SiteEntry
            # wrote the new index.html, and a page opened in between asked for scripts
            # that were gone (a blank page for some seconds). The cost: earlier builds'
            # files stay in the bucket (a few hundred KB each).
            prune=False,
            log_group=deploy_logs,
        )
        # index.html and config.json name the current asset files and the Cognito client.
        # A browser must not cache them. Otherwise, after a deploy it keeps the
        # previous build and its config.json. They are written after the assets, and then the
        # CloudFront cache is cleared.
        site_entry = s3deploy.BucketDeployment(
            self,
            "SiteEntry",
            destination_bucket=site_bucket,
            distribution=distribution,
            cache_control=[s3deploy.CacheControl.no_cache()],
            exclude=["*"],
            include=["index.html", "config.json"],
            prune=False,  # the asset files belong to SiteFiles, so do not delete them
            log_group=deploy_logs,
            sources=[
                dist_files,
                s3deploy.Source.json_data(
                    "config.json",
                    {
                        "authority": f"https://cognito-idp.{self.region}.amazonaws.com/{data.user_pool.user_pool_id}",
                        "clientId": client.user_pool_client_id,
                        "domain": data.login_domain.base_url(),
                    },
                ),
            ],
        )
        site_entry.node.add_dependency(site_files)

        CfnOutput(self, "Url", value=url)
        CfnOutput(self, "UserPoolId", value=data.user_pool.user_pool_id)
        CfnOutput(self, "ApiLogGroup", value=api_logs.log_group_name)
        CfnOutput(self, "WorkerLogGroup", value=worker_logs.log_group_name)
        CfnOutput(self, "ClusterName", value=cluster.cluster_name)
        CfnOutput(self, "IngestTaskDef", value=self.ingest_task.task_definition_arn)
        CfnOutput(self, "Bucket", value=data.files_bucket.bucket_name)
