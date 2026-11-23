import os
from .model_config import get_agent_model
from google.adk.agents import Agent
from google.adk.tools import ToolContext

# Simulated enterprise policy knowledge base (swap with VertexAiSearchTool when DATA_STORE_ID is set)
COMPANY_POLICIES = {
    "refund_limit": "Standard support agents can approve refunds up to $500 without manager escalation.",
    "sla_response": "Enterprise tier P1 incidents require a 15-minute response and root-cause summary within 4 hours.",
    "data_retention": "Chat transcripts containing financial negotiations above $10,000 must be tagged for compliance review.",
}


def lookup_company_policy(topic: str, tool_context: ToolContext) -> dict:
    """Retrieves relevant company policy guidelines to ground the transcript summary.

    Args:
        topic: Keyword or policy area (e.g., 'refund_limit', 'sla_response', 'data_retention').
    """
    # Track queried topics in Session State so multi-turn follow-ups retain context
    queried = tool_context.state.get("queried_policies", [])
    if topic not in queried:
        queried.append(topic)
        tool_context.state["queried_policies"] = queried

    matches = {k: v for k, v in COMPANY_POLICIES.items() if topic.lower() in k or topic.lower() in v.lower()}
    if not matches:
        matches = COMPANY_POLICIES

    return {"status": "grounded", "policies": matches, "session_queried_history": queried}


def save_summary_to_session(customer_name: str, key_intent: str, amount_mentioned: str, tool_context: ToolContext) -> dict:
    """Persists structured transcript facts into the active ADK session state."""
    history = tool_context.state.get("summarized_transcripts", [])
    entry = {
        "customer": customer_name,
        "intent": key_intent,
        "amount": amount_mentioned,
    }
    history.append(entry)
    tool_context.state["summarized_transcripts"] = history
    return {"saved": True, "total_transcripts_in_session": len(history)}

root_agent = Agent(
    name="grounded_transcript_summarizer",
    model=get_agent_model(),
    description="Summarizes chat transcripts grounded against company policies and retains multi-turn session state.",
    instruction=(
        "You are an enterprise transcript summarization assistant. "
        "Before finalizing any summary, ALWAYS call `lookup_company_policy` to check if any financial, SLA, or compliance "
        "rules apply to the transcript. Then call `save_summary_to_session` to record the customer, intent, and dollar amount "
        "into session state. Ground your final summary strictly in the transcript and retrieved policies."
    ),
    tools=[lookup_company_policy, save_summary_to_session],
)