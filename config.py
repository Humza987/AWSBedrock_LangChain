import os
from dataclasses import dataclass

# Only load dotenv if file exists (local dev)
try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

@dataclass
class AWSConfig:
    # Lambda automatically sets AWS_REGION, AWS_DEFAULT_REGION
    region: str = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    s3_bucket: str = os.getenv("S3_BUCKET", "aml-rag-documents")
    
config = AWSConfig()