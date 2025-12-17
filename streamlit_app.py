"""
Audio Customer Support Agent - Streamlit Interface
Interactive web interface for the customer support chatbot with real-time audio
"""

import streamlit as st
import requests
import io
import asyncio
import sys
from pathlib import Path
import logging
from typing import Optional
import time

# Add src to path for direct imports
sys.path.append(str(Path(__file__).parent / "src"))

# Import real-time audio components
try:
    from real_time_audio import audio_chat_interface, simple_text_to_audio_interface
    REAL_TIME_AVAILABLE = True
except ImportError:
    REAL_TIME_AVAILABLE = False
    st.warning("⚠️ Real-time audio components not available. Install streamlit-webrtc for full functionality.")

# Configure page
st.set_page_config(
    page_title="Audio Customer Support Agent",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for enhanced UI
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .feature-box {
        padding: 1rem;
        border-radius: 10px;
        border: 2px solid #e1e5e9;
        margin: 1rem 0;
        background-color: #f8f9fa;
    }
    .status-success {
        color: #28a745;
        font-weight: bold;
    }
    .status-error {
        color: #dc3545;
        font-weight: bold;
    }
    .real-time-badge {
        background: linear-gradient(90deg, #ff6b6b, #4ecdc4);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Constants
SERVER_URL = "http://localhost:8001"

def check_server_health():
    """Check if the server is running and healthy."""
    try:
        response = requests.get(f"{SERVER_URL}/health", timeout=5)
        return response.status_code == 200, response.json() if response.status_code == 200 else None
    except requests.RequestException:
        return False, None

def display_health_status(health_data):
    """Display component health status."""
    if not health_data:
        st.error("❌ Server not responding")
        return
    
    status = health_data.get("status", "unknown")
    components = health_data.get("components", {})
    
    # Overall status
    if status == "healthy":
        st.success("✅ System Healthy")
    elif status == "degraded":
        st.warning("⚠️ System Degraded")
    else:
        st.error("❌ System Error")
    
    # Component details
    st.subheader("Component Status")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.write("**STT Service**")
        stt_status = components.get("stt", {})
        if stt_status.get("initialized"):
            st.success("✅ Ready")
            st.write(f"Type: {stt_status.get('service_type', 'Unknown')}")
            if 'model' in stt_status:
                st.write(f"Model: {stt_status['model']}")
        else:
            st.error("❌ Not Ready")
            if 'error' in stt_status:
                st.write(f"Error: {stt_status['error']}")
    
    with col2:
        st.write("**LLM Agent**")
        llm_status = components.get("llm_agent", {})
        if llm_status.get("initialized"):
            st.success("✅ Ready")
            if llm_status.get("collection_available"):
                st.write("📚 Knowledge Base: Ready")
            else:
                st.warning("📚 Knowledge Base: Not Available")
            if llm_status.get("llm_available"):
                st.write("🤖 LLM: Ready")
            else:
                st.warning("🤖 LLM: Not Available")
        else:
            st.error("❌ Not Ready")
            if 'error' in llm_status:
                st.write(f"Error: {llm_status['error']}")
    
    with col3:
        st.write("**TTS Service**")
        tts_status = components.get("tts", {})
        if tts_status.get("initialized"):
            st.success("✅ Ready")
            st.write(f"Type: {tts_status.get('service_type', 'Unknown')}")
            if 'voice' in tts_status:
                st.write(f"Voice: {tts_status['voice']}")
        else:
            st.error("❌ Not Ready")
            if 'error' in tts_status:
                st.write(f"Error: {tts_status['error']}")

def text_chat_interface():
    """Text chat interface."""
    st.header("💬 Text Chat")
    
    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Ask me about our services..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Get bot response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = requests.post(
                        f"{SERVER_URL}/chat/text",
                        json={"text": prompt},
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        bot_response = response.json()["response"]
                        st.markdown(bot_response)
                        st.session_state.messages.append({"role": "assistant", "content": bot_response})
                    else:
                        error_msg = f"Error {response.status_code}: {response.text}"
                        st.error(error_msg)
                        st.session_state.messages.append({"role": "assistant", "content": error_msg})
                        
                except requests.RequestException as e:
                    error_msg = f"Connection error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})

def audio_chat_interface():
    """Enhanced audio chat interface with real-time capabilities."""
    st.header("🎤 Audio Chat")
    
    # Real-time mode selector
    mode = st.radio(
        "Choose audio interaction mode:",
        ["📁 File Upload", "🎙️ Real-time Chat"],
        horizontal=True
    )
    
    if mode == "🎙️ Real-time Chat":
        if REAL_TIME_AVAILABLE:
            st.markdown('<div class="real-time-badge">🎙️ REAL-TIME MODE ACTIVE</div>', unsafe_allow_html=True)
            
            # Check server status first
            try:
                response = requests.get(f"{SERVER_URL}/health", timeout=5)
                if response.status_code == 200:
                    st.success("🟢 Server is ready for real-time audio!")
                    
                    # Simple text-to-audio interface for now
                    st.subheader("💬 Text to Audio Chat")
                    
                    # Text input
                    user_input = st.text_input("Type your message:", placeholder="Ask me about our services...")
                    
                    if st.button("� Send & Get Audio Response", type="primary") and user_input:
                        with st.spinner("Processing your message..."):
                            try:
                                # Send text to server
                                response = requests.post(
                                    f"{SERVER_URL}/chat/text",
                                    json={"text": user_input},
                                    timeout=30
                                )
                                
                                if response.status_code == 200:
                                    text_response = response.json()["response"]
                                    
                                    # Get audio response
                                    audio_response = requests.get(
                                        f"{SERVER_URL}/chat/audio/{text_response}",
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
                                        if "real_time_history" not in st.session_state:
                                            st.session_state.real_time_history = []
                                        
                                        st.session_state.real_time_history.extend([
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
                    if "real_time_history" in st.session_state and st.session_state.real_time_history:
                        st.subheader("💬 Conversation History")
                        for message in st.session_state.real_time_history:
                            with st.chat_message(message["role"]):
                                st.write(message["content"])
                                if "audio" in message:
                                    st.audio(message["audio"], format="audio/mpeg")
                    
                    # Test audio system
                    st.subheader("🔊 Audio System Test")
                    if st.button("🎤 Test Audio Response"):
                        test_message = "Hello! This is a test of our real-time audio system. How can I help you today?"
                        try:
                            audio_response = requests.get(
                                f"{SERVER_URL}/chat/audio/{test_message}",
                                timeout=30
                            )
                            if audio_response.status_code == 200:
                                st.success("✅ Audio system working!")
                                st.audio(audio_response.content, format="audio/mpeg")
                            else:
                                st.error("❌ Audio system error")
                        except Exception as e:
                            st.error(f"Error: {e}")
                
                else:
                    st.error("🔴 Server is not responding properly")
            except Exception as e:
                st.error(f"🔴 Cannot connect to server: {e}")
                st.info("Please make sure the server is running: `uvicorn src.api.server:app --host 127.0.0.1 --port 8001`")
        else:
            st.warning("⚠️ Real-time audio requires additional dependencies.")
            st.info("Install: `pip install streamlit-webrtc`")
            st.info("For now, use the File Upload mode below.")
    
    else:  # File Upload mode
        st.write("Upload an audio file to test the complete audio pipeline:")
        
        audio_file = st.file_uploader(
            "Choose an audio file",
            type=['wav', 'mp3', 'ogg', 'flac'],
            help="Upload an audio file with your question"
        )
        
        if audio_file is not None:
            # Display uploaded audio
            st.audio(audio_file, format='audio/wav')
            
            if st.button("🎯 Process Audio", type="primary"):
                with st.spinner("Processing audio through STT → LLM → TTS pipeline..."):
                    try:
                        # Send audio to server
                        files = {"audio": audio_file.getvalue()}
                        response = requests.post(
                            f"{SERVER_URL}/chat/audio",
                            files=files,
                            timeout=60  # Longer timeout for audio processing
                        )
                        
                        if response.status_code == 200:
                            st.success("✅ Audio processed successfully!")
                            
                            # Play response audio
                            st.write("**Response Audio:**")
                            st.audio(response.content, format='audio/mpeg')
                            
                            # Provide download link
                            st.download_button(
                                label="💾 Download Response",
                                data=response.content,
                                file_name="response.mp3",
                                mime="audio/mpeg"
                            )
                        else:
                            st.error(f"Error {response.status_code}: {response.text}")
                            
                    except requests.RequestException as e:
                        st.error(f"Connection error: {str(e)}")
        
        # Quick TTS test
        st.subheader("🔊 Quick Text-to-Speech Test")
        tts_text = st.text_input("Enter text to convert to speech:", placeholder="Hello! How can I help you today?")
        
        if st.button("🔊 Generate Speech") and tts_text:
            with st.spinner("Generating speech..."):
                try:
                    response = requests.get(f"{SERVER_URL}/chat/audio/{tts_text}", timeout=30)
                    
                    if response.status_code == 200:
                        st.success("✅ Speech generated!")
                        st.audio(response.content, format='audio/mpeg')
                        
                        st.download_button(
                            label="💾 Download Audio",
                            data=response.content,
                            file_name="tts_output.mp3",
                            mime="audio/mpeg"
                        )
                    else:
                        st.error(f"Error {response.status_code}: {response.text}")
                        
                except requests.RequestException as e:
                    st.error(f"Connection error: {str(e)}")

def debug_interface():
    """Debug interface for testing individual components."""
    st.header("🔧 Debug Tools")
    
    tab1, tab2, tab3 = st.tabs(["STT Debug", "LLM Debug", "TTS Debug"])
    
    with tab1:
        st.subheader("🎤 Speech-to-Text Debug")
        
        debug_audio = st.file_uploader(
            "Upload audio for STT testing",
            type=['wav', 'mp3', 'ogg', 'flac'],
            key="debug_stt"
        )
        
        if debug_audio and st.button("🎯 Test STT"):
            with st.spinner("Transcribing..."):
                try:
                    files = {"audio": debug_audio.getvalue()}
                    response = requests.post(f"{SERVER_URL}/debug/stt", files=files, timeout=30)
                    
                    if response.status_code == 200:
                        transcription = response.json()["transcription"]
                        st.success("✅ Transcription successful!")
                        st.write("**Transcription:**")
                        st.code(transcription)
                    else:
                        st.error(f"Error {response.status_code}: {response.text}")
                        
                except requests.RequestException as e:
                    st.error(f"Connection error: {str(e)}")
    
    with tab2:
        st.subheader("🤖 LLM Debug")
        
        debug_text = st.text_area("Enter text for LLM testing:", placeholder="What is your return policy?")
        
        if st.button("🤖 Test LLM") and debug_text:
            with st.spinner("Processing..."):
                try:
                    response = requests.post(
                        f"{SERVER_URL}/debug/llm",
                        json={"text": debug_text},
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        llm_response = response.json()["response"]
                        st.success("✅ LLM response generated!")
                        st.write("**Response:**")
                        st.markdown(llm_response)
                    else:
                        st.error(f"Error {response.status_code}: {response.text}")
                        
                except requests.RequestException as e:
                    st.error(f"Connection error: {str(e)}")
    
    with tab3:
        st.subheader("🔊 Text-to-Speech Debug")
        
        debug_tts_text = st.text_input("Enter text for TTS testing:", placeholder="This is a test of the TTS system.")
        
        if st.button("🔊 Test TTS") and debug_tts_text:
            with st.spinner("Generating speech..."):
                try:
                    response = requests.get(f"{SERVER_URL}/debug/tts/{debug_tts_text}", timeout=30)
                    
                    if response.status_code == 200:
                        st.success("✅ TTS audio generated!")
                        st.audio(response.content, format='audio/mpeg')
                    else:
                        st.error(f"Error {response.status_code}: {response.text}")
                        
                except requests.RequestException as e:
                    st.error(f"Connection error: {str(e)}")

def main():
    """Main Streamlit app."""
    st.markdown('<div class="main-header">🎧 Audio Customer Support Agent</div>', unsafe_allow_html=True)
    st.markdown("AI-powered customer support with speech-to-text, LLM, and text-to-speech capabilities")
    
    # Show real-time capabilities
    if REAL_TIME_AVAILABLE:
        st.success("🎙️ Real-time audio capabilities available!")
    else:
        st.info("💡 For real-time audio features, install: `pip install streamlit-webrtc`")
    
    # Sidebar
    with st.sidebar:
        st.header("🔍 System Status")
        
        # Auto-refresh toggle
        auto_refresh = st.checkbox("Auto-refresh status", value=True)
        
        if st.button("🔄 Refresh Status") or auto_refresh:
            is_healthy, health_data = check_server_health()
            
            if is_healthy:
                display_health_status(health_data)
            else:
                st.error("❌ Server not responding")
                st.write("Please make sure the FastAPI server is running:")
                st.code("uvicorn src.api.server:app --host 127.0.0.1 --port 8001")
        
        st.divider()
        
        st.header("📚 Quick Help")
        st.markdown("""
        **Text Chat**: Test the LLM with RAG knowledge base
        
        **Audio Chat**: 
        - 🎙️ Real-time: Type and get instant audio responses
        - 📁 File Upload: Complete STT → LLM → TTS pipeline
        
        **Debug Tools**: Test individual components
        
        **Server Commands**:
        ```bash
        # Start server
        uvicorn src.api.server:app --host 127.0.0.1 --port 8001
        
        # Test knowledge base
        python src/utils/kb_test.py
        ```
        """)
        
        # Feature status
        st.subheader("🚀 Features")
        st.write("✅ Text Chat")
        st.write("✅ Audio File Processing")
        st.write("✅ Text-to-Speech")
        if REAL_TIME_AVAILABLE:
            st.write("✅ Real-time Audio")
        else:
            st.write("⚪ Real-time Audio (install streamlit-webrtc)")
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["💬 Text Chat", "🎤 Audio Chat", "🔧 Debug"])
    
    with tab1:
        text_chat_interface()
    
    with tab2:
        audio_chat_interface()
    
    with tab3:
        debug_interface()
    
    # Auto-refresh for status
    if auto_refresh:
        time.sleep(5)
        st.rerun()

if __name__ == "__main__":
    main()