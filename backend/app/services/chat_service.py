from typing import List, Dict, Generator
import openai
from app.core.config import settings


class ChatService:
    """Service for AI chat interactions using OpenAI-compatible API (豆包)."""
    
    def __init__(self):
        """Initialize chat service."""
        self.client = openai.OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        self.model = settings.OPENAI_MODEL
        self.max_context_length = 12000  # Characters
    
    def prepare_context(
        self,
        report_text: str,
        title: str = '',
        summary: str = ''
    ) -> str:
        """
        Prepare report context for chat.
        
        Args:
            report_text: Full report text
            title: Report title
            summary: Report summary
            
        Returns:
            Prepared context string
        """
        context_parts = []
        
        if title:
            context_parts.append(f"Report Title: {title}\n")
        
        if summary:
            context_parts.append(f"Summary: {summary}\n")
        
        # Add truncated report content
        if report_text:
            truncated_content = report_text[:self.max_context_length]
            context_parts.append(f"Report Content:\n{truncated_content}")
        
        return '\n'.join(context_parts)
    
    def generate_response(
        self,
        user_message: str,
        report_context: str,
        chat_history: List[Dict[str, str]] = None
    ) -> str:
        """
        Generate AI response to user message.
        
        Args:
            user_message: User's question/message
            report_context: Report context
            chat_history: Previous messages in format [{"role": "user|assistant", "content": "..."}]
            
        Returns:
            AI response
        """
        messages = [
            {
                "role": "system",
                "content": f"""You are an expert financial analyst assistant helping users understand research reports. 
You have access to the following research report:

{report_context}

Answer user questions based on the report content. Be accurate, concise, and cite specific information from the report when relevant. 
If information is not in the report, clearly state that. Respond in Chinese if the user asks in Chinese."""
            }
        ]
        
        # Add chat history if available
        if chat_history:
            messages.extend(chat_history[-10:])  # Last 10 messages for context
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
            )
            
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"Failed to generate response: {str(e)}")
    
    def generate_response_stream(
        self,
        user_message: str,
        report_context: str,
        chat_history: List[Dict[str, str]] = None
    ) -> Generator[str, None, None]:
        """
        Generate streaming AI response.
        
        Args:
            user_message: User's question/message
            report_context: Report context
            chat_history: Previous messages
            
        Yields:
            Response chunks
        """
        messages = [
            {
                "role": "system",
                "content": f"""You are an expert financial analyst assistant helping users understand research reports. 
You have access to the following research report:

{report_context}

Answer user questions based on the report content. Be accurate, concise, and cite specific information from the report when relevant. 
If information is not in the report, clearly state that. Respond in Chinese if the user asks in Chinese."""
            }
        ]
        
        if chat_history:
            messages.extend(chat_history[-10:])
        
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
                stream=True,
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            raise Exception(f"Failed to generate streaming response: {str(e)}")
    
    def generate_summary(self, report_text: str, title: str = '') -> str:
        """
        Generate summary of report.
        
        Args:
            report_text: Full report text
            title: Report title
            
        Returns:
            Generated summary
        """
        # Use first portion of text for summary
        content = report_text[:self.max_context_length]
        
        prompt = f"""Summarize this research report in 3-5 bullet points. Focus on:
- Main investment thesis and recommendation
- Key findings and insights
- Price targets or ratings (if mentioned)
- Major risks or concerns

Report Title: {title}

Report Content:
{content}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a financial analyst. Create concise, informative summaries of research reports."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.5,
                max_tokens=500,
            )
            
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"Failed to generate summary: {str(e)}")


# Create singleton instance
chat_service = ChatService()
