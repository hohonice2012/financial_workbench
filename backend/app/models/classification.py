from sqlalchemy import Column, String, Float, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base


class ClassificationType(str, enum.Enum):
    """Classification type enum."""
    STOCK = "stock"
    INDUSTRY = "industry"
    MACRO = "macro"
    SECTOR = "sector"


class ReportClassification(Base):
    """Report classification model."""
    
    __tablename__ = "report_classifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    classification_type = Column(Enum(ClassificationType), nullable=False, index=True)
    classification_value = Column(String, nullable=False, index=True)
    confidence = Column(Float, default=1.0)
    
    # Relationship
    report = relationship("Report", back_populates="classifications")
    
    def __repr__(self):
        return f"<ReportClassification(type={self.classification_type}, value={self.classification_value})>"
