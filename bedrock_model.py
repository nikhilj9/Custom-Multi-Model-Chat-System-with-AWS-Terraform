import boto3
import json
from botocore.session import Session
from datetime import datetime
import uuid

# Haiku pricing (as of Jan 2025)
PRICING = {
    "input": 0.003 / 1000,      # $0.003 per 1K tokens
    "output": 0.015 / 1000       # $0.015 per 1K tokens
}

COST_LOG_FILE = "cost_tracking.jsonl"

session = boto3.Session(profile_name='multimodel-dev')
bedrock = session.client('bedrock-runtime', region_name='us-east-1')

def calculate_cost(input_tokens: int, output_tokens: int) -> dict:

    input_tokens = int(input_tokens)
    output_tokens = int(output_tokens)

    input_cost = input_tokens * PRICING["input"]
    output_cost = output_tokens * PRICING["output"]
    total_cost = input_cost + output_cost
    return {
        "input_cost": round(input_cost,6),
        "output_cost": round(output_cost,6),
        "total_cost": round(total_cost,6),
        "cost_ratio": round((output_cost / total_cost) * 100, 1) if total_cost > 0 else 0
    }

def log_cost_file(cost_data: dict) -> None:
    with open(COST_LOG_FILE, "a") as f:
        f.write(json.dumps(cost_data) + "\n")

def call_bedrock_safely(prompt: str, max_token: int = 1024) -> dict:

    if not prompt or len(prompt) > 10000:
        raise ValueError("Prompt must be between 1 and 10000 characters.")

    if max_token > 4096:
        raise ValueError("max_token should not exceed 4096.")
    
    modelId='global.anthropic.claude-haiku-4-5-20251001-v1:0'
    callId = str(uuid.uuid4())
    timestamp = datetime.now().isoformat() + "Z"

    try:
        response = bedrock.invoke_model(
            modelId=modelId,
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_token,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            })
        )

        response_body = json.loads(response['body'].read())

        if response_body.get('stop_sequence') == 'max_token':
            print("Warning: Response was trucnated at max token limit")

        input_tokens = response_body["usage"]["input_tokens"]
        output_tokens = response_body["usage"]["output_tokens"]
        cost_breakdown = calculate_cost(input_tokens, output_tokens)

        tracking_record = {
            "timestamp": timestamp,
            "call_id": callId,
            "model_id": modelId,
            "prompt_length_chars": len(prompt),
            "max_tokens_requested": max_token,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "stop_raeson": response_body["stop_reason"],
            "cost_breakdown": cost_breakdown
        }

        log_cost_file(tracking_record)
    
        return{
            "text": response_body["content"][0]["text"],
            "stop_reason": response_body["stop_reason"],
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "cost_breakdown": cost_breakdown
        }

    except Exception as e:
        print(f"Error calling Bedrock: {e}")
        raise

def print_cost_summary(result: dict) -> None:

    cb = result["cost_breakdown"]
    print(f"\n--- Cost Breakdown ---")
    print(f"Input:  {result['input_tokens']:>5} tokens * ${PRICING['input']:.6f} = ${cb['input_cost']:.6f}")
    print(f"Output: {result['output_tokens']:>5} tokens * ${PRICING['output']:.6f} = ${cb['output_cost']:.6f}")
    print(f"Total:  {result['total_tokens']:>5} tokens = ${cb['total_cost']:.6f}")
    print(f"Output % of total cost: {cb['cost_ratio']:.1f}%")
    print("---------------------\n")

if __name__ == "__main__":
    prompt="what is MLOps?"

    result = call_bedrock_safely(prompt=prompt, max_token=100)

    print(f"Response: {result['text']}\n")
    print(f"Stop reason: {result['stop_reason']}")
    print_cost_summary(result)
    print(f"Data logged to: {COST_LOG_FILE}")
