from typing import List, Dict, Tuple
import re
from app.models.classification import ClassificationType


class ReportClassifier:
    """Service for classifying research reports."""
    
    # Industry keywords mapping
    INDUSTRY_KEYWORDS = {
        'Technology': [
            'AI', 'artificial intelligence', 'cloud', 'semiconductor', 'software',
            'internet', 'e-commerce', 'fintech', 'cybersecurity', 'data center',
            'SaaS', 'hardware', 'chip', 'technology', 'digital', 'IT', 'tech'
        ],
        'Healthcare': [
            'pharma', 'pharmaceutical', 'biotech', 'biotechnology', 'medical',
            'healthcare', 'hospital', 'drug', 'clinical', 'therapy', 'medicine',
            'health', 'diagnostic', 'device'
        ],
        'Finance': [
            'bank', 'banking', 'insurance', 'asset management', 'securities',
            'financial services', 'payment', 'lending', 'credit', 'wealth management',
            'fintech', 'REIT', 'finance'
        ],
        'Energy': [
            'oil', 'gas', 'renewable', 'solar', 'wind', 'energy', 'power',
            'electricity', 'coal', 'nuclear', 'petroleum', 'LNG', 'offshore'
        ],
        'Consumer': [
            'retail', 'consumer', 'e-commerce', 'brand', 'apparel', 'fashion',
            'food', 'beverage', 'restaurant', 'hotel', 'travel', 'leisure',
            'luxury', 'cosmetics', 'duty free'
        ],
        'Industrial': [
            'manufacturing', 'machinery', 'automation', 'industrial', 'logistics',
            'transportation', 'shipping', 'aviation', 'construction', 'materials'
        ],
        'Real Estate': [
            'property', 'real estate', 'developer', 'REIT', 'residential',
            'commercial property', 'land', 'housing'
        ],
        'Telecommunications': [
            'telecom', 'telecommunications', 'wireless', '5G', 'network',
            'mobile', 'broadband', 'infrastructure'
        ],
        'Automotive': [
            'auto', 'automotive', 'vehicle', 'car', 'EV', 'electric vehicle',
            'NEV', 'battery', 'mobility'
        ],
        'Materials': [
            'chemicals', 'metals', 'mining', 'steel', 'aluminum', 'copper',
            'materials', 'commodities'
        ],
    }
    
    # Sector-specific keywords
    SECTOR_KEYWORDS = {
        'Data Centers': ['data center', 'datacenter', 'server', 'cloud infrastructure'],
        'Semiconductors': ['semiconductor', 'chip', 'wafer', 'foundry', 'IC', 'TSMC'],
        'Electric Vehicles': ['EV', 'electric vehicle', 'NEV', 'battery', 'charging'],
        'Artificial Intelligence': ['AI', 'artificial intelligence', 'machine learning', 'neural network'],
        'Cloud Computing': ['cloud', 'AWS', 'Azure', 'SaaS', 'IaaS', 'PaaS'],
        'Gaming': ['gaming', 'esports', 'game developer', 'mobile game'],
        'E-commerce': ['e-commerce', 'ecommerce', 'online retail', 'marketplace'],
        'Renewable Energy': ['renewable', 'solar', 'wind', 'green energy'],
    }
    
    # Macro report keywords
    MACRO_KEYWORDS = [
        'GDP', 'inflation', 'monetary policy', 'fiscal policy', 'economy',
        'economic outlook', 'macro', 'macroeconomic', 'central bank',
        'interest rate', 'Fed', 'ECB', 'PBoC', 'trade war', 'tariff',
        'recession', 'growth forecast', 'employment', 'CPI', 'PMI'
    ]
    
    def __init__(self):
        """Initialize classifier."""
        pass
    
    def classify_by_stock(self, stock_codes: List[str]) -> List[Tuple[str, float]]:
        """
        Classify by stock codes.
        
        Args:
            stock_codes: List of stock codes
            
        Returns:
            List of (classification_value, confidence) tuples
        """
        classifications = []
        for code in stock_codes:
            classifications.append((code, 1.0))
        return classifications
    
    def classify_by_industry(self, text: str, title: str = '') -> List[Tuple[str, float]]:
        """
        Classify by industry based on keywords.
        
        Args:
            text: Report text content
            title: Report title
            
        Returns:
            List of (industry, confidence) tuples
        """
        search_text = (title + '\n' + text[:3000]).lower()
        industry_scores = {}
        
        for industry, keywords in self.INDUSTRY_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                # Count keyword occurrences
                count = search_text.count(keyword.lower())
                score += count
            
            if score > 0:
                industry_scores[industry] = score
        
        if not industry_scores:
            return []
        
        # Normalize scores to 0-1 range
        max_score = max(industry_scores.values())
        classifications = [
            (industry, min(score / max_score, 1.0))
            for industry, score in industry_scores.items()
            if score / max_score >= 0.2  # Only include if confidence >= 0.2
        ]
        
        # Sort by confidence
        classifications.sort(key=lambda x: x[1], reverse=True)
        
        return classifications[:3]  # Return top 3 industries
    
    def classify_by_sector(self, text: str, title: str = '') -> List[Tuple[str, float]]:
        """
        Classify by specific sector.
        
        Args:
            text: Report text content
            title: Report title
            
        Returns:
            List of (sector, confidence) tuples
        """
        search_text = (title + '\n' + text[:3000]).lower()
        sector_scores = {}
        
        for sector, keywords in self.SECTOR_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                count = search_text.count(keyword.lower())
                score += count * 2  # Higher weight for sector-specific keywords
            
            if score > 0:
                sector_scores[sector] = score
        
        if not sector_scores:
            return []
        
        # Normalize scores
        max_score = max(sector_scores.values())
        classifications = [
            (sector, min(score / max_score, 1.0))
            for sector, score in sector_scores.items()
            if score / max_score >= 0.3  # Higher threshold for sectors
        ]
        
        classifications.sort(key=lambda x: x[1], reverse=True)
        
        return classifications[:2]  # Return top 2 sectors
    
    def classify_by_macro(self, text: str, title: str = '') -> List[Tuple[str, float]]:
        """
        Classify if report is macro-economic.
        
        Args:
            text: Report text content
            title: Report title
            
        Returns:
            List with ('Macroeconomic', confidence) if macro report
        """
        search_text = (title + '\n' + text[:2000]).lower()
        
        macro_score = 0
        for keyword in self.MACRO_KEYWORDS:
            count = search_text.count(keyword.lower())
            macro_score += count
        
        # If significant macro keywords found
        if macro_score >= 3:
            confidence = min(macro_score / 10, 1.0)
            return [('Macroeconomic', confidence)]
        
        return []
    
    def classify_report(
        self,
        text: str,
        title: str = '',
        stock_codes: List[str] = None,
        filename: str = ''
    ) -> Dict[str, List[Tuple[str, float]]]:
        """
        Classify report into multiple categories.
        
        Args:
            text: Report text content
            title: Report title
            stock_codes: List of stock codes
            filename: Filename
            
        Returns:
            Dictionary with classifications by type
        """
        classifications = {
            ClassificationType.STOCK: [],
            ClassificationType.INDUSTRY: [],
            ClassificationType.SECTOR: [],
            ClassificationType.MACRO: [],
        }
        
        # Stock classifications
        if stock_codes:
            classifications[ClassificationType.STOCK] = self.classify_by_stock(stock_codes)
        
        # Industry classifications
        industry_results = self.classify_by_industry(text, title)
        if industry_results:
            classifications[ClassificationType.INDUSTRY] = industry_results
        
        # Sector classifications
        sector_results = self.classify_by_sector(text, title)
        if sector_results:
            classifications[ClassificationType.SECTOR] = sector_results
        
        # Macro classification
        macro_results = self.classify_by_macro(text, title)
        if macro_results:
            classifications[ClassificationType.MACRO] = macro_results
        
        return classifications


# Create singleton instance
classifier = ReportClassifier()
