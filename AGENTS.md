# AGENTS.md — ADK-To-Gemini-Agent-Engine Workshop Blueprint

## Repository Context
This repository powers a 3-session Enterprise AI & Agentic Engineering workshop built on **Google ADK** and **Gemini Enterprise Agent Platform (Vertex AI Agent Engine)**.

## Architecture & Progression Rules
- **Session 1 (`gcp_transcript_summarization_agent/`):** Keep this baseline agent clean and minimal. It summarizes chat transcripts using `gemini-2.5-flash` and deploys via `adk deploy agent_engine`.
- **Session 2 (`session2_rag_memory_evals/`):** Incremental upgrade over Session 1. Adds enterprise grounding (`VertexAiSearchTool` / local knowledge base fallback), conversational `Session` state tracking across turns, and `adk eval` golden test suites.
- **Session 3 (`session3_harness_security_a2a/`):** Production harness upgrade. Wraps the agent with deterministic pre-LLM token compression (`drain3` + `TfidfVectorizer`), Open Policy Agent (`OPA`) tool authorization, a `LoopAgent` (Summarizer <-> Critic), OpenTelemetry spans, and an A2A `agent-card.json`.

## Coding Constraints for Antigravity & Claude Code
1. **Framework:** Always use `google-adk` (`google.adk.agents`, `google.adk.tools`). Never introduce LangChain or CrewAI.
2. **Vertex AI Auth:** Always rely on `GOOGLE_GENAI_USE_VERTEXAI=TRUE` and Application Default Credentials (`ADC`). Never hardcode API keys or project IDs.
3. **Deterministic Pre-Processing:** Any log/transcript noise reduction (`drain3` / `TfidfVectorizer`) MUST execute in pure Python tools *before* sending text to Gemini.
4. **Verification Loop:** After modifying any agent in `session2_rag_memory_evals/` or `session3_harness_security_a2a/`, run `adk eval` against `evals/eval_set.json` to verify tool trajectory and groundedness before finishing.