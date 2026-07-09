from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.sql import func

from .database import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_name = Column(String(200), default="")
    interaction_type = Column(String(50), default="Meeting")
    date = Column(String(20), default="")
    time = Column(String(10), default="")
    attendees = Column(Text, default="")
    topics_discussed = Column(Text, default="")
    materials_shared = Column(Text, default="")
    samples_distributed = Column(Text, default="")
    sentiment = Column(String(20), default="Neutral")
    outcomes = Column(Text, default="")
    follow_up_actions = Column(Text, default="")
    ai_suggested_followups = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "hcp_name": self.hcp_name or "",
            "interaction_type": self.interaction_type or "Meeting",
            "date": self.date or "",
            "time": self.time or "",
            "attendees": self.attendees or "",
            "topics_discussed": self.topics_discussed or "",
            "materials_shared": self.materials_shared or "",
            "samples_distributed": self.samples_distributed or "",
            "sentiment": self.sentiment or "Neutral",
            "outcomes": self.outcomes or "",
            "follow_up_actions": self.follow_up_actions or "",
            "ai_suggested_followups": self.ai_suggested_followups or "",
        }


class FollowUp(Base):
    __tablename__ = "followups"

    id = Column(Integer, primary_key=True, index=True)
    interaction_id = Column(Integer, nullable=True)
    hcp_name = Column(String(200), default="")
    action = Column(Text, default="")
    due_date = Column(String(20), default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "interaction_id": self.interaction_id,
            "hcp_name": self.hcp_name or "",
            "action": self.action or "",
            "due_date": self.due_date or "",
        }
