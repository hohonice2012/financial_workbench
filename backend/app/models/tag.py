import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Tag(Base):
    __tablename__ = "tags"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, unique=True, index=True)
    color = Column(String, default="#0f766e")
    type = Column(String, default="user")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    report_links = relationship("ReportTag", back_populates="tag", cascade="all, delete-orphan")


class ReportTag(Base):
    __tablename__ = "report_tags"
    __table_args__ = (UniqueConstraint("report_id", "tag_id", name="uq_report_tag"),)

    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    report = relationship("Report", back_populates="tag_links")
    tag = relationship("Tag", back_populates="report_links")
