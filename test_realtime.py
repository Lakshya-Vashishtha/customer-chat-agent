"""
Quick test script for real-time audio functionality
"""

import requests
import time

def test_server_health():
    """Test if the server is healthy."""
    try:
        response = requests.get("http://localhost:8001/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print("✅ Server is healthy!")
            print(f"Status: {health_data['status']}")
            print("Components:")
            for component, status in health_data['components'].items():
                print(f"  - {component}: {'✅' if status.get('initialized') else '❌'}")
            return True
        else:
            print(f"❌ Server returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        return False

def test_text_to_audio():
    """Test text-to-audio conversion."""
    print("\n🎵 Testing text-to-audio conversion...")
    
    test_message = "Hello! Welcome to our customer support. How can I help you today?"
    
    try:
        response = requests.get(
            f"http://localhost:8001/chat/audio/{test_message}",
            timeout=30
        )
        
        if response.status_code == 200:
            audio_size = len(response.content)
            print(f"✅ Audio generated successfully! Size: {audio_size} bytes")
            
            # Save test audio
            with open("test_audio_response.mp3", "wb") as f:
                f.write(response.content)
            print("📁 Audio saved as 'test_audio_response.mp3'")
            return True
        else:
            print(f"❌ Audio generation failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error during audio generation: {e}")
        return False

def test_text_chat():
    """Test text chat functionality."""
    print("\n💬 Testing text chat...")
    
    test_questions = [
        "What is your return policy?",
        "How can I track my order?",
        "Do you offer technical support?"
    ]
    
    for question in test_questions:
        try:
            response = requests.post(
                "http://localhost:8001/chat/text",
                json={"text": question},
                timeout=30
            )
            
            if response.status_code == 200:
                answer = response.json()["response"]
                print(f"Q: {question}")
                print(f"A: {answer[:100]}..." if len(answer) > 100 else f"A: {answer}")
                print("✅ Text response generated successfully!")
            else:
                print(f"❌ Text chat failed for: {question}")
                
        except Exception as e:
            print(f"❌ Error during text chat: {e}")
        
        print("-" * 50)

def main():
    """Run all tests."""
    print("🚀 Testing Real-time Audio Customer Support System")
    print("=" * 60)
    
    # Test 1: Server health
    if not test_server_health():
        print("\n❌ Server health check failed. Please start the server first:")
        print("uvicorn src.api.server:app --host 127.0.0.1 --port 8001")
        return
    
    # Test 2: Text chat
    test_text_chat()
    
    # Test 3: Text-to-audio
    test_text_to_audio()
    
    print("\n🎉 Testing complete!")
    print("\n📱 You can now use the real-time audio features in the Streamlit app:")
    print("http://localhost:8502")
    print("\n🎙️ Features available:")
    print("  - Text Chat: Type questions and get responses")
    print("  - Text-to-Audio: Get audio responses from text")
    print("  - File Upload: Upload audio files for processing")
    print("  - Real-time Chat: Type and get instant audio responses")

if __name__ == "__main__":
    main()