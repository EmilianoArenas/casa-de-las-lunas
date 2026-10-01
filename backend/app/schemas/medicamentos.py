from pydantic import BaseModel


class MedicamentoResponse(BaseModel):
    id: str
    nombre: str
    dosis: str
    via: str
    frecuencia: str
    fecha_inicio: str
    fecha_termino: str | None
    indicaciones: str
    estado: str