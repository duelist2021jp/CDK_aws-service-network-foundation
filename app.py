#!/usr/bin/env python3
"""AWS CDK application entry point.

Instantiates four stacks in deployment order:
1. RG-Network (VPC, Subnets, RDS, VPC Lattice Resource Gateway/Configuration)
2. CS-ServiceNetwork (Consumer VPC, NAT GW, VPC Lattice Service Network)
3. CS-PrivateEC2 (Private EC2 instance)
4. SSM-Endpoint (SSM VPC Endpoints)
"""

import aws_cdk as cdk

from stacks import (
    CsPrivateEc2Stack,
    CsServiceNetworkStack,
    RgNetworkStack,
    SsmEndpointStack,
)

app = cdk.App()

# Stack 1: RG-Network
rg_network_stack = RgNetworkStack(
    app,
    "RG-Network",
)

# Stack 2: CS-ServiceNetwork (depends on Stack 1)
cs_service_network_stack = CsServiceNetworkStack(
    app,
    "CS-ServiceNetwork",
    resource_config_id=rg_network_stack.resource_config_id,
)

# Stack 3: CS-PrivateEC2 (depends on Stack 2)
cs_private_ec2_stack = CsPrivateEc2Stack(
    app,
    "CS-PrivateEC2",
    private_subnet_02_id=cs_service_network_stack.private_subnet_02_id,
    private_subnet_sec_grp_02_id=cs_service_network_stack.private_subnet_sec_grp_02_id,
)

# Stack 4: SSM-Endpoint (depends on Stack 2)
ssm_endpoint_stack = SsmEndpointStack(
    app,
    "SSM-Endpoint",
    vpc_id=cs_service_network_stack.vpc_id,
    vpc_cidr_block=cs_service_network_stack.vpc_cidr_block,
    private_subnet_02_id=cs_service_network_stack.private_subnet_02_id,
)

app.synth()
