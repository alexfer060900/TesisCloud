# Informe de Actividades — Semanas 1 a 7

**Título del trabajo de titulación:** Plataforma Cloud para la Transcripción Automatizada y Generación de Actas Judiciales mediante IA, bajo Protocolos de Seguridad y Privacidad de Datos.

**Autor:** Alex Fernando Aguirre Rojas

**Repositorio (evidencia principal):** https://github.com/alexfer060900/TesisCloud (rama `main`)

**Resumen ejecutivo:** Al cierre de la semana 7 la plataforma se encuentra implementada de extremo a extremo (E2E) y funcional: un usuario crea un **expediente**, dentro de él crea **audiencias**, sube un **audio**, el sistema lo **transcribe automáticamente** (faster-whisper), **identifica a los hablantes** (pyannote), **genera un acta judicial estructurada** (Google Gemini), permite **editarla**, **validarla** (juez/secretario) y **exportarla a PDF**, con **control de roles (RBAC)** y **logs de auditoría**. El trabajo no se limitó a diagramas: existe código funcional (~1,944 líneas en el backend y ~3,264 en el frontend), base de datos con 7 tablas, y 2 commits consolidados en el repositorio.

> **Nota para el director:** además de los diagramas (modelo de base de datos, `modelo_base_datos.dbml`), el avance incluye la plataforma ya construida y probada en vivo. Las evidencias sugeridas por semana se listan al final de cada sección, indicando el archivo, captura o enlace exacto que las respalda.

---

## Semana 1 — Arquitectura, backend base, base de datos y seguridad inicial

**Actividades realizadas**
- Diseño de la arquitectura general (backend API REST + base de datos relacional + frontend SPA).
- Configuración del proyecto: FastAPI + SQLAlchemy (async) + PostgreSQL 16 en Docker.
- Modelado inicial de la base de datos (usuarios, expedientes, audiencias, audios, transcripciones, actas, logs de auditoría).
- Implementación de seguridad base: autenticación **JWT**, hashing de contraseñas con **bcrypt** y **roles** (`admin`, `judge`, `secretary`, `viewer`).
- Implementación del pipeline de IA local: **ASR con faster-whisper** (modelo `small`) e integración con **Google Gemini** para la generación de actas.
- Endpoints base: login, creación de audiencias, subida de audio, transcripción y generación de acta.
- Contenerización con `docker-compose.yml` (PostgreSQL + backend) y variables de entorno vía `.env`.

**Archivos/entregables en el repositorio**
- `backend/app/models.py`, `schemas.py`, `main.py`, `config.py`, `database.py`, `auth.py`
- `backend/app/routes/auth.py`, `meetings.py`, `acts.py`, `audit.py`
- `backend/app/services/transcription.py`, `llm_processor.py`
- `docker-compose.yml`, `backend/Dockerfile`, `.env.example`

**Evidencias sugeridas para adjuntar**
1. Captura de **Swagger UI** en `http://localhost:8000/docs` mostrando los endpoints base.
2. Captura de `docker compose ps` / `docker ps` con los contenedores `db` (PostgreSQL) y `backend` activos.
3. Captura de un **login exitoso** devolviendo el token JWT (Swagger o Postman).
4. Fragmento de `models.py` con las entidades y de `auth.py` con la fábrica de roles.
5. Enlace al commit/repositorio con el código del backend.

---

## Semana 2 — Frontend (interfaz de usuario)

**Actividades realizadas**
- Creación de la aplicación **React + Vite** con proxy hacia el backend.
- Estructura del frontend por capas: `api`, `components`, `pages`, `context`.
- Implementación de páginas: **Login**, **Dashboard**, **Nueva audiencia**, **Detalle de audiencia**.
- Integración de autenticación con JWT (`AuthContext`) y cliente HTTP (axios) con interceptor de token.
- Barra de navegación, rutas protegidas y cierre de sesión.

**Archivos/entregables en el repositorio**
- `frontend/src/App.jsx`
- `frontend/src/pages/Login.jsx`, `Dashboard.jsx`, `NewMeeting.jsx`, `MeetingDetail.jsx`
- `frontend/src/components/Navbar.jsx`
- `frontend/src/context/AuthContext.jsx`
- `frontend/src/api/` (cliente axios con JWT)
- `frontend/vite.config.js`

**Evidencias sugeridas para adjuntar**
1. Capturas de pantalla de **Login**, **Dashboard** y **Detalle de audiencia** funcionando en `http://localhost:3000`.
2. Captura del flujo de autenticación (usuario logueado en la barra de navegación).
3. Salida de `npm run build` compilando sin errores (evidencia de que el frontend es reproducible).
4. Enlace al código del frontend en el repositorio.

---

## Semana 3 — Diarización de hablantes y procesamiento de audio

**Actividades realizadas**
- Integración de **pyannote-audio** (speaker-diarization-3.1) para identificar quién habla en cada intervención.
- **Conversión automática de audio** a WAV 16 kHz mono con `av`/FFmpeg para soportar cualquier formato de entrada (M4A, MP3, OGG, etc.).
- Fusión de segmentos contiguos del mismo hablante para una transcripción diarizada limpia.
- Asignación **manual de roles** a los hablantes (Juez, Defensa, Fiscalía, Testigo, etc.) con persistencia en base de datos.
- Visualización de la transcripción con marca de tiempo y hablante en el frontend.

**Archivos/entregables en el repositorio**
- `backend/app/services/diarization.py`
- `backend/app/services/audio_utils.py` (función `convert_to_wav`)
- `backend/app/routes/meetings.py` (endpoint de asignación de roles a hablantes)
- `frontend/src/pages/MeetingDetail.jsx` (visualización diarizada)

**Evidencias sugeridas para adjuntar**
1. Captura de la **transcripción diarizada** mostrando `[tiempo] — Hablante: texto`.
2. Captura del panel de **asignación de roles** a los speakers.
3. Captura de logs del pipeline donde se ve la conversión de audio y el tiempo de diarización.
4. Fragmento de código de `audio_utils.py` (conversión a WAV) y `diarization.py`.
5. (Opcional) Audio corto de prueba y su transcripción resultante como ejemplo comparativo.

---

## Semana 4 — Calidad de transcripción, documentación técnica, PDF y experiencia de usuario

**Actividades realizadas**
- Cálculo de una **métrica de confianza real** de la transcripción (a partir de `avg_logprob` de Whisper).
- Corrección del **orden de los hablantes** (SPEAKER_00, SPEAKER_01, …) y limpieza de la salida.
- Habilitación de **Swagger** con autenticación JWT integrada (botón *Authorize*).
- **Exportación del acta a PDF** con `fpdf2` (formato de acta judicial).
- Indicadores de carga (*loading states*) con temporizador en tiempo real durante tareas largas (transcripción/diarización).
- Ajustes de robustez y corrección de errores (wrap de texto en resoluciones del PDF, etc.).

**Archivos/entregables en el repositorio**
- `backend/app/services/transcription.py` (cálculo de confianza)
- `backend/app/services/pdf_generator.py` (NUEVO)
- `backend/app/routes/acts.py` (endpoint `export-pdf`)
- `frontend/src/pages/MeetingDetail.jsx` (estados de carga)
- `frontend/src/index.css` (estilos de UI)

**Evidencias sugeridas para adjuntar**
1. **PDF de un acta judicial** exportada (ejemplo real generado por la plataforma).
2. Captura de Swagger con el botón *Authorize* y el token aplicado.
3. Captura de la transcripción con la métrica de confianza / metadatos técnicos.
4. Captura del indicador de carga durante la transcripción.

---

## Semana 5 — Gestión de expedientes y acta judicial editable

**Actividades realizadas**
- Nuevo modelo **Expediente** (caso judicial) con relación **1:N** hacia audiencias.
- CRUD completo de expedientes (crear, listar, ver, actualizar, eliminar).
- Creación de audiencias **dentro** de un expediente, heredando datos del caso.
- Rediseño del **Dashboard** para mostrar expedientes (con estado y conteo de audiencias).
- **Acta judicial editable** en la interfaz: formulario con secciones (información general, comparecientes, desarrollo de la diligencia, resoluciones/acuerdos) con alta/baja dinámica de comparecientes y resoluciones.
- Endpoint de actualización del acta y registro de auditoría del cambio.

**Archivos/entregables en el repositorio**
- `backend/app/models.py` (modelo `Expediente`)
- `backend/app/schemas.py` (`ExpedienteCreate/Update/Response`, `JudicialActUpdate`)
- `backend/app/routes/expedientes.py` (NUEVO)
- `backend/app/routes/acts.py` (`PUT /api/acts/{id}`)
- `frontend/src/pages/Dashboard.jsx`, `NewExpediente.jsx` (NUEVO), `ExpedienteDetail.jsx` (NUEVO), `NewMeeting.jsx`, `MeetingDetail.jsx`

**Evidencias sugeridas para adjuntar**
1. Capturas del **Dashboard de expedientes** y del **detalle de un expediente** con sus audiencias.
2. Captura del formulario **Crear expediente**.
3. Captura del **acta editable** (secciones y botones Agregar/Eliminar compareciente y resolución).
4. Captura del acta guardada tras edición.

---

## Semana 6 — Respaldo en la nube, modelo de datos documentado, control de acceso y auditoría

**Actividades realizadas**
- **Respaldo del proyecto en GitHub** (repositorio `TesisCloud`), con `.gitignore` protegiendo `.env`, `venv/`, `node_modules/` y audios.
- Creación de **`.env.example`** (plantilla sin secretos).
- Documentación del **modelo de base de datos** en `modelo_base_datos.dbml` (7 tablas reales + enums + 8 relaciones, importable a dbdiagram.io para generar el diagrama).
- **Análisis pre-cloud**: identificación de bloqueantes para el despliegue (parches de dependencias, storage efímero, colas de tareas, migraciones Alembic, gestión de secretos, tests, rate limiting, observabilidad).
- **Endurecimiento de seguridad (RBAC)**: restricción del registro público (antes permitía auto-registro con rol `admin`), separación de roles en el frontend (rutas y menús por rol).
- **Página de auditoría** (solo admin): tabla con filtros por usuario/acción/recurso, paginación y detalles; el login ahora queda auditado con IP.
- **CRUD completo de usuarios** (solo admin): crear, editar, activar/desactivar, reset de contraseña y eliminar, con protecciones (no auto-desactivarse, no auto-quitarse rol admin).
- Validaciones de formularios (campos obligatorios, longitudes, formato de email, mensajes de error por campo).

**Archivos/entregables en el repositorio**
- `modelo_base_datos.dbml` (NUEVO) — **diagrama de base de datos**.
- `.gitignore`, `.env.example`, `README.md`
- `backend/app/routes/audit.py` (reescrito: filtros + paginación + username)
- `backend/app/routes/auth.py` (registro restringido, PUT/DELETE usuarios, `/judges`)
- `backend/app/main.py` (seed multi-usuario: admin, testjudge, secretary)
- `frontend/src/pages/AuditPage.jsx`, `UsersPage.jsx`, `App.jsx` (rutas por rol), `components/Navbar.jsx`

**Evidencias sugeridas para adjuntar**
1. **Diagrama de base de datos** exportado desde dbdiagram.io (PNG/PDF) a partir de `modelo_base_datos.dbml`.
2. **Enlace al repositorio GitHub** + captura de los commits (`e051206` y `6020e5d`).
3. Captura de la **página de Auditoría** con filtros y registros (login, cambios).
4. Captura del **CRUD de usuarios** (lista + formulario de creación/edición).
5. Captura del **menú diferenciado por rol** (admin ve Usuarios/Auditoría; judge/secretary no).
6. Captura de la validación de formularios (mensajes de error por campo).

---

## Semana 7 — Paginación, juez responsable, validación de actas y cierre del flujo

**Actividades realizadas**
- **Paginación** en los listados de expedientes y audiencias (backend con `page`/`page_size`/`total`; frontend con controles Anterior/Siguiente).
- **Cierre del flujo huérfano**: toda audiencia debe crearse dentro de un expediente (se elimina la creación suelta de audiencias).
- **Juez responsable del caso**: campo `judge_id` en el expediente, selector de juez en el frontend y validación de que el usuario tenga rol `judge`.
- **Validación de actas**: endpoints para *validar* y *revertir validación* (juez/secretario); una acta validada **bloquea su edición** y el **PDF** incluye la marca "ACTA VALIDADA" y el usuario validador.
- **Clasificación del expediente** por **materia** (Civil, Penal, Laboral, etc.) y **procedimiento**, con migración automática de columnas.
- Actualización final del **modelo de base de datos** (`modelo_base_datos.dbml`) acorde al estado real implementado.

**Archivos/entregables en el repositorio**
- `backend/app/routes/expedientes.py`, `meetings.py`, `acts.py`, `auth.py`
- `backend/app/main.py` (migraciones `migrate_add_judge_id`, `migrate_add_materia_procedimiento`)
- `backend/app/models.py`, `schemas.py`, `services/pdf_generator.py`
- `frontend/src/pages/Dashboard.jsx`, `NewExpediente.jsx`, `ExpedienteDetail.jsx`, `MeetingDetail.jsx`
- `modelo_base_datos.dbml` (versión final)
- Notebooks/migraciones: `backend/alembic.ini`, `backend/migrations/`

**Evidencias sugeridas para adjuntar**
1. Captura de la **paginación** en el listado de expedientes ("Página X de Y — N expedientes").
2. Captura del **expediente con juez asignado** (nombre y cuenta del juez).
3. Captura del **acta validada** (badge "Validada por…") y del intento de edición bloqueado.
4. **PDF de acta validada** mostrando la cabecera "ACTA VALIDADA" y "Validada por:".
5. Captura del formulario de expediente con **materia y procedimiento**.
6. Diagrama de base de datos **actualizado** (export final).

---

## Evidencias transversales (recomendadas para el informe global)

| Evidencia | Qué demuestra | Dónde se obtiene |
|---|---|---|
| Enlace al repositorio GitHub | Existencia y trazabilidad del código | https://github.com/alexfer060900/TesisCloud |
| Historial de commits | Progreso real por etapas | `git log` (commits `e051206`, `6020e5d`) |
| Swagger UI (`/docs`) | API funcional y documentada | http://localhost:8000/docs |
| Diagrama de base de datos | Diseño de datos de la tesis | `modelo_base_datos.dbml` → dbdiagram.io |
| Actas en PDF (con y sin validar) | Resultado final del pipeline | Botón "Exportar PDF" en la app |
| Capturas del flujo E2E | Funcionamiento real | Expediente → audiencia → audio → transcripción → acta |
| Logs con tiempos del pipeline | Métricas de rendimiento (para la tesis) | Logs de transcripción/diarización |
| `README.md` y `.env.example` | Reproducibilidad y despliegue | Raíz del repositorio |

## Observaciones y siguientes pasos (para conversar con el director)

1. **Backend y frontend implementados y probados en vivo**; el avance supera la etapa de diagramas.
2. Existen **cambios recientes aún no confirmados en Git** (campos `materia`/`procedimiento`, juez obligatorio). Se recomienda **hacer commit** para que queden como evidencia formal.
3. **Pendientes técnicos pre-despliegue en la nube** (ya identificados): empaquetar los parches de pyannote/speechbrain, migrar almacenamiento de audio a la nube (S3/blob) o volumen persistente, mover el procesamiento pesado a una **cola de tareas con workers**, migraciones formales con **Alembic**, gestión de secretos, pruebas automatizadas, y cumplimiento de **LOPDP** (cifrado y retención de datos).
4. Métricas de rendimiento medidas (CPU): transcripción `small` ≈ 3–4 min por cada 3 min de audio; diarización ≈ 7 min; pipeline total ≈ 10–11 min. Útil para la sección de resultados/rendimiento de la tesis.

### Avances recientes (bloque local - sesión actual)

- **Step A**: Diagnóstico del entorno - Verificado: Docker no corriendo, config.py lee .env de la raíz, archivos detectados INFORME_SEMANAS_1-7.docx y archivo candado Word.
- **Step B**: Reproducibilidad - Bloqueado por falta de red/internet para instalar pyannote/speechbrain. Se recomienda crear directorio `vendor/` con versiones cuando haya conectividad.
- **Step C**: Alembic + higiene de secrets - Creado `backend/.env.example`, actualizado `config.py` para leer de `backend/.env` y raíz `.env`, con `.env` en `.gitignore`.
- **Step D**: Artefactos de producción - Creado `Dockerfile.prod`, `docker-compose.prod.yml`, `.env.prod.example`, `Caddyfile`, y `DEPLOYMENT_GUIDE.md`.
- **Step E**: CI/CD GitHub Actions - Creado `.github/workflows/ci.yml` con build, lint, migrations y tests.
- **Step F**: Tests básicos - Creado `tests/test_basic.py` con health check y root endpoint tests.
- **Step G**: Doc seguridad/privacidad - Creado `SECURITY_PRIVACY.md` con detalles LOPDP, cifrado, retención, controles RBAC.

Se recomienda hacer commit de los cambios pending (materia/procedimiento columns, judge_id) para evidenciar el estado actual antes del despliegue en la nube.
