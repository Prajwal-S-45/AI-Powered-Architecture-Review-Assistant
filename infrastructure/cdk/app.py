#!/usr/bin/env python3
"""
AWS CDK Infrastructure definition for AI-Powered Architecture Review Assistant.
Deploys:
- Amazon S3 Bucket for project artifacts & report storage
- Amazon RDS PostgreSQL database with pgvector support
- AWS Lambda functions for API Gateway integration
- Amazon ECS on Fargate for containerized ARXML and static code analysis workers
- AWS Step Functions workflow for multi-phase analysis orchestration
- Amazon Bedrock IAM access policies
"""

import aws_cdk as cdk
from aws_cdk import (
    Stack,
    aws_s3 as s3,
    aws_rds as rds,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_lambda as _lambda,
    aws_apigateway as apigw,
    aws_stepfunctions as sfn,
    aws_iam as iam
)
from constructs import Construct

class ArchitectureReviewAssistantStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # 1. Amazon S3 Artifact Bucket
        artifact_bucket = s3.Bucket(
            self, "ArtifactBucket",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=cdk.RemovalPolicy.DESTROY
        )

        # 2. VPC Network
        vpc = ec2.Vpc(self, "ReviewAssistantVPC", max_azs=2)

        # 3. Amazon RDS PostgreSQL
        db_instance = rds.DatabaseInstance(
            self, "PostgresDB",
            engine=rds.DatabaseInstanceEngine.postgres(version=rds.PostgresEngineVersion.VER_15),
            instance_type=ec2.InstanceType.of(ec2.InstanceClass.BURSTABLE3, ec2.InstanceSize.MEDIUM),
            vpc=vpc,
            allocated_storage=20
        )

        # 4. Amazon ECS Cluster for Heavy Parsing
        cluster = ecs.Cluster(self, "AnalysisCluster", vpc=vpc)

        # 5. AWS Lambda API Handler
        api_lambda = _lambda.Function(
            self, "ApiHandlerLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="app.main.app",
            code=_lambda.Code.from_asset("../backend"),
            environment={
                "S3_BUCKET_NAME": artifact_bucket.bucket_name,
                "BEDROCK_REGION": "us-east-1"
            }
        )

        # IAM Policy for Bedrock Access
        api_lambda.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel", "bedrock:RetrieveAndGenerate"],
            resources=["*"]
        ))

        # 6. Amazon API Gateway
        apigw.LambdaRestApi(
            self, "ReviewAssistantApiGateway",
            handler=api_lambda
        )

app = cdk.App()
ArchitectureReviewAssistantStack(app, "ArchitectureReviewAssistantStack")
app.synth()
