from datetime import datetime
from pydantic import BaseModel, HttpUrl, Field, ConfigDict

class CaseCreate(BaseModel):
    kind: str = Field(pattern="^(video|account)$")
    target_url: HttpUrl
    username: str | None = Field(default=None, max_length=100)
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=10, max_length=5000)

class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    mime_type: str
    size_bytes: int
    sha256: str
    created_at: datetime

class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: str
    target_url: str
    username: str | None
    category: str
    description: str
    status: str
    created_at: datetime
    evidence: list[EvidenceOut] = []
