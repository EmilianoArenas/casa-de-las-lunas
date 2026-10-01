from pydantic import BaseModel

class comidacreate(BaseModel):
    desayuno:str
    colacion1:str
    comida:str
    colacion2:str
    cena:str
    ingreso_liquido_turno:str
    ingreso_ensure_turno:str