"""The CDK app's entry point.

All Regional resources go to the project's selected Region (ap-southeast-2).
The account ID is not written in the code. The CDK CLI fills in CDK_DEFAULT_ACCOUNT
from the current AWS credentials, so the public repo does not show it.
"""

import os

import aws_cdk as cdk

from stacks.app import AppStack
from stacks.cicd import CiCdStack
from stacks.data import DataStack
from stacks.network import NetworkStack

REGION = "ap-southeast-2"

app = cdk.App()
env = cdk.Environment(account=os.environ.get("CDK_DEFAULT_ACCOUNT"), region=REGION)

network = NetworkStack(app, "SdRag-Network", env=env)
# Termination protection is on for the real deployment. A rehearsal passes
# -c rehearsal=true to turn it off.
rehearsal = app.node.try_get_context("rehearsal") == "true"
# The address that the dead-letter-queue alarm sends mail to. The deploy job sets it
# from a secret, so the address is neither in the repo nor in the job log.
alarm_email = os.environ.get("ALARM_EMAIL") or None
data = DataStack(
    app,
    "SdRag-Data",
    network=network,
    alarm_email=alarm_email,
    env=env,
    termination_protection=not rehearsal,
)
AppStack(app, "SdRag-App", network=network, data=data, env=env)
CiCdStack(app, "SdRag-CiCd", bucket_name=data.files_bucket.bucket_name, env=env)

cdk.Tags.of(app).add("project", "sd-rag")

app.synth()
