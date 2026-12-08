import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    JUDGE = "judge"
    SECRETARY = "secretary"
    VIEWER = "viewer"


class AuditAction(str, enum.Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    TRANSCRIBE = "transcribe"
    GENERATE_ACTA = "generate_acta"
    LOGIN = "login"
    EXPORT = "export"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)
    is_active = Column(String(10), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    audits = relationship("AuditLog", back_populates="user")
    expedientes = relationship("Expediente", back_populates="created_by_user", foreign_keys="Expediente.created_by")
    meetings = relationship("Meeting", back_populates="created_by_user")


class Expediente(Base):
    __tablename__ = "expedientes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_number = Column(String(100), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    plaintiff = Column(String(255), nullable=True)
    defendant = Column(String(255), nullable=True)
    court_name = Column(String(255), nullable=True)
    judge_name = Column(String(255), nullable=True)
    materia = Column(String(255), nullable=True)
    procedimiento = Column(String(255), nullable=True)
    status = Column(String(50), default="abierto", nullable=False)
    judge_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    created_by_user = relationship("User", back_populates="expedientes", foreign_keys=[created_by])
    judge = relationship("User", foreign_keys=[judge_id])
    meetings = relationship("Meeting", back_populates="expediente", cascade="all, delete-orphan")

    @property
    def judge_username(self):
        return self.judge.username if self.judge else None


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    meeting_date = Column(DateTime, nullable=False)
    case_number = Column(String(100), nullable=True, index=True)
    court_name = Column(String(255), nullable=True)
    judge_name = Column(String(255), nullable=True)
    expediente_id = Column(UUID(as_uuid=True), ForeignKey("expedientes.id"), nullable=True, index=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    expediente = relationship("Expediente", back_populates="meetings")
    created_by_user = relationship("User", back_populates="meetings")
    audio_files = relationship("AudioFile", back_populates="meeting", cascade="all, delete-orphan")
    acts = relationship("JudicialAct", back_populates="meeting", cascade="all, delete-orphan")


class AudioFile(Base):
    __tablename__ = "audio_files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"), nullable=False)
    original_filename = Column(String(500), nullable=False)
    stored_path = Column(String(1000), nullable=False)
    file_size_bytes = Column(String(50), nullable=True)
    duration_seconds = Column(String(50), nullable=True)
    mime_type = Column(String(100), nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    meeting = relationship("Meeting", back_populates="audio_files")
    transcription = relationship("Transcription", back_populates="audio_file", uselist=False)


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audio_file_id = Column(UUID(as_uuid=True), ForeignKey("audio_files.id"), nullable=False, unique=True)
    full_text = Column(Text, nullable=False)
    language_detected = Column(String(10), nullable=True)
    confidence_score = Column(String(10), nullable=True)
    language_probability = Column(String(10), nullable=True)
    speakers = Column(JSON, nullable=True)
    speaker_labels = Column(JSON, nullable=True)
    segments = Column(JSON, nullable=True)
    processing_time_seconds = Column(String(50), nullable=True)
    whisper_model = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    audio_file = relationship("AudioFile", back_populates="transcription")


class JudicialAct(Base):
    __tablename__ = "judicial_acts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"), nullable=False)
    act_type = Column(String(255), nullable=False)
    legal_framework = Column(String(500), nullable=True)
    content = Column(JSON, nullable=False)
    raw_llm_response = Column(Text, nullable=True)
    llm_model_used = Column(String(200), nullable=True)
    is_validated = Column(String(10), default="false")
    validated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    meeting = relationship("Meeting", back_populates="acts")
    validated_by_user = relationship("User", foreign_keys=[validated_by])

    @property
    def validated_by_name(self):
        return self.validated_by_user.username if self.validated_by_user else None


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    action = Column(Enum(AuditAction), nullable=False)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(100), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="audits")
