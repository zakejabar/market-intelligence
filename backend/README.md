# AMI Backend

## Setup

1. Create a `.env` file based on `.env.example`:
```bash
cp .env.example .env
```

2. Add your API keys to `.env`:
```
GROQ_API_KEY=your_groq_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the server:
```bash
uvicorn app.main:app --reload --port 8000
```

## API Endpoints

- `POST /upload` - Upload CSV file to start audit
- `GET /status/{job_id}` - Get real-time progress
- `GET /report/{job_id}` - Get final results

## Architecture

```
app/
├── main.py      # FastAPI endpoints
├── agent.py     # LangGraph workflow + AgentState
├── tools.py     # Tavily, scraping, Groq LLM
└── storage.py   # In-memory job store
```
