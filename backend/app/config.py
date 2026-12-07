import os
from dataclasses import dataclass

@dataclass
class Settings:
    app_name: str = "AI-Powered Architecture Review Assistant"
    version: str = "2.0.0"
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")
    bedrock_model_id: str = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")
    bedrock_embed_model_id: str = os.getenv("BEDROCK_EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
    bedrock_kb_id: str = os.getenv("BEDROCK_KB_ID", "")
    s3_bucket_name: str = os.getenv("S3_BUCKET_NAME", "")
    database_url: str = os.getenv("DATABASE_URL", "")
    sqlite_path: str = os.getenv(
        "SQLITE_DB_PATH",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "arch_review.db"))
    )
    upload_dir: str = os.getenv(
        "UPLOAD_DIR",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "uploads"))
    )
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
    cognito_user_pool_id: str = os.getenv("COGNITO_USER_POOL_ID", "")
    cognito_client_id: str = os.getenv("COGNITO_CLIENT_ID", "")
    sqs_queue_url: str = os.getenv("SQS_QUEUE_URL", "")
    step_function_arn: str = os.getenv("STEP_FUNCTION_ARN", "")

settings = Settings()
