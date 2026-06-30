import json

from financial_llm_kit import ReportPrompts, ReportSummary
from financial_llm_kit.text import chunk_text
from financial_llm_kit.vision import image_file_to_data_url

from app.core.config import settings
from app.services.llm_provider import get_llm_client, get_translation_llm_client


class ReportAIService:
    def translate_title(self, title: str) -> str | None:
        client = get_translation_llm_client()
        if not client or not title:
            return None
        translated = client.text(input=title, instructions=ReportPrompts.title_translator(), max_output_tokens=200)
        lines = [line.strip(" `\"'：:") for line in translated.splitlines() if line.strip()]
        return lines[0][:240] if lines else None

    def summarize(self, title: str, text: str) -> tuple[str | None, dict | None]:
        client = get_translation_llm_client()
        if not client:
            raise RuntimeError("AIHUB API key is not configured")
        if not text:
            raise RuntimeError("Report text is empty")
        sample = text[:30000]
        try:
            summary = client.json(
                input=f"标题：{title}\n\n正文：\n{sample}",
                schema=ReportSummary,
                instructions=ReportPrompts.report_summary_schema(),
            )
            return summary.one_sentence, summary.model_dump()
        except Exception:
            raw = client.text(
                input=f"标题：{title}\n\n正文：\n{sample}",
                instructions="请用中文用 5 条以内 bullet 总结这份金融研报。",
                max_output_tokens=1200,
            )
            return raw, {"one_sentence": raw, "raw": raw}

    def translate_full_text(self, text: str) -> str:
        client = get_translation_llm_client()
        if not client:
            raise RuntimeError("AIHUB API key is not configured")
        translated: list[str] = []
        for chunk in chunk_text(text, max_chars=4000):
            translated.append(self.translate_text_chunk(chunk))
        return "\n\n".join(translated)

    def translate_text_chunk(self, text: str) -> str:
        client = get_translation_llm_client()
        if not client:
            raise RuntimeError("AIHUB API key is not configured")
        return client.text(
            input=text,
            instructions=(
                "你是金融文档翻译助手。请把内容翻译为专业中文，输出 Markdown。"
                "保留表格、列表、标题层级、数字、股票代码、英文专有名词和来源页信息。"
                "不要添加原文没有的评论。"
            ),
        )

    def translate_image_page(self, image_path: str, context: str = "") -> str:
        client = get_translation_llm_client()
        if not client:
            raise RuntimeError("AIHUB API key is not configured")
        prompt = (
            "你是金融研报图片页解析与翻译助手。请识别图片中的全部可读内容，并输出中文 Markdown。\n"
            "要求：\n"
            "1. 保留标题层级、项目符号、表格、数字、日期、股票代码、公司名、分析师姓名和来源信息。\n"
            "2. 如果页面包含表格，请尽量输出 Markdown 表格。\n"
            "3. 如果页面包含图表，请说明图表标题、坐标/图例、关键数据趋势和投资含义。\n"
            "4. 不要编造看不清的内容；无法识别处写“无法识别”。\n"
            "5. 只输出 Markdown 正文。\n"
        )
        if context:
            prompt += f"\n研报上下文：{context[:1200]}\n"
        return client.vision(image_file_to_data_url(image_path), prompt)

    def embed(self, text: str) -> list[float] | None:
        client = get_llm_client()
        if not client or not settings.ENABLE_EMBEDDINGS:
            return None
        try:
            return client.embed(text)
        except Exception:
            return None

    @staticmethod
    def embedding_to_text(embedding: list[float] | None) -> str | None:
        return json.dumps(embedding) if embedding else None


report_ai_service = ReportAIService()
