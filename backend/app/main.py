import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.routers.RegistroEnfermero import router as enfermeros_router
from app.routers.usuarios import router as usuarios_router
from app.routers.residentes import router as residentes_router
from app.routers.datos_salud import router as datos_salud_router
from app.routers.egresos import router as egresos_router
from app.routers.comidas import router as comidas_router
from app.routers.medicamentos import router as medicamentos_router
from app.routers.administracion_medicamentos import router as administracion_medicamentos_router
from app.routers.resumen_diaro import router as resumen_diario_router
from app.routers.voz import router as voz_router
from app.routers.reportes import router as reportes_router
from app.routers.portada import router as portada_router
from app.routers.asistente import router as asistente_router
from app.routers.registros import router as registros_router
from app.firebase.connection import db
from app.services.dictado import FRASES_FIJAS
from app.services.respuestas import FRASES_FIJAS_ASISTENTE
from app.services.voz import iniciar_voz
from app.services import gemini
from app.services.portada import precargar_residentes


@asynccontextmanager
async def lifespan(app):
    iniciar_voz(FRASES_FIJAS + FRASES_FIJAS_ASISTENTE)
    # la primera pregunta no espera a abrir la conexion con Gemini ni a leer los residentes
    gemini.iniciar()
    precargar_residentes()
    yield

class QuitarPrefijoApi:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith("/api/"):
            scope = dict(scope, path=scope["path"][len("/api"):])
        await self.app(scope, receive, send)


app = FastAPI(lifespan=lifespan)

ORIGENES = os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,#permiso
    allow_origins=[origen.strip() for origen in ORIGENES],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.add_middleware(QuitarPrefijoApi)

#registro enfemeros
app.include_router(enfermeros_router)
#ver login de enfermos y usuarios
app.include_router(usuarios_router)
#registrar residentes
app.include_router(residentes_router)
#datos de la salud
app.include_router(datos_salud_router)
#egresos
app.include_router(egresos_router)
#comidas
app.include_router(comidas_router)
#ver medicamentos
app.include_router(medicamentos_router)
#administracion medicamentos
app.include_router(administracion_medicamentos_router)
#resumen diario
app.include_router(resumen_diario_router)
#voz (dictado para el residente)
app.include_router(voz_router)
#reporte
app.include_router(reportes_router)
#portada (el residente dice su nombre)
app.include_router(portada_router)
#asistente de voz (preguntas del residente)
app.include_router(asistente_router)
#deshacer un registro guardado por error
app.include_router(registros_router)

@app.get("/")
def root():
    return {
        "mensaje": "Backend funcionando"
    }
