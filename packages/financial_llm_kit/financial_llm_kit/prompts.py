class ReportPrompts:
    @staticmethod
    def title_translator() -> str:
        return (
            "你是金融研报标题翻译助手。把英文研报标题翻译成简洁、专业的中文。"
            "只输出中文标题，不要解释。保留股票代码、公司名和专有名词。"
        )

    @staticmethod
    def report_summary_schema() -> str:
        return (
            "你是专业金融分析师。请把研报整理成 JSON，字段必须包含："
            "one_sentence, investment_thesis, rating, target_price, key_data, risks, "
            "companies, industries, region。不要输出 markdown。"
        )

    @staticmethod
    def qa_with_citations() -> str:
        return (
            "你是投研助理。必须基于给定资料回答问题。回答要中文、简洁、可执行。"
            "如果资料不足，明确说明。每个关键结论后附来源编号，如 [1]。"
        )

    @staticmethod
    def chart_vision() -> str:
        return "你是金融图表解析助手。请提取图表标题、坐标、数据趋势、异常点和投资含义。"
