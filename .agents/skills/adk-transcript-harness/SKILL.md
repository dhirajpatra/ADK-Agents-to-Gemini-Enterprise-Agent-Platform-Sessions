---
name: adk-transcript-harness
description: Builds and modifies the Google ADK transcript-summarization agent and its production harness (Drain3/TF-IDF compression, OPA authorization, critic LoopAgent, OTel spans, MCP server, A2A card, adk eval). Use when editing anything under gcp_transcript_summarization_agent/, adding tools, policies, evals, or deploying to Vertex AI Agent Engine.
---

# ADK Transcript Harness

Workshop repo built on `google-adk` + Vertex AI Agent Engine (Gemini Enterprise Agent Platform).
Baseline summarizer plus a Session 3 production harness: deterministic pre-LLM
compression, OPA zero-trust export guard, critic loop, OpenTelemetry spans,
MCP tool serving, and an A2A agent card.

## Goal

Keep every change to this repo producing governed, grounded, PII-free
transcript summaries through the fixed pipeline —
compress -> ground -> save -> audit -> export — with each decision
observable (OTel spans, session state, OPA verdict) and verified by
`adk eval` before it ships.

## Architecture (do not flatten)

Pipeline in `gcp_transcript_summarization_agent/agent.py`
(`SequentialAgent`: drafter -> critic loop -> exporter):

1. `transcript_drafter` (`grounded_transcript_summarizer`, `output_key: draft_summary`)
   - `compress_noisy_transcript` FIRST (Drain3 + TF-IDF + PII redact, pre-LLM)
   - `lookup_company_policy` (`data_retention` for >$10k, `sla_response` for P1, `refund_limit` for refunds)
   - `save_summary_to_session` (customer, intent, amount into session state)
2. `refinement_loop` (`LoopAgent`, max 2) — `compliance_critic` audits
   `{draft_summary?}` for PII/policy gaps; calls `approve_and_exit_loop`
   (sets `escalate=True`) and replies `AUDIT_PASSED` only when clean.
3. `crm_exporter` — calls `export_summary_to_crm` with
   `compliance_tagged=True` when `amount_usd > 10000`, then presents the
   governed summary + OPA verdict. Denies land in `last_opa_decision`, never silent.

Session 1 baseline vs harness: `AGENTS.md` describes planned
`session2_rag_memory_evals/` / `session3_harness_security_a2a/` splits, but the
real code consolidated into `gcp_transcript_summarization_agent/`. Keep the
drafter minimal; put hardening in `tools/`, `policies/`, and the loop/exporter stages.

## Key files

- `gcp_transcript_summarization_agent/agent.py` — pipeline (`root_agent`)
- `gcp_transcript_summarization_agent/model_config.py` — Vertex Gemini ⇄ local Ollama switch (`USE_LOCAL_OLLAMA`, `LOCAL_OLLAMA_MODEL`)
- `gcp_transcript_summarization_agent/tools/noise_filter.py` — `compress_noisy_transcript`, `redact_pii`
- `gcp_transcript_summarization_agent/tools/opa_guard.py` — `check_export_policy`, `export_summary_to_crm` (real Rego via `opa` binary, else deterministic Python mirror)
- `gcp_transcript_summarization_agent/tools/telemetry.py` — `@traced` / `set_span_attributes` (no-op locally, Cloud Trace on Agent Engine)
- `gcp_transcript_summarization_agent/tools/mcp_server.py` — MCP stdio server exposing the same tools
- `gcp_transcript_summarization_agent/policies/transcript_policy.rego` — `allow_crm_export` rules
- `gcp_transcript_summarization_agent/.well-known/agent-card.json` — A2A discovery card
- `gcp_transcript_summarization_agent/evals/transcript.evalset.json` — 5-tool golden trajectory; `evals/test_config.json` — thresholds (`tool_trajectory_avg_score` 1.0, `response_match_score` 0.4)
- `gcp_transcript_summarization_agent/query_agent_engine.py` — queries the deployed agent
- `agent_engine_utils.py` — `list` / `delete` deployments (via `fire`)
- `run.sh` / `stop.sh`, `.env.example`, `gcp_session3_steps.txt`, `requirements.txt`

## Constraints

1. Framework is `google-adk` (`google.adk.agents`, `google.adk.tools`) only. Never add LangChain or CrewAI.
2. Auth via `GOOGLE_GENAI_USE_VERTEXAI=TRUE` + Application Default Credentials. Never hardcode API keys or project IDs; never commit `.env`.
3. Noise reduction (`drain3`, `TfidfVectorizer`, PII redaction) MUST run in pure-Python tools BEFORE any Gemini call — never as prompt instructions.
4. OPA denies are recorded in session state (`last_opa_decision`), never silent. Keep the Rego file and the Python mirror in `opa_guard.py` in sync (role allowlist, PII check, >$10k `compliance_tagged` rule).
5. Deterministic tools emit OTel spans via `@traced("transcript.*")` with decision attributes (`transcript.reduction_pct`, `opa.allowed`, ...).
6. MCP server and agent tools must stay the same functions — a new harness tool must be reachable from both `agent.py` and `tools/mcp_server.py`.
7. The A2A card must advertise every delegable skill the pipeline actually serves.
8. Do not break the `compress -> ground -> save -> audit -> export` tool order.
9. Do not deploy without a passing `adk eval`.
10. Do not run `agent_engine_utils.py delete` unless the user verified the exact resource name first (it force-deletes the deployment).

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
./run.sh                                    # Ollama + optional evals + adk web on :8000
./stop.sh                                   # stop adk web + Ollama
adk web                                     # ADK web UI only
adk eval gcp_transcript_summarization_agent \
  gcp_transcript_summarization_agent/evals/transcript.evalset.json \
  --print_detailed_results                  # quality gate before every deploy
python gcp_transcript_summarization_agent/tools/mcp_server.py   # MCP stdio demo
cat gcp_transcript_summarization_agent/.well-known/agent-card.json  # A2A card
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

Follow these steps for any change to the agent, tools, policies, or evals:

1. Read `agent.py` first and identify the stage you touch: drafter (compress/ground/save), critic loop (audit), or exporter (OPA + CRM). Never add a parallel path around them.
2. Implement deterministic logic as a plain Python function in `tools/` — redact, dedupe, and authorize in code, before any Gemini call.
3. Wrap the function with `@traced("transcript.<tool_name>")` and set span attributes for its decision (reduction, verdict, role, amount).
4. Wire it into the correct pipeline stage in `agent.py` with an explicit instruction step and `output_key`/state update where needed.
5. Expose the same function in `tools/mcp_server.py` so MCP and the agent never drift.
6. If it gates an external action, add the rule in `policies/transcript_policy.rego` AND mirror it in `opa_guard.py` (role allowlist, PII check, >$10k `compliance_tagged` rule).
7. Extend `evals/transcript.evalset.json` so the golden trajectory covers the new call, then run the Verification loop below.

## Examples

Few-shot input/output shapes. Match these formats exactly.

### 1. Compression tool

Input (`compress_noisy_transcript`):

```text
[INFO] ping
[INFO] ping
Customer Alex: boat $50,000 alex.buyer@example.com
```

Output:

```json
{
  "compressed_transcript": "Customer Alex: boat $50,000 [REDACTED_EMAIL]",
  "original_lines": 3,
  "retained_lines": 1,
  "reduction_pct": 66.7
}
```

### 2. OPA policy check

Input (`check_export_policy('agent_service', 'Alex boat, compliance tagged', 50000, True)`):

```json
{"allowed": true, "reason": "OPA Policy Approved."}
```

Input (`check_export_policy('agent_service', 'mail alex.buyer@example.com', 100, False)`):

```json
{"allowed": false, "reason": "OPA Policy Denied: unredacted PII detected in summary."}
```

Input (`check_export_policy('intern', 'ok', 10, False)`):

```json
{"allowed": false, "reason": "OPA Policy Denied: unauthorized caller role."}
```

### 3. Final governed summary (exporter reply shape)

```text
Customer Alex discussed a $50,000 boat purchase (compliance tagged per
data_retention policy). Contact PII redacted before inference.

Session state: 1 transcript saved; queried policies: [data_retention].
OPA: EXPORTED — OPA Policy Approved.
```

## Verification loop (run before finishing)

1. `adk eval` against `gcp_transcript_summarization_agent/evals/transcript.evalset.json` — trajectory 1.0 / response 0.4 must pass.
2. Spot-check OPA (one allow, three denies) and compression (PII redacted, templates collapsed) per `README.md` topic demos.
3. `adk web` smoke test when agent instructions changed.
4. Confirm no secrets or project IDs hardcoded and `.env` untouched by git.
