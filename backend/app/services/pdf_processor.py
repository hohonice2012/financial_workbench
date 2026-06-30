import re
import fitz  # PyMuPDF
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import hashlib


class PDFProcessor:
    """Service for processing PDF files and extracting metadata."""
    
    # Stock code patterns for different exchanges
    STOCK_PATTERNS = [
        r'\b\d{4,6}\.(HK|SS|SZ|T|TW|US)\b',  # Standard format
        r'\b\d{6}\.(SS|SZ)\b',  # Shanghai/Shenzhen
        r'\b\d{4}\.HK\b',  # Hong Kong
        r'\b\d{4}\.T\b',  # Tokyo
        r'\b\d{4}\.TW\b',  # Taiwan
        r'\b[A-Z]{1,5}\b(?=\s+(?:Inc|Corp|Ltd|Co))',  # US tickers
    ]
    
    # Broker name patterns (from folder structure or filename)
    BROKER_PATTERNS = [
        'Goldman Sachs',
        'Morgan Stanley',
        'JPMorgan',
        'UBS',
        'CITI',
        'BofA Securities',
        'Barclays',
        'Nomura',
        'CLSA',
        'Bernstein',
    ]
    
    def __init__(self):
        """Initialize PDF processor."""
        pass
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract all text content from PDF file.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text content
        """
        try:
            doc = fitz.open(pdf_path)
            text_content = []
            
            for page in doc:
                text = page.get_text()
                text_content.append(text)
            
            doc.close()
            
            return '\n'.join(text_content)
        except Exception as e:
            raise Exception(f"Failed to extract text from PDF: {str(e)}")
    
    def get_pdf_metadata(self, pdf_path: str) -> Dict:
        """
        Extract PDF metadata.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with metadata
        """
        try:
            doc = fitz.open(pdf_path)
            metadata = doc.metadata
            page_count = len(doc)
            doc.close()
            
            return {
                'page_count': page_count,
                'title': metadata.get('title', ''),
                'author': metadata.get('author', ''),
                'subject': metadata.get('subject', ''),
                'creator': metadata.get('creator', ''),
                'producer': metadata.get('producer', ''),
                'creation_date': metadata.get('creationDate', ''),
                'mod_date': metadata.get('modDate', ''),
            }
        except Exception as e:
            raise Exception(f"Failed to extract PDF metadata: {str(e)}")
    
    def extract_stock_codes(self, text: str, filename: str) -> List[str]:
        """
        Extract stock codes from text and filename.
        
        Args:
            text: Text content
            filename: Filename
            
        Returns:
            List of unique stock codes
        """
        stock_codes = set()
        
        # Combine filename and first part of text for better accuracy
        search_text = filename + '\n' + text[:2000]
        
        for pattern in self.STOCK_PATTERNS:
            matches = re.findall(pattern, search_text, re.IGNORECASE)
            if isinstance(matches, list):
                if matches and isinstance(matches[0], tuple):
                    # For patterns with groups
                    stock_codes.update([f"{m[0]}.{m[1]}" if isinstance(m, tuple) else m for m in matches])
                else:
                    stock_codes.update(matches)
        
        return sorted(list(stock_codes))
    
    def extract_broker_from_path(self, file_path: str) -> Optional[str]:
        """
        Extract broker name from file path.
        
        Args:
            file_path: Full file path
            
        Returns:
            Broker name if found
        """
        path = Path(file_path)
        
        # Check parent directories
        for part in path.parts:
            for broker in self.BROKER_PATTERNS:
                if broker.lower() in part.lower():
                    return broker
        
        # Check filename
        filename = path.name
        for broker in self.BROKER_PATTERNS:
            if broker.lower() in filename.lower():
                return broker
        
        return None
    
    def extract_date_from_filename(self, filename: str) -> Optional[datetime]:
        """
        Extract date from filename.
        
        Args:
            filename: Filename
            
        Returns:
            Datetime object if date found
        """
        # Common date patterns in filenames
        date_patterns = [
            r'(\d{4})-(\d{2})-(\d{2})',  # 2026-01-19
            r'(\d{4})(\d{2})(\d{2})',    # 20260119
            r'(\d{8})',                   # 20260119
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, filename)
            if match:
                try:
                    if len(match.groups()) == 3:
                        year, month, day = match.groups()
                        return datetime(int(year), int(month), int(day))
                    elif len(match.groups()) == 1:
                        date_str = match.group(1)
                        if len(date_str) == 8:
                            year = int(date_str[:4])
                            month = int(date_str[4:6])
                            day = int(date_str[6:8])
                            return datetime(year, month, day)
                except (ValueError, IndexError):
                    continue
        
        return None
    
    def extract_company_name(self, text: str, filename: str) -> Optional[str]:
        """
        Extract company name from text and filename.
        
        Args:
            text: Text content
            filename: Filename
            
        Returns:
            Company name if found
        """
        # Look for common company patterns in first 1000 chars
        search_text = text[:1000]
        
        # Pattern: Company name before stock code
        patterns = [
            r'([A-Z][A-Za-z\s&]+(?:Inc|Corp|Ltd|Limited|Company|Co\.|Group))',
            r'([A-Z][A-Za-z\s&]+)\s+\(\d{4,6}\.',  # Name before (stock code)
        ]
        
        for pattern in patterns:
            match = re.search(pattern, search_text)
            if match:
                company_name = match.group(1).strip()
                if len(company_name) > 3:  # Minimum reasonable length
                    return company_name
        
        return None
    
    def extract_title_from_text(self, text: str) -> Optional[str]:
        """
        Extract report title from text.
        
        Args:
            text: Text content
            
        Returns:
            Title if found
        """
        # Usually the title is in the first few lines
        lines = text.split('\n')[:20]
        
        # Look for lines that look like titles (capitalized, reasonable length)
        for line in lines:
            line = line.strip()
            if 10 < len(line) < 200 and not line.startswith('http'):
                # Filter out common headers/footers
                if not any(skip in line.lower() for skip in ['page', 'confidential', 'disclaimer', 'copyright']):
                    return line
        
        return None
    
    def calculate_file_hash(self, file_path: str) -> str:
        """
        Calculate MD5 hash of file for duplicate detection.
        
        Args:
            file_path: Path to file
            
        Returns:
            MD5 hash string
        """
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def clean_filename_for_title(self, filename: str) -> str:
        """
        Clean filename to use as title.
        Remove .pdf extension and trailing duplicates like (1), (2), etc.
        
        Args:
            filename: Original filename
            
        Returns:
            Cleaned title
        """
        # Remove .pdf extension
        title = filename.replace('.pdf', '')
        
        # Remove trailing duplicates like " (1)", " (2)", etc.
        title = re.sub(r'\s*\(\d+\)$', '', title)
        
        return title.strip()
    
    def process_pdf(self, file_path: str) -> Dict:
        """
        Process PDF file and extract all information.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with all extracted information
        """
        path = Path(file_path)
        
        # Extract text content
        text_content = self.extract_text_from_pdf(file_path)
        
        # Extract PDF metadata
        pdf_metadata = self.get_pdf_metadata(file_path)
        
        # Extract information from text and filename
        filename = path.name
        stock_codes = self.extract_stock_codes(text_content, filename)
        broker = self.extract_broker_from_path(file_path)
        report_date = self.extract_date_from_filename(filename)
        company_name = self.extract_company_name(text_content, filename)
        
        # Use cleaned filename as title (remove .pdf and (1), (2) etc)
        title = self.clean_filename_for_title(filename)
        
        # Get file size
        file_size = path.stat().st_size
        
        # Calculate file hash
        file_hash = self.calculate_file_hash(file_path)
        
        return {
            'filename': filename,
            'file_path': str(path.absolute()),
            'file_size': file_size,
            'file_hash': file_hash,
            'broker': broker,
            'title': title,
            'stock_codes': stock_codes,
            'company_name': company_name,
            'report_date': report_date,
            'page_count': pdf_metadata['page_count'],
            'full_text': text_content,
            'pdf_metadata': pdf_metadata,
        }


# Create singleton instance
pdf_processor = PDFProcessor()
