# Deploy an ADK Agent to Gemini Enterprise Agent Platform

This project contains a Google ADK agent that summarizes a chat transcript with Gemini. It shows how to:

- configure a Google Cloud project for Vertex AI
- deploy an ADK agent to Agent Engine
- run the deployed agent from Python
- monitor usage and traces in Gemini Platform

The deployed agent is named `transcript_summarization_agent` and uses `gemini-2.5-flash` by default.

Gemini Enterprise Agent Platform is the evolution and rebrand of Vertex AI (launched by Google Cloud in April 2026), shifting Google's AI suite from a model-centric MLOps platform to an "agent-first" platform while retaining Vertex AI's underlying model and machine learning tools.

## Repository layout

```text
ADK-To-Gemini-Agent-Engine/
├── AGENTS.md                                      # NEW: Repo-level rules for Antigravity & Claude Code
├── README.md                                      # UPDATED: 3-Session Workshop Guide + Session 1-3 steps
├── requirements.txt                               # UPDATED: Added drain3, scikit-learn, opentelemetry
├── .env.example                                   # EXISTING (+ optional DATA_STORE_ID for Session 2)
├── agent_engine_utils.py                          # EXISTING: Lists or deletes Agent Engine deployments
├── docs/                                          # EXISTING: Setup & deployment screenshots
│
├── gcp_transcript_summarization_agent/            # SESSION 1 (Existing Base Agent — untouched!)
│   ├── __init__.py
│   ├── agent.py                                   # Basic transcript_summarization_agent (gemini-2.5-flash)
│   └── query_agent_engine.py                      # Queries deployed Agent Engine instance
│
├── session2_rag_memory_evals/                     # SESSION 2 (Incremental Upgrade: RAG + State + Evals)
│   ├── __init__.py
│   ├── agent.py                                   # Grounded summarizer + VertexAiSearchTool + Session State
│   ├── query_with_memory.py                       # Multi-turn session state & Memory Bank demo
│   └── evals/
│       └── eval_set.json                          # Golden dataset for `adk eval` (trajectory + groundedness)
│
└── session3_harness_security_a2a/                 # SESSION 3 (Harness + Drain3/TF-IDF + OPA + Loop + A2A)
    ├── __init__.py
    ├── agent.py                                   # Graph/Loop agent (Summarizer <-> Critic) + OTel spans
    ├── tools/
    │   ├── noise_filter.py                        # Deterministic Drain3 + TF-IDF transcript compressor
    │   └── opa_guard.py                           # Pre-execution OPA policy check for sensitive actions
    ├── policies/
    │   └── transcript_policy.rego                 # Rego policy blocking unapproved PII/external export
    └── .well-known/
        └── agent-card.json                        # A2A Protocol v1.0.0 Agent Card for cross-agent discovery

```

## Primitives used

- **Google ADK:** defines and deploys the agent.
- **Gemini 2.5 Flash:** generates the transcript summary.
- **Vertex AI Agent Engine:** hosts the agent and manages sessions.
- **Vertex AI Agent Runtime:** serves the deployed application.
- **Google Cloud Logging:** collects remote agent output.
- **Gemini Platform:** provides traces, evaluation tools, and dashboards.

## Prerequisites

- A Google Cloud project with billing enabled
- Access to Vertex AI Gemini models
- Google Cloud SDK with `gcloud`
- Python 3.10 or later
- An Agent Engine-compatible role for the identity that deploys or runs the agent

The following Google Cloud APIs must be enabled:

```bash
gcloud services enable \
  aiplatform.googleapis.com \
  logging.googleapis.com \
  storage.googleapis.com
```

## 1. Configure Google Cloud access

Open Google Cloud IAM and confirm that the deploying account has the roles needed for:

- Vertex AI / Agent Platform
- Cloud Storage
- Cloud Logging

For the service agent, the screenshots show:

- `Vertex AI Reasoning Engine Service Agent`
- `Agent Platform User`

![IAM project permissions](docs/Screenshot%20From%202026-11-21%2009-21-10.png)

Open the IAM **Grant access** dialog and assign the required roles to the service principal.

![Viewing project principals](docs/Screenshot%20From%202026-11-21%2009-21-27.png)

The Agent Platform roles can be assigned from the principal editor.

![Selecting Agent Platform roles](docs/Screenshot%20From%202026-11-21%2009-22-21.png)

![Assigning Reasoning Engine and Agent Platform roles](docs/Screenshot%20From%202026-11-21%2009-22-30.png)

Confirm that the principal is assigned the expected roles before continuing.

![Confirmed Agent Platform service roles](docs/Screenshot%20From%202026-11-21%2009-22-41.png)

> Available role names can vary by project and Google Cloud release. In Cloud IAM, search for `Agent Platform`, `Vertex AI`, or `Reasoning Engine` rather than copying a project-specific role name.

## 2. Authenticate and select a project

```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

Verify the active project:

```bash
gcloud config get-value project
```

## 3. Create a Python environment

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

This project requires `google-cloud-aiplatform[agent_engines,adk]`, `cloudpickle`, and `fire`.

## 4. Create staging resources

Create a Cloud Storage bucket for Agent Engine staging. The bucket name must be unique.

```bash
export GOOGLE_CLOUD_PROJECT="$(gcloud config get-value project)"
export GOOGLE_CLOUD_LOCATION="us-central1"
export GOOGLE_CLOUD_BUCKET="gs://${GOOGLE_CLOUD_PROJECT}-bucket"

gcloud storage buckets create "$GOOGLE_CLOUD_BUCKET" \
  --location="$GOOGLE_CLOUD_LOCATION"
```

If the bucket already exists, skip the create command.

## 5. Configure environment variables

Copy the example file:

```bash
cp .env.example .env
```

Edit `.env` and replace the placeholders:

```dotenv
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
GOOGLE_CLOUD_LOCATION=us-central1
MODEL=gemini-2.5-flash
APP_NAME=Transcript Summarizer
```

Do not commit `.env`. It may contain project-specific configuration and credentials.

## 6. Deploy the agent

Run the deployment from the repository root:

```bash
adk deploy agent_engine gcp_transcript_summarization_agent \
  --project="$GOOGLE_CLOUD_PROJECT" \
  --display_name="Transcript Summarizer" \
  --region="$GOOGLE_CLOUD_LOCATION" \
  --staging_bucket="$GOOGLE_CLOUD_BUCKET"
```

The deployment process uploads the agent source, resolves dependencies, initializes Vertex AI, and returns an Agent Engine resource ID.

![Deployment completed in Cloud Shell](docs/Screenshot%20From%202026-11-21%2009-25-54.png)

The terminal output confirms that dependencies resolved and the agent was created on Agent Engine.

![Agent deployment terminal output](docs/Screenshot%20From%202026-11-21%2009-26-47.png)

After deployment, confirm the result:

```bash
python agent_engine_utils.py list
```

The deployed agent should appear as **Transcript Summarizer**.

## 7. Open the Agent Engine deployment

In Google Cloud console, open:

**Gemini Platform > Agents > Deployments**

Gemini Platform can use Application Default Credentials for local development. If prompted, choose **Application Default Credentials** and complete setup.

![Gemini Platform authentication options](docs/Screenshot%20From%202026-11-21%2009-26-57.png)

The Platform build menu and authentication panel guide you through setup, model calls, and environment configuration.

![Gemini Platform build and authentication setup](docs/Screenshot%20From%202026-11-21%2009-27-05.png)

The deployment page shows the agent name, resource identity, framework, region, and telemetry status.

![Transcript Summarizer deployment](docs/Screenshot%20From%202026-11-21%2009-27-18.png)

The dashboard is the starting point for checking sessions, usage, traces, logs, security, and evaluation data.

![Agent dashboard and telemetry](docs/Screenshot%20From%202026-11-21%2009-29-31.png)

## 8. Query the deployed agent

The query script finds the deployed app by `APP_NAME`, creates a session, and sends a hard-coded transcript:

```bash
python gcp_transcript_summarization_agent/query_agent_engine.py
```

The script prints streamed events and the remote summary:

```text
[remote response] The user wants to buy a boat for $50,000...
```

The Cloud Shell result should resemble the following:

![Remote agent response](docs/Screenshot%20From%202026-11-21%2009-25-54.png)

To call an agent interactively, edit the `transcript_to_summarize` variable in `query_agent_engine.py`.

## Agent Engine utilities

List deployed agents:

```bash
python agent_engine_utils.py list
```

Delete an agent by resource name:

```bash
python agent_engine_utils.py delete \
  projects/YOUR_PROJECT_ID/locations/us-central1/reasoningEngines/REASONING_ENGINE_ID
```

The delete command uses `force=True`, so review the resource name before running it.

## Evaluation

Gemini Platform includes predefined metrics for agent evaluation:

- Multi-turn task success
- Tool use quality
- Trajectory quality
- Final response quality
- Safety and hallucination

Open **Gemini Platform > Agents > Evaluation** to create an evaluation or inspect traces.

![Evaluation metrics](docs/Screenshot%20From%202026-11-21%2009-28-18.png)

When creating an experiment, select the deployed agent and choose traces or sessions as the input.

![Experiment input and storage configuration](docs/Screenshot%20From%202026-11-21%2009-28-37.png)

## Troubleshooting

### Authentication failure

Run:

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

### Missing project or location

Check `.env` and confirm that `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` match the deployed resources.

### Agent deployment is not found

Run:

```bash
python agent_engine_utils.py list
```

Then set `APP_NAME` in `.env` to the exact value shown in the Agent Engine deployment list.

### Permission denied

Confirm IAM access for the deploying account and deployment service agent. For a new project, grant only the roles required for Agent Engine, Vertex AI, Storage, and Logging.

### Staging bucket missing

Create or verify the bucket:

```bash
gcloud storage buckets create "gs://${GOOGLE_CLOUD_PROJECT}-bucket" \
  --location=us-central1
```
