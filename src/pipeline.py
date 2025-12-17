"""
Audio Customer Support Pipeline

Integrates STT → LLM Agent (with RAG) → TTS into a complete audio processing pipeline.
"""

import asyncio
from typing import Dict, Any, Optional
import logging
import src

from src.stt.base_stt import create_stt_service, BaseSTTService
from src.llm.agent import CustomerSupportAgent
from src.tts.base_tts import create_tts_service, BaseTTSService

logger = logging.getLogger(__name__)


class AudioPipelineConfig:
    """Configuration for the audio pipeline."""
    
    def __init__(self, stt_config: Dict[str, Any], llm_config: Dict[str, Any], tts_config: Dict[str, Any]):
        self.stt_config = stt_config
        self.llm_config = llm_config
        self.tts_config = tts_config


class AudioCustomerSupportPipeline:
    """
    Complete audio customer support pipeline.
    
    Audio Input → STT → LLM Agent (with RAG) → TTS → Audio Output
    """
    
    def __init__(self, config: AudioPipelineConfig):
        self.config = config
        self.stt: Optional[BaseSTTService] = None
        self.llm_agent: Optional[CustomerSupportAgent] = None
        self.tts: Optional[BaseTTSService] = None
        self.is_initialized = False
        
    async def initialize(self) -> None:
        """Initialize all pipeline components."""
        try:
            logger.info("Initializing Audio Customer Support Pipeline...")
            
            # Initialize STT
            logger.info("Initializing STT service...")
            self.stt = create_stt_service(self.config.stt_config)
            await self.stt.initialize()
            logger.info("✅ STT service initialized")
            
            # Initialize LLM Agent
            logger.info("Initializing LLM Agent with RAG...")
            self.llm_agent = CustomerSupportAgent(self.config.llm_config)
            await self.llm_agent.initialize()
            logger.info("✅ LLM Agent initialized")
            
            # Initialize TTS
            logger.info("Initializing TTS service...")
            self.tts = create_tts_service(self.config.tts_config)
            await self.tts.initialize()
            logger.info("✅ TTS service initialized")
            
            self.is_initialized = True
            logger.info("🎉 Audio Customer Support Pipeline fully initialized!")
            
        except Exception as e:
            logger.error(f"Failed to initialize pipeline: {e}")
            self.is_initialized = False
            raise
    
    async def process_audio(self, audio_bytes: bytes, **kwargs) -> bytes:
        """
        Process audio through the complete pipeline.
        
        Args:
            audio_bytes: Input audio data
            **kwargs: Additional parameters for processing
            
        Returns:
            bytes: Output audio response
        """
        try:
            if not self.is_initialized:
                raise RuntimeError("Pipeline not initialized")
            
            logger.info("🎤 Starting audio pipeline processing...")
            
            # Step 1: STT - Convert audio to text
            logger.info("Step 1: Converting speech to text...")
            text_input = await self.stt.transcribe(audio_bytes)
            logger.info(f"📝 Transcription: '{text_input[:100]}{'...' if len(text_input) > 100 else ''}'")
            
            if not text_input.strip():
                logger.warning("Empty transcription received")
                text_input = "I'm sorry, I didn't hear anything. Could you please repeat your question?"
            
            # Step 2: LLM Agent - Process query with RAG
            logger.info("Step 2: Processing query with LLM Agent...")
            agent_response = await self.llm_agent.process_query(text_input)
            logger.info(f"🤖 Agent response: '{agent_response[:100]}{'...' if len(agent_response) > 100 else ''}'")
            
            # Step 3: TTS - Convert text response to audio
            logger.info("Step 3: Converting text to speech...")
            response_audio = await self.tts.synthesize(agent_response)
            logger.info(f"🔊 Audio generated: {len(response_audio)} bytes")
            
            logger.info("✅ Audio pipeline processing complete!")
            return response_audio
            
        except Exception as e:
            logger.error(f"Pipeline processing failed: {e}")
            
            # Generate error response audio
            error_message = "I apologize, but I'm experiencing technical difficulties. Please contact our customer service team directly for assistance."
            try:
                if self.tts and self.tts.is_initialized:
                    return await self.tts.synthesize(error_message)
                else:
                    # Return empty bytes if TTS is not available
                    return b""
            except:
                return b""
    
    async def process_text(self, text: str) -> str:
        """
        Process text query directly (for text-only interactions).
        
        Args:
            text: Input text query
            
        Returns:
            str: Text response from LLM agent
        """
        try:
            if not self.is_initialized:
                raise RuntimeError("Pipeline not initialized")
            
            if not self.llm_agent:
                raise RuntimeError("LLM Agent not available")
            
            logger.info(f"📝 Processing text query: '{text[:100]}{'...' if len(text) > 100 else ''}'")
            response = await self.llm_agent.process_query(text)
            logger.info(f"🤖 Agent response: '{response[:100]}{'...' if len(response) > 100 else ''}'")
            
            return response
            
        except Exception as e:
            logger.error(f"Text processing failed: {e}")
            return "I apologize, but I'm experiencing technical difficulties. Please contact our customer service team directly for assistance."
    
    async def synthesize_text(self, text: str) -> bytes:
        """
        Convert text to speech only.
        
        Args:
            text: Text to convert to speech
            
        Returns:
            bytes: Audio data
        """
        try:
            if not self.is_initialized:
                raise RuntimeError("Pipeline not initialized")
            
            if not self.tts:
                raise RuntimeError("TTS service not available")
            
            logger.info(f"🔊 Converting text to speech: '{text[:100]}{'...' if len(text) > 100 else ''}'")
            audio_bytes = await self.tts.synthesize(text)
            logger.info(f"🔊 Audio generated: {len(audio_bytes)} bytes")
            
            return audio_bytes
            
        except Exception as e:
            logger.error(f"Text-to-speech failed: {e}")
            return b""
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status of all pipeline components."""
        status = {
            "pipeline_initialized": self.is_initialized,
            "stt": None,
            "llm_agent": None,
            "tts": None
        }
        
        try:
            if self.stt:
                status["stt"] = await self.stt.get_health_status()
        except Exception as e:
            status["stt"] = {"error": str(e)}
        
        try:
            if self.llm_agent:
                status["llm_agent"] = await self.llm_agent.get_health_status()
        except Exception as e:
            status["llm_agent"] = {"error": str(e)}
        
        try:
            if self.tts:
                status["tts"] = await self.tts.get_health_status()
        except Exception as e:
            status["tts"] = {"error": str(e)}
        
        return status


# Factory function for easier pipeline creation
async def create_pipeline(
    stt_config: Dict[str, Any],
    llm_config: Dict[str, Any], 
    tts_config: Dict[str, Any]
) -> AudioCustomerSupportPipeline:
    """
    Create and initialize a complete audio customer support pipeline.
    
    Args:
        stt_config: STT service configuration
        llm_config: LLM agent configuration  
        tts_config: TTS service configuration
        
    Returns:
        AudioCustomerSupportPipeline: Initialized pipeline
    """
    config = AudioPipelineConfig(stt_config, llm_config, tts_config)
    pipeline = AudioCustomerSupportPipeline(config)
    await pipeline.initialize()
    return pipeline


# For testing
async def test_pipeline():
    """Test the complete pipeline."""
    # Configuration for completely free setup
    stt_config = {
        "service_type": "whisper",
        "model": "base"
    }
    
    llm_config = {
        "model": "gpt-3.5-turbo",
        "temperature": 0.7
    }
    
    tts_config = {
        "service_type": "edge",
        "voice": "en-US-AriaNeural"
    }
    
    # Create and test pipeline
    try:
        pipeline = await create_pipeline(stt_config, llm_config, tts_config)
        
        # Test text processing
        test_text = "What is your return policy?"
        response = await pipeline.process_text(test_text)
        print(f"Text test successful!")
        print(f"Query: {test_text}")
        print(f"Response: {response[:200]}...")
        
        # Test TTS
        audio_bytes = await pipeline.synthesize_text("Hello! This is a test of the text-to-speech system.")
        print(f"TTS test successful! Generated {len(audio_bytes)} bytes of audio")
        
        # Get health status
        health = await pipeline.get_health_status()
        print(f"Pipeline health: {health}")
        
    except Exception as e:
        logger.error(f"Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    print("🎯 Testing Audio Customer Support Pipeline")
    asyncio.run(test_pipeline())