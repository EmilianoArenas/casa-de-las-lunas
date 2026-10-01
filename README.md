# La Casa de las Lunas: sistema del geriátrico

Portada por voz para residentes (dicen su nombre y escuchan su información) y panel para enfermeros y dueño.

- **Frontend:** React + Vite + Tailwind (`frontend/`)
- **Backend:** FastAPI (`backend/`)
- **Datos e inicio de sesión:** Firebase (Firestore + Auth), proyecto `bd-casa-de-las-lunas`
- **Voz:** Google Cloud Text-to-Speech
- **En producción:** https://amraam.xyz (Firebase Hosting + Cloud Run)

## Correr en local

Se necesitan las credenciales en `backend/credentials/` (no están en el repositorio, pídelas al equipo):
- `firebase-service-account.json`
- `google-tts-api-key.txt`

**Backend** (desde la raíz del proyecto):
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cd backend
uvicorn app.main:app --reload
```

**Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

Abrir http://localhost:5173 en Chrome o Edge (el micrófono no funciona en otros navegadores).

## Cómo trabajamos

1. Nadie trabaja directo en `main`: cada tarea va en su propia rama (`git checkout -b nombre-de-la-tarea`).
2. Al terminar se abre un **Pull Request** y otro integrante lo revisa.
3. Al hacer **merge a `main`** se publica solo en https://amraam.xyz (ver abajo).

## Publicar cambios

**Automático:** cada merge a `main` ejecuta [`.github/workflows/publicar.yml`](.github/workflows/publicar.yml), que publica solo lo que cambió:
- `backend/`, `requirements.txt` o `Dockerfile` → Cloud Run
- `frontend/` o `firebase.json` → Firebase Hosting (después del backend)

El avance se ve en la pestaña **Actions** de GitHub. Para publicar todo a mano: **Actions → Publicar en amraam.xyz → Run workflow**.

**Manual (respaldo)**, desde Cloud Shell con el repositorio en `~/asilo`:

```bash
cd ~/asilo && git pull

# backend
gcloud run deploy asilo-backend --source . --region us-central1 \
  --memory 512Mi --min-instances 0 --set-env-vars GOOGLE_CLOUD_PROJECT=bd-casa-de-las-lunas

# frontend
cd frontend && npm ci && npm run build && cd .. && firebase deploy --only hosting
```

## Notas

- En producción el frontend llama al backend en `/api` (ver `frontend/.env.production` y `firebase.json`).
- El servidor usa la hora de México (`TZ` en el `Dockerfile`).
- **Nunca** subir el contenido de `backend/credentials/`.
