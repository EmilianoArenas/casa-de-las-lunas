from pydantic import BaseModel
from datetime import date
from typing import List
from typing import Optional

class FamiliarCreate(BaseModel):
    nombre: str
    apellidos: str
    telefono: str
    ocupacion: str
    parentesco: str


class MedicoCreate(BaseModel):
    nombre: str
    apellidos: str
    telefono: str
    especialidad: str


class MedicamentosCreate(BaseModel):
    nombre: str
    dosis: str
    via: str
    frecuencia: str
    fecha_inicio: date
    fecha_termino: Optional[date]=None
    indicaciones: str
    estado: str


class ResidenteCreate(BaseModel):
    nombre: str
    apellidos: str
    fecha_nacimiento: date
    gustos: str
    tipo_sangre: str
    enfermedad: str
    padecimientos: str
    fecha_ingreso: date

    familiar: FamiliarCreate
    medico: MedicoCreate
    medicamentos: List[MedicamentosCreate]