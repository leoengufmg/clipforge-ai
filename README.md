# ClipForge AI

ClipForge AI is a production-oriented, agent-based system that turns long live videos into viral short-form content. It downloads or ingests a long video, transcribes it, finds high‑engagement moments, generates hooks/captions/hashtags, edits the clips into 9:16 vertical format with subtitles, and validates UX quality before returning ready-to-post outputs.

## Architecture

### Agents
- **Orchestrator**: Coordinates the full workflow and handles regeneration when UX validation fails.
- **Live Analyzer**: Downloads video, transcribes with Whisper, detects high‑engagement moments.
- **Storytelling**: Generates hooks, captions, hashtags, and titles (LLM-backed when configured).
- **Video Editor**: Cuts clips, converts to 9:16 vertical, burns subtitles, applies a simple viral template.
- **UX Guardian**: Validates clarity/readability and rejects low‑quality outputs.

### Flow
1. `LiveAnalyzerAgent` downloads and transcribes the video.
2. Candidate moments are scored for engagement.
3. `StorytellingAgent` generates hook/caption/hashtags per candidate.
4. `VideoEditorAgent` produces vertical clips with subtitles + title overlay.
5. `UXGuardianAgent` approves or rejects outputs. If rejected, the orchestrator regenerates a limited number of times.

## Monorepo Structure
```
apps/
  api/                FastAPI service
packages/
  agents/             Agent implementations
  core/               Shared models, config, storage, utilities
  pipelines/          YAML pipeline spec
scripts/              Repo/bootstrap scripts
.github/workflows/    CI pipeline
```

## Requirements
- Python 3.11
- FFmpeg installed and in `PATH` (or set `FFMPEG_BIN`/`FFPROBE_BIN`)
- (Optional) `OPENAI_API_KEY` to enable LLM storytelling via LangChain

## Ejecución Local (Paso a Paso)
### 1) Requisitos previos
- Python 3.11
- FFmpeg instalado y disponible en `PATH` (o definir `FFMPEG_BIN` y `FFPROBE_BIN`)
- (Opcional) `OPENAI_API_KEY` para generación de storytelling con LLM

### 2) Crear entorno virtual e instalar dependencias
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3) Ejecutar la API
```bash
uvicorn apps.api.clipforge_api.main:app --reload
```

### 4) Enviar un trabajo
```bash
curl -X POST http://localhost:8000/v1/jobs \
  -H "Content-Type: application/json" \
  -d '{"video_url": "path-or-url.mp4", "max_clips": 3}'
```

### 5) Consultar estado
```bash
curl http://localhost:8000/v1/jobs/<job_id>
```

## Ejemplos con URLs públicas (reales)
Puedes usar cualquiera de estos MP4 públicos para pruebas rápidas:
- `https://download.samplelib.com/mp4/sample-5s.mp4`
- `https://download.samplelib.com/mp4/sample-10s.mp4`

Ejemplo:
```bash
curl -X POST http://localhost:8000/v1/jobs \
  -H "Content-Type: application/json" \
  -d '{"video_url": "https://download.samplelib.com/mp4/sample-10s.mp4", "max_clips": 2}'
```

## Docker
```bash
docker-compose up --build
```

## CI
GitHub Actions runs linting and tests for `main`, `develop`, and `staging` branches.

## Pipelines
A YAML pipeline spec is included at `packages/pipelines/clip_pipeline.yaml` to document the stage-based workflow.

## Repository Initialization
Use the scripts in `scripts/` to initialize and set up branches:
- `scripts/init_repo.ps1`
- `scripts/init_repo.sh`

Example:
```bash
# PowerShell
./scripts/init_repo.ps1 -CreateRemote

# Bash
./scripts/init_repo.sh clipforge-ai true
```

## Outputs
For each clip, the system returns:
- Ready‑to‑post vertical MP4
- Captions and hashtags
- Structured metadata per clip

## Extending
- Swap or add LLM providers in `packages/agents/storytelling.py`.
- Replace the engagement scoring logic in `packages/agents/live_analyzer.py`.
- Add new templates in `packages/agents/video_editor.py`.

## Validación de Funcionalidad (QA Técnico)
### 1) Verificar pruebas unitarias
```bash
pytest -q
```

### 2) Validar que el pipeline genera outputs
1. Enviar un job con un video local corto (30s a 2min).
2. Confirmar que el job pasa a `completed`.
3. Verificar que el campo `outputs` contiene:
   - `video_path` existente en disco
   - `story` con `hook`, `caption`, `hashtags` y `title`
   - `metadata` con `start`, `end`, `score`

### 3) Verificar assets generados en disco
- Clips generados: `data/outputs/*.mp4`
- Subtítulos temporales: `data/work/*.srt`
- Estado de jobs: `data/jobs/*.json`

## Flujo E2E automatizado (punta a punta)
### 1) Levantar la API
```bash
uvicorn apps.api.clipforge_api.main:app --reload
```

### 2) Ejecutar prueba E2E con URL pública
```bash
python scripts/e2e_public_url.py \
  --video-url https://download.samplelib.com/mp4/sample-10s.mp4
```

Si corres la API en Docker y el path del output está dentro del contenedor, agrega:
```bash
python scripts/e2e_public_url.py \
  --video-url https://download.samplelib.com/mp4/sample-10s.mp4 \
  --allow-missing-files
```

## Validación como End‑User (UX)
### Caso 1: Creador no técnico
1. Ejecutar la API localmente con `uvicorn`.
2. Enviar un job con un video real.
3. Recibir clips listos para publicar sin editar manualmente.
4. Validar:
   - El clip inicia en un punto atractivo.
   - El contenido es legible en formato vertical.
   - Los subtítulos son fáciles de leer.
   - El título y hook generan interés.

### Caso 2: Rechazo por calidad
1. Enviar un video con bajo contenido de habla o muy poco contexto.
2. Confirmar que `UXGuardianAgent` devuelve `rejections`.
3. Verificar que el orquestador reintenta hasta `MAX_REGEN_ATTEMPTS`.

### Checklist UX rápida
- El primer segundo engancha.
- Texto visible y legible en móvil.
- Narrativa clara en menos de 60 segundos.
- Hashtags relevantes y no excesivos.
