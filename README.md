# Audio Customer Support Agent

This project implements a complete audio-based customer support agent using the STT → LLM → TTS pipeline.

## Features

- **Speech-to-Text (STT)**: OpenAI Whisper for local speech recognition
- **LLM Agent with RAG**: ChromaDB-powered knowledge base for customer support
- **Text-to-Speech (TTS)**: Microsoft Edge TTS for natural speech synthesis
- **FastAPI Server**: REST API endpoints for all functionality
- **Streamlit UI**: Interactive web interface for testing

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment

```bash
cp .env.example .env
# Edit .env with your API keys if using cloud services
```

### 3. Test Knowledge Base

```bash
python src/utils/kb_test.py
```

### 4. Start Server

```bash
python -m src.api.server
```

### 5. Launch UI

```bash
streamlit run streamlit_app.py
```

## Architecture

```
Audio Input → STT → LLM Agent (with RAG) → TTS → Audio Output
```

### Components

- **STT Service**: Converts speech to text using OpenAI Whisper (local) or Deepgram (API)
- **LLM Agent**: Processes queries using OpenAI GPT with ChromaDB for RAG
- **TTS Service**: Converts text to speech using Edge TTS (free) or ElevenLabs (API)
- **Pipeline**: Orchestrates the complete audio processing workflow

## Configuration

### Free Setup (No API Keys Required)

- STT: OpenAI Whisper (local model)
- LLM: Works without API key (returns RAG results only)
- TTS: Microsoft Edge TTS (free)

### Full Setup (Best Quality)

- STT: Deepgram API (free $200 credits)
- LLM: OpenAI API (pay-per-use)
- TTS: ElevenLabs API (free 10k chars/month)

## API Endpoints

- `GET /health` - System health status
- `POST /chat/text` - Text chat with LLM
- `POST /chat/audio` - Audio chat (complete pipeline)
- `GET /chat/audio/{text}` - Text-to-speech
- `POST /debug/stt` - Debug STT component
- `POST /debug/llm` - Debug LLM component
- `GET /debug/tts/{text}` - Debug TTS component

## Testing

### Component Tests

```bash
# Test knowledge base
python src/utils/kb_test.py

# Test STT
curl -X POST http://localhost:8000/debug/stt -F "audio=@test.wav"

# Test TTS
curl "http://localhost:8000/debug/tts/Hello%20world" --output test.mp3

# Test LLM
curl -X POST http://localhost:8000/debug/llm \
  -H "Content-Type: application/json" \
  -d '{"text": "What is your return policy?"}'
```

### End-to-End Tests

```bash
# Text chat
curl -X POST http://localhost:8000/chat/text \
  -H "Content-Type: application/json" \
  -d '{"text": "What is your return policy?"}'

# Audio chat
curl -X POST http://localhost:8000/chat/audio \
  -F "audio=@question.wav" --output response.mp3
```

## Project Structure

```
audio-customer-support/
├── src/
│   ├── api/
│   │   ├── __init__.py
│   │   └── server.py          # FastAPI server
│   ├── llm/
│   │   ├── __init__.py
│   │   └── agent.py           # LLM agent with RAG
│   ├── stt/
│   │   ├── __init__.py
│   │   └── base_stt.py        # STT service implementations
│   ├── tts/
│   │   ├── __init__.py
│   │   └── base_tts.py        # TTS service implementations
│   ├── utils/
│   │   ├── __init__.py
│   │   └── kb_test.py         # Knowledge base testing
│   ├── __init__.py
│   └── pipeline.py            # Main pipeline orchestration
├── data/
│   └── customer_support/      # Knowledge base documents
├── docs/
├── chroma_db/                 # ChromaDB storage (auto-created)
├── .env.example              # Environment template
├── requirements.txt          # Python dependencies
├── streamlit_app.py          # Streamlit UI
└── README.md
```

## Knowledge Base

The system includes 16 comprehensive customer support documents covering:

- Returns and exchanges policy
- Shipping information
- Product warranty
- Customer support guide
- Payment methods
- Account management
- Product information
- Order processing
- Technical support
- Promotions and discounts
- Gift cards
- Privacy policy
- Accessibility services
- International shipping
- Safety and recalls
- Environmental sustainability

## Troubleshooting

### Common Issues

1. **Empty transcription**: Check audio format (WAV recommended)
2. **API errors**: Verify API keys in .env file
3. **Pipeline not ready**: Check /health endpoint for component status
4. **Import errors**: Ensure all dependencies are installed

### Logs

Check server logs for detailed error information:

```bash
python -m src.api.server  # Shows all component initialization and errors
```

## Development

### Adding New Services

1. Extend the appropriate base class (BaseSTTService, BaseTTSService)
2. Implement required methods (initialize, transcribe/synthesize)
3. Add to factory function in the service module
4. Update configuration options

### Extending Knowledge Base

1. Add new .txt files to `data/customer_support/`
2. Restart the server to automatically ingest new documents
3. Test with `python src/utils/kb_test.py`

## License

This project is provided as an educational example for building audio AI pipelines.