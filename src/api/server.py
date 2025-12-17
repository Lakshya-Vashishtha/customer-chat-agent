"""
FastAPI Server for Audio Customer Support Agent

Provides REST API endpoints for:
- Text chat
- Audio chat (STT → LLM → TTS)
- Health monitoring
- Debug endpoints
"""

import os
import asyncio
import logging
from typing import Dict, Any, Optional
from pathlib import Path
import sys

from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv
import uuid

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from pipeline import create_pipeline, AudioCustomerSupportPipeline
from api.websocket_audio import init_stream_manager, websocket_handler

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Audio Customer Support Agent",
    description="AI-powered customer support with speech-to-text, LLM, and text-to-speech capabilities",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global pipeline instance
pipeline: Optional[AudioCustomerSupportPipeline] = None


# Request/Response models
class TextChatRequest(BaseModel):
    text: str


class TextChatResponse(BaseModel):
    response: str
    status: str = "success"


class HealthResponse(BaseModel):
    status: str
    components: Dict[str, Any]


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize the pipeline on startup."""
    global pipeline
    
    try:
        logger.info("🚀 Starting Audio Customer Support Agent server...")
        
        # Configure services based on environment variables
        stt_config = {
            "service_type": "whisper",
            "model": os.getenv("WHISPER_MODEL", "base")
        }
        
        llm_config = {
            "api_key": os.getenv("OPENAI_API_KEY"),
            "model": os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
            "temperature": float(os.getenv("OPENAI_TEMPERATURE", "0.7"))
        }
        
        tts_config = {
            "service_type": "edge",
            "voice": os.getenv("EDGE_TTS_VOICE", "en-US-AriaNeural")
        }
        
        # Initialize pipeline
        logger.info("Initializing pipeline...")
        pipeline = await create_pipeline(stt_config, llm_config, tts_config)
        logger.info("✅ Pipeline initialized successfully!")
        
        # Initialize WebSocket stream manager
        init_stream_manager(pipeline)
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize pipeline: {e}")
        # Continue running server even if pipeline fails
        pipeline = None


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("🛑 Shutting down Audio Customer Support Agent server...")


# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Get health status of all components."""
    try:
        if not pipeline:
            return HealthResponse(
                status="error",
                components={"error": "Pipeline not initialized"}
            )
        
        health_data = await pipeline.get_health_status()
        
        # Determine overall status
        all_healthy = (
            health_data.get("pipeline_initialized", False) and
            health_data.get("stt", {}).get("initialized", False) and
            health_data.get("llm_agent", {}).get("initialized", False) and
            health_data.get("tts", {}).get("initialized", False)
        )
        
        status = "healthy" if all_healthy else "degraded"
        
        return HealthResponse(
            status=status,
            components=health_data
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="error",
            components={"error": str(e)}
        )


# Text chat endpoint
@app.post("/chat/text", response_model=TextChatResponse)
async def text_chat(request: TextChatRequest):
    """Process text chat query."""
    try:
        if not pipeline:
            raise HTTPException(status_code=503, detail="Pipeline not available")
        
        response = await pipeline.process_text(request.text)
        
        return TextChatResponse(
            response=response,
            status="success"
        )
        
    except Exception as e:
        logger.error(f"Text chat failed: {e}")
        raise HTTPException(status_code=500, detail=f"Text processing failed: {str(e)}")


# Audio chat endpoint
@app.post("/chat/audio")
async def audio_chat(audio: UploadFile = File(...)):
    """Process audio chat - complete STT → LLM → TTS pipeline."""
    try:
        if not pipeline:
            raise HTTPException(status_code=503, detail="Pipeline not available")
        
        # Read audio file
        audio_bytes = await audio.read()
        
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="No audio data received")
        
        # Process through pipeline
        response_audio = await pipeline.process_audio(audio_bytes)
        
        if not response_audio:
            raise HTTPException(status_code=500, detail="Failed to generate audio response")
        
        # Return audio response
        return Response(
            content=response_audio,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "attachment; filename=response.mp3"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio chat failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio processing failed: {str(e)}")


# Text-to-speech endpoint
@app.get("/chat/audio/{text}")
async def text_to_speech(text: str):
    """Convert text to speech."""
    try:
        if not pipeline:
            raise HTTPException(status_code=503, detail="Pipeline not available")
        
        audio_bytes = await pipeline.synthesize_text(text)
        
        if not audio_bytes:
            raise HTTPException(status_code=500, detail="Failed to generate audio")
        
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "attachment; filename=tts_output.mp3"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Text-to-speech failed: {e}")
        raise HTTPException(status_code=500, detail=f"TTS failed: {str(e)}")


# Debug endpoints
@app.post("/debug/stt")
async def debug_stt(audio: UploadFile = File(...)):
    """Debug STT functionality."""
    try:
        if not pipeline or not pipeline.stt:
            raise HTTPException(status_code=503, detail="STT service not available")
        
        audio_bytes = await audio.read()
        transcription = await pipeline.stt.transcribe(audio_bytes)
        
        return {"transcription": transcription}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"STT debug failed: {e}")
        raise HTTPException(status_code=500, detail=f"STT debug failed: {str(e)}")


@app.get("/debug/tts/{text}")
async def debug_tts(text: str):
    """Debug TTS functionality."""
    try:
        if not pipeline or not pipeline.tts:
            raise HTTPException(status_code=503, detail="TTS service not available")
        
        audio_bytes = await pipeline.tts.synthesize(text)
        
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "attachment; filename=debug_tts.mp3"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"TTS debug failed: {e}")
        raise HTTPException(status_code=500, detail=f"TTS debug failed: {str(e)}")


@app.post("/debug/llm")
async def debug_llm(request: TextChatRequest):
    """Debug LLM functionality."""
    try:
        if not pipeline or not pipeline.llm_agent:
            raise HTTPException(status_code=503, detail="LLM agent not available")
        
        response = await pipeline.llm_agent.process_query(request.text)
        
        return {"response": response}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"LLM debug failed: {e}")
        raise HTTPException(status_code=500, detail=f"LLM debug failed: {str(e)}")


# WebSocket endpoint for real-time audio streaming
@app.websocket("/ws/audio/{client_id}")
async def websocket_audio_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time audio streaming."""
    await websocket_handler(websocket, client_id)


# WebSocket endpoint with auto-generated client ID
@app.websocket("/ws/audio")
async def websocket_audio_auto(websocket: WebSocket):
    """WebSocket endpoint with auto-generated client ID."""
    client_id = str(uuid.uuid4())
    await websocket_handler(websocket, client_id)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with basic information."""
    return {
        "service": "Audio Customer Support Agent",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "text_chat": "/chat/text",
            "audio_chat": "/chat/audio",
            "text_to_speech": "/chat/audio/{text}",
            "websocket_audio": "/ws/audio",
            "websocket_audio_with_id": "/ws/audio/{client_id}",
            "debug_stt": "/debug/stt",
            "debug_tts": "/debug/tts/{text}",
            "debug_llm": "/debug/llm"
        }
    }


# Development server
if __name__ == "__main__":
    uvicorn.run(
        "src.api.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )