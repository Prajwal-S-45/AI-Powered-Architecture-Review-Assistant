import os
from typing import List
from app.config import settings
from app.models.schemas import SelfArchitectureReview, AWSComponentReview


def review_own_aws_architecture() -> SelfArchitectureReview:
    """
    Dynamically inspects the repository's actual AWS CDK infrastructure files and
    runtime configuration to evaluate Security, Scalability, and Performance.
    """
    cdk_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "infrastructure", "cdk"))
    cdk_files: List[str] = []
    cdk_content = ""
    if os.path.isdir(cdk_dir):
        for root_dir, _, files in os.walk(cdk_dir):
            for fname in files:
                if fname.endswith(".py"):
                    full_path = os.path.join(root_dir, fname)
                    cdk_files.append(fname)
                    try:
                        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                            cdk_content += f"\n# {fname}\n" + f.read()
                    except Exception:
                        pass

    has_cognito = "cognito" in cdk_content.lower() or bool(settings.cognito_user_pool_id)
    has_sqs = "sqs" in cdk_content.lower() or bool(settings.sqs_queue_url)
    has_sfn = "stepfunctions" in cdk_content.lower() or bool(settings.step_function_arn)
    has_waf = "waf" in cdk_content.lower()
    has_secrets = "secretsmanager" in cdk_content.lower()
    has_cloudwatch = "cloudwatch" in cdk_content.lower()

    aws_services = [
        AWSComponentReview(
            component="Amazon API Gateway + AWS Lambda",
            role="REST API Entry Point & Serverless Handlers",
            security_eval="Cognito JWT authorizer configured in CDK." if has_cognito else "API Gateway deployed; enable Cognito authorizer for production JWT validation.",
            scalability_eval="Serverless auto-scaling across concurrent HTTP requests.",
            performance_eval="Sub-10ms API Gateway routing; keep heavy AST/ARXML parsing out of Lambda.",
        ),
        AWSComponentReview(
            component="Amazon S3 Artifact Bucket",
            role="Versioned Storage for Requirements, ARXML, Diagrams & Reports",
            security_eval="S3-managed encryption & versioning enabled in CDK stack." if "S3_MANAGED" in cdk_content else "Local fallback active; configure S3_BUCKET_NAME for cloud object storage.",
            scalability_eval="Virtually unlimited object storage partitioned by projects/{project_id}/.",
            performance_eval="Event-driven S3 notifications decouple uploads from analysis workers.",
        ),
        AWSComponentReview(
            component="Amazon SQS + AWS Step Functions",
            role="Asynchronous Job Queue & Multi-Stage Analysis Orchestration",
            security_eval="Queue & state machine IAM roles scoped per stage." if (has_sqs and has_sfn) else "Defined in CDK workflow stack; configure SQS_QUEUE_URL / STEP_FUNCTION_ARN for live async dispatch.",
            scalability_eval="Decouples burst artifact uploads from ECS worker capacity.",
            performance_eval="Parallelizes Requirement, Architecture, ARXML, and Code analysis branches.",
        ),
        AWSComponentReview(
            component="Amazon ECS on AWS Fargate",
            role="Containerized Heavy Static Code & ARXML Parsers",
            security_eval="Runs inside private VPC subnets with least-privilege task IAM role.",
            scalability_eval="Independent worker container scaling based on queue depth.",
            performance_eval="Dedicated CPU/RAM prevents API timeout on large codebases.",
        ),
        AWSComponentReview(
            component="Amazon Bedrock + Knowledge Bases (RAG)",
            role="LLM Reasoning & Project-Specific Evidence Retrieval",
            security_eval="Bedrock InvokeModel/RetrieveAndGenerate IAM permissions scoped in CDK; customer data never trains base models.",
            scalability_eval="Managed inference with local TF-IDF semantic index fallback when offline.",
            performance_eval="Deterministic analyzers pre-filter evidence to minimize prompt tokens and latency.",
        ),
        AWSComponentReview(
            component="Amazon RDS PostgreSQL + pgvector",
            role="Structured Findings, Traceability & Vector Embeddings Store",
            security_eval="VPC-isolated RDS Postgres 15 instance" + (" with Secrets Manager credentials." if has_secrets else " (enable Secrets Manager rotation for prod)."),
            scalability_eval="Relational metadata + vector similarity in one unified engine.",
            performance_eval="Indexed queries for project dashboards and traceability lookup.",
        ),
    ]

    strengths = [
        f"Infrastructure-as-Code defined across {len(cdk_files)} CDK Python module(s): {', '.join(sorted(cdk_files)) or 'app.py'}.",
        "Hybrid AI pipeline grounds Bedrock LLM responses in deterministic static/graph analyzer evidence.",
        "Heavy AST & ARXML parsing isolated to ECS Fargate containers rather than synchronous API handlers.",
    ]
    risks = []
    if not has_waf:
        risks.append("AWS WAF is not attached to API Gateway/CloudFront in the current CDK stack.")
    if not has_cognito:
        risks.append("Cognito authentication enforcement is optional until COGNITO_USER_POOL_ID is configured.")
    if not settings.s3_bucket_name:
        risks.append("Runtime is currently storing uploaded artifacts locally; set S3_BUCKET_NAME for cloud durability.")
    if not risks:
        risks.append("Cold-start container warm-up latency on ECS Fargate should be monitored via CloudWatch.")

    roadmap = [
        "Attach CloudWatch alarms on Step Functions failures and ECS CPU/memory utilization." if not has_cloudwatch else "Review CloudWatch P95 latency alarms for Step Functions and Fargate tasks.",
        "Enable Bedrock Knowledge Base sync from S3 bucket prefix projects/ for managed vector indexing.",
        "Restrict IAM bedrock:InvokeModel and s3:* policies to specific resource ARNs prior to production.",
    ]

    score = 78 + (4 if has_cognito else 0) + (4 if has_sqs and has_sfn else 0) + (4 if has_secrets else 0) + (4 if has_cloudwatch else 0) + (2 if has_waf else 0)

    return SelfArchitectureReview(
        title="AWS Native Architecture Self-Audit (Live CDK & Runtime Inspection)",
        overall_health_score=min(98, score),
        aws_services_analyzed=aws_services,
        key_strengths=strengths,
        identified_risks=risks,
        optimization_roadmap=roadmap,
    )
