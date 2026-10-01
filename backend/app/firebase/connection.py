from pathlib import Path

import firebase_admin
from firebase_admin import credentials, firestore

ARCHIVO_CREDENCIALES = Path("credentials/firebase-service-account.json")

if ARCHIVO_CREDENCIALES.exists():
    #en local: archivo de la cuenta de servicio
    cred = credentials.Certificate(str(ARCHIVO_CREDENCIALES))
else:
    #en Cloud Run: la cuenta de servicio del propio servidor, sin archivos con claves
    cred = credentials.ApplicationDefault()

app=firebase_admin.initialize_app(cred)
print("Proyecto:", app.project_id)
print("Cuenta:", getattr(cred, "service_account_email", "cuenta del servidor (Cloud Run)"))
db = firestore.client()
