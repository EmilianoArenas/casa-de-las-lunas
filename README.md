# La Casa de las Lunas: Proyecto IHM

- **En producción:** https://amraam.xyz (Firebase Hosting + Cloud Run)

## Correr en local

Se necesitan las credenciales en `backend/credentials/` (no están en el repositorio):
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

## Para publicar cambios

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
