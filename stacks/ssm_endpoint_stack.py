"""SSM Endpoint Stack: SSM, SSM Messages, EC2 Messages VPC Endpoints.

Converts Create_SSMEndpoint.yaml into CDK Python.
"""

from aws_cdk import (
    Fn,
    Stack,
)
from aws_cdk import aws_ec2 as ec2
from constructs import Construct


class SsmEndpointStack(Stack):
    """Stack 4: Creates SSM Interface VPC Endpoints for Systems Manager connectivity.

    Imports VPC ID, VPC CIDR block, and subnet ID from CS-ServiceNetwork stack.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        vpc_id: str,
        vpc_cidr_block: str,
        private_subnet_02_id: str,
        my_network_stack_name: str = "CS-ServiceNetwork",
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ============================================================
        # Security Group
        # ============================================================

        # SSMEndpointSecGrp - TCP 443 from VPC CIDR block
        ssm_endpoint_sec_grp = ec2.CfnSecurityGroup(
            self,
            "SSMEndpointSecGrp",
            group_description="Security Group for VPC Endpoint (SSM)",
            vpc_id=vpc_id,
            security_group_ingress=[
                ec2.CfnSecurityGroup.IngressProperty(
                    ip_protocol="tcp",
                    from_port=443,
                    to_port=443,
                    cidr_ip=vpc_cidr_block,
                ),
            ],
            tags=[{"key": "Name", "value": "SSMEndpoint-Security-Group"}],
        )

        # ============================================================
        # VPC Endpoint Policy Document (shared by all three endpoints)
        # ============================================================

        policy_document = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": "*",
                    "Action": ["*"],
                    "Resource": ["*"],
                }
            ],
        }

        # ============================================================
        # VPC Endpoints
        # ============================================================

        # MySSMEndpoint - com.amazonaws.{region}.ssm
        my_ssm_endpoint = ec2.CfnVPCEndpoint(
            self,
            "MySSMEndpoint",
            vpc_endpoint_type="Interface",
            service_name=Fn.sub("com.amazonaws.${AWS::Region}.ssm"),
            private_dns_enabled=True,
            vpc_id=vpc_id,
            subnet_ids=[private_subnet_02_id],
            security_group_ids=[ssm_endpoint_sec_grp.ref],
            policy_document=policy_document,
        )
        my_ssm_endpoint.add_dependency(ssm_endpoint_sec_grp)

        # MySSMMSGEndpoint - com.amazonaws.{region}.ssmmessages
        my_ssm_msg_endpoint = ec2.CfnVPCEndpoint(
            self,
            "MySSMMSGEndpoint",
            vpc_endpoint_type="Interface",
            service_name=Fn.sub("com.amazonaws.${AWS::Region}.ssmmessages"),
            private_dns_enabled=True,
            vpc_id=vpc_id,
            subnet_ids=[private_subnet_02_id],
            security_group_ids=[ssm_endpoint_sec_grp.ref],
            policy_document=policy_document,
        )
        my_ssm_msg_endpoint.add_dependency(ssm_endpoint_sec_grp)

        # MySSMEC2MSGEndpoint - com.amazonaws.{region}.ec2messages
        my_ssm_ec2_msg_endpoint = ec2.CfnVPCEndpoint(
            self,
            "MySSMEC2MSGEndpoint",
            vpc_endpoint_type="Interface",
            service_name=Fn.sub("com.amazonaws.${AWS::Region}.ec2messages"),
            private_dns_enabled=True,
            vpc_id=vpc_id,
            subnet_ids=[private_subnet_02_id],
            security_group_ids=[ssm_endpoint_sec_grp.ref],
            policy_document=policy_document,
        )
        my_ssm_ec2_msg_endpoint.add_dependency(ssm_endpoint_sec_grp)
