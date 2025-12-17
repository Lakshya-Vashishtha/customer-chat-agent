"""
Real-time Audio Chat Component for Streamlit
Uses WebRTC for real-time audio capture and WebSocket for communication
"""

import streamlit as st
import asyncio
import websockets
import json
import base64
import threading
import queue
import time
from streamlit_webrtc import webrtc_streamer, AudioProcessorBase, RTCConfiguration, MediaStreamConstraints
import numpy as np
import av
import io


class AudioChatProcessor(AudioProcessorBase):
    """Processes real-time audio for the chat system"""
    
    def __init__(self):
        self.audio_queue = queue.Queue()
        self.sample_rate = 16000
        self.chunk_duration = 2.0  # seconds
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.audio_buffer = np.array([], dtype=np.float32)
        
    def recv_audio(self, frame):
        """Receive audio frame from WebRTC"""
        try:
            # Convert frame to numpy array
            audio_array = frame.to_ndarray()
            
            # Ensure mono audio
            if len(audio_array.shape) > 1:
                audio_array = np.mean(audio_array, axis=1)
            
            # Add to buffer
            self.audio_buffer = np.concatenate([self.audio_buffer, audio_array.astype(np.float32)])
            
            # If we have enough audio, send it for processing
            if len(self.audio_buffer) >= self.chunk_size:
                chunk = self.audio_buffer[:self.chunk_size]
                self.audio_buffer = self.audio_buffer[self.chunk_size:]
                
                # Convert to WAV bytes
                audio_bytes = self._numpy_to_wav(chunk)
                
                # Add to queue for processing
                self.audio_queue.put(audio_bytes)
                
        except Exception as e:
            st.error(f"Audio processing error: {e}")
        
        return av.AudioFrame.from_ndarray(np.zeros((1024, 1), dtype=np.int16), format="s16", layout="mono")
    
    def _numpy_to_wav(self, audio_array):
        """Convert numpy array to WAV bytes"""
        try:
            # Normalize and convert to int16
            audio_normalized = np.clip(audio_array, -1.0, 1.0)
            audio_int16 = (audio_normalized * 32767).astype(np.int16)
            
            # Create WAV file in memory
            wav_buffer = io.BytesIO()
            
            # Write WAV header
            wav_buffer.write(b'RIFF')
            wav_buffer.write((36 + len(audio_int16) * 2).to_bytes(4, 'little'))
            wav_buffer.write(b'WAVE')
            wav_buffer.write(b'fmt ')
            wav_buffer.write((16).to_bytes(4, 'little'))
            wav_buffer.write((1).to_bytes(2, 'little'))  # PCM
            wav_buffer.write((1).to_bytes(2, 'little'))  # Mono
            wav_buffer.write(self.sample_rate.to_bytes(4, 'little'))
            wav_buffer.write((self.sample_rate * 2).to_bytes(4, 'little'))
            wav_buffer.write((2).to_bytes(2, 'little'))
            wav_buffer.write((16).to_bytes(2, 'little'))
            wav_buffer.write(b'data')
            wav_buffer.write((len(audio_int16) * 2).to_bytes(4, 'little'))
            wav_buffer.write(audio_int16.tobytes())
            
            return wav_buffer.getvalue()
            
        except Exception as e:
            st.error(f"WAV conversion error: {e}")
            return b""


def real_time_audio_interface():
    """Real-time audio chat interface"""
    st.header("🎙️ Real-time Audio Chat")
    
    # WebSocket connection status
    ws_status = st.empty()
    
    # Audio controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🎤 Start Audio Chat", type="primary"):
            st.session_state.audio_chat_active = True
            
    with col2:
        if st.button("⏹️ Stop Audio Chat"):
            st.session_state.audio_chat_active = False
            
    with col3:
        if st.button("🔄 Reset"):
            if "audio_messages" in st.session_state:
                st.session_state.audio_messages = []
    
    # Initialize session state
    if "audio_chat_active" not in st.session_state:
        st.session_state.audio_chat_active = False
    if "audio_messages" not in st.session_state:
        st.session_state.audio_messages = []
    
    # Display chat messages
    if st.session_state.audio_messages:
        st.subheader("💬 Conversation")
        for message in st.session_state.audio_messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])
                if "audio" in message and message["audio"]:
                    st.audio(message["audio"], format="audio/mp3")
    
    # WebRTC Audio Streaming
    if st.session_state.audio_chat_active:
        ws_status.success("🔴 Audio chat active - Speak into your microphone")
        
        # Create audio processor
        audio_processor = AudioChatProcessor()
        
        # WebRTC settings
        rtc_configuration = RTCConfiguration(
            iceServers=[{"urls": ["stun:stun.l.google.com:19302"]}]
        )
        
        media_stream_constraints = MediaStreamConstraints(
            video=False, 
            audio=True
        )
        
        # Start WebRTC streamer
        webrtc_ctx = webrtc_streamer(
            key="audio-chat",
            audio_processor_factory=lambda: audio_processor,
            rtc_configuration=rtc_configuration,
            media_stream_constraints=media_stream_constraints,
            async_processing=True,
        )
        
        # Process audio in background
        if webrtc_ctx.state.playing:
            # Start WebSocket connection in background
            if "ws_thread" not in st.session_state or not st.session_state.ws_thread.is_alive():
                st.session_state.ws_thread = threading.Thread(
                    target=websocket_audio_handler,
                    args=(audio_processor.audio_queue,),
                    daemon=True
                )
                st.session_state.ws_thread.start()
    else:
        ws_status.info("⚪ Audio chat inactive - Click 'Start Audio Chat' to begin")


def websocket_audio_handler(audio_queue):
    """Handle WebSocket communication in background thread"""
    asyncio.run(websocket_audio_loop(audio_queue))


async def websocket_audio_loop(audio_queue):
    """Main WebSocket communication loop"""
    uri = "ws://localhost:8001/ws/audio"
    
    try:
        async with websockets.connect(uri) as websocket:
            st.success("🔗 Connected to audio server")
            
            # Listen for messages
            while True:
                try:
                    # Check for outgoing audio
                    if not audio_queue.empty():
                        audio_data = audio_queue.get_nowait()
                        
                        # Send audio to server
                        message = {
                            "type": "audio_input",
                            "data": base64.b64encode(audio_data).decode('utf-8')
                        }
                        await websocket.send(json.dumps(message))
                    
                    # Check for incoming messages
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=0.1)
                        data = json.loads(message)
                        
                        # Handle response
                        if data["type"] == "audio_response":
                            audio_data = base64.b64decode(data["data"])
                            
                            # Add to session state (this won't update UI in real-time)
                            if "audio_messages" not in st.session_state:
                                st.session_state.audio_messages = []
                            
                            st.session_state.audio_messages.append({
                                "role": "assistant",
                                "content": "🔊 Audio response received",
                                "audio": audio_data
                            })
                            
                    except asyncio.TimeoutError:
                        continue
                        
                except Exception as e:
                    st.error(f"WebSocket error: {e}")
                    break
                    
                await asyncio.sleep(0.01)
                
    except Exception as e:
        st.error(f"Failed to connect to audio server: {e}")


def simple_text_to_audio_interface():
    """Simple text-to-audio interface for testing"""
    st.header("💬 Text to Audio Chat")
    
    # Text input
    user_input = st.text_input("Type your message:", placeholder="Ask me about our services...")
    
    if st.button("🎯 Send & Get Audio Response") and user_input:
        with st.spinner("Processing your message..."):
            try:
                import requests
                
                # Send text to server
                response = requests.post(
                    "http://localhost:8001/chat/text",
                    json={"text": user_input},
                    timeout=30
                )
                
                if response.status_code == 200:
                    text_response = response.json()["response"]
                    
                    # Get audio response
                    audio_response = requests.get(
                        f"http://localhost:8001/chat/audio/{text_response}",
                        timeout=30
                    )
                    
                    if audio_response.status_code == 200:
                        st.success("✅ Response received!")
                        
                        # Display text
                        st.write("**Text Response:**")
                        st.write(text_response)
                        
                        # Play audio
                        st.write("**Audio Response:**")
                        st.audio(audio_response.content, format="audio/mpeg")
                        
                        # Add to conversation history
                        if "simple_chat_history" not in st.session_state:
                            st.session_state.simple_chat_history = []
                        
                        st.session_state.simple_chat_history.extend([
                            {"role": "user", "content": user_input},
                            {"role": "assistant", "content": text_response, "audio": audio_response.content}
                        ])
                    else:
                        st.error(f"Audio generation failed: {audio_response.status_code}")
                else:
                    st.error(f"Text processing failed: {response.status_code}")
                    
            except Exception as e:
                st.error(f"Error: {e}")
    
    # Display conversation history
    if "simple_chat_history" in st.session_state and st.session_state.simple_chat_history:
        st.subheader("💬 Conversation History")
        for message in st.session_state.simple_chat_history:
            with st.chat_message(message["role"]):
                st.write(message["content"])
                if "audio" in message:
                    st.audio(message["audio"], format="audio/mpeg")


def audio_chat_interface():
    """Main audio chat interface with tabs"""
    st.header("🎧 Real-time Audio Support")
    
    # Check server status first
    try:
        import requests
        response = requests.get("http://localhost:8001/health", timeout=5)
        if response.status_code == 200:
            st.success("🟢 Server is running and ready!")
        else:
            st.error("🔴 Server is not responding properly")
            return
    except Exception as e:
        st.error(f"🔴 Cannot connect to server: {e}")
        st.info("Please make sure the server is running: `uvicorn src.api.server:app --host 127.0.0.1 --port 8001`")
        return
    
    # Tabs for different interfaces
    tab1, tab2 = st.tabs(["💬 Text to Audio", "🎙️ Real-time Audio"])
    
    with tab1:
        simple_text_to_audio_interface()
    
    with tab2:
        st.info("🚧 Real-time audio streaming requires additional setup. Use the Text to Audio tab for now.")
        st.write("**Features:**")
        st.write("- Type your message and get instant audio responses")
        st.write("- Full conversation with both text and audio")
        st.write("- Real-time speech synthesis")
        
        # For now, show a simple interface
        if st.button("🎤 Test Audio Response"):
            test_message = "Hello! This is a test of our real-time audio system. How can I help you today?"
            try:
                import requests
                audio_response = requests.get(
                    f"http://localhost:8001/chat/audio/{test_message}",
                    timeout=30
                )
                if audio_response.status_code == 200:
                    st.success("✅ Audio system working!")
                    st.audio(audio_response.content, format="audio/mpeg")
                else:
                    st.error("❌ Audio system error")
            except Exception as e:
                st.error(f"Error: {e}")


if __name__ == "__main__":
    audio_chat_interface()