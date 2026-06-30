import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class SyncSource(Base):
    __tablename__ = "sync_sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String, nullable=False)
    name = Column(String, nullable=False)
    config = Column(JSON, default=dict)
    enabled = Column(Boolean, default=True)
    last_synced_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    files = relationship("SyncFile", back_populates="source", cascade="all, delete-orphan")


class SyncFile(Base):
    __tablename__ = "sync_files"
    __table_args__ = (UniqueConstraint("source_id", "source_file_id", name="uq_sync_file_source"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(UUID(as_uuid=True), ForeignKey("sync_sources.id", ondelete="CASCADE"), nullable=False)
    source_file_id = Column(Text, nullable=False)
    name = Column(Text, nullable=False)
    path = Column(Text)
    file_hash = Column(String)
    status = Column(String, default="pending")
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="SET NULL"))
    error = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    source = relationship("SyncSource", back_populates="files")
