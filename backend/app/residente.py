from pydantic import BaseModel
from datetime import date


class Residente(BaseModel):
    nombre:str
    apellidos:str
    fecha_nacimiento:date
    gustos:str
    tipo_sangre:str
    enfermedad:str
