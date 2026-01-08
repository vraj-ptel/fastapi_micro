from pydantic import BaseModel

class Orderschema(BaseModel):
    product_id: str
    quantity: int
    amount:int
    
    
class User_token(BaseModel):
    id:str
    name:str
    email:str
    created_at:str
    updated_at:str