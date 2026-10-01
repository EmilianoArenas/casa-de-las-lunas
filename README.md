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

## Publicar cambios

Desde Cloud Shell (https://shell.cloud.google.com), con el repositorio clonado en `~/asilo`:

```bash
cd ~/asilo && git pull

# si cambió el backend
gcloud run deploy asilo-backend --source . --region us-central1 --allow-unauthenticated \
  --memory 512Mi --min-instances 0 --set-env-vars GOOGLE_CLOUD_PROJECT=bd-casa-de-las-lunas

# si cambió el frontend
cd frontend && npm ci && npm run build && cd .. && firebase deploy --only hosting
```

## Notas

- En producción el frontend llama al backend en `/api` (ver `frontend/.env.production` y `firebase.json`).
- El servidor usa la hora de México (`TZ` en el `Dockerfile`).
- **Nunca** subir el contenido de `backend/credentials/`.
