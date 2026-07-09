from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import FollowUp, Interaction
from ..schemas import InteractionUpdate

router = APIRouter()


@router.get("/interactions/latest")
def get_latest_interaction(db: Session = Depends(get_db)):
    row = db.query(Interaction).order_by(Interaction.id.desc()).first()
    return row.to_dict() if row else None


@router.get("/interactions")
def list_interactions(db: Session = Depends(get_db)):
    rows = db.query(Interaction).order_by(Interaction.id.desc()).limit(50).all()
    return [r.to_dict() for r in rows]


@router.post("/interactions")
def create_interaction(payload: InteractionUpdate, db: Session = Depends(get_db)):
    row = Interaction(**payload.model_dump(exclude_none=True))
    db.add(row)
    db.commit()
    db.refresh(row)
    return row.to_dict()


@router.get("/interactions/{interaction_id}")
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    row = db.get(Interaction, interaction_id)
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return row.to_dict()


@router.put("/interactions/{interaction_id}")
def update_interaction(
    interaction_id: int, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    row = db.get(Interaction, interaction_id)
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    return row.to_dict()


@router.get("/followups")
def list_followups(db: Session = Depends(get_db)):
    rows = db.query(FollowUp).order_by(FollowUp.id.desc()).limit(50).all()
    return [r.to_dict() for r in rows]
