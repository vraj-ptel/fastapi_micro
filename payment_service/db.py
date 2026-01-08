from sqlalchemy import Column, String, DateTime,Float,Enum
import uuid
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from utils.config import settings
import enum


class Base(DeclarativeBase):
    pass
class PaymentStatus(enum.Enum):
    SUCCESS="success"
    FAIL="fail"
    PENDING="pending"





class Payment(Base):
    __tablename__ = "payments"
    id = Column(UUID(as_uuid=True), default=uuid.uuid4, primary_key=True)
    amount = Column(Float(), nullable=False)
    status = Column(Enum(PaymentStatus), nullable=False)
    shipping_fee = Column(Float(), nullable=False)
    user_id= Column(UUID(as_uuid=True), nullable=False)
    order_id = Column(UUID(as_uuid=True),nullable=False,unique=True)
    product_id = Column(UUID(as_uuid=True),nullable=False)
    created_at = Column(DateTime(), default=datetime.utcnow)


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
