from pydantic import BaseModel

class Egresos(BaseModel):
    orina:str
    heces:str
    vomito:str
    turno:str