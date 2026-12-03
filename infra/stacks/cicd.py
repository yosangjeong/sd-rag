"""Access to AWS for GitHub Actions, without stored keys (OIDC).

GitHub gives each workflow run a token. The token is exchanged for short-lived
credentials of the roles below. Their trust policy accepts only this repository.

- DeployRole is for jobs in the `aws` environment only, and that environment allows
  only the main branch. The role assumes the CDK bootstrap roles, which do the actual
  deployment (cdk deploy). So this role itself has no broad permissions.
- EvalRole is for pull requests and for the main branch of the repository. It is used
  by the evaluation gate (.github/workflows/eval.yml). It calls the Bedrock models that
  the retrieval uses and Textract (the OCR check), and it reads the corpus from S3.
  It can only read and call models, so a pull request cannot change anything in the
  project.

This stack is deployed once by hand (cdk deploy SdRag-CiCd). The role ARNs then go
into the repository's Actions variables.
"""

from aws_cdk import CfnOutput, Duration, Stack
from aws_cdk import aws_iam as iam
from constructs import Construct

from stacks.app import MODELS

# The subject of GitHub's token, in the immutable form that the repository uses
# ("use_immutable_subject"). In this form the owner and repository names carry their
# numeric IDs. So a repository that is deleted and created again with the same name
# does not match. To check it:
#   gh api repos/yosangjeong/sd-rag/actions/oidc/customization/sub
REPO = "yosangjeong@22970102/sd-rag@1456241745"


class CiCdStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, bucket_name: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        provider = iam.OpenIdConnectProvider(
            self,
            "GitHub",
            url="https://token.actions.githubusercontent.com",
            client_ids=["sts.amazonaws.com"],
        )

        def principal(sub: list[str]) -> iam.WebIdentityPrincipal:
            return iam.WebIdentityPrincipal(
                provider.open_id_connect_provider_arn,
                conditions={
                    "StringEquals": {
                        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
                    },
                    "StringLike": {"token.actions.githubusercontent.com:sub": sub},
                },
            )

        deploy = iam.Role(
            self,
            "DeployRole",
            # A job with `environment: aws` (deploy.yml) gets the subject
            # "repo:<repo>:environment:aws". The environment allows only the main branch
            # (in the repository settings). There is no ":ref:refs/heads/main" subject on
            # purpose: with it, any workflow on main could deploy without the
            # environment and its protection rules.
            assumed_by=principal([f"repo:{REPO}:environment:aws"]),
            max_session_duration=Duration.hours(1),
        )
        deploy.add_to_policy(
            iam.PolicyStatement(
                actions=["sts:AssumeRole"],
                resources=[f"arn:aws:iam::{self.account}:role/cdk-*-{self.account}-{self.region}"],
            )
        )

        eval_role = iam.Role(
            self,
            "EvalRole",
            assumed_by=principal([f"repo:{REPO}:pull_request", f"repo:{REPO}:ref:refs/heads/main"]),
            max_session_duration=Duration.hours(1),
        )
        eval_role.add_to_policy(
            iam.PolicyStatement(
                actions=["bedrock:InvokeModel"],
                # The same models as the service roles (app.py), so a change of model
                # reaches the evaluation gate too.
                resources=[f"arn:aws:bedrock:{self.region}::foundation-model/{m}" for m in MODELS],
            )
        )
        # The index step runs OCR with the Textract check on (backend config
        # ocr_check=True). Textract accepts only "*" as the resource.
        eval_role.add_to_policy(
            iam.PolicyStatement(actions=["textract:AnalyzeDocument"], resources=["*"])
        )
        eval_role.add_to_policy(
            iam.PolicyStatement(
                actions=["s3:GetObject"], resources=[f"arn:aws:s3:::{bucket_name}/corpus/*"]
            )
        )
        # Listing only under corpus/: the bucket also holds the evaluators' uploads,
        # whose names this role need not see. (A missing corpus file is then a 403, not
        # a 404: S3 checks the list right on a read without the prefix.)
        eval_role.add_to_policy(
            iam.PolicyStatement(
                actions=["s3:ListBucket"],
                resources=[f"arn:aws:s3:::{bucket_name}"],
                conditions={"StringLike": {"s3:prefix": ["corpus/*"]}},
            )
        )
        CfnOutput(self, "DeployRoleArn", value=deploy.role_arn)
        CfnOutput(self, "EvalRoleArn", value=eval_role.role_arn)
