from pydantic import BaseModel,EmailStr
class User_schema(BaseModel):
    name: str
    email: EmailStr
    
class User_login(BaseModel):
    email:EmailStr
class User_response(BaseModel):
    id: str
    name: str
    email: str
    created_at: str
    updated_at: str