"""RG-Network Stack: VPC, Subnets, Route Tables, Security Groups, RDS PostgreSQL, VPC Lattice resources.

Converts CreateRG-NetWork.yaml into CDK Python.
"""

from aws_cdk import (
    CfnOutput,
    Fn,
    Stack,
)
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_rds as rds
from aws_cdk import aws_vpclattice as vpclattice
from constructs import Construct


class RgNetworkStack(Stack):
    """Stack 1: Creates VPC01, private subnets, RDS PostgreSQL, VPC Lattice Resource Gateway and Configuration.

    Exports VPC ID, CIDR block, subnet IDs, security group IDs, and Resource Configuration ARN/ID.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        az_name_01: str = "ap-northeast-1a",
        az_name_02: str = "ap-northeast-1c",
        vpc_cidr_block: str = "10.0.0.0/16",
        private_subnet_cidr_01: str = "10.0.1.0/24",
        private_subnet_cidr_02: str = "10.0.2.0/24",
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ============================================================
        # VPC and Networking
        # ============================================================

        # VPC01
        vpc01 = ec2.CfnVPC(
            self,
            "VPC01",
            cidr_block=vpc_cidr_block,
            enable_dns_hostnames=True,
            enable_dns_support=True,
            tags=[{"key": "Name", "value": "VPC01"}],
        )

        # PrivateSubnet01
        private_subnet_01 = ec2.CfnSubnet(
            self,
            "PrivateSubnet01",
            vpc_id=vpc01.ref,
            cidr_block=private_subnet_cidr_01,
            availability_zone=az_name_01,
            tags=[{"key": "Name", "value": "PrivateSubnet01"}],
        )
        private_subnet_01.add_dependency(vpc01)

        # PrivateSubnet02
        private_subnet_02 = ec2.CfnSubnet(
            self,
            "PrivateSubnet02",
            vpc_id=vpc01.ref,
            cidr_block=private_subnet_cidr_02,
            availability_zone=az_name_02,
            tags=[{"key": "Name", "value": "PrivateSubnet02"}],
        )
        private_subnet_02.add_dependency(vpc01)

        # PrivateRtbl01
        private_rtbl_01 = ec2.CfnRouteTable(
            self,
            "PrivateRtbl01",
            vpc_id=vpc01.ref,
            tags=[{"key": "Name", "value": "PrivateRtbl01"}],
        )

        # PrivateRtbl02
        private_rtbl_02 = ec2.CfnRouteTable(
            self,
            "PrivateRtbl02",
            vpc_id=vpc01.ref,
            tags=[{"key": "Name", "value": "PrivateRtbl02"}],
        )

        # Subnet Route Table Associations
        ec2.CfnSubnetRouteTableAssociation(
            self,
            "PrivateSubnetRouteTblAssociation01",
            route_table_id=private_rtbl_01.ref,
            subnet_id=private_subnet_01.ref,
        )

        ec2.CfnSubnetRouteTableAssociation(
            self,
            "PrivateSubnetRouteTblAssociation02",
            route_table_id=private_rtbl_02.ref,
            subnet_id=private_subnet_02.ref,
        )

        # ============================================================
        # Security Groups
        # ============================================================

        # ResourceGatewaySecGrp - no ingress rules
        resource_gateway_sec_grp = ec2.CfnSecurityGroup(
            self,
            "ResourceGatewaySecGrp",
            group_description="ResourceGatewaySecGrp",
            vpc_id=vpc01.ref,
            tags=[{"key": "Name", "value": "ResourceGatewaySecGrp"}],
        )

        # PrivateSubnetSecGrp01 - ingress TCP 5432 from ResourceGatewaySecGrp
        private_subnet_sec_grp_01 = ec2.CfnSecurityGroup(
            self,
            "PrivateSubnetSecGrp01",
            group_description="PrivateSecGrp01",
            vpc_id=vpc01.ref,
            security_group_ingress=[
                ec2.CfnSecurityGroup.IngressProperty(
                    ip_protocol="tcp",
                    from_port=5432,
                    to_port=5432,
                    source_security_group_id=resource_gateway_sec_grp.ref,
                )
            ],
            tags=[{"key": "Name", "value": "PrivateSecGrp01"}],
        )

        # PrivateSubnetSecGrp02 - no ingress rules
        private_subnet_sec_grp_02 = ec2.CfnSecurityGroup(
            self,
            "PrivateSubnetSecGrp02",
            group_description="PrivateSecGrp02",
            vpc_id=vpc01.ref,
            tags=[{"key": "Name", "value": "PrivateSecGrp02"}],
        )

        # ============================================================
        # RDS PostgreSQL
        # ============================================================

        # RDSSubnetGrp01
        rds_subnet_grp_01 = rds.CfnDBSubnetGroup(
            self,
            "RDSSubnetGrp01",
            db_subnet_group_description="DB Subnet Group for RDS Instance",
            db_subnet_group_name="rdssubnetgrp",
            subnet_ids=[private_subnet_01.ref, private_subnet_02.ref],
            tags=[{"key": "Name", "value": "RDSSubnetGrp01"}],
        )
        rds_subnet_grp_01.add_dependency(private_subnet_01)

        # Use CloudFormation dynamic reference to resolve KMS Key ID from SSM at deploy time
        # This matches the original template: {{resolve:ssm:MyKMSKeyID}}
        kms_key_id = "{{resolve:ssm:MyKMSKeyID}}"

        # RDS01 - PostgreSQL instance
        rds01 = rds.CfnDBInstance(
            self,
            "RDS01",
            db_instance_class="db.t3.small",
            db_instance_identifier="rds-pgsql",
            db_name="db01",
            allocated_storage="20",
            engine="postgres",
            engine_version="16.6",
            availability_zone=az_name_01,
            master_username="postgres",
            manage_master_user_password=True,
            master_user_secret=rds.CfnDBInstance.MasterUserSecretProperty(
                kms_key_id=kms_key_id,
            ),
            publicly_accessible=False,
            network_type="IPV4",
            storage_type="gp2",
            vpc_security_groups=[private_subnet_sec_grp_01.ref],
            db_subnet_group_name=rds_subnet_grp_01.ref,
            tags=[{"key": "Name", "value": "RDS01"}],
        )
        rds01.add_dependency(rds_subnet_grp_01)

        # ============================================================
        # VPC Lattice Resources
        # ============================================================

        # ResourceGateway01
        resource_gateway_01 = vpclattice.CfnResourceGateway(
            self,
            "ResourceGateway01",
            ip_address_type="IPV4",
            name="my-rgw",
            security_group_ids=[resource_gateway_sec_grp.ref],
            subnet_ids=[private_subnet_01.ref, private_subnet_02.ref],
            vpc_identifier=vpc01.ref,
            tags=[{"key": "Name", "value": "my-rgw"}],
        )

        # ResourceConfig01
        resource_config_01 = vpclattice.CfnResourceConfiguration(
            self,
            "ResourceConfig01",
            name="my-rcf",
            resource_configuration_type="ARN",
            resource_gateway_id=resource_gateway_01.ref,
            resource_configuration_definition=vpclattice.CfnResourceConfiguration.ResourceConfigurationDefinitionProperty(
                arn_resource=rds01.attr_db_instance_arn,
            ),
            tags=[{"key": "Name", "value": "my-rcf"}],
        )
        resource_config_01.add_dependency(rds01)

        # ============================================================
        # Outputs / Exports
        # ============================================================

        CfnOutput(
            self,
            "VPC01ID",
            description="The ID of My VPC",
            value=vpc01.ref,
            export_name=Fn.sub("${AWS::StackName}--VPCId"),
        )

        CfnOutput(
            self,
            "VPC01CidrBlock",
            description="The CIDR block of My VPC",
            value=vpc01.attr_cidr_block,
            export_name=Fn.sub("${AWS::StackName}--VPCCidrBlock"),
        )

        CfnOutput(
            self,
            "PrivateSubnet01ID",
            description="The ID of My Private Subnet for Azname01",
            value=private_subnet_01.ref,
            export_name=Fn.sub("${AWS::StackName}--PrivateSubnet01ID"),
        )

        CfnOutput(
            self,
            "PrivateSubnet02ID",
            description="The ID of My Private Subnet for Azname02",
            value=private_subnet_02.ref,
            export_name=Fn.sub("${AWS::StackName}--PrivateSubnet02ID"),
        )

        CfnOutput(
            self,
            "PrivateSubnetSecGrp01ID",
            description="The ID of Private Security Group 01",
            value=private_subnet_sec_grp_01.ref,
            export_name=Fn.sub("${AWS::StackName}--PrivateSubnetSecGrp01ID"),
        )

        CfnOutput(
            self,
            "PrivateSubnetSecGrp02ID",
            description="The ID of Private Security Group 02",
            value=private_subnet_sec_grp_02.ref,
            export_name=Fn.sub("${AWS::StackName}--PrivateSubnetSecGrp02ID"),
        )

        CfnOutput(
            self,
            "ResourceConfigARN",
            description="Resource Configuration ARN",
            value=resource_config_01.ref,
            export_name=Fn.sub("${AWS::StackName}--ResourceConfigARN"),
        )

        CfnOutput(
            self,
            "ResourceConfigID",
            description="Resource Configuration ID",
            value=resource_config_01.attr_id,
            export_name=Fn.sub("${AWS::StackName}--ResourceConfigID"),
        )

        # ============================================================
        # Stack properties for CDK cross-stack references
        # ============================================================

        self.vpc_id: str = vpc01.ref
        self.vpc_cidr_block: str = vpc01.attr_cidr_block
        self.private_subnet_01_id: str = private_subnet_01.ref
        self.private_subnet_02_id: str = private_subnet_02.ref
        self.private_subnet_sec_grp_01_id: str = private_subnet_sec_grp_01.ref
        self.private_subnet_sec_grp_02_id: str = private_subnet_sec_grp_02.ref
        self.resource_config_arn: str = resource_config_01.ref
        self.resource_config_id: str = resource_config_01.attr_id
