from fastapi import APIRouter, Depends, HTTPException
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from sqlalchemy.orm import Session

from ..agent import tools as agent_tools
from ..agent.graph import build_system_prompt, get_agent
from ..database import get_db
from ..models import Interaction
from ..schemas import ChatRequest

router = APIRouter()


@router.post("/chat")
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    agent_tools.reset_request_context()
    agent_tools.set_pending_form(req.form_data)

    current = None
    if req.interaction_id:
        row = db.get(Interaction, req.interaction_id)
        if row:
            current = row.to_dict()
    if current is None:
        row = db.query(Interaction).order_by(Interaction.id.desc()).first()
        if row:
            current = row.to_dict()

    messages = [SystemMessage(content=build_system_prompt(current, req.form_data))]
    for item in (req.history or [])[-8:]:
        if item.role == "user":
            messages.append(HumanMessage(content=item.text))
        else:
            messages.append(AIMessage(content=item.text))
    messages.append(HumanMessage(content=req.message))

    try:
        result = get_agent().invoke({"messages": messages})
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Agent error: {exc}") from exc

    final = result["messages"][-1]
    reply = final.content if isinstance(final.content, str) else str(final.content)
    tools_used = [m.name for m in result["messages"] if isinstance(m, ToolMessage)]
    if not reply.strip():
        reply = "Done — the form has been updated." if tools_used else "How can I help with your HCP interactions?"

    # Tools commit in their own DB sessions; expire so we re-read fresh rows.
    db.expire_all()
    interaction = None
    target_id = (
        agent_tools.LAST_TOUCHED_ID
        or (req.form_data or {}).get("id")
        or (current["id"] if current else None)
    )
    if target_id:
        row = db.get(Interaction, target_id)
        if row:
            interaction = row.to_dict()

    return {"reply": reply, "interaction": interaction, "tools_used": tools_used}
