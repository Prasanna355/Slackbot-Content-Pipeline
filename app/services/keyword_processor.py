import re
import string
from typing import List, Tuple
import pandas as pd
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import logging

logger = logging.getLogger(__name__)

# Download NLTK data (run once)
try:
    nltk.data.find('corpora/stopwords')
    nltk.data.find('corpora/wordnet')
    nltk.data.find('tokenizers/punkt')
except LookupError:
    logger.info("Downloading NLTK data...")
    nltk.download('stopwords', quiet=True)
    nltk.download('wordnet', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('omw-1.4', quiet=True)

class KeywordProcessor:
    def __init__(self, max_keyword_length: int = 200, min_keyword_length: int = 2):
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))

        # Common brand/filler words to remove (optional)
        self.brand_words = {'inc', 'llc', 'ltd', 'corp', 'corporation', 'company'}

        # Validation limits
        self.max_keyword_length = max_keyword_length
        self.min_keyword_length = min_keyword_length

        # Pre-compile regex patterns for better performance
        self._special_char_pattern = re.compile(r"[^a-z0-9\s\-']")
        self._whitespace_pattern = re.compile(r'\s+')
        
    def validate_keyword(self, keyword: str) -> bool:
        """
        Validate keyword against length and content requirements
        """
        if not keyword or not isinstance(keyword, str):
            return False

        keyword_len = len(keyword)
        if keyword_len < self.min_keyword_length or keyword_len > self.max_keyword_length:
            return False

        # Check if keyword has at least one alphanumeric character
        if not any(c.isalnum() for c in keyword):
            return False

        return True

    def clean_keyword(self, keyword: str) -> str:
        """
        Clean keyword: trim, lowercase, remove special chars, collapse whitespace
        (Optimized with pre-compiled regex patterns)
        """
        if not keyword or not isinstance(keyword, str):
            return ""

        keyword = keyword.strip().lower()
        keyword = keyword.replace('_', ' ')

        # Use pre-compiled patterns
        keyword = self._special_char_pattern.sub('', keyword)
        keyword = self._whitespace_pattern.sub(' ', keyword)
        keyword = keyword.strip()

        return keyword
    
    def normalize_keyword(self, keyword: str) -> str:
        """
        Normalize keyword: lemmatization, remove stopwords
        """
        if not keyword:
            return ""
        
        words = keyword.split()
        words = [w for w in words if w not in self.stop_words and w not in self.brand_words]
        lemmatized = [self.lemmatizer.lemmatize(word) for word in words]
        normalized = ' '.join(lemmatized)
        
        return normalized if normalized else keyword
    
    def process_keywords(self, raw_keywords: List[str], batch_size: int = 100) -> Tuple[List[dict], pd.DataFrame]:
        """
        Process a list of raw keywords with batching for large lists
        Returns: (list of dicts, pandas DataFrame)
        """
        logger.info(f"Processing {len(raw_keywords)} raw keywords")

        processed = []
        seen_cleaned = set()
        invalid_count = 0

        # Process in batches to avoid memory issues with very large lists
        for batch_start in range(0, len(raw_keywords), batch_size):
            batch_end = min(batch_start + batch_size, len(raw_keywords))
            batch = raw_keywords[batch_start:batch_end]

            logger.debug(f"Processing batch {batch_start}-{batch_end}")

            for raw in batch:
                if not raw or not isinstance(raw, str):
                    invalid_count += 1
                    continue

                # Validate before processing
                if not self.validate_keyword(raw):
                    invalid_count += 1
                    continue

                cleaned = self.clean_keyword(raw)

                if not cleaned or cleaned in seen_cleaned:
                    continue

                seen_cleaned.add(cleaned)
                normalized = self.normalize_keyword(cleaned)

                if not normalized:
                    continue

                processed.append({
                    'raw_keyword': raw.strip(),
                    'cleaned_keyword': cleaned,
                    'normalized_keyword': normalized
                })

        logger.info(f"✅ Processed: {len(processed)} unique keywords (removed {len(raw_keywords) - len(processed)} duplicates/invalid, {invalid_count} failed validation)")

        df = pd.DataFrame(processed) if processed else pd.DataFrame()
        return processed, df
    
    def parse_csv_content(self, csv_content: str, stream: bool = True, chunk_size: int = 1000) -> List[str]:
        """
        Parse CSV content and extract keywords with streaming support for large files

        Args:
            csv_content: CSV file content as string
            stream: If True, process CSV in chunks (for large files)
            chunk_size: Number of rows to process at a time when streaming
        """
        try:
            import io

            if stream and len(csv_content) > 10000:  # Stream for files > 10KB
                logger.info(f"📄 Streaming large CSV file ({len(csv_content)} bytes)")

                keywords = []
                csv_buffer = io.StringIO(csv_content)

                # Read CSV in chunks
                for chunk in pd.read_csv(csv_buffer, chunksize=chunk_size):
                    if len(chunk.columns) > 0:
                        chunk_keywords = chunk.iloc[:, 0].astype(str).tolist()
                        keywords.extend(chunk_keywords)
                        logger.debug(f"Processed chunk: {len(chunk_keywords)} keywords")

                logger.info(f"✅ Streamed {len(keywords)} keywords from CSV")
                return keywords
            else:
                # Small file, process normally
                df = pd.read_csv(io.StringIO(csv_content))

                if len(df.columns) > 0:
                    keywords = df.iloc[:, 0].astype(str).tolist()
                else:
                    keywords = []

                logger.info(f"📄 Parsed {len(keywords)} keywords from CSV")
                return keywords

        except Exception as e:
            logger.error(f"CSV parsing failed: {e}")
            # Fallback to line-by-line parsing
            return [line.strip() for line in csv_content.split('\n') if line.strip()]
    
    def parse_text_input(self, text: str) -> List[str]:
        """Parse plain text input (comma or newline separated)"""
        if ',' in text:
            keywords = [kw.strip() for kw in text.split(',')]
        else:
            keywords = [kw.strip() for kw in text.split('\n')]
        
        keywords = [kw for kw in keywords if kw]
        logger.info(f"📝 Parsed {len(keywords)} keywords from text input")
        return keywords