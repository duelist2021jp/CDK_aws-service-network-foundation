"""CS-PrivateEC2 Stack: Private EC2 instance with cross-stack imports.

Converts CreateCS-PrivateEC2.yaml into CDK Python.
"""

from aws_cdk import (
    CfnOutput,
    Fn,
    Stack,
)
from aws_cdk import aws_ec2 as ec2
from constructs import Construct


class CsPrivateEc2Stack(Stack):
    """Stack 3: Creates a private EC2 instance in the consumer VPC.

    Imports subnet and security group from CS-ServiceNetwork stack.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        private_subnet_02_id: str,
        private_subnet_sec_grp_02_id: str,
        my_network_stack_name: str = "CS-ServiceNetwork",
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ============================================================
        # EC2 Instance
        # ============================================================

        # UserData script matching the original template
        user_data_script = "#!/bin/bash\napt update -y\napt dist-upgrade -y\napt install -y postgresql-client-16\n"

        # MyPrivateInstance
        my_private_instance = ec2.CfnInstance(
            self,
            "MyPrivateInstance",
            instance_type="t2.micro",
            image_id="ami-0b2cd2a95639e0e5b",
            iam_instance_profile="EC2Instance_Role",
            credit_specification=ec2.CfnInstance.CreditSpecificationProperty(
                cpu_credits="standard",
            ),
            network_interfaces=[
                ec2.CfnInstance.NetworkInterfaceProperty(
                    associate_public_ip_address=False,
                    device_index="0",
                    subnet_id=private_subnet_02_id,
                    group_set=[private_subnet_sec_grp_02_id],
                ),
            ],
            user_data=Fn.base64(user_data_script),
            tags=[{"key": "Name", "value": "CS-PrivateEC2-Instance"}],
        )

        # ============================================================
        # Outputs
        # ============================================================

        CfnOutput(
            self,
            "MyPrivateInstanceIPaddr",
            description="My Private Instance's Private IP address for AzName",
            value=my_private_instance.attr_private_ip,
        )
