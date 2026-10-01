from pydantic import BaseModel
from datetime import datetime

class DatosSaludCreate(BaseModel):
    frecuencia_cardiaca: str
    frecuencia_respiratoria: str
    tension_arterial: str
    saturacion_oxigeno: str
    glucosa: str
    temperatura: str
    comentarios: str
    turno: str