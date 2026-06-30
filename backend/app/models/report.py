import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(UUID(as_uuid=True), ForeignKey("sync_sources.id"), nullable=True, index=True)
    source_file_id = Column(Text, nullable=True, index=True)
    filename = Column(Text, nullable=False, index=True)
    title_original = Column(Text)
    title_zh = Column(Text)
    broker = Column(String, index=True)
    stock_codes = Column(ARRAY(String), default=list)
    company_name = Column(String)
    report_date = Column(Date, index=True)
    page_count = Column(Integer)
    file_hash = Column(String, nullable=False, unique=True, index=True)
    file_path = Column(Text, nullable=False, unique=True)
    file_size = Column(BigInteger)
    language = Column(String, default="en")
    status = Column(String, default="pending", index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    content = relationship("ReportContent", back_populates="report", uselist=False, cascade="all, delete-orphan")
    chunks = relationship("ReportChunk", back_populates="report", cascade="all, delete-orphan")
    pages = relationship("ReportPage", back_populates="report", cascade="all, delete-orphan")
    blocks = relationship("ReportBlock", back_populates="report", cascade="all, delete-orphan")
    assets = relationship("ReportAsset", back_populates="report", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="report", cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="report", cascade="all, delete-orphan")
    note_links = relationship("NoteReportLink", back_populates="report", cascade="all, delete-orphan")
    tag_links = relationship("ReportTag", back_populates="report", cascade="all, delete-orphan")

    @property
    def title(self) -> str:
        return self.title_original or self.filename


class ReportContent(Base):
    __tablename__ = "report_content"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, unique=True)
    full_text = Column(Text)
    summary = Column(Text)
    translated_text = Column(Text)
    key_points = Column(JSON)
    extraction_meta = Column(JSON)

    report = relationship("Report", back_populates="content")


class ReportChunk(Base):
    __tablename__ = "report_chunks"
    __table_args__ = (UniqueConstraint("report_id", "chunk_index", name="uq_report_chunk_index"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_start = Column(Integer)
    page_end = Column(Integer)
    content = Column(Text, nullable=False)
    content_zh = Column(Text)
    embedding = Column(Text)
    token_count = Column(Integer, default=0)

    report = relationship("Report", back_populates="chunks")


class ReportPage(Base):
    __tablename__ = "report_pages"
    __table_args__ = (UniqueConstraint("report_id", "page_number", name="uq_report_page_number"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False, index=True)
    width = Column(Float)
    height = Column(Float)
    text_length = Column(Integer, default=0)
    image_count = Column(Integer, default=0)
    is_scanned = Column(Boolean, default=False, index=True)
    page_image_path = Column(Text)

    report = relationship("Report", back_populates="pages")
    blocks = relationship("ReportBlock", back_populates="page", cascade="all, delete-orphan")
    assets = relationship("ReportAsset", back_populates="page", cascade="all, delete-orphan")


class ReportBlock(Base):
    __tablename__ = "report_blocks"
    __table_args__ = (UniqueConstraint("report_id", "block_index", name="uq_report_block_index"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    page_id = Column(UUID(as_uuid=True), ForeignKey("report_pages.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False, index=True)
    block_index = Column(Integer, nullable=False, index=True)
    block_type = Column(String, nullable=False, index=True)
    bbox = Column(JSON)
    content = Column(Text)
    content_md = Column(Text)
    content_zh_md = Column(Text)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("report_assets.id", ondelete="SET NULL"), nullable=True)
    meta = Column(JSON)

    report = relationship("Report", back_populates="blocks")
    page = relationship("ReportPage", back_populates="blocks")
    asset = relationship("ReportAsset", foreign_keys=[asset_id])


class ReportAsset(Base):
    __tablename__ = "report_assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    page_id = Column(UUID(as_uuid=True), ForeignKey("report_pages.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False, index=True)
    asset_type = Column(String, nullable=False, index=True)
    file_path = Column(Text, nullable=False)
    mime_type = Column(String, default="image/png")
    width = Column(Integer)
    height = Column(Integer)
    bbox = Column(JSON)
    meta = Column(JSON)

    report = relationship("Report", back_populates="assets")
    page = relationship("ReportPage", back_populates="assets")
