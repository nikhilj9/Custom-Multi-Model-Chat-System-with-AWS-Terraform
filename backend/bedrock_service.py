import boto3
from typing import List, Dict, Generator, Tuple
from functools import lru_cache
import time
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

class BedrockService:
    """Handles AWS Bedrock API interactions with clean credential management."""
    
    def __init__(self, region: str = "us-east-1"):
        """Initialize clients using default AWS credentials."""
        self.region = region
        self.client = boto3.client('bedrock')
        self.runtime_client = boto3.client('bedrock-runtime')
        self._models_cache = None
        self._models_cache_time = 0
        self._cache_ttl = 300  # 5 minutes

    def get_available_models(self) -> List[Dict]:
        """Get active text generation models, with caching."""
        if self._valid_cache():
            return self._models_cache

        try:
            response = self.client.list_foundation_models()
            models = response.get('modelSummaries', [])
            
            text_models = [
                model for model in models 
                if ('TEXT' in model.get('outputModalities', []) 
                    and model.get('modelLifecycle', {}).get('status') == 'ACTIVE')
            ]
            
            self._update_cache(text_models)
            return text_models
            
        except Exception as e:
            logger.error(f"Model fetch failed: {e}")
            return self._models_cache or []

    def generate_response(self, model_id: str, messages: List[Dict]) -> Generator[Tuple[str, Dict], None, None]:
        """Generate streaming response using the specified model."""
        formatted_messages = [
            {'role': msg.get('role', 'user'), 'content': [{'text': msg.get('content', '')}]}
            for msg in messages
        ]
        
        actual_model_id = self._get_model_id(model_id)
        logger.info(f"Generating with model: {actual_model_id}")
        
        try:
            stream = self.runtime_client.converse_stream(
                modelId=actual_model_id,
                messages=formatted_messages
            )
            
            for event in stream.get('stream', []):
                if 'contentBlockDelta' in event:
                    yield event['contentBlockDelta']['delta'].get('text', ''), event
                elif 'metadata' in event:
                    yield '', event
        except Exception as e:
            raise RuntimeError(f"Bedrock API error: {e}")

    def test_connection(self) -> bool:
        """Test connection to AWS Bedrock."""
        try:
            self.client.list_foundation_models()
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def _valid_cache(self) -> bool:
        """Check if cached models are still valid."""
        return (self._models_cache and 
                time.time() - self._models_cache_time < self._cache_ttl)

    def _update_cache(self, models: List[Dict]):
        """Update model cache with timestamp."""
        self._models_cache = models
        self._models_cache_time = time.time()

    def _get_model_id(self, model_id: str) -> str:
        """Convert model ID to proper format (ARN if needed)."""

        # response = self.client.list_inference_profiles()
        # inference_profile_ids = [profile["inferenceProfileId"] for profile in response.get("inferenceProfileSummaries", [])]

        # matches = [model_id for model_id in inference_profile_ids if model_id in model_id]
        # if matches:
        #     print(f"First matched ID (list comprehension): {matches}")

        try:
            model_details = self.client.get_foundation_model(modelIdentifier=model_id)
        except Exception as e:
            logger.error(f"Invalid model ID {model_id}: {e}")
            raise ValueError(f"Unavailable model: {model_id}")

        if "INFERENCE_PROFILE" in model_details["modelDetails"]["inferenceTypesSupported"]:
            arn = f"us.{model_id}"
            logger.info(f"Using inference profile ARN: {arn}")
            return arn
        
        return model_id