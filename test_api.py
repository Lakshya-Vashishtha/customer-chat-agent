"""
Quick API test to verify the server is working properly
"""
import requests
import json

def test_api():
    print("🧪 Testing Audio Customer Support Agent API")
    print("=" * 50)
    
    base_url = "http://127.0.0.1:8001"
    
    # Test 1: Health check
    print("\n1. Testing Health Endpoint...")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Health check passed!")
            print(f"   Status: {data['status']}")
            print(f"   Components: {len(data['components'])} found")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False
    
    # Test 2: Text chat
    print("\n2. Testing Text Chat...")
    try:
        test_message = "What is your return policy?"
        response = requests.post(
            f"{base_url}/chat/text",
            json={"text": test_message},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Text chat working!")
            print(f"   Query: {test_message}")
            print(f"   Response: {data['response'][:150]}...")
        else:
            print(f"❌ Text chat failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Text chat error: {e}")
        return False
    
    # Test 3: TTS endpoint
    print("\n3. Testing Text-to-Speech...")
    try:
        test_text = "Hello! Welcome to our customer support."
        response = requests.get(f"{base_url}/chat/audio/{test_text}", timeout=30)
        
        if response.status_code == 200:
            audio_size = len(response.content)
            print("✅ TTS working!")
            print(f"   Generated audio: {audio_size} bytes")
        else:
            print(f"❌ TTS failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ TTS error: {e}")
        return False
    
    print("\n🎉 All API endpoints working successfully!")
    print("\n🌐 Access the web interface at: http://localhost:8080")
    print("🔧 API server running at: http://127.0.0.1:8001")
    
    return True

if __name__ == "__main__":
    test_api()