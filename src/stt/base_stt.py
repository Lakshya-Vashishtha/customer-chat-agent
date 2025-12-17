"""
Speech-to-Text (STT) Service using OpenAI Whisper
"""

import os
import tempfile
import asyncio
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class BaseSTTService(ABC):
    """Abstract base class for STT services."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the STT service."""
        pass
    
    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> str:
        """Transcribe audio bytes to text."""
        pass
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status of the STT service."""
        return {
            "initialized": self.is_initialized,
            "service_type": self.__class__.__name__
        }


class WhisperSTTService(BaseSTTService):
    """STT service using OpenAI Whisper (local model)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = None
        
    async def initialize(self) -> None:
        """Initialize Whisper model."""
        try:
            import whisper
            
            # Get model name from config
            model_name = self.config.get("model", "base")
            logger.info(f"Loading Whisper model: {model_name}")
            
            # Load Whisper model (this might take a while for first load)
            self.client = whisper.load_model(model_name)
            
            self.is_initialized = True
            logger.info(f"Whisper STT service initialized with model: {model_name}")
            
        except ImportError:
            logger.error("OpenAI Whisper not installed. Run: pip install openai-whisper")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Whisper STT: {e}")
            raise
    
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> str:
        """Transcribe audio bytes using Whisper."""
        try:
            if not self.is_initialized:
                raise RuntimeError("STT service not initialized")
            
            # Create temporary file for audio
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_file.flush()
                
                try:
                    # Transcribe using Whisper
                    # Run in thread pool to avoid blocking async event loop
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(
                        None, 
                        lambda: self.client.transcribe(temp_file.name)
                    )
                    
                    transcription = result["text"].strip()
                    logger.info(f"Transcription successful: {len(transcription)} characters")
                    return transcription
                    
                finally:
                    # Clean up temporary file
                    try:
                        os.unlink(temp_file.name)
                    except OSError:
                        pass
                        
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status including model info."""
        status = await super().get_health_status()
        status.update({
            "model": self.config.get("model", "base"),
            "client_available": self.client is not None
        })
        return status


class DeepgramSTTService(BaseSTTService):
    """STT service using Deepgram API (alternative implementation)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = None
        
    async def initialize(self) -> None:
        """Initialize Deepgram client."""
        try:
            from deepgram import DeepgramClient
            
            api_key = self.config.get("api_key") or os.getenv("DEEPGRAM_API_KEY")
            if not api_key:
                raise ValueError("Deepgram API key not provided")
            
            self.client = DeepgramClient(api_key)
            self.is_initialized = True
            logger.info("Deepgram STT service initialized")
            
        except ImportError:
            logger.error("Deepgram SDK not installed. Run: pip install deepgram-sdk")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Deepgram STT: {e}")
            raise
    
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> str:
        """Transcribe audio using Deepgram API."""
        try:
            if not self.is_initialized:
                raise RuntimeError("STT service not initialized")
            
            # Prepare audio for Deepgram
            response = await self.client.listen.prerecorded.v("1").transcribe_file(
                {"buffer": audio_bytes},
                {
                    "model": self.config.get("model", "nova-2"),
                    "smart_format": True,
                    "language": "en"
                }
            )
            
            # Extract transcription
            transcription = response["results"]["channels"][0]["alternatives"][0]["transcript"]
            logger.info(f"Deepgram transcription successful: {len(transcription)} characters")
            return transcription
            
        except Exception as e:
            logger.error(f"Deepgram transcription failed: {e}")
            raise


# Factory function to create STT service
def create_stt_service(config: Dict[str, Any]) -> BaseSTTService:
    """Create an STT service based on configuration."""
    service_type = config.get("service_type", "whisper").lower()
    
    if service_type == "whisper":
        return WhisperSTTService(config)
    elif service_type == "deepgram":
        return DeepgramSTTService(config)
    else:
        raise ValueError(f"Unknown STT service type: {service_type}")


# Main STTService class (for backward compatibility)
class STTService(WhisperSTTService):
    """Default STT service using Whisper."""
    pass


# For testing
async def test_stt_service():
    """Test the STT service with a sample audio file."""
    config = {
        "service_type": "whisper",
        "model": "base"
    }
    
    stt = create_stt_service(config)
    await stt.initialize()
    
    # For testing, you would need an actual audio file
    print("STT service initialized successfully!")
    
    health = await stt.get_health_status()
    print(f"Health status: {health}")


if __name__ == "__main__":
    asyncio.run(test_stt_service())