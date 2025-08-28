# Minimal Bedrock client wrapper (stub)
import os
import boto3

def invoke_bedrock(prompt: str, model_id: str = "anthropic.claude-3-5-sonnet-20240620-v1:0") -> str:
    client = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION","us-east-1"))
    # NOTE: Replace with real payload per model contract
    return f"[bedrock:{model_id}] -> {prompt[:80]}..."
