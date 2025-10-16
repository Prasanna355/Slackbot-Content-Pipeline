from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
from uuid import UUID

class KeywordInput(BaseModel):
    keywords: List[str]

class KeywordCleaned(BaseModel):
    raw: str
    cleaned: str
    normalized: str

class BatchCreate(BaseModel):
    user_id: str
    channel_id: str
    total_keywords: int = 0

class BatchResponse(BaseModel):
    id: UUID
    user_id: str
    channel_id: str
    status: str
    total_keywords: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class KeywordDB(BaseModel):
    id: UUID
    batch_id: UUID
    raw_keyword: str
    cleaned_keyword: str
    normalized_keyword: str
    cluster_id: Optional[int] = None

class SearchResult(BaseModel):
    rank: int
    title: str
    url: str
    headings: Dict[str, List[str]]
    content: str

class OutlineSection(BaseModel):
    heading: str
    subheadings: List[str] = []
    key_points: List[str] = []

class Outline(BaseModel):
    intro: str
    sections: List[OutlineSection]
    conclusion: str

class PostIdea(BaseModel):
    title: str
    description: str
    target_audience: str
    key_points: List[str]
    estimated_word_count: int = 1500