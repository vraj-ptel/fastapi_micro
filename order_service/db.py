from sqlalchemy import Column, String, DateTime, Float, Integer, ForeignKey, Enum
import uuid
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from utils.config import settings
import enum

class OrderStatus(enum.Enum):
    PENDING = "pending"
    CANCELED = "canceled"
    SUCCESS = "success"
    SHIPPING = "shipping"

class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"
    id = Column(UUID(as_uuid=True), default=uuid.uuid4, primary_key=True)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    product_id = Column(UUID(as_uuid=True), nullable=False)
    status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.PENDING)
    product_amount = Column(Float(), nullable=False,default=0.0)
    shipping_fee = Column(Float(), nullable=False,default=0.0)
    detail = Column(String(50),nullable=True)
    quantity = Column(Integer(), nullable=False)
    created_at = Column(DateTime(), default=datetime.utcnow)
    updated_at = Column(
        DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow
    )
    


async_engine = create_async_engine(
    settings.db_url,
    echo=settings.debug
)
async_session = async_sessionmaker(async_engine)


async def create_db_table(): 
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print('✓ Connected to Database')


async def get_async_session():
    async with async_session() as session:
        yield session
