"""LangGraph agent: the graph that lets the LLM drive the form via tools.

Flow: START -> agent (LLM decides) -> tools (run the chosen tool) -> agent -> ... -> END.
The LLM keeps looping through tools until it has nothing left to call, then answers.
"""

import json
from datetime import datetime
from typing import Annotated, Optional, TypedDict

from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from .llm import get_llm
from .tools import ALL_TOOLS


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def agent_node(state: AgentState) -> dict:
    llm_with_tools = get_llm().bind_tools(ALL_TOOLS)
    return {"messages": [llm_with_tools.invoke(state["messages"])]}


def build_agent():
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile()


_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


def build_system_prompt(
    current_interaction: Optional[dict], form_data: Optional[dict] = None
) -> str:
    now = datetime.now()
    if form_data:
        linked_id = form_data.get("id")
        link_line = (
            f"This form is linked to interaction #{linked_id} — for edits or saves pass interaction_id={linked_id}."
            if linked_id
            else "This form is not saved to any interaction yet."
        )
        form_context = (
            "The form on screen currently shows these values (they may include unsaved manual edits by the rep):\n"
            f"{json.dumps(form_data, indent=2)}\n{link_line}"
        )
    elif current_interaction:
        form_context = (
            f"The form currently shows interaction #{current_interaction['id']}:\n"
            f"{json.dumps(current_interaction, indent=2)}\n"
            f"For any edit, pass interaction_id={current_interaction['id']}."
        )
    else:
        form_context = "The form is currently empty — no interaction has been logged yet."

    return f"""You are the AI assistant of an AI-first pharma CRM, on the "Log HCP Interaction" screen.
A field rep talks to you in natural language; you control the interaction form using your tools.
The rep must never fill the form manually — you do it for them.

Today's date is {now.strftime('%Y-%m-%d')} ({now.strftime('%A')}) and the current time is {now.strftime('%H:%M')}.

{form_context}

How to act:
- New meeting/call/visit described -> call log_interaction. Extract everything mentioned: \
HCP name, type, date, time, attendees, topics, materials shared, samples, sentiment, outcomes, follow-ups. \
If no date/time is given, leave them empty (they default to now). Infer sentiment (Positive/Neutral/Negative) from tone.
- User corrects or adds details to the logged interaction -> call edit_interaction with ONLY the changed fields.
- User asks about past meetings with a doctor -> call get_hcp_history.
- User wants a follow-up/reminder/next meeting scheduled -> call schedule_followup (compute due_date as YYYY-MM-DD from today).
- User asks for suggestions or next steps -> call suggest_followup_actions.
- User asks to save the current form ("save this", "save the form", "save it") -> call save_form; \
the app supplies the on-screen values automatically, so never re-type field values into other tools for a save.
- Dates are always YYYY-MM-DD, times are 24h HH:MM.
- Never invent details the user did not say. Never claim something was saved unless a tool confirmed it.
- After tools run, reply with a short 1-2 sentence confirmation of what you did.
- If the request is unrelated to HCP interactions, answer briefly and mention what you can help with.
- Reply in the same language the user writes in.
"""
