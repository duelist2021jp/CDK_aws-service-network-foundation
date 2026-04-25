"""CS-ServiceNetwork Stack: Consumer VPC, NAT Gateway, VPC Lattice Service Network, Service Network VPC Endpoint.

Converts CreateCS-ServiceNetWork.yaml into CDK Python.
"""

from aws_cdk import (
    CfnOutput,
    Fn,
    Stack,
)
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_vpclattice as vpclattice
from constructs import Construct


class CsServiceNetworkStack(Stack):
    """Stack 2: Creates VPC02, private subnet, IGW, NAT GW, VPC Lattice Service Network.

    Imports Resource Configuration ID from Stack 1 (RG-Network).
    Exports VPC ID, CIDR block, subnet ID, and security group ID.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        resource_config_id: str,
        az_name: str = "ap-northeast-1a",
        vpc_cidr_block: str = "20.0.0.0/16",
        private_subnet_cidr: str = "20.0.1.0/24",
        resource_network_stack_name: str = "RG-Network",
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ============================================================
        # VPC and Networking
        # ============================================================

        # VPC02
        vpc02 = ec2.CfnVPC(
            self,
            "VPC02",
            cidr_block=vpc_cidr_block,
            enable_dns_hostnames=True,
            enable_dns_support=True,
            tags=[{"key": "Name", "value": "VPC02"}],
        )

        # PrivateSubnet02
        private_subnet_02 = ec2.CfnSubnet(
            self,
            "PrivateSubnet02",
            vpc_id=vpc02.ref,
            cidr_block=private_subnet_cidr,
            availability_zone=az_name,
            tags=[{"key": "Name", "value": "PrivateSubnet02"}],
        )
        private_subnet_02.add_dependency(vpc02)

        # IGW02
        igw02 = ec2.CfnInternetGateway(
            self,
            "IGW02",
            tags=[{"key": "Name", "value": "IGW02"}],
        )
        igw02.add_dependency(vpc02)

        # IGWAttachToVPC
        igw_attach_to_vpc = ec2.CfnVPCGatewayAttachment(
            self,
            "IGWAttachToVPC",
            vpc_id=vpc02.ref,
            internet_gateway_id=igw02.ref,
        )

        # NGW02 - Public NAT Gateway (regional)
        ngw02 = ec2.CfnNatGateway(
            self,
            "NGW02",
            connectivity_type="public",
            vpc_id=vpc02.ref,
            tags=[{"key": "Name", "value": "NGW02"}],
        )
        ngw02.add_override("Properties.AvailabilityMode", "regional")
        ngw02.add_dependency(igw_attach_to_vpc)

        # PrivateRtbl02
        private_rtbl_02 = ec2.CfnRouteTable(
            self,
            "PrivateRtbl02",
            vpc_id=vpc02.ref,
            tags=[{"key": "Name", "value": "PrivateRtbl02"}],
        )

        # PrivateRoute02 - default route through NAT Gateway
        private_route_02 = ec2.CfnRoute(
            self,
            "PrivateRoute02",
            route_table_id=private_rtbl_02.ref,
            destination_cidr_block="0.0.0.0/0",
            nat_gateway_id=ngw02.ref,
        )
        private_route_02.add_dependency(ngw02)

        # PrivateSubnetRouteTblAssociation02
        ec2.CfnSubnetRouteTableAssociation(
            self,
            "PrivateSubnetRouteTblAssociation02",
            route_table_id=private_rtbl_02.ref,
            subnet_id=private_subnet_02.ref,
        )

        # ============================================================
        # Security Groups
        # ============================================================

        # PrivateSubnetSecGrp02 - no ingress rules
        private_subnet_sec_grp_02 = ec2.CfnSecurityGroup(
            self,
            "PrivateSubnetSecGrp02",
            group_description="Private-SecGrp",
            vpc_id=vpc02.ref,
            tags=[{"key": "Name", "value": "PrivateSecGrp02"}],
        )

        # ServiceNetworkEndpointSecGrp - TCP 5432 and TCP 443 from PrivateSubnetSecGrp02
        service_network_endpoint_sec_grp = ec2.CfnSecurityGroup(
            self,
            "ServiceNetworkEndpointSecGrp",
            group_description="ServiceNetworkEndpoint-SecGrp",
            vpc_id=vpc02.ref,
            security_group_ingress=[
                ec2.CfnSecurityGroup.IngressProperty(
                    ip_protocol="tcp",
                    from_port=5432,
                    to_port=5432,
                    source_security_group_id=private_subnet_sec_grp_02.ref,
                ),
                ec2.CfnSecurityGroup.IngressProperty(
                    ip_protocol="tcp",
                    from_port=443,
                    to_port=443,
                    source_security_group_id=private_subnet_sec_grp_02.ref,
                ),
            ],
            tags=[{"key": "Name", "value": "ServiceNetworkEndpointSecGrp"}],
        )

        # ============================================================
        # VPC Lattice Service Network
        # ============================================================

        # ServiceNetwork01
        service_network_01 = vpclattice.CfnServiceNetwork(
            self,
            "ServiceNetwork01",
            name="my-service-network",
            auth_type="NONE",
            sharing_config=vpclattice.CfnServiceNetwork.SharingConfigProperty(
                enabled=True,
            ),
            tags=[{"key": "Name", "value": "ServiceNetwork01"}],
        )

        # ServiceNetworkResourceAssociation01
        # Uses CDK cross-stack reference (resource_config_id passed from RG-Network stack)
        vpclattice.CfnServiceNetworkResourceAssociation(
            self,
            "ServiceNetworkResourceAssociation01",
            service_network_id=service_network_01.attr_id,
            resource_configuration_id=resource_config_id,
        )

        # ============================================================
        # Service Network VPC Endpoint
        # ============================================================

        # ServiceNetworkEndpoint01
        ec2.CfnVPCEndpoint(
            self,
            "ServiceNetworkEndpoint01",
            vpc_endpoint_type="ServiceNetwork",
            vpc_id=vpc02.ref,
            service_network_arn=service_network_01.ref,
            subnet_ids=[private_subnet_02.ref],
            security_group_ids=[service_network_endpoint_sec_grp.ref],
            private_dns_enabled=True,
            tags=[{"key": "Name", "value": "ServiceNetworkEndpoint01"}],
        )

        # ============================================================
        # Outputs / Exports
        # ============================================================

        CfnOutput(
            self,
            "VPC02ID",
            description="The ID of My VPC",
            value=vpc02.ref,
            export_name=Fn.sub("${AWS::StackName}--VPCId"),
        )

        CfnOutput(
            self,
            "VPC02CidrBlock",
            description="The CIDR block of My VPC",
            value=vpc02.attr_cidr_block,
            export_name=Fn.sub("${AWS::StackName}--VPCCidrBlock"),
        )

        CfnOutput(
            self,
            "PrivateSubnet02ID",
            description="The ID of My Private Subnet for Azname",
            value=private_subnet_02.ref,
            export_name=Fn.sub("${AWS::StackName}--PrivateSubnet02ID"),
        )

        CfnOutput(
            self,
            "PrivateSubnetSecGrp02ID",
            description="The ID of My Private Security Group",
            value=private_subnet_sec_grp_02.ref,
            export_name=Fn.sub("${AWS::StackName}--PrivateSubnetSecGrp02ID"),
        )

        # ============================================================
        # Stack properties for CDK cross-stack references
        # ============================================================

        self.vpc_id: str = vpc02.ref
        self.vpc_cidr_block: str = vpc02.attr_cidr_block
        self.private_subnet_02_id: str = private_subnet_02.ref
        self.private_subnet_sec_grp_02_id: str = private_subnet_sec_grp_02.ref
