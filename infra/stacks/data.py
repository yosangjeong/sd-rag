"""The resources that hold data (stateful resources).

They are in a stack of their own, so a change to the app never replaces them.

- An OpenSearch 3.7 domain, with the optional nori plugin. It has one t3.small.search
  node in an isolated subnet. Only the app's security group can reach it, over HTTPS
  with IAM (SigV4) authentication, so there are no passwords anywhere.
- A DynamoDB table for each user's records (conversations, upload status), billed on
  demand.
- An S3 bucket for uploads, and for the corpus files and caches that the bulk ingest
  uses.
- An SQS queue for upload jobs. The worker tries a job 3 times. A 4th delivery only
  records the failure. The dead-letter queue (DLQ) keeps what even that could not
  handle. An alarm goes off on the DLQ's first message and sends mail to the address
  given at deploy time (ALARM_EMAIL).
- A Cognito user pool, with users created by the admin only (evaluator accounts), and
  an app client for the managed login page (authorization code + PKCE).

This is the assignment's scale: a single node, no replicas and no dedicated master
nodes. Production would use 3 AZs and replicas (docs/design.md, limitations).
"""

from aws_cdk import CfnOutput, Duration, Fn, RemovalPolicy, Stack
from aws_cdk import aws_cloudwatch as cw
from aws_cdk import aws_cloudwatch_actions as cw_actions
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_opensearchservice as os_
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sqs as sqs
from aws_cdk import custom_resources as cr
from constructs import Construct

from stacks.network import NetworkStack

OPENSEARCH_VERSION = os_.EngineVersion.open_search("3.7")  # the version run locally
# nori (the Korean analyzer) is an optional plugin on AWS OpenSearch Service. It is a
# ZIP-PLUGIN package for each engine version and Region, and it is associated with the
# domain. To find the package id:
#   aws opensearch describe-packages --filters Name=PackageName,Value=analysis-nori
# The first deploy did not have it and failed with
# "Unknown tokenizer type [nori_tokenizer]".
NORI_PACKAGE = {"ap-southeast-2": "G123153125"}  # analysis-nori for OpenSearch_3.7
# The queue's default visibility timeout. It is used only by a receive that does not
# set its own. The worker sets its own (worker/main.py HOLD_S: 5 minutes, renewed every
# minute), so this value does not limit how long a job can run.
QUEUE_VISIBILITY_TIMEOUT = Duration.minutes(30)


class DataStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        network: NetworkStack,
        alarm_email: str | None = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.search = os_.Domain(
            self,
            "Search",
            version=OPENSEARCH_VERSION,
            vpc=network.vpc,
            vpc_subnets=[ec2.SubnetSelection(subnets=[network.vpc.isolated_subnets[0]])],
            security_groups=[network.search_sg],
            capacity=os_.CapacityConfig(
                data_nodes=1,
                # t3.small (2 GB): the index is 33 MB and its vectors about 30 MB, so the
                # JVM heap is more than enough. It halves the largest line of the bill.
                data_node_instance_type="t3.small.search",
                multi_az_with_standby_enabled=False,
            ),
            ebs=os_.EbsOptions(volume_size=20, volume_type=ec2.EbsDeviceVolumeType.GP3),
            zone_awareness=os_.ZoneAwarenessConfig(enabled=False),
            enforce_https=True,
            node_to_node_encryption=True,
            encryption_at_rest=os_.EncryptionAtRestOptions(enabled=True),
            # the index can be rebuilt from S3 in minutes, so it may be deleted
            removal_policy=RemovalPolicy.DESTROY,
        )
        # The domain leaves the decision to IAM. Requests signed by this account's
        # principals are passed on to their identity policies, and only the app's task
        # roles have such a policy (app.py grant_read_write). With no resource policy at
        # all, the domain denied these requests.
        self.search.add_access_policies(
            iam.PolicyStatement(
                principals=[iam.AccountRootPrincipal()],
                actions=["es:ESHttp*"],
                resources=[f"{self.search.domain_arn}/*"],
            )
        )

        # Associating a plugin runs a blue/green deployment of the domain (10-20 minutes).
        # The index is created afterwards, by the corpus ingest task.
        nori = cr.AwsCustomResource(
            self,
            "Nori",
            on_create=cr.AwsSdkCall(
                service="OpenSearch",
                action="associatePackage",
                parameters={
                    "PackageID": NORI_PACKAGE[self.region],
                    "DomainName": self.search.domain_name,
                },
                physical_resource_id=cr.PhysicalResourceId.of("nori"),
                # Only "already associated" is ignored. A wrong package id or engine
                # version (ValidationException, ResourceNotFound) must make the deploy
                # fail. Otherwise the domain would be left without nori, and only the
                # corpus ingest would find out later.
                ignore_error_codes_matching="Conflict.*|ResourceAlreadyExists.*",
            ),
            policy=cr.AwsCustomResourcePolicy.from_statements(
                [
                    iam.PolicyStatement(
                        actions=[
                            "es:AssociatePackage",
                            "es:DescribePackages",
                            "es:DescribeDomain",
                            "es:UpdatePackageScope",
                        ],
                        resources=["*"],
                    )
                ]
            ),
        )
        nori.node.add_dependency(self.search)
        # The access policy above and nori share one CDK helper Lambda. The first one
        # creates it, so a log_group passed here is ignored. Its log group is kept for
        # 14 days like the service logs, not for CDK's default of 2 years. The group
        # exists only with the feature flag @aws-cdk/aws-lambda:useCdkManagedLogGroup
        # (set in cdk.json; not set in the unit tests).
        helper = self.node.find_child("AWS679f53fac002430cb0da5b7982bd2287")
        helper_logs = helper.node.try_find_child("LogGroup")
        if helper_logs:
            helper_logs.node.default_child.retention_in_days = 14
        # scripts/after_deploy.sh finds this domain by name and waits for nori on it
        CfnOutput(self, "SearchDomainName", value=self.search.domain_name)

        self.records_table = ddb.TableV2(
            self,
            "Records",
            partition_key=ddb.Attribute(name="pk", type=ddb.AttributeType.STRING),
            sort_key=ddb.Attribute(name="sk", type=ddb.AttributeType.STRING),
            billing=ddb.Billing.on_demand(),
            removal_policy=RemovalPolicy.DESTROY,
        )

        self.files_bucket = s3.Bucket(
            self,
            "Files",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            lifecycle_rules=[s3.LifecycleRule(prefix="uploads/", expiration=Duration.days(30))],
        )

        dlq = sqs.Queue(self, "UploadsDlq", retention_period=Duration.days(14), enforce_ssl=True)
        self.queue = sqs.Queue(
            self,
            "Uploads",
            visibility_timeout=QUEUE_VISIBILITY_TIMEOUT,
            enforce_ssl=True,
            # 3 tries, plus 1 delivery that records "failed" when every try died in the
            # middle of the job (worker/main.py MAX_TRIES). The DLQ keeps what even that
            # delivery could not handle.
            dead_letter_queue=sqs.DeadLetterQueue(queue=dlq, max_receive_count=4),
        )

        # A message in the DLQ is a file that no one will finish. Say so at once, instead
        # of waiting for someone to look. The mail address is not in the public repo: the
        # deploy job passes it from a secret. Without an address, the alarm still shows
        # in the console.
        self.alarm_topic = sns.Topic(self, "Alarms", enforce_ssl=True)
        if alarm_email:
            # A fixed id. add_subscription(EmailSubscription(...)) names the resource
            # after the address ("Alarms" + its letters). In the 12/1 rehearsal the
            # deploy log printed that name unmasked, because GitHub masks only the
            # exact secret.
            sns.Subscription(
                self,
                "AlarmMail",
                topic=self.alarm_topic,
                endpoint=alarm_email,
                protocol=sns.SubscriptionProtocol.EMAIL,
            )
        dlq_alarm = cw.Alarm(
            self,
            "UploadsDlqNotEmpty",
            alarm_description="an upload job reached the dead-letter queue (docs/operations.md)",
            metric=dlq.metric_approximate_number_of_messages_visible(
                period=Duration.minutes(1), statistic="Maximum"
            ),
            threshold=1,
            comparison_operator=cw.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            evaluation_periods=1,
            treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
        )
        dlq_alarm.add_alarm_action(cw_actions.SnsAction(self.alarm_topic))
        # enforce_ssl gives the topic a policy of its own (one Deny). That policy replaces
        # the default one, which let the account publish. Without this Allow, the alarm
        # went off but failed with "CloudWatch Alarms is not authorized to perform:
        # SNS:Publish" (12/1 rehearsal).
        self.alarm_topic.add_to_resource_policy(
            iam.PolicyStatement(
                principals=[iam.ServicePrincipal("cloudwatch.amazonaws.com")],
                actions=["sns:Publish"],
                resources=[self.alarm_topic.topic_arn],
                conditions={
                    "ArnEquals": {"aws:SourceArn": dlq_alarm.alarm_arn},
                    "StringEquals": {"aws:SourceAccount": self.account},
                },
            )
        )

        self.user_pool = cognito.UserPool(
            self,
            "Users",
            self_sign_up_enabled=False,  # evaluator accounts are created by the admin
            sign_in_aliases=cognito.SignInAliases(email=True),
            password_policy=cognito.PasswordPolicy(min_length=12),
            account_recovery=cognito.AccountRecovery.NONE,
            removal_policy=RemovalPolicy.DESTROY,
        )
        # Evaluator accounts go in this group. Being in it opens the log viewer in the app.
        cognito.CfnUserPoolGroup(
            self,
            "Evaluators",
            user_pool_id=self.user_pool.user_pool_id,
            group_name="evaluators",
            description="may read the service logs",
        )
        # The prefix must be unique across all of AWS. The account id would be unique,
        # but the login URL is public, so a piece of this stack's UUID is used instead.
        stack_uuid = Fn.select(2, Fn.split("/", self.stack_id))
        self.login_domain = self.user_pool.add_domain(
            "Login",
            cognito_domain=cognito.CognitoDomainOptions(
                domain_prefix=Fn.join("-", ["sdrag", Fn.select(0, Fn.split("-", stack_uuid))])
            ),
            managed_login_version=cognito.ManagedLoginVersion.NEWER_MANAGED_LOGIN,
        )
