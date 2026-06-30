from sqlalchemy import Column, String, Text, DateTime, JSON, Integer
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from app.core.database import Base


class Mega7Report(Base):
    """Mega7 (美股七姐妹) research report model."""
    
    __tablename__ = "mega7_reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(String, unique=True, nullable=False, index=True)  # Unique identifier
    
    # Basic info
    original_filename = Column(String, nullable=False)
    publish_date = Column(DateTime, index=True)
    
    # AI extracted structured data (JSON format)
    structured_data = Column(JSON, nullable=False)
    # Fields in structured_data:
    # {
    #   "title_cn": "中文标题",
    #   "institution": "机构名称",
    #   "institution_type": "sell_side/buy_side/third_party",
    #   "analysts": ["姓名1", "姓名2"],
    #   "report_type": "in_depth/commentary/strategy/industry/minutes",
    #   "market_type": "a_share/us_stock/hk_stock/global",
    #   "sector": "行业名称",
    #   "related_stocks": [{"code": "AAPL", "name": "Apple Inc."}],
    #   "rating": "buy/overweight/neutral/sell/none",
    #   "target_price": "150-160 or null",
    #   "core_view": "核心观点一句话",
    #   "summary": "200字摘要",
    #   "sentiment": "positive/neutral/negative",
    #   "keywords": ["AI", "iPhone", "增长"]
    # }
    
    # Full text content
    full_text = Column(Text, nullable=False)
    
    # Matched keywords
    matched_keywords = Column(JSON)  # List of matched Mega7 keywords
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Mega7Report(id={self.report_id}, filename={self.original_filename})>"


class Mega7Config(Base):
    """Mega7 keyword configuration."""
    
    __tablename__ = "mega7_config"
    
    id = Column(Integer, primary_key=True)
    keywords = Column(JSON, nullable=False)
    # Format: {
    #   "AAPL": ["Apple", "AAPL", "苹果", "iPhone", "Mac"],
    #   "MSFT": ["Microsoft", "MSFT", "微软", "Azure", "Windows"],
    #   ...
    # }
    
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Mega7Config(id={self.id})>"
