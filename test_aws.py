import boto3
from config import config

def test_aws_connection():
    """Test AWS connectivity."""
    
    # Test S3
    try:
        s3 = boto3.client('s3', region_name=config.region)
        response = s3.list_buckets()
        print("✅ S3 Connection Successful")
        print(f"Found buckets: {[b['Name'] for b in response['Buckets']]}")
    except Exception as e:
        print(f"❌ S3 Connection Failed: {e}")
    
    # Test Bedrock
    try:
        bedrock = boto3.client('bedrock', region_name=config.region)
        response = bedrock.list_foundation_models()
        print("✅ Bedrock Connection Successful")
        print(f"Found {len(response['modelSummaries'])} models")
    except Exception as e:
        print(f"❌ Bedrock Connection Failed: {e}")

if __name__ == "__main__":
    test_aws_connection()