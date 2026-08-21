# Plataforma Judicial - Transcripción y Generación de Actas Judiciales

Plataforma cloud para la transcripción automatizada y generación de actas judiciales mediante IA, bajo protocolos de seguridad y privacidad de datos.

## Requisitos

- Python 3.12+
- Docker y Docker Compose
- Google Gemini API Key
- HuggingFace Token (para diarización)

## Instalación Rápida

```bash
# 1. Clonar el proyecto
git clone <repo-url>
cd plataforma-judicial

# 2. Crear archivo .env desde el ejemplo
cp .env.example backend/.env
# Editar backend/.env con tus API keys

# 3. Levantar con Docker Compose
docker-compose up -d

# 4. La API estará disponible en http://localhost:8000
# Documentación Swagger en http://localhost:8000/docs
```

## Instalación Manual (Desarrollo)

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Endpoints Principales

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/auth/register` | Registrar usuario |
| POST | `/api/auth/login` | Iniciar sesión (JWT) |
| POST | `/api/meetings/` | Crear reunión |
| POST | `/api/meetings/{id}/upload-audio` | Subir archivo de audio |
| POST | `/api/meetings/{id}/transcribe` | Transcribir audio |
| POST | `/api/acts/generate` | Generar acta judicial con IA |
| GET | `/api/acts/meeting/{id}` | Obtener actas de una reunión |
| GET | `/api/audit/` | Logs de auditoría |

## Stack

- **Backend**: FastAPI + SQLAlchemy + PostgreSQL
- **ASR**: faster-whisper (Whisper local)
- **Diarización**: pyannote-audio
- **LLM**: Google Gemini API
- **Seguridad**: JWT + bcrypt + auditoría
- **Infra**: Docker + PostgreSQL 16
