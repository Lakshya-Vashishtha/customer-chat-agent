"""
Test file to check streamlit-webrtc imports
"""

try:
    import streamlit as st
    print("✅ Streamlit imported successfully")
except ImportError as e:
    print(f"❌ Streamlit import error: {e}")

try:
    from streamlit_webrtc import webrtc_streamer, AudioProcessorBase, ClientSettings
    print("✅ streamlit-webrtc imported successfully")
    print("✅ webrtc_streamer imported")
    print("✅ AudioProcessorBase imported")
    print("✅ ClientSettings imported")
except ImportError as e:
    print(f"❌ streamlit-webrtc import error: {e}")

try:
    import websockets
    print("✅ websockets imported successfully")
except ImportError as e:
    print(f"❌ websockets import error: {e}")

try:
    import numpy as np
    print("✅ numpy imported successfully")
except ImportError as e:
    print(f"❌ numpy import error: {e}")

try:
    import av
    print("✅ av imported successfully")
except ImportError as e:
    print(f"❌ av import error: {e}")

print("\n🔍 Checking if real_time_audio.py imports work...")
try:
    from real_time_audio import audio_chat_interface, simple_text_to_audio_interface
    print("✅ real_time_audio imports successful")
except ImportError as e:
    print(f"❌ real_time_audio import error: {e}")

print("\n🎉 Import test complete!")