"""
Real-time Audio Streaming WebSocket Server
Handles live audio input/output for real-time conversations
"""

import asyncio
import json
import logging
import base64
import io
from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect
import numpy as np

logger = logging.getLogger(__name__)


class AudioStreamProcessor:
    """Handles real-time audio stream processing"""
    
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.sample_rate = 16000
        self.chunk_duration = 1.0  # seconds
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        
    async def process_audio_chunk(self, audio_data: bytes) -> bytes:
        """Process a chunk of audio data through the pipeline"""
        try:
            # Convert audio chunk to the pipeline
            response_audio = await self.pipeline.process_audio(audio_data)
            return response_audio
        except Exception as e:
            logger.error(f"Error processing audio chunk: {e}")
            # Return error message as audio
            error_msg = "Sorry, I had trouble processing that. Could you please try again?"
            return await self.pipeline.synthesize_text(error_msg)

    async def process_text_stream(self, text: str) -> bytes:
        """Process text input and return audio response"""
        try:
            # Get text response from LLM
            text_response = await self.pipeline.process_text(text)
            
            # Convert to audio
            audio_response = await self.pipeline.synthesize_text(text_response)
            return audio_response
        except Exception as e:
            logger.error(f"Error processing text stream: {e}")
            error_msg = "Sorry, I encountered an error. Please try again."
            return await self.pipeline.synthesize_text(error_msg)


class AudioStreamManager:
    """Manages WebSocket connections and audio streaming"""
    
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.processor = AudioStreamProcessor(pipeline)
        self.active_connections: Dict[str, WebSocket] = {}
        
    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept new WebSocket connection"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected for audio streaming")
        
        # Send welcome message
        welcome_audio = await self.processor.process_text_stream(
            "Hello! I'm your audio customer support agent. How can I help you today?"
        )
        
        await self.send_audio(client_id, welcome_audio)

    def disconnect(self, client_id: str):
        """Remove WebSocket connection"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"Client {client_id} disconnected")

    async def send_audio(self, client_id: str, audio_data: bytes):
        """Send audio data to client"""
        if client_id in self.active_connections:
            try:
                # Encode audio as base64 for transmission
                audio_b64 = base64.b64encode(audio_data).decode('utf-8')
                
                message = {
                    "type": "audio_response",
                    "data": audio_b64,
                    "format": "mp3",
                    "sample_rate": 22050
                }
                
                await self.active_connections[client_id].send_text(json.dumps(message))
                logger.info(f"Sent audio response to client {client_id}: {len(audio_data)} bytes")
                
            except Exception as e:
                logger.error(f"Error sending audio to client {client_id}: {e}")

    async def send_text(self, client_id: str, text: str, message_type: str = "text_response"):
        """Send text message to client"""
        if client_id in self.active_connections:
            try:
                message = {
                    "type": message_type,
                    "text": text
                }
                
                await self.active_connections[client_id].send_text(json.dumps(message))
                
            except Exception as e:
                logger.error(f"Error sending text to client {client_id}: {e}")

    async def handle_message(self, client_id: str, message: dict):
        """Handle incoming WebSocket message"""
        try:
            message_type = message.get("type")
            
            if message_type == "audio_input":
                await self._handle_audio_input(client_id, message)
            elif message_type == "text_input":
                await self._handle_text_input(client_id, message)
            elif message_type == "ping":
                await self._handle_ping(client_id)
            else:
                logger.warning(f"Unknown message type: {message_type}")
                
        except Exception as e:
            logger.error(f"Error handling message from client {client_id}: {e}")
            await self.send_text(client_id, "Sorry, I encountered an error processing your message.", "error")

    async def _handle_audio_input(self, client_id: str, message: dict):
        """Handle incoming audio data"""
        try:
            # Decode base64 audio data
            audio_b64 = message.get("data", "")
            audio_data = base64.b64decode(audio_b64)
            
            logger.info(f"Received audio from client {client_id}: {len(audio_data)} bytes")
            
            # Send status update
            await self.send_text(client_id, "Processing your audio...", "status")
            
            # Process audio through pipeline
            response_audio = await self.processor.process_audio_chunk(audio_data)
            
            # Send audio response
            await self.send_audio(client_id, response_audio)
            
        except Exception as e:
            logger.error(f"Error handling audio input: {e}")
            await self.send_text(client_id, "Sorry, I had trouble processing your audio.", "error")

    async def _handle_text_input(self, client_id: str, message: dict):
        """Handle incoming text message"""
        try:
            text = message.get("text", "")
            logger.info(f"Received text from client {client_id}: {text}")
            
            # Send status update
            await self.send_text(client_id, "Processing your message...", "status")
            
            # Process text and generate audio response
            response_audio = await self.processor.process_text_stream(text)
            
            # Also send text response
            text_response = await self.pipeline.process_text(text)
            await self.send_text(client_id, text_response, "text_response")
            
            # Send audio response
            await self.send_audio(client_id, response_audio)
            
        except Exception as e:
            logger.error(f"Error handling text input: {e}")
            await self.send_text(client_id, "Sorry, I had trouble processing your message.", "error")

    async def _handle_ping(self, client_id: str):
        """Handle ping message"""
        message = {
            "type": "pong",
            "timestamp": asyncio.get_event_loop().time()
        }
        
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_text(json.dumps(message))


# Global stream manager instance
stream_manager = None


def init_stream_manager(pipeline):
    """Initialize the global stream manager"""
    global stream_manager
    stream_manager = AudioStreamManager(pipeline)
    return stream_manager


async def websocket_handler(websocket: WebSocket, client_id: str):
    """WebSocket endpoint handler"""
    global stream_manager
    
    if not stream_manager:
        await websocket.close(code=1011, reason="Server not ready")
        return
    
    await stream_manager.connect(websocket, client_id)
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle message
            await stream_manager.handle_message(client_id, message)
            
    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {e}")
    finally:
        stream_manager.disconnect(client_id)