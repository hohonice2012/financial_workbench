from typing import List, Generator
import openai
from app.core.config import settings


class TranslationService:
    """Service for translating text using OpenAI-compatible API (豆包)."""
    
    def __init__(self):
        """Initialize translation service."""
        self.client = openai.OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        self.model = settings.OPENAI_MODEL
        self.chunk_size = 4000  # Reduced for faster processing (~1000 tokens per chunk)
    
    def chunk_text(self, text: str, chunk_size: int = None) -> List[str]:
        """
        Split text into chunks for translation.
        
        Args:
            text: Input text
            chunk_size: Size of each chunk in characters
            
        Returns:
            List of text chunks
        """
        if chunk_size is None:
            chunk_size = self.chunk_size
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        paragraphs = text.split('\n\n')
        current_chunk = []
        current_length = 0
        
        for para in paragraphs:
            para_length = len(para)
            
            if current_length + para_length > chunk_size and current_chunk:
                # Save current chunk
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_length = para_length
            else:
                current_chunk.append(para)
                current_length += para_length
        
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks
    
    def translate_to_chinese(self, text: str, progress_callback=None) -> str:
        """
        Translate English text to Chinese with progress tracking.
        
        Args:
            text: English text
            progress_callback: Optional callback function(current, total, translated_text)
            
        Returns:
            Chinese translation
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        # Split into chunks if text is long
        chunks = self.chunk_text(text)
        total_chunks = len(chunks)
        
        print(f"[Translation] Splitting into {total_chunks} chunks")
        
        translated_chunks = []
        
        for i, chunk in enumerate(chunks):
            try:
                print(f"[Translation] Processing chunk {i+1}/{total_chunks}")
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a professional translator specializing in financial and business documents. Translate the following English text to Chinese, maintaining the original meaning, tone, and technical terminology. Keep formatting and structure intact."
                        },
                        {
                            "role": "user",
                            "content": chunk
                        }
                    ],
                    temperature=0.3,
                    max_tokens=4000,  # Limit response length
                )
                
                translated_chunk = response.choices[0].message.content
                translated_chunks.append(translated_chunk)
                
                # Call progress callback if provided
                if progress_callback:
                    current_translation = '\n\n'.join(translated_chunks)
                    progress_callback(i + 1, total_chunks, current_translation)
                
                print(f"[Translation] Completed chunk {i+1}/{total_chunks}")
                
            except Exception as e:
                error_msg = f"Failed to translate chunk {i+1}/{len(chunks)}: {str(e)}"
                print(f"[Translation Error] {error_msg}")
                raise Exception(error_msg)
        
        final_translation = '\n\n'.join(translated_chunks)
        print(f"[Translation] All chunks completed successfully")
        return final_translation
    
    def translate_to_chinese_stream(self, text: str) -> Generator[str, None, None]:
        """
        Translate English text to Chinese with streaming output.
        
        Args:
            text: English text
            
        Yields:
            Translated text chunks in real-time
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        # Split into chunks if text is long
        chunks = self.chunk_text(text)
        total_chunks = len(chunks)
        
        print(f"[Translation Stream] Starting stream translation of {total_chunks} chunks")
        
        for i, chunk in enumerate(chunks):
            try:
                print(f"[Translation Stream] Streaming chunk {i+1}/{total_chunks}")
                
                # Yield chunk start indicator
                yield f"\n\n[翻译段落 {i+1}/{total_chunks}]\n"
                
                # Stream translation of this chunk
                stream = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a professional translator specializing in financial and business documents. Translate the following English text to Chinese, maintaining the original meaning, tone, and technical terminology. Keep formatting and structure intact."
                        },
                        {
                            "role": "user",
                            "content": chunk
                        }
                    ],
                    temperature=0.3,
                    max_tokens=4000,
                    stream=True,  # Enable streaming!
                )
                
                # Stream each piece as it arrives
                for chunk_response in stream:
                    if chunk_response.choices[0].delta.content:
                        yield chunk_response.choices[0].delta.content
                
                print(f"[Translation Stream] Completed streaming chunk {i+1}/{total_chunks}")
                
            except Exception as e:
                error_msg = f"\n\n[翻译错误: 第{i+1}段失败 - {str(e)}]\n"
                print(f"[Translation Stream Error] {error_msg}")
                yield error_msg
        
        print(f"[Translation Stream] All chunks streamed successfully")
    
    def translate_summary(self, summary: str) -> str:
        """
        Translate summary text to Chinese.
        
        Args:
            summary: English summary
            
        Returns:
            Chinese translation
        """
        if not summary or not summary.strip():
            return ""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional translator. Translate this research report summary to Chinese concisely and accurately."
                    },
                    {
                        "role": "user",
                        "content": summary
                    }
                ],
                temperature=0.3,
            )
            
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"Failed to translate summary: {str(e)}")


# Create singleton instance
translator = TranslationService()
