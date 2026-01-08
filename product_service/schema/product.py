from pydantic import BaseModel
import enum

class Product_schema(BaseModel):
    name: str
    price: float
    quantity: int
    
class Product_response(BaseModel):
    id: str
    name: str
    price: float
    quantity: int
    created_at: str
    updated_at: str
    
    
class User_token(BaseModel):
    id:str
    name:str
    email:str
    created_at:str
    updated_at:str
    
class OrderStatus(enum.Enum):
    PENDING = "pending"
    CANCELED = "canceled"
    SUCCESS = "success"
    SHIPPING = "shipping"
