from sqlalchemy import Column, String, DateTime, Float, Integer
from uuid import uuid4
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from utils.config import settings

class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    id = Column(UUID(as_uuid=True), default=uuid4, primary_key=True)
    price = Column(Float(), nullable=False)
    name = Column(String(50), nullable=False)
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
