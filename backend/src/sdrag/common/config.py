"""Application settings, read from environment variables (each one starts with SDRAG_).

In ECS, the values come from the task definition (plain values) or from Secrets
Manager (secrets). Locally, they can come from a .env file.
"""

import os

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SDRAG_", env_file=".env", extra="ignore")

    env: str = "local"
    aws_region: str = "ap-southeast-2"
    # The OCR model for scanned PDF pages: a Bedrock vision model (eval/ocr_bench.py).
    ocr_model: str = "qwen.qwen3-vl-235b-a22b"
    # Empty means no cache. Set it locally to avoid paying twice for the same page.
    ocr_cache_dir: str = ""
    # Textract reads each scanned page too. If the model invented text on a page, the
    # page keeps Textract's text instead.
    ocr_check: bool = True
    # Embeddings: Titan Text Embeddings v2 (eval/embed_bench.py).
    embed_model: str = "amazon.titan-embed-text-v2:0"
    embed_dims: int = 1024
    embed_cache_dir: str = ""
    # The search index. For local development, start it with infra/local/opensearch/up.sh.
    opensearch_url: str = "http://127.0.0.1:9200"
    index: str = "chunks-structure"
    # The model for the reranker, query translation, the agent and the answers
    # (chosen with eval/run_retrieval.py on the dev set).
    llm_model: str = "zai.glm-4.7"
    # Sign-in: "cognito" in AWS. "dev" locally, where the user comes from the
    # X-Dev-User header.
    auth_mode: str = "dev"
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""
    # Per-user records and uploads: the DynamoDB table, S3 bucket and SQS queue in AWS.
    # When empty (local runs), memory, the local disk and a thread are used instead.
    table: str = ""
    upload_bucket: str = ""
    upload_queue_url: str = ""
    upload_dir: str = "/tmp/sdrag-uploads"
    # The worker service that the API wakes after an upload (worker/sqs.py).
    worker_cluster: str = ""
    worker_service: str = ""
    # The evaluators' log viewer: CloudWatch log groups (comma-separated) in AWS.
    # Locally, the file that the API's printed output is redirected to.
    log_groups: str = ""
    local_log_file: str = "../data/raw/logs/api-local.log"

    @model_validator(mode="after")
    def _no_dev_auth_in_aws(self):
        """Refuse "dev" sign-in anywhere but on a developer's machine."""
        if self.env != "local" and self.auth_mode != "cognito":
            raise ValueError("auth_mode must be 'cognito' outside local development")
        # Also refuse it in an ECS task (its metadata endpoint is set), even if
        # SDRAG_ENV were missing.
        if os.environ.get("ECS_CONTAINER_METADATA_URI_V4") and self.auth_mode != "cognito":
            raise ValueError("auth_mode 'dev' is not allowed in an ECS task")
        return self


settings = Settings()
