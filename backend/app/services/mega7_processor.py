import re
import json
import uuid
from typing import Dict, List, Tuple, Optional
from pathlib import Path
from datetime import datetime
import openai

from app.core.config import settings
from app.services.pdf_processor import pdf_processor


class Mega7Processor:
    """Service for processing Mega7 (美股七姐妹) research reports."""
    
    # Default Mega7 keywords
    DEFAULT_KEYWORDS = {
        "AAPL": ["Apple", "AAPL", "苹果", "iPhone", "Mac", "iPad", "Apple Inc"],
        "MSFT": ["Microsoft", "MSFT", "微软", "Azure", "Windows", "Office", "Microsoft Corporation"],
        "GOOGL": ["Google", "GOOGL", "GOOG", "Alphabet", "谷歌", "YouTube", "Android"],
        "AMZN": ["Amazon", "AMZN", "亚马逊", "AWS", "Amazon.com", "Bezos"],
        "NVDA": ["NVIDIA", "NVDA", "英伟达", "GeForce", "CUDA", "Jensen Huang"],
        "META": ["Meta", "META", "Facebook", "FB", "Instagram", "WhatsApp", "Zuckerberg"],
        "TSLA": ["Tesla", "TSLA", "特斯拉", "Elon Musk", "Model", "Cybertruck"]
    }
    
    def __init__(self):
        """Initialize Mega7 processor."""
        self.client = openai.OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        self.model = settings.OPENAI_MODEL
    
    def match_keywords(self, text: str, keywords_config: Dict[str, List[str]] = None) -> Tuple[bool, List[str]]:
        """
        Match Mega7 keywords in text.
        
        Args:
            text: Text content to search
            keywords_config: Custom keyword configuration (optional)
            
        Returns:
            (is_match, matched_stocks): Tuple of match status and list of matched stock codes
        """
        if keywords_config is None:
            keywords_config = self.DEFAULT_KEYWORDS
        
        matched_stocks = []
        text_lower = text.lower()
        
        for stock_code, keywords in keywords_config.items():
            for keyword in keywords:
                # Case-insensitive search
                if keyword.lower() in text_lower:
                    matched_stocks.append(stock_code)
                    break  # Found match for this stock, move to next
        
        is_match = len(matched_stocks) > 0
        return is_match, matched_stocks
    
    def extract_structured_data(self, text: str, filename: str) -> Dict:
        """
        Use AI to extract structured data from report.
        
        Args:
            text: Report text content
            filename: Original filename
            
        Returns:
            Structured data dictionary
        """
        # Prepare prompt for AI
        prompt = self._build_extraction_prompt(text, filename)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional financial analyst assistant. Extract structured information from research reports and return in JSON format. Always respond in valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            ai_response = response.choices[0].message.content.strip()
            
            # Parse JSON response
            # Try to extract JSON if wrapped in markdown code blocks
            if "```json" in ai_response:
                json_start = ai_response.find("```json") + 7
                json_end = ai_response.find("```", json_start)
                ai_response = ai_response[json_start:json_end].strip()
            elif "```" in ai_response:
                json_start = ai_response.find("```") + 3
                json_end = ai_response.find("```", json_start)
                ai_response = ai_response[json_start:json_end].strip()
            
            structured_data = json.loads(ai_response)
            
            return structured_data
            
        except json.JSONDecodeError as e:
            print(f"[Mega7] Failed to parse JSON response: {e}")
            print(f"[Mega7] Raw response: {ai_response}")
            # Return default structure
            return self._get_default_structure(filename)
        except Exception as e:
            print(f"[Mega7] Error extracting structured data: {e}")
            return self._get_default_structure(filename)
    
    def _build_extraction_prompt(self, text: str, filename: str) -> str:
        """Build prompt for AI extraction."""
        # Limit text length to avoid token limits
        text_preview = text[:8000] if len(text) > 8000 else text
        
        prompt = f"""请从以下研究报告中提取结构化信息，并以JSON格式返回。

文件名：{filename}

报告内容（前8000字符）：
{text_preview}

请提取以下信息并返回JSON（使用英文字段名）：

{{
  "publish_date": "YYYY-MM-DD格式的发布日期（从文件名或内容推断）",
  "title_cn": "研报的中文标题",
  "institution": "发布机构名称（如Goldman Sachs, Morgan Stanley等）",
  "institution_type": "机构属性（sell_side/buy_side/third_party）",
  "analysts": ["分析师姓名数组"],
  "report_type": "研报类型（in_depth/commentary/strategy/industry/minutes）",
  "market_type": "市场类型（a_share/us_stock/hk_stock/global）",
  "sector": "所属板块或行业",
  "related_stocks": [{{"code": "股票代码", "name": "股票名称"}}],
  "rating": "投资评级（buy/overweight/neutral/sell/none）",
  "target_price": "目标价（数值、区间或null）",
  "core_view": "核心观点（一句话总结）",
  "summary": "研报摘要（200字左右）",
  "sentiment": "情绪倾向（positive/neutral/negative）",
  "keywords": ["关键词1", "关键词2", "关键词3"]
}}

注意：
1. 所有字段名使用英文（如上所示）
2. 如果某个信息无法从报告中提取，请填写合理的默认值或null
3. publish_date 尽量从文件名（如20260119）或报告内容中提取
4. 确保返回的是有效的JSON格式
5. 不要在JSON外添加任何解释文字
"""
        return prompt
    
    def _get_default_structure(self, filename: str) -> Dict:
        """Get default structure when extraction fails."""
        return {
            "publish_date": None,
            "title_cn": filename.replace('.pdf', ''),
            "institution": "Unknown",
            "institution_type": "third_party",
            "analysts": [],
            "report_type": "commentary",
            "market_type": "us_stock",
            "sector": "Technology",
            "related_stocks": [],
            "rating": "none",
            "target_price": None,
            "core_view": "待AI分析",
            "summary": "AI提取失败，需要手动处理",
            "sentiment": "neutral",
            "keywords": []
        }
    
    def process_pdf(self, pdf_path: str, keywords_config: Dict[str, List[str]] = None) -> Optional[Dict]:
        """
        Process a single PDF file for Mega7 analysis.
        
        Args:
            pdf_path: Path to PDF file
            keywords_config: Custom keyword configuration
            
        Returns:
            Processed data dictionary or None if not matched
        """
        try:
            # Extract text from PDF
            full_text = pdf_processor.extract_text_from_pdf(pdf_path)
            
            if not full_text or len(full_text.strip()) < 100:
                print(f"[Mega7] Skipping {pdf_path}: Text too short")
                return None
            
            # Match keywords
            is_match, matched_stocks = self.match_keywords(full_text, keywords_config)
            
            if not is_match:
                print(f"[Mega7] Skipping {pdf_path}: No Mega7 keywords found")
                return None
            
            print(f"[Mega7] Processing {pdf_path}: Matched {matched_stocks}")
            
            # Extract filename
            filename = Path(pdf_path).name
            
            # Extract structured data using AI
            structured_data = self.extract_structured_data(full_text, filename)
            
            # Generate unique report ID
            report_id = str(uuid.uuid4())
            
            # Parse publish date if available
            publish_date = None
            if structured_data.get('publish_date'):
                try:
                    publish_date = datetime.strptime(structured_data['publish_date'], '%Y-%m-%d')
                except:
                    # Try to extract from filename
                    date_match = re.search(r'(\d{4})[-_]?(\d{2})[-_]?(\d{2})', filename)
                    if date_match:
                        year, month, day = date_match.groups()
                        publish_date = datetime(int(year), int(month), int(day))
            
            return {
                "report_id": report_id,
                "original_filename": filename,
                "publish_date": publish_date,
                "structured_data": structured_data,
                "full_text": full_text,
                "matched_keywords": matched_stocks
            }
            
        except Exception as e:
            print(f"[Mega7] Error processing {pdf_path}: {e}")
            import traceback
            traceback.print_exc()
            return None


# Create singleton instance
mega7_processor = Mega7Processor()
