from pydantic import BaseModel
from datetime import date

class Enfermero(BaseModel):
    nombre:str
    apellidos:str
    fecha_nacimiento:str
    telefono:str
    