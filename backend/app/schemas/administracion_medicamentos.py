from pydantic import BaseModel


class AdministracionMedicamentoCreate(BaseModel):
    medicamento_id: str
    estado: str
    observaciones: str