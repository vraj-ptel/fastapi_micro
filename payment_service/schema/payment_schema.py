from pydantic import BaseModel
import enum
class Payment_schema(BaseModel):
    user_id:str
    order_id:str
class OrderStatus(enum.Enum):
    PENDING = "pending"
    CANCELED = "canceled"
    SUCCESS = "success"
    SHIPPING = "shipping"