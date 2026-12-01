"""The network layer: the VPC, its subnets and the security groups.

This is a design at the assignment's scale. It has no NAT gateway, which saves about
$43 a month:
- PUBLIC subnets hold the ALB and the ECS tasks. The tasks get a public IP, so they
  can call AWS APIs (Bedrock, ECR, SQS, ...) directly. Their security group accepts
  traffic only from the ALB, so nothing on the internet can reach them.
- ISOLATED subnets hold OpenSearch. They have no route to or from the internet at all.
- An S3 gateway endpoint (free) keeps S3 traffic on the AWS network.

Production would instead put tasks in private subnets behind NAT or VPC
interface endpoints (see docs/design.md, "Limitations").
"""

from aws_cdk import Stack
from aws_cdk import aws_ec2 as ec2
from constructs import Construct

API_PORT = 8000


class NetworkStack(Stack):
    @property
    def availability_zones(self) -> list[str]:
        # A fixed list of AZs. This stops CDK from looking the AZs up and saving the
        # result (which includes the account ID) in cdk.context.json.
        return [f"{self.region}a", f"{self.region}b"]

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # An ALB needs subnets in at least two Availability Zones.
        self.vpc = ec2.Vpc(
            self,
            "Vpc",
            ip_addresses=ec2.IpAddresses.cidr("10.0.0.0/16"),
            max_azs=2,
            nat_gateways=0,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="public", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=24
                ),
                ec2.SubnetConfiguration(
                    name="isolated", subnet_type=ec2.SubnetType.PRIVATE_ISOLATED, cidr_mask=24
                ),
            ],
            gateway_endpoints={
                "S3": ec2.GatewayVpcEndpointOptions(service=ec2.GatewayVpcEndpointAwsService.S3)
            },
        )

        # The security groups are defined here (not in each stack), so the rules between
        # the layers can be seen in one place:
        #   CloudFront --80--> ALB --8000--> app tasks --443--> OpenSearch
        self.alb_sg = ec2.SecurityGroup(
            self, "AlbSg", vpc=self.vpc, description="ALB: public HTTP/HTTPS"
        )
        # CloudFront reaches the ALB over HTTP on port 80 (the only listener). The
        # listener refuses requests without CloudFront's secret header (app.py).
        # Limiting this rule to CloudFront's prefix list would need a lookup at synth
        # time, so it is listed under the limitations instead.
        self.alb_sg.add_ingress_rule(ec2.Peer.any_ipv4(), ec2.Port.tcp(80), "HTTP from CloudFront")

        self.app_sg = ec2.SecurityGroup(
            self, "AppSg", vpc=self.vpc, description="ECS tasks (API and worker)"
        )
        self.app_sg.add_ingress_rule(self.alb_sg, ec2.Port.tcp(API_PORT), "API from ALB only")

        self.search_sg = ec2.SecurityGroup(
            self,
            "SearchSg",
            vpc=self.vpc,
            description="OpenSearch domain",
            allow_all_outbound=False,
        )
        self.search_sg.add_ingress_rule(self.app_sg, ec2.Port.tcp(443), "OpenSearch from app tasks")
