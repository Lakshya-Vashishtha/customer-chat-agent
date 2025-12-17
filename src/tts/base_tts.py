"""
Text-to-Speech (TTS) Service using Edge TTS and other providers
"""

import os
import asyncio
from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class BaseTTSService(ABC):
    """Abstract base class for TTS services."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the TTS service."""
        pass
    
    @abstractmethod
    async def synthesize(self, text: str, **kwargs) -> bytes:
        """Synthesize text to speech audio bytes."""
        pass
    
    async def get_available_voices(self) -> List[str]:
        """Get list of available voices."""
        return []
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status of the TTS service."""
        return {
            "initialized": self.is_initialized,
            "service_type": self.__class__.__name__
        }


class EdgeTTSService(BaseTTSService):
    """TTS service using Microsoft Edge TTS (free)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.voice = None
        
    async def initialize(self) -> None:
        """Initialize Edge TTS service."""
        try:
            import edge_tts
            
            # Set voice from config or use default
            self.voice = self.config.get("voice", "en-US-AriaNeural")
            
            # Verify voice is available
            voices = await edge_tts.list_voices()
            available_voices = [voice["Name"] for voice in voices]
            
            if self.voice not in available_voices:
                logger.warning(f"Voice {self.voice} not found. Using default en-US-AriaNeural")
                self.voice = "en-US-AriaNeural"
            
            self.is_initialized = True
            logger.info(f"Edge TTS service initialized with voice: {self.voice}")
            
        except ImportError:
            logger.error("Edge TTS not installed. Run: pip install edge-tts")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Edge TTS: {e}")
            raise
    
    async def synthesize(self, text: str, **kwargs) -> bytes:
        """Synthesize text using Edge TTS."""
        try:
            if not self.is_initialized:
                raise RuntimeError("TTS service not initialized")
            
            import edge_tts
            
            # Create communication object
            communicate = edge_tts.Communicate(text, self.voice)
            
            # Collect audio data
            audio_bytes = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_bytes += chunk["data"]
            
            logger.info(f"TTS synthesis successful: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            raise
    
    async def get_available_voices(self) -> List[str]:
        """Get list of available Edge TTS voices."""
        try:
            import edge_tts
            voices = await edge_tts.list_voices()
            return [voice["Name"] for voice in voices]
        except Exception as e:
            logger.error(f"Failed to get voices: {e}")
            return []
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status including voice info."""
        status = await super().get_health_status()
        status.update({
            "voice": self.voice,
            "voices_available": len(await self.get_available_voices()) > 0
        })
        return status


class ElevenLabsTTSService(BaseTTSService):
    """TTS service using ElevenLabs API (alternative implementation)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = None
        self.voice_id = None
        
    async def initialize(self) -> None:
        """Initialize ElevenLabs client."""
        try:
            from elevenlabs import ElevenLabs
            
            api_key = self.config.get("api_key") or os.getenv("ELEVENLABS_API_KEY")
            if not api_key:
                raise ValueError("ElevenLabs API key not provided")
            
            self.client = ElevenLabs(api_key=api_key)
            self.voice_id = self.config.get("voice_id", "21m00Tcm4TlvDq8ikWAM")  # Rachel voice
            
            self.is_initialized = True
            logger.info(f"ElevenLabs TTS service initialized with voice: {self.voice_id}")
            
        except ImportError:
            logger.error("ElevenLabs not installed. Run: pip install elevenlabs")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize ElevenLabs TTS: {e}")
            raise
    
    async def synthesize(self, text: str, **kwargs) -> bytes:
        """Synthesize text using ElevenLabs API."""
        try:
            if not self.is_initialized:
                raise RuntimeError("TTS service not initialized")
            
            # Use ElevenLabs streaming API
            audio_stream = self.client.text_to_speech.stream(
                text=text,
                voice_id=self.voice_id,
                model="eleven_turbo_v2_5"
            )
            
            # Collect audio data
            audio_bytes = b""
            for chunk in audio_stream:
                audio_bytes += chunk
            
            logger.info(f"ElevenLabs TTS synthesis successful: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"ElevenLabs TTS synthesis failed: {e}")
            raise


class OpenAITTSService(BaseTTSService):
    """TTS service using OpenAI TTS API (alternative implementation)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = None
        
    async def initialize(self) -> None:
        """Initialize OpenAI TTS client."""
        try:
            from openai import AsyncOpenAI
            
            api_key = self.config.get("api_key") or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OpenAI API key not provided")
            
            self.client = AsyncOpenAI(api_key=api_key)
            self.is_initialized = True
            logger.info("OpenAI TTS service initialized")
            
        except ImportError:
            logger.error("OpenAI library not installed. Run: pip install openai")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI TTS: {e}")
            raise
    
    async def synthesize(self, text: str, **kwargs) -> bytes:
        """Synthesize text using OpenAI TTS API."""
        try:
            if not self.is_initialized:
                raise RuntimeError("TTS service not initialized")
            
            response = await self.client.audio.speech.create(
                model="tts-1",
                voice=self.config.get("voice", "alloy"),
                input=text
            )
            
            audio_bytes = response.content
            logger.info(f"OpenAI TTS synthesis successful: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"OpenAI TTS synthesis failed: {e}")
            raise


# Factory function to create TTS service
def create_tts_service(config: Dict[str, Any]) -> BaseTTSService:
    """Create a TTS service based on configuration."""
    service_type = config.get("service_type", "edge").lower()
    
    if service_type == "edge":
        return EdgeTTSService(config)
    elif service_type == "elevenlabs":
        return ElevenLabsTTSService(config)
    elif service_type == "openai":
        return OpenAITTSService(config)
    else:
        raise ValueError(f"Unknown TTS service type: {service_type}")


# Main TTSService class (for backward compatibility)
class TTSService(EdgeTTSService):
    """Default TTS service using Edge TTS."""
    pass


# For testing
async def test_tts_service():
    """Test the TTS service with sample text."""
    config = {
        "service_type": "edge",
        "voice": "en-US-AriaNeural"
    }
    
    tts = create_tts_service(config)
    await tts.initialize()
    
    # Test synthesis
    test_text = "Hello! Welcome to our customer support. How can I help you today?"
    audio_bytes = await tts.synthesize(test_text)
    
    print(f"TTS service test successful!")
    print(f"Generated audio: {len(audio_bytes)} bytes")
    
    # Get available voices
    voices = await tts.get_available_voices()
    print(f"Available voices: {len(voices)}")
    
    health = await tts.get_health_status()
    print(f"Health status: {health}")


if __name__ == "__main__":
    asyncio.run(test_tts_service())