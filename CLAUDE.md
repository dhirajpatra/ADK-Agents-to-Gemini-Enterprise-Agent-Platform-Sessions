# CLAUDE.md — ADK Transcript Summarizer

## Project overview
Google ADK agent that summarizes chat transcripts with Gemini and deploys to Vertex AI Agent Engine (Gemini Enterprise Agent Platform). Baseline agent is `transcript_summarization_agent` using `gemini-2.5-flash`.

## Repository layout
- `gcp_transcript_summarization_agent/agent.py` — agent definition (`root_agent`, `GlobalGemini` model).
- `gcp_transcript_summarization_agent/query_agent_engine.py` — queries the deployed agent (finds app by `APP_NAME`, creates session, streams a hard-coded transcript).
- `agent_engine_utils.py` — `list` / `delete` helpers for Agent Engine deployments (via `fire`).
- `run.sh` / `stop.sh` — start/stop local dev stack (Ollama container, optional `adk eval`, `adk web`).
- `.env.example` — env template. Never commit `.env`.
- `docs/` — setup/deployment screenshots referenced by README.

Note: `AGENTS.md` describes a 3-session workshop progression (`session2_rag_memory_evals/`, `session3_harness_security_a2a/`). Those directories do not exist yet; treat them as planned, not current code.

## Environment setup
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env  # then fill in project-specific values
```

Auth uses Application Default Credentials:
```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

Required env vars (`GOOGLE_GENAI_USE_VERTEXAI` must be `TRUE`):
```dotenv
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
GOOGLE_CLOUD_LOCATION=us-central1
MODEL=gemini-2.5-flash
APP_NAME=Transcript Summarizer
```

## Common commands
```bash
./run.sh                                   # Ollama + optional evals + adk web on :8000
./stop.sh                                  # stop adk web + Ollama
adk web                                    # ADK web UI only
python gcp_transcript_summarization_agent/query_agent_engine.py  # query deployed agent
python agent_engine_utils.py list          # list deployments
python agent_engine_utils.py delete <resource_name>  # force-deletes; verify name first
```

Deploy (from repo root):
```bash
adk deploy agent_engine gcp_transcript_summarization_agent \
  --project="$GOOGLE_CLOUD_PROJECT" \
  --display_name="Transcript Summarizer" \
  --region="$GOOGLE_CLOUD_LOCATION" \
  --staging_bucket="$GOOGLE_CLOUD_BUCKET"
```

## Architecture notes
- `GlobalGemini` pins the model client to the `global` Vertex AI endpoint because Agent Runtime sets `GOOGLE_CLOUD_LOCATION` to the deploy region while current Gemini models serve from `global`. Keep this behavior.
- Retry policy: `HttpRetryOptions(initial_delay=1, max_delay=3, attempts=30)`.
- Query path uses `vertexai.agent_engines` with `staging_bucket=gs://<project>-bucket` and Cloud Logging handler `transcript-summarizer`.

## Coding constraints
1. Framework is `google-adk` (`google.adk.agents`, `google.adk.tools`) only. Never add LangChain or CrewAI.
2. Auth via `GOOGLE_GENAI_USE_VERTEXAI=TRUE` + ADC. Never hardcode API keys or project IDs.
3. Any transcript/log noise reduction (`drain3`, `TfidfVectorizer`) must run in pure Python before sending text to Gemini.
4. Keep `gcp_transcript_summarization_agent/` minimal — it is the Session 1 baseline.

## Verification
- After agent changes, run `adk eval` against the eval set when one exists on the branch (see `run.sh` for the expected path convention), plus `adk web` smoke test.
- Before finishing, confirm no secrets or project IDs were hardcoded and `.env` is untouched by git.
