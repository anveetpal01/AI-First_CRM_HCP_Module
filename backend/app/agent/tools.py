"""The 6 LangGraph tools that drive the Interaction Details form.

The LLM never touches the database or the form directly — it can only
call these tools. Each tool persists its result to PostgreSQL and records
which interaction it touched, so the chat endpoint can send the fresh
form state back to the React frontend.
"""

import json
from datetime import datetime
from typing import Optional

from langchain_core.tools import tool

from ..database import SessionLocal
from ..models import FollowUp, Interaction

VALID_SENTIMENTS = ("Positive", "Neutral", "Negative")
VALID_TYPES = ("Meeting", "Call", "Visit", "Conference", "Virtual")

# The chat endpoint reads this after a graph run to know which
# interaction the form should display. Reset before every run.
LAST_TOUCHED_ID: Optional[int] = None

# Snapshot of the on-screen form values sent by the frontend with each chat
# request — save_form persists exactly this, so manual edits are never lost
# and the LLM never has to re-type field values.
PENDING_FORM: Optional[dict] = None


def reset_request_context() -> None:
    global LAST_TOUCHED_ID, PENDING_FORM
    LAST_TOUCHED_ID = None
    PENDING_FORM = None


def set_pending_form(form_data: Optional[dict]) -> None:
    global PENDING_FORM
    PENDING_FORM = form_data


def _set_last_touched(interaction_id: int) -> None:
    global LAST_TOUCHED_ID
    LAST_TOUCHED_ID = interaction_id


def _clean_sentiment(value: str) -> str:
    value = (value or "Neutral").strip().capitalize()
    return value if value in VALID_SENTIMENTS else "Neutral"


def _clean_type(value: str) -> str:
    value = (value or "Meeting").strip().capitalize()
    return value if value in VALID_TYPES else "Meeting"


def _resolve_interaction(db, interaction_id: Optional[int], hcp_name: str = ""):
    """Find the interaction to work on: explicit id > latest for HCP > latest overall."""
    if interaction_id:
        row = db.get(Interaction, interaction_id)
        if row:
            return row
    query = db.query(Interaction)
    if hcp_name:
        row = (
            query.filter(Interaction.hcp_name.ilike(f"%{hcp_name}%"))
            .order_by(Interaction.id.desc())
            .first()
        )
        if row:
            return row
    return db.query(Interaction).order_by(Interaction.id.desc()).first()


@tool
def log_interaction(
    hcp_name: str,
    interaction_type: str = "Meeting",
    date: str = "",
    time: str = "",
    attendees: str = "",
    topics_discussed: str = "",
    materials_shared: str = "",
    samples_distributed: str = "",
    sentiment: str = "Neutral",
    outcomes: str = "",
    follow_up_actions: str = "",
) -> str:
    """Log a NEW interaction with a healthcare professional (HCP) and fill the form.

    Use this when the field rep describes a new meeting, call or visit with a doctor.
    Extract every detail the user mentioned. Formats: date must be YYYY-MM-DD
    (leave empty for today), time must be 24h HH:MM (leave empty for now).
    interaction_type is one of: Meeting, Call, Visit, Conference, Virtual.
    sentiment is one of: Positive, Neutral, Negative — infer it from the user's tone.
    materials_shared and samples_distributed are comma-separated lists
    (e.g. "Brochure, Product X leaflet"). Never invent details the user did not say.
    """
    db = SessionLocal()
    try:
        row = Interaction(
            hcp_name=hcp_name.strip(),
            interaction_type=_clean_type(interaction_type),
            date=date.strip() or datetime.now().strftime("%Y-%m-%d"),
            time=time.strip() or datetime.now().strftime("%H:%M"),
            attendees=attendees.strip(),
            topics_discussed=topics_discussed.strip(),
            materials_shared=materials_shared.strip(),
            samples_distributed=samples_distributed.strip(),
            sentiment=_clean_sentiment(sentiment),
            outcomes=outcomes.strip(),
            follow_up_actions=follow_up_actions.strip(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        _set_last_touched(row.id)
        return json.dumps(
            {
                "status": "success",
                "message": f"Interaction #{row.id} logged for {row.hcp_name}. The form has been filled.",
                "interaction": row.to_dict(),
            }
        )
    except Exception as exc:
        db.rollback()
        return json.dumps({"status": "error", "message": str(exc)})
    finally:
        db.close()


@tool
def edit_interaction(
    interaction_id: Optional[int] = None,
    hcp_name: Optional[str] = None,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[str] = None,
    samples_distributed: Optional[str] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
) -> str:
    """Edit an ALREADY LOGGED interaction — update only the fields the user wants changed.

    Use this when the user corrects a mistake or adds information to the interaction
    currently shown on the form (e.g. "sorry, the name was Dr. John and sentiment was
    negative"). Pass interaction_id from the current form context. Only pass the fields
    that must change; every other field stays untouched. Same formats as log_interaction.
    """
    db = SessionLocal()
    try:
        row = _resolve_interaction(db, interaction_id, hcp_name="")
        if not row:
            return json.dumps(
                {"status": "error", "message": "No interaction exists yet. Log one first."}
            )

        updates = {
            "hcp_name": hcp_name,
            "interaction_type": _clean_type(interaction_type) if interaction_type else None,
            "date": date,
            "time": time,
            "attendees": attendees,
            "topics_discussed": topics_discussed,
            "materials_shared": materials_shared,
            "samples_distributed": samples_distributed,
            "sentiment": _clean_sentiment(sentiment) if sentiment else None,
            "outcomes": outcomes,
            "follow_up_actions": follow_up_actions,
        }
        changed = []
        for field, value in updates.items():
            if value is not None:
                setattr(row, field, value.strip() if isinstance(value, str) else value)
                changed.append(field)

        if not changed:
            return json.dumps(
                {"status": "error", "message": "No fields to update were provided."}
            )

        db.commit()
        db.refresh(row)
        _set_last_touched(row.id)
        return json.dumps(
            {
                "status": "success",
                "message": f"Interaction #{row.id} updated. Changed fields: {', '.join(changed)}.",
                "interaction": row.to_dict(),
            }
        )
    except Exception as exc:
        db.rollback()
        return json.dumps({"status": "error", "message": str(exc)})
    finally:
        db.close()


@tool
def get_hcp_history(hcp_name: str, limit: int = 5) -> str:
    """Fetch past logged interactions with a specific HCP from the database.

    Use this when the user asks about previous meetings, history or "when did I last
    meet" a doctor. Returns the most recent interactions (default 5) with their date,
    type, sentiment, topics and outcomes so you can summarise them for the user.
    """
    db = SessionLocal()
    try:
        rows = (
            db.query(Interaction)
            .filter(Interaction.hcp_name.ilike(f"%{hcp_name.strip()}%"))
            .order_by(Interaction.id.desc())
            .limit(max(1, min(limit, 20)))
            .all()
        )
        if not rows:
            return json.dumps(
                {
                    "status": "success",
                    "message": f"No past interactions found for '{hcp_name}'.",
                    "history": [],
                }
            )
        history = [
            {
                "id": r.id,
                "date": r.date,
                "time": r.time,
                "type": r.interaction_type,
                "sentiment": r.sentiment,
                "topics_discussed": r.topics_discussed,
                "outcomes": r.outcomes,
                "follow_up_actions": r.follow_up_actions,
            }
            for r in rows
        ]
        return json.dumps(
            {
                "status": "success",
                "message": f"Found {len(history)} past interaction(s) for {hcp_name}.",
                "history": history,
            }
        )
    except Exception as exc:
        return json.dumps({"status": "error", "message": str(exc)})
    finally:
        db.close()


@tool
def schedule_followup(
    action: str,
    due_date: str = "",
    hcp_name: str = "",
    interaction_id: Optional[int] = None,
) -> str:
    """Schedule a follow-up action or reminder linked to an interaction.

    Use this when the user wants to set a follow-up, reminder or next meeting
    (e.g. "schedule a follow-up meeting in 2 weeks"). Compute due_date yourself as
    YYYY-MM-DD using today's date from the system prompt. The follow-up is saved in
    the followups table and also appended to the interaction's follow-up actions
    field so it appears on the form.
    """
    db = SessionLocal()
    try:
        row = _resolve_interaction(db, interaction_id, hcp_name)
        followup = FollowUp(
            interaction_id=row.id if row else None,
            hcp_name=(hcp_name or (row.hcp_name if row else "")).strip(),
            action=action.strip(),
            due_date=due_date.strip(),
        )
        db.add(followup)

        if row:
            line = action.strip() + (f" (due {due_date.strip()})" if due_date.strip() else "")
            row.follow_up_actions = (
                (row.follow_up_actions + "\n" + line).strip() if row.follow_up_actions else line
            )
            _set_last_touched(row.id)

        db.commit()
        return json.dumps(
            {
                "status": "success",
                "message": f"Follow-up scheduled: '{action.strip()}'"
                + (f" due {due_date.strip()}" if due_date.strip() else "")
                + (f" (linked to interaction #{row.id})" if row else ""),
            }
        )
    except Exception as exc:
        db.rollback()
        return json.dumps({"status": "error", "message": str(exc)})
    finally:
        db.close()


@tool
def suggest_followup_actions(interaction_id: Optional[int] = None) -> str:
    """Generate 3 AI-suggested follow-up actions for a logged interaction.

    Use this when the user asks for suggestions or next steps (e.g. "what should I do
    next?", "suggest follow-ups"). Reads the interaction from the database, asks the
    LLM for 3 short specific suggestions, saves them to the form's "AI Suggested
    Follow-ups" section and returns them.
    """
    from .llm import get_llm

    db = SessionLocal()
    try:
        row = _resolve_interaction(db, interaction_id, hcp_name="")
        if not row:
            return json.dumps(
                {"status": "error", "message": "No interaction exists yet. Log one first."}
            )

        prompt = (
            "You are helping a pharma field rep plan next steps after an HCP interaction.\n"
            f"Interaction details: {json.dumps(row.to_dict())}\n\n"
            "Suggest exactly 3 short, specific, actionable follow-up actions.\n"
            "Rules: one per line, no numbering or bullets, each under 12 words, "
            "grounded in the interaction details above."
        )
        response = get_llm().invoke(prompt)
        suggestions = [
            line.strip(" -•\t") for line in str(response.content).strip().splitlines() if line.strip()
        ][:3]

        row.ai_suggested_followups = "\n".join(suggestions)
        db.commit()
        _set_last_touched(row.id)
        return json.dumps(
            {
                "status": "success",
                "message": f"3 follow-up suggestions generated for interaction #{row.id}.",
                "suggestions": suggestions,
            }
        )
    except Exception as exc:
        db.rollback()
        return json.dumps({"status": "error", "message": str(exc)})
    finally:
        db.close()


@tool
def save_form(interaction_id: Optional[int] = None) -> str:
    """Save the form exactly as it currently appears on screen, including manual edits.

    Use this when the user asks to save the current form — e.g. "save this",
    "save the form", "save it as it is". The app automatically supplies the
    on-screen values, so you do NOT need to pass any field values. Pass
    interaction_id from the form context to update that record, or leave it
    empty to create a new one if the form is not linked to an interaction yet.
    """
    db = SessionLocal()
    try:
        if not PENDING_FORM:
            return json.dumps(
                {"status": "error", "message": "No on-screen form data was provided by the app."}
            )
        data = PENDING_FORM
        target_id = interaction_id or data.get("id")
        row = db.get(Interaction, target_id) if target_id else None
        created = row is None
        if created:
            row = Interaction()
            db.add(row)
        row.hcp_name = (data.get("hcp_name") or "").strip()
        row.interaction_type = _clean_type(data.get("interaction_type") or "")
        row.date = (data.get("date") or "").strip() or datetime.now().strftime("%Y-%m-%d")
        row.time = (data.get("time") or "").strip() or datetime.now().strftime("%H:%M")
        row.attendees = (data.get("attendees") or "").strip()
        row.topics_discussed = (data.get("topics_discussed") or "").strip()
        row.materials_shared = (data.get("materials_shared") or "").strip()
        row.samples_distributed = (data.get("samples_distributed") or "").strip()
        row.sentiment = _clean_sentiment(data.get("sentiment") or "")
        row.outcomes = (data.get("outcomes") or "").strip()
        row.follow_up_actions = (data.get("follow_up_actions") or "").strip()
        row.ai_suggested_followups = (data.get("ai_suggested_followups") or "").strip()
        db.commit()
        db.refresh(row)
        _set_last_touched(row.id)
        verb = "created" if created else "updated"
        return json.dumps(
            {
                "status": "success",
                "message": f"Form saved — interaction #{row.id} {verb} exactly as shown on screen.",
                "interaction": row.to_dict(),
            }
        )
    except Exception as exc:
        db.rollback()
        return json.dumps({"status": "error", "message": str(exc)})
    finally:
        db.close()


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    get_hcp_history,
    schedule_followup,
    suggest_followup_actions,
    save_form,
]
