from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from uuid import UUID
from typing import Optional


# --- Auth ---
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: str = "viewer"


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    is_active: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)


class UserResponse(BaseModel):
    id: UUID
    username: str
    email: str
    full_name: str
    role: str
    is_active: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class LoginRequest(BaseModel):
    username: str
    password: str


# --- Expediente ---
class ExpedienteCreate(BaseModel):
    case_number: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    plaintiff: str = Field(..., min_length=1, max_length=255)
    defendant: str = Field(..., min_length=1, max_length=255)
    court_name: str = Field(..., min_length=1, max_length=255)
    judge_name: Optional[str] = None
    judge_id: UUID
    materia: str = Field(..., min_length=1, max_length=255)
    procedimiento: str = Field(..., min_length=1, max_length=255)
    status: str = "abierto"


class ExpedienteUpdate(BaseModel):
    case_number: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    plaintiff: Optional[str] = None
    defendant: Optional[str] = None
    court_name: Optional[str] = None
    judge_name: Optional[str] = None
    judge_id: Optional[UUID] = None
    materia: Optional[str] = None
    procedimiento: Optional[str] = None
    status: Optional[str] = None


class MeetingBrief(BaseModel):
    id: UUID
    title: str
    meeting_date: datetime
    court_name: Optional[str]
    judge_name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ExpedienteResponse(BaseModel):
    id: UUID
    case_number: str
    title: str
    description: Optional[str]
    plaintiff: Optional[str]
    defendant: Optional[str]
    court_name: Optional[str]
    judge_name: Optional[str]
    judge_id: Optional[UUID] = None
    judge_username: Optional[str] = None
    materia: Optional[str] = None
    procedimiento: Optional[str] = None
    status: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    meetings: list[MeetingBrief] = []

    class Config:
        from_attributes = True


class ExpedienteListResponse(BaseModel):
    id: UUID
    case_number: str
    title: str
    plaintiff: Optional[str]
    defendant: Optional[str]
    court_name: Optional[str]
    judge_name: Optional[str]
    judge_id: Optional[UUID] = None
    judge_username: Optional[str] = None
    materia: Optional[str] = None
    procedimiento: Optional[str] = None
    status: str
    meetings_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


# --- Meeting ---
class MeetingCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    meeting_date: datetime
    case_number: Optional[str] = None
    court_name: Optional[str] = None
    judge_name: Optional[str] = None
    expediente_id: Optional[str] = None


class MeetingResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    meeting_date: datetime
    case_number: Optional[str]
    court_name: Optional[str]
    judge_name: Optional[str]
    expediente_id: Optional[UUID] = None
    created_by: UUID
    created_at: datetime

    class Config:
        from_attributes = True


# --- Audio ---
class AudioFileResponse(BaseModel):
    id: UUID
    meeting_id: UUID
    original_filename: str
    file_size_bytes: Optional[str]
    duration_seconds: Optional[str]
    mime_type: Optional[str]
    uploaded_at: datetime

    class Config:
        from_attributes = True


# --- Transcription ---
class TranscriptionResponse(BaseModel):
    id: UUID
    audio_file_id: UUID
    full_text: str
    language_detected: Optional[str]
    confidence_score: Optional[str]
    language_probability: Optional[str] = None
    speakers: Optional[list] = None
    speaker_labels: Optional[dict] = None
    segments: Optional[list] = None
    whisper_model: Optional[str]
    processing_time_seconds: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Judicial Act ---
class ActaJudicialContent(BaseModel):
    marco_normativo: str
    tipo_diligencia: str
    fecha_registro: str
    unidad_judicial: Optional[str] = None
    comparecientes: list[dict] = []
    desarrollo: dict = {}
    resoluciones_o_acuerdos: list[dict] = []


class JudicialActCreate(BaseModel):
    meeting_id: UUID


class JudicialActUpdate(BaseModel):
    content: dict


class JudicialActResponse(BaseModel):
    id: UUID
    meeting_id: UUID
    act_type: str
    legal_framework: Optional[str]
    content: dict
    llm_model_used: Optional[str]
    is_validated: str
    validated_by: Optional[UUID] = None
    validated_by_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Audit ---
class AuditLogResponse(BaseModel):
    id: UUID
    user_id: Optional[UUID]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    details: Optional[dict]
    ip_address: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# --- Pagination ---
class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
