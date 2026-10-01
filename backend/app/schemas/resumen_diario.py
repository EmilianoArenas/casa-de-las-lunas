from pydantic import BaseModel

class ResumenDiarioResponse(BaseModel):
    fecha:str
    salud:list 
    comidas:list
    egresos:list
    medicamentos:list