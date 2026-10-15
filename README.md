# La Casa de las Lunas: Proyecto IHM

- **En producción:** https://amraam.xyz (Firebase Hosting + Cloud Run)

## Correr en local

Se necesitan las credenciales en `backend/credentials/` (no están en el repositorio):
- `firebase-service-account.json` (también se usa para la voz de Google TTS)
- `gemini-api-key.txt` (clave del proyecto `bd-casa-de-las-lunas`; no usar claves de otros proyectos)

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
  --memory 512Mi --min-instances 1 --update-env-vars GOOGLE_CLOUD_PROJECT=bd-casa-de-las-lunas \
  --update-secrets GEMINI_API_KEY=gemini-api-key:latest

# frontend
cd frontend && npm ci && npm run build && cd .. && firebase deploy --only hosting
```

## Asistente de voz

La pantalla del residente funciona **solo por voz**, con la asistente **Luna**:

1. El navegador escucha continuamente hasta oír **"Oye, Luna"**.
2. En la portada Luna pregunta el nombre (o se dice de una vez: "Oye, Luna, soy María"),
   lee la información del residente y pregunta "¿En qué puedo ayudarte?".
3. Con un residente identificado: "Oye, Luna, ¿qué medicamento me toca?". Después de cada
   respuesta Luna escucha una frase más sin palabra clave ("¿Y para qué sirve?").
4. "Oye, Luna, léeme mi información" repite el resumen; "Oye, Luna, adiós" cierra la sesión.
   "Oye, Luna, ¿qué puedes hacer?" explica lo que Luna sabe contestar. Un toque en la pantalla
   mientras Luna habla la interrumpe y pasa a escuchar (los avisos de emergencia no se interrumpen).
   Sin actividad por 2 minutos se regresa sola a la portada.
5. Si con la sesión abierta otra persona dice "soy Carlos", Luna cierra la sesión anterior
   y busca a Carlos.

Un toque en el logo abre el acceso del personal.

En las pantallas del personal, cada registro (salud, egresos, comidas y tomas de medicamento)
se puede **deshacer** durante 10 minutos, solo por quien lo guardó; los datos regresan al formulario
para corregirlos.

**Kiosco:** Chrome no reproduce audio hasta que alguien toca la página; si pasa, la portada
muestra "Toca la pantalla para despertar a Luna" (un solo toque). Para evitarlo, abrir Chrome con:

```
chrome.exe --kiosk --autoplay-policy=no-user-gesture-required https://amraam.xyz
```

El micrófono debe tener permiso permanente para el sitio. El reconocimiento de voz de Chrome
usa los servidores de Google, así que necesita internet.

Flujo: micrófono del navegador → `POST /asistente/preguntar` → clasificador de intenciones →
datos locales (Firestore) **o** Gemini → Google TTS → audio.

- La mayoría de las preguntas (nombre, edad, medicamentos, horarios, salud, agenda, citas, fecha)
  se resuelven **sin Gemini**. Emergencias, síntomas, consejos médicos, tomas olvidadas,
  peticiones al personal ("llama a la enfermera", "quiero ir al baño") y preguntas sobre otra
  persona tienen respuestas fijas y nunca pasan por Gemini.
- Respuestas cortas: "no, nada" hace que Luna deje de escuchar (sin cerrar la sesión);
  "¿mande?" o "repíteme" repite la última respuesta.
- El micrófono no corta la frase en la primera pausa: espera ~1–2 s de silencio, y después de
  "Oye, Luna" sigue escuchando aunque la pregunta llegue tras una pausa.
- Gemini solo se usa para explicar un medicamento (recibe únicamente nombre y dosis),
  explicar el estado de salud del día (solo la categoría) y conversación general.
- La sesión (`sesiones_asistente` en Firestore) queda atada a un `resident_id` al identificar
  al residente y expira por inactividad.
- Si hay nombres repetidos se pide la fecha de nacimiento.

| Archivo (`backend/app/`) | Responsabilidad |
|---|---|
| `routers/asistente.py` | Endpoints del asistente y métricas |
| `services/asistente.py` | Orquestador: sesión → intención → respuesta |
| `services/intenciones.py` | Clasificador local (reglas) |
| `services/identidad.py` | Nombre → `resident_id`, desambiguación |
| `services/sesiones.py` | Sesiones y memoria corta |
| `services/medicacion.py` | Consultas de medicamentos |
| `services/respuestas.py` | Textos locales y mensajes de seguridad |
| `services/gemini.py` | **Única** capa que llama a Gemini (conexión reutilizada, segundo intento, caché `cache_gemini` en Firestore) |
| `services/cuota_gemini.py` | Límite diario (`uso_gemini` en Firestore) |
| `services/metricas.py` | Contadores (`metricas_asistente` en Firestore) |
| `services/voz.py` | Google TTS (sin cambios) |

### Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `GEMINI_API_KEY` | — | Clave de Gemini (en local también `credentials/gemini-api-key.txt`) |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Modelo principal (~0.9 s por respuesta; `gemini-3.5-flash-lite` tardaba ~4.7 s y fallaba por saturación) |
| `GEMINI_MODEL_RESPALDO` | `gemini-3.5-flash-lite` | Modelo del segundo intento cuando el principal responde 500/503 o no responde |
| `GEMINI_TIMEOUT_SECONDS` | `8` | Tiempo máximo por llamada |
| `GEMINI_SEGUNDO_INTENTO_SECONDS` | `2.5` | Si el principal no ha respondido en este tiempo, se lanza un segundo intento en paralelo y se usa la primera respuesta |
| `GEMINI_MAX_OUTPUT_TOKENS` | `1024` | Límite de la respuesta |
| `MAX_GEMINI_REQUESTS_PER_DAY` | `300` | Cuota diaria total |
| `MAX_GEMINI_REQUESTS_PER_RESIDENT_PER_DAY` | `30` | Cuota diaria por residente |
| `SESSION_TIMEOUT_MINUTES` | `5` | Expiración de la sesión por inactividad |
| `ASISTENTE_LOG_SENSIBLE` | `false` | `true` imprime preguntas y respuestas (solo desarrollo) |
| `ASISTENTE_LOG_LEVEL` | `INFO` | Nivel de los logs `[VOICE] [INTENT] [GEMINI]...` |

En Cloud Run, la clave se guarda una sola vez (de preferencia con Secret Manager):

```bash
gcloud run services update asilo-backend --region us-central1   --update-secrets GEMINI_API_KEY=gemini-api-key:latest
```

El despliegue usa `--update-env-vars`, así que no borra estas variables.

### Métricas

`GET /asistente/metricas?dias=7` (con el token de un dueño o enfermero) devuelve el total de
consultas, las resueltas localmente, las enviadas a Gemini, el porcentaje de uso, los errores,
y el detalle por intención y por residente, además de la cuota de hoy.

### Pruebas

```powershell
cd backend
python -m unittest discover -s tests -v
```
