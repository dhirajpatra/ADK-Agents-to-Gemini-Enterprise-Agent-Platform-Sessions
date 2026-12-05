---
name: adk-transcript-harness
description: Builds and modifies the Google ADK transcript-summarization agent on the session2 branch (grounded summarizer with company-policy lookup, multi-turn session state, adk eval golden tests). Use when editing anything under gcp_transcript_summarization_agent/, adding tools, evals, or deploying to Vertex AI Agent Engine.
---

# ADK Transcript Harness (Session 2)

Workshop repo built on `google-adk` + Vertex AI Agent Engine (Gemini Enterprise Agent Platform).
Session 2 scope: a grounded single-agent summarizer — policy lookup +
session memory + `adk eval` golden tests. The Session 3 production
harness (Drain3/TF-IDF compression, OPA guard, critic LoopAgent, OTel
spans, MCP server, A2A card) does NOT exist on this branch; do not
reference it as if it does.

## Goal

Keep every change to this repo producing grounded transcript summaries
through the fixed pipeline — ground -> save — with multi-turn context
in session state and every change verified by `adk eval` before it ships.

## Architecture (do not flatten)

Single `Agent` in `gcp_transcript_summarization_agent/agent.py`
(`grounded_transcript_summarizer`):

1. `lookup_company_policy` FIRST — grounds the summary against
   `COMPANY_POLICIES` (`data_retention` for >$10k, `sla_response` for
   P1, `refund_limit` for refunds). Local-dict fallback; swap with
   `VertexAiSearchTool` when `DATA_STORE_ID` is set. Appends the topic
   to `queried_policies` in session state.
2. `save_summary_to_session` — persists customer, intent, and amount
   into `summarized_transcripts` in session state so follow-up turns
   retain context.

Branch layout note: `AGENTS.md` describes planned
`session2_rag_memory_evals/` / `session3_harness_security_a2a/` splits,
but the real code consolidated into `gcp_transcript_summarization_agent/`.
Keep the agent minimal; new capability goes in new plain-Python tools.

## Key files

- `gcp_transcript_summarization_agent/agent.py` — agent (`root_agent`) + both tools
- `gcp_transcript_summarization_agent/model_config.py` — Vertex Gemini ⇄ local Ollama switch (`USE_LOCAL_OLLAMA`, `LOCAL_OLLAMA_MODEL`)
- `gcp_transcript_summarization_agent/evals/transcript.evalset.json` — golden trajectory (ground -> save); `evals/test_config.json` — thresholds (`tool_trajectory_avg_score` 1.0, `response_match_score` 0.4)
- `gcp_transcript_summarization_agent/eval_set_1.evalset.json` — recorded eval set
- `gcp_transcript_summarization_agent/query_agent_engine.py` — queries the deployed agent
- `agent_engine_utils.py` — `list` / `delete` deployments (via `fire`)
- `.env.example`, `requirements.txt`

## Constraints

1. Framework is `google-adk` (`google.adk.agents`, `google.adk.tools`) only. Never add LangChain or CrewAI.
2. Auth via `GOOGLE_GENAI_USE_VERTEXAI=TRUE` + Application Default Credentials. Never hardcode API keys or project IDs; never commit `.env`.
3. Grounding lookup MUST run before the final summary — never summarize first and cite policies after the fact.
4. Session state keys (`queried_policies`, `summarized_transcripts`) are append-only history; never overwrite them with a single turn's data.
5. Do not break the `ground -> save` tool order.
6. Do not deploy without a passing `adk eval`.
7. Do not run `agent_engine_utils.py delete` unless the user verified the exact resource name first (it force-deletes the deployment).

## Environment

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env  # then fill in project-specific values
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

Required env (`GOOGLE_GENAI_USE_VERTEXAI` must be `TRUE` on Vertex):

```dotenv
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
GOOGLE_CLOUD_LOCATION=us-central1
MODEL=gemini-2.5-flash
APP_NAME=Transcript Summarizer
```

Offline practice only: `GOOGLE_GENAI_USE_VERTEXAI=FALSE`, `USE_LOCAL_OLLAMA=TRUE` (needs Docker + Ollama).

## Common commands (repo root)

```bash
adk web                                     # ADK web UI
adk eval gcp_transcript_summarization_agent \
  gcp_transcript_summarization_agent/evals/transcript.evalset.json \
  --print_detailed_results                  # quality gate before every deploy
python gcp_transcript_summarization_agent/query_agent_engine.py  # query deployed agent
python agent_engine_utils.py list           # list deployments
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

## Instructions

Follow these steps for any change to the agent, tools, or evals:

1. Read `agent.py` first and identify what you touch: grounding (`lookup_company_policy`), memory (`save_summary_to_session`), or agent instructions. Never add a parallel path around them.
2. Implement deterministic logic as a plain Python function in `agent.py` — look up, persist, and format in code, before any Gemini call.
3. Update the agent `instruction` with an explicit step for the new behavior so the model reliably calls it.
4. Persist any new multi-turn fact into `tool_context.state` under a clear key; read it back in follow-up turns.
5. Extend `evals/transcript.evalset.json` so the golden trajectory covers the new call, then run the Verification loop below.

## Examples

Few-shot input/output shapes. Match these formats exactly.

### 1. Policy lookup

Input (`lookup_company_policy('data_retention')`):

```json
{
  "status": "grounded",
  "policies": {
    "data_retention": "Chat transcripts containing financial negotiations above $10,000 must be tagged for compliance review."
  },
  "session_queried_history": ["data_retention"]
}
```

### 2. Save to session

Input (`save_summary_to_session('Alex', 'Buy a boat', '$50,000')`):

```json
{"saved": true, "total_transcripts_in_session": 1}
```

### 3. Final grounded summary (agent reply shape)

```text
Customer Alex intends to purchase a boat for $50,000 via wire deposit
today. Per company data retention policy, financial negotiations above
$10,000 require compliance review tagging.
```

## Verification loop (run before finishing)

1. `adk eval` against `gcp_transcript_summarization_agent/evals/transcript.evalset.json` — trajectory 1.0 / response 0.4 must pass.
2. `adk web` smoke test when agent instructions changed (ground -> save order, session state accumulates across turns).
3. Confirm no secrets or project IDs hardcoded and `.env` untouched by git.
