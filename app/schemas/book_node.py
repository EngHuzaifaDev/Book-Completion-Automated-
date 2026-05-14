from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional

class OutlineRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    notes_before: str = Field(..., min_length=1)

class OutlineResponse(BaseModel):
    node_id: str
    title: str
    notes_before: str
    generated_outline: str
    outline_short: str
    chapters_list: List[str]
    created_at: datetime
    status: str = "outline_generated"

class RetryOutlineRequest(BaseModel):
    node_id: str
    new_notes_before: str

class ChapterRequest(BaseModel):
    outline_node_id: str
    chapter_index: int = Field(..., ge=1)
    chapter_title: str = Field(..., min_length=1, max_length=200)
    chapter_notes: Optional[str] = ""

class ChapterResponse(BaseModel):
    node_id: str
    outline_node_id: str
    chapter_index: int
    chapter_title: str
    chapter_notes: str
    generated_chapter: str
    chapter_short: str
    created_at: datetime
    status: str = "chapter_generated"

class RetryChapterRequest(BaseModel):
    node_id: str
    new_chapter_notes: str = Field(default="")