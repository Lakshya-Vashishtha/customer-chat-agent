"""
Quick test script to verify all components are working before starting the server
"""
import asyncio
import sys
import os
from pathlib import Path
from src import llm, tts, stt, pipeline

# Add src to path
sys.path.append('src')

async def test_components():
    print("🔍 Testing Audio Customer Support Agent Components")
    print("=" * 60)
    
    # Test 1: Knowledge Base
    print("\n1. Testing Knowledge Base...")
    try:
        from src.llm.agent import CustomerSupportAgent
        
        config = {
            "api_key": os.getenv("OPENAI_API_KEY"),
            "model": "gpt-3.5-turbo",
            "temperature": 0.7
        }
        
        agent = CustomerSupportAgent(config)
        await agent.initialize()
        
        test_query = "What is your return policy?"
        response = await agent.process_query(test_query)
        
        print(f"✅ Knowledge Base working!")
        print(f"Query: {test_query}")
        print(f"Response: {response[:150]}...")
        
    except Exception as e:
        print(f"❌ Knowledge Base error: {e}")
        return False
    
    # Test 2: TTS
    print("\n2. Testing TTS...")
    try:
        from src.tts.base_tts import EdgeTTSService
        
        tts_config = {
            "service_type": "edge",
            "voice": "en-US-AriaNeural"
        }
        
        tts = EdgeTTSService(tts_config)
        await tts.initialize()
        
        audio_bytes = await tts.synthesize("Hello! This is a test of the text-to-speech system.")
        print(f"✅ TTS working! Generated {len(audio_bytes)} bytes of audio")
        
    except Exception as e:
        print(f"❌ TTS error: {e}")
        return False
    
    # Test 3: STT  
    print("\n3. Testing STT...")
    try:
        from src.stt.base_stt import WhisperSTTService
        
        stt_config = {
            "service_type": "whisper", 
            "model": "base"
        }
        
        stt = WhisperSTTService(stt_config)
        await stt.initialize()
        
        print(f"✅ STT working! Whisper model loaded")
        
    except Exception as e:
        print(f"❌ STT error: {e}")
        return False
    
    # Test 4: Complete Pipeline
    print("\n4. Testing Complete Pipeline...")
    try:
        from src.pipeline import create_pipeline
        
        stt_config = {"service_type": "whisper", "model": "base"}
        llm_config = {
            "api_key": os.getenv("OPENAI_API_KEY"),
            "model": "gpt-3.5-turbo",
            "temperature": 0.7
        }
        tts_config = {"service_type": "edge", "voice": "en-US-AriaNeural"}
        
        pipeline = await create_pipeline(stt_config, llm_config, tts_config)
        
        # Test text processing
        response = await pipeline.process_text("What payment methods do you accept?")
        print(f"✅ Pipeline working!")
        print(f"Text response: {response[:150]}...")
        
        # Test TTS
        audio = await pipeline.synthesize_text("Welcome to our customer support!")
        print(f"✅ Pipeline TTS: Generated {len(audio)} bytes")
        
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        return False
    
    print("\n🎉 All components working successfully!")
    print("Ready to start the server!")
    return True

if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    result = asyncio.run(test_components())
    if result:
        print("\n🚀 You can now start the server with:")
        print("   uvicorn src.api.server:app --host 127.0.0.1 --port 8001")
        print("\n🎨 And the UI with:")
        print("   streamlit run streamlit_app.py")