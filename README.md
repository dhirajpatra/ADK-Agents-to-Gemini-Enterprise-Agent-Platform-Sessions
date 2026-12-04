# Deploy an ADK Agent to Gemini Enterprise Agent Platform

This project contains a Google ADK agent that summarizes a chat transcript with Gemini. It shows how to:

- configure a Google Cloud project for Vertex AI
- deploy an ADK agent to Agent Engine
- run the deployed agent from Python
- monitor usage and traces in Gemini Platform
- tear everything down for zero ongoing cost

The deployed agent is named `transcript_summarization_agent` and uses `gemini-2.5-flash` by default (the deployment steps below switch it to `gemini-3.5-flash-lite`).

Gemini Enterprise Agent Platform is the evolution and rebrand of Vertex AI (launched by Google Cloud in April 2026), shifting Google's AI suite from a model-centric MLOps platform to an "agent-first" platform while retaining Vertex AI's underlying model and machine learning tools.

---

> **Always start in an incognito window.**

---

## Repository layout

```text
.
├── gcp_transcript_summarization_agent/
│   ├── agent.py                 # Agent definition and Gemini configuration
│   └── query_agent_engine.py    # Calls the deployed agent
├── agent_engine_utils.py        # Lists or deletes Agent Engine deployments
├── docs/                        # Setup and deployment screenshots
├── .env.example                 # Environment variable template
└── requirements.txt
```

## Primitives used

- **Google ADK:** defines and deploys the agent.
- **Gemini 2.5 Flash / Gemini 3.5 Flash Lite:** generates the transcript summary.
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
  storage.googleapis.com \
  artifactregistry.googleapis.com
```

---

## 1. Clone the Repository and Set Environment Variables

Clone your repository, move into the project directory, and set your variables for `dhiraj-agent-tests` (`us-central1`). Check the `.env.example` and create the `.env` as shown in later steps.

```bash
cd ~
git clone https://github.com/dhirajpatra/ADK-Agents-to-Gemini-Enterprise-Agent-Platform-Sessions.git
cd ADK-Agents-to-Gemini-Enterprise-Agent-Platform-Sessions

export GOOGLE_CLOUD_PROJECT="dhiraj-agent-tests"
export GOOGLE_CLOUD_LOCATION="us-central1"
export GOOGLE_CLOUD_BUCKET="gs://${GOOGLE_CLOUD_PROJECT}-bucket"

pwd
ls -la
```

## 2. Authenticate and Enable Required GCP APIs

Set your active project, authenticate Application Default Credentials (ADC) with quota project binding, and enable Vertex AI, Logging, Cloud Storage, and Artifact Registry.

> It will give you a URL at the end which you need to copy and paste into the browser. You will get an auth token which you need to copy to paste back in the GCP terminal.

```bash
gcloud config set project "$GOOGLE_CLOUD_PROJECT"
gcloud auth application-default login
gcloud auth application-default set-quota-project "$GOOGLE_CLOUD_PROJECT"

gcloud services enable \
  aiplatform.googleapis.com \
  logging.googleapis.com \
  storage.googleapis.com \
  artifactregistry.googleapis.com
```

## 3. Open Editor Antigravity and Set Up the Project There

You can see your project there. Browse the code.

## 4. Grant IAM Roles to Your User and Service Agent

Ensure your deploying account (`dhiraj.patra@gmail.com`) and the Vertex AI Reasoning Engine Service Agent have permissions to deploy and run the agent.

```bash
export GOOGLE_CLOUD_PROJECT="dhiraj-agent-tests"
export GOOGLE_CLOUD_LOCATION="us-central1"
export GOOGLE_CLOUD_BUCKET="gs://${GOOGLE_CLOUD_PROJECT}-bucket"

gcloud config set project "$GOOGLE_CLOUD_PROJECT"

# 1. Rewrite .env with the populated project ID
cat <<EOF > .env
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT}
GOOGLE_CLOUD_LOCATION=global
MODEL=gemini-3.5-flash-lite
APP_NAME=Transcript Summarizer
EOF

# 2. Fetch project number and bind IAM roles
PROJECT_NUMBER=$(gcloud projects describe "$GOOGLE_CLOUD_PROJECT" --format="value(projectNumber)")

gcloud projects add-iam-policy-binding "$GOOGLE_CLOUD_PROJECT" \
  --member="user:dhiraj.patra@gmail.com" \
  --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding "$GOOGLE_CLOUD_PROJECT" \
  --member="user:dhiraj.patra@gmail.com" \
  --role="roles/storage.admin"

gcloud beta services identity create \
  --service=aiplatform.googleapis.com \
  --project="$GOOGLE_CLOUD_PROJECT"

gcloud projects add-iam-policy-binding "$GOOGLE_CLOUD_PROJECT" \
  --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com" \
  --role="roles/aiplatform.reasoningEngineServiceAgent"

# 3. Verify .env and IAM bindings
cat .env

gcloud projects get-iam-policy "$GOOGLE_CLOUD_PROJECT" \
  --flatten="bindings[].members" \
  --format="table(bindings.role)" \
  --filter="bindings.members:dhiraj.patra@gmail.com"

gcloud projects get-iam-policy "$GOOGLE_CLOUD_PROJECT" \
  --flatten="bindings[].members" \
  --format="table(bindings.role)" \
  --filter="bindings.members:service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
```

You will get similar output if all successfully executed as below:

```text
ROLE: roles/aiplatform.admin
ROLE: roles/bigquery.admin
ROLE: roles/compute.admin
ROLE: roles/editor
ROLE: roles/resourcemanager.projectIamAdmin
ROLE: roles/storage.admin
Updated IAM policy for project [dhiraj-agent-tests].
bindings:
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/aiplatform.admin
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/aiplatform.user
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/bigquery.admin
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/compute.admin
- members:
  - serviceAccount:1034121727842@cloudservices.gserviceaccount.com
  role: roles/compute.instanceGroupManagerServiceAgent
- members:
  - serviceAccount:service-1034121727842@compute-system.iam.gserviceaccount.com
  role: roles/compute.serviceAgent
- members:
  - serviceAccount:1034121727842-compute@developer.gserviceaccount.com
  - user:dhiraj.patra@gmail.com
  role: roles/editor
- members:
  - user:cyriacpeter@gmail.com
  role: roles/owner
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/resourcemanager.projectIamAdmin
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/storage.admin
etag: BwZhw9zxJQw=
version: 1
...
Service identity created: service-1034121727842@gcp-sa-aiplatform.iam.gserviceaccount.com
Updated IAM policy for project [dhiraj-agent-tests].
bindings:
- members:
  - user:dhiraj.patra@gmail.com
  role: roles/aiplatform.admin
- members:
  - serviceAccount:service-1034121727842@gcp-sa-aiplatform-re.iam.gserviceaccount.com
  role: roles/aiplatform.reasoningEngineServiceAgent
...
```

## 5. Create the Cloud Storage Staging Bucket

Create the regional staging bucket required by `adk deploy`:

```bash
export GOOGLE_CLOUD_PROJECT="dhiraj-agent-tests"
export GOOGLE_CLOUD_LOCATION="us-central1"
export GOOGLE_CLOUD_BUCKET="gs://${GOOGLE_CLOUD_PROJECT}-bucket"

gcloud storage buckets create "$GOOGLE_CLOUD_BUCKET" \
  --location="$GOOGLE_CLOUD_LOCATION"
```

If the bucket already exists, skip the create command.

## 6. Set Up Python Virtual Environment and `.env`

Create the virtual environment, install dependencies, and write your `.env` file directly:

```bash
# 1. Create and activate virtual environment, install dependencies
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 2. Write .env BEFORE deploying so it gets packaged with the agent
cat <<EOF > .env
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=dhiraj-agent-tests
GOOGLE_CLOUD_LOCATION=global
MODEL=gemini-3.5-flash-lite
APP_NAME=Transcript Summarizer
EOF

chmod -R a+rX .venv/lib/python3.12/site-packages/google/adk/cli/browser/

# 3. Ensure agent.py uses gemini-3.5-flash-lite instead of retired gemini-2.5-flash
sed -i 's/gemini-2.5-flash/gemini-3.5-flash-lite/g' gcp_transcript_summarization_agent/agent.py

# 4. Deploy to Agent Engine in us-central1 (while .env routes model inference to global)
adk deploy agent_engine gcp_transcript_summarization_agent \
  --project="dhiraj-agent-tests" \
  --display_name="Transcript Summarizer" \
  --region="us-central1" \
  --staging_bucket="gs://dhiraj-agent-tests-bucket"
```

This project requires `google-cloud-aiplatform[agent_engines,adk]`, `cloudpickle`, and `fire`.

## 7. Deploy the Agent to Vertex AI Agent Engine

Package and deploy `gcp_transcript_summarization_agent` to Agent Engine. (See the Q&A section below for *why* Agent Engine.)

```bash
# confirm everything is set
adk deploy agent_engine gcp_transcript_summarization_agent \
  --project="dhiraj-agent-tests" \
  --display_name="Transcript Summarizer" \
  --region="us-central1" \
  --staging_bucket="gs://dhiraj-agent-tests-bucket"

# confirm agent resources created in correct zone
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://us-central1-aiplatform.googleapis.com/v1/projects/dhiraj-agent-tests/locations/us-central1/reasoningEngines"

adk deploy agent_engine gcp_transcript_summarization_agent \
  --project="$GOOGLE_CLOUD_PROJECT" \
  --display_name="Transcript Summarizer" \
  --region="$GOOGLE_CLOUD_LOCATION" \
  --staging_bucket="$GOOGLE_CLOUD_BUCKET"
```

Verify the deployment and note the resource path:

```text
projects/.../locations/us-central1/reasoningEngines/REASONING_ENGINE_ID
```

Example:

```text
✅ Created agent engine: projects/1034121727842/locations/us-central1/reasoningEngines/3803447390355062784
```

```bash
# verify and run a query
GOOGLE_CLOUD_LOCATION=us-central1 python agent_engine_utils.py list
GOOGLE_CLOUD_LOCATION=us-central1 python gcp_transcript_summarization_agent/query_agent_engine.py
```

## 8. Test the Deployed Agent

Run the remote query script to send a transcript and stream the summary back from Agent Engine:

```bash
python agent_engine_utils.py list
python gcp_transcript_summarization_agent/query_agent_engine.py
```

The script finds the deployed app by `APP_NAME`, creates a session, and sends a hard-coded transcript. To call the agent interactively, edit the `transcript_to_summarize` variable in `query_agent_engine.py`.

Example output:

```text
[remote response] The user wants to buy a boat for $50,000...
```

### 8a. Check via REST API (curl)

If you are outside your Python environment, query the Vertex AI Agent Engine endpoint directly for `us-central1`:

```bash
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://us-central1-aiplatform.googleapis.com/v1/projects/dhiraj-agent-tests/locations/us-central1/reasoningEngines"
```

**Verification:** A JSON block containing `"reasoningEngines"` with your `"displayName": "Transcript Summarizer"` and `"createTime"` confirms it is actively deployed in `us-central1`. If it returns `{}` (empty JSON), no instance is currently running in that region.

### 8b. Check in the Google Cloud Console (UI + Traces)

1. Open the Google Cloud Console and ensure `dhiraj-agent-tests` is selected in the top project bar.
2. Navigate to **Gemini Platform** (or **Vertex AI**) > **Agents** > **Deployments**.
3. Set the **Region** filter dropdown at the top of the list to `us-central1`.

**Verification:** **Transcript Summarizer** will appear in the table with a green status indicator, showing its active region, endpoint URL, and live session/trace metrics.

### 8c. Check Underlying Staging & Container Artifacts

To verify the supporting storage and container images created alongside the runtime:

```bash
# Check the Cloud Storage staging bucket
gcloud storage ls gs://dhiraj-agent-tests-bucket

# Check the Artifact Registry container repository in us-central1
gcloud artifacts repositories list --location=us-central1
```

**Verification:** You will see packaged `.pkl` / `.tar.gz` artifacts in the bucket and an auto-generated repository (such as `reasoning-engine`) in `us-central1` if the deployment artifacts are still present.

## 9. Local ADK Web UI (`adk web`) for Browser Chat Testing

Because Agent Engine only exposes programmatic RPC endpoints (`query` and `streamQuery`) rather than a public web UI, if you want a browser-based chat interface to interact with your agent code, run ADK's built-in web dev UI locally from your repository root:

```bash
chmod -R a+rX .venv/lib/python3.12/site-packages/google/adk/cli/browser/
gcloud cloud-shell ssh --authorize-session \
  --ssh-flag="-4" \
  --ssh-flag="-N" \
  --ssh-flag="-L 8080:127.0.0.1:8080"

adk web --host 0.0.0.0 --port 8080 --allow_origins="regex:.*"
```

**Verification:** Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser, select `gcp_transcript_summarization_agent` from the top-left dropdown, and test prompts with live event and tool inspection.

> **Note:** `adk web` runs the agent locally against Vertex AI's Gemini model rather than routing through the deployed Agent Engine endpoint.

## 10. Complete Teardown & Cleanup (Zero Ongoing Cost)

Once you finish testing, delete the Agent Engine instance, the staging bucket, and the auto-created Artifact Registry container repository:

```bash
cd ~

PROJECT_ID=$(gcloud config get-value project)
REGION="us-central1"

echo "Cleaning up project: $PROJECT_ID in $REGION..."

# 1. Fetch and delete EVERY deployed Agent Engine in us-central1 via REST API (bypasses Python script/env issues)
ENGINES=$(curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://${REGION}-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines" \
  | python3 -c "import sys, json; data = json.load(sys.stdin); print('\n'.join([e['name'] for e in data.get('reasoningEngines', [])]))")

for ENGINE in $ENGINES; do
  echo "Deleting Agent Engine: $ENGINE"
  curl -s -X DELETE -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    "https://${REGION}-aiplatform.googleapis.com/v1/${ENGINE}?force=true"
done

# 2. Delete the Cloud Storage staging bucket (and any matching project buckets)
gcloud storage rm --recursive "gs://${PROJECT_ID}-bucket" 2>/dev/null || true

# 3. List and delete ALL Artifact Registry repositories across all regions
for REPO_INFO in $(gcloud artifacts repositories list --format="value(name,location)"); do
  REPO_NAME=$(echo "$REPO_INFO" | awk '{print $1}' | awk -F'/' '{print $NF}')
  REPO_LOC=$(echo "$REPO_INFO" | awk '{print $2}')
  echo "Deleting Artifact Registry repo: $REPO_NAME in $REPO_LOC"
  gcloud artifacts repositories delete "$REPO_NAME" --location="$REPO_LOC" --quiet
done
```

For a fully hardened sweep (deleting **all** buckets and repositories in the project):

```bash
PROJECT_ID="dhiraj-agent-tests"
REGION="us-central1"

echo "Cleaning up project: $PROJECT_ID in $REGION..."

# 1. Fetch and delete EVERY deployed Agent Engine in us-central1 via REST API
ENGINES=$(curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://${REGION}-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines" \
  | python3 -c "import sys, json; data = json.load(sys.stdin); print('\n'.join([e['name'] for e in data.get('reasoningEngines', [])]))")

for ENGINE in $ENGINES; do
  echo "Deleting Agent Engine: $ENGINE"
  curl -s -X DELETE -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    "https://${REGION}-aiplatform.googleapis.com/v1/${ENGINE}?force=true"
  echo ""
done

# 2. Delete ALL Cloud Storage buckets belonging to this project (both manual and auto-generated ADK buckets)
for BUCKET in $(gcloud storage buckets list --project="$PROJECT_ID" --format="value(name)"); do
  echo "Deleting bucket: gs://${BUCKET}"
  gcloud storage rm --recursive "gs://${BUCKET}" --quiet
done

# 3. List and delete ALL Artifact Registry repositories across all regions in this project
while IFS=$'\t' read -r REPO_PATH REPO_LOC; do
  [ -z "$REPO_PATH" ] && continue
  REPO_NAME=$(basename "$REPO_PATH")
  echo "Deleting Artifact Registry repo: $REPO_NAME in $REPO_LOC"
  gcloud artifacts repositories delete "$REPO_NAME" --project="$PROJECT_ID" --location="$REPO_LOC" --quiet
done < <(gcloud artifacts repositories list --project="$PROJECT_ID" --format="value(name,location)")
```

## 11. Verify Everything Is Gone

It should show 0 items.

```bash
PROJECT_ID=$(gcloud config get-value project)

# Should return {}
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://us-central1-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/us-central1/reasoningEngines"

# Should return empty
gcloud storage buckets list --filter="name:${PROJECT_ID}"

# Should return "Listed 0 items."
gcloud artifacts repositories list

rm -f .env
rm -rf .adk
```

---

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

Open **Gemini Platform > Agents > Evaluation** to create an evaluation or inspect traces. When creating an experiment, select the deployed agent and choose traces or sessions as the input.

## Troubleshooting

### Authentication failure

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

### Missing project or location

Check `.env` and confirm that `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` match the deployed resources.

### Agent deployment is not found

```bash
python agent_engine_utils.py list
```

Then set `APP_NAME` in `.env` to the exact value shown in the Agent Engine deployment list.

### Permission denied

Confirm IAM access for the deploying account and deployment service agent. For a new project, grant only the roles required for Agent Engine, Vertex AI, Storage, and Logging.

### Staging bucket missing

```bash
gcloud storage buckets create "gs://${GOOGLE_CLOUD_PROJECT}-bucket" \
  --location=us-central1
```

---

## Q&A: Why Deploy to Agent Engine?

Deploying an ADK agent to Vertex AI Agent Engine (now part of Gemini Enterprise Agent Platform) is **not strictly mandatory** to run your Python code—you can run ADK locally, on Cloud Run, or on GKE. You deploy to Agent Engine when you want Google Cloud to manage the stateful agent infrastructure, security, and observability that standard web servers lack.

### 1. Why Vertex AI / Gemini Enterprise Agent Platform? (Model & Governance Layer)

Calling an LLM from a laptop works for prototyping, while Vertex AI provides the enterprise control plane around the model:

- **Enterprise Data & IAM Security:** Requests authenticate via GCP IAM and service accounts instead of static API keys, and your prompts/data are never used to train public models.
- **Built-in Guardrails (Model Armor & Agent Gateway):** Automatically filters prompt injections, PII leaks, and unsafe outputs at the gateway before they reach your agent.
- **Model Garden & Routing:** Lets you swap or route across Gemini 3.x and 200+ partner/open models (like Claude or Gemma) under unified billing and quota controls.

### 2. Why Agent Engine Specifically? (Managed Stateful Runtime)

If you deploy an ADK agent to a generic container host like Cloud Run, you have to build and wire up session databases, memory stores, tracing, and evaluation pipelines yourself. Agent Engine (Agent Runtime) packages those specifically for multi-turn agents:

| Capability | Local (`adk web`) / Generic Cloud Run | Vertex AI Agent Engine |
|---|---|---|
| **Session & Long-Term Memory** | In-memory (lost on restart) or requires custom Redis/Cloud SQL setup | Managed Sessions and Memory Bank persist state across turns and days out of the box |
| **Long-Running Tasks** | HTTP request timeouts (typically 5–60 mins) | Supports asynchronous/long-running agent workflows up to 7 days |
| **Observability & Tracing** | Manual OpenTelemetry instrumentation required | Automatic step-by-step Cloud Trace & Logging for every tool call, token count, and reasoning step |
| **Evaluation & Optimization** | Manual local `adk eval` scripts | Built-in Agent Evaluation and Optimizer scoring live traffic for trajectory quality and hallucination |
| **Enterprise Integration** | Custom REST/gRPC wrapper required | Native registration into Agent Registry, A2A (Agent-to-Agent) networks, and Gemini Enterprise workspace apps |
| **Billing Model** | Always-on VM or per-container uptime | Serverless consumption billing—$0 during idle time between conversation turns |