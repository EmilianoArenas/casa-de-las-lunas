from pydantic import BaseModel

class egresoscreate(BaseModel):
    orina:str
    heces:str
    vomito:str
    turno:str