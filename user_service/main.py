import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status
from utils.rabbitmq_client import RabbitMQClient
from contextlib import asynccontextmanager
from db import create_db_table, get_async_session, User
from schema.user_schema import User_response, User_schema, User_login
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Select
from utils.auth_token import create_access_token
import uuid

rabbitmq_client = RabbitMQClient()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await rabbitmq_client.connect()
    await create_db_table()
    yield
    await rabbitmq_client.close()


app = FastAPI(lifespan=lifespan)


@app.post("/user/create", tags=["user"])
async def create_user(
    user: User_schema, session: AsyncSession = Depends(get_async_session)
) :
    result = await session.execute(Select(User).where(User.email == str(user.email)))
    existing_user = result.scalars().first()
    if existing_user is None:
        user_to_create = User(name=user.name, email=user.email)
        session.add(user_to_create)
        await session.commit()
        await session.refresh(user_to_create)
        user_data_to_send = {
            "id": str(user_to_create.id),
            "name": user_to_create.name,
            "email": user_to_create.email,
            "created_at": str(user_to_create.created_at),
            "updated_at": str(user_to_create.updated_at),
        }
        await rabbitmq_client.publish_event(
            exchange_name="microservices",
            routing_key="user.created",
            message={
                "event_type": "user_created",
                "user_id": str(user_to_create.id),
                "user_data": user_data_to_send,
            },
        )
        user_payload = {
            "id": str(user_to_create.id),
            "name": user_to_create.name,
            "email": user_to_create.email,
            "created_at": str(user_to_create.created_at),
            "updated_at": str(user_to_create.updated_at),
        }
        token = create_access_token(user_payload)
        return token
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists"
        )


@app.post("/user/login", tags=["user"])
async def login_user(
    user: User_login, session: AsyncSession = Depends(get_async_session)
):
    result = await session.execute(Select(User).where(User.email == str(user.email)))
    db_user = result.scalar_one_or_none()
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid credentials"
        )
    else:
        token = create_access_token(
           data= {
                "id": str(db_user.id),
                "name": str(db_user.name),
                "email": str(db_user.email),
                "created_at": str(db_user.created_at),
                "updated_at": str(db_user.updated_at),
            }
        )
        return {
            'user_id':str(db_user.id),
            "token":token
        }


@app.get("/user/{user_id}", tags=["user"])
async def get_user(user_id: str, session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(Select(User).where(User.id == str(user_id)))
    user = result.scalars().first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "created_at": str(user.created_at),
        "updated_at": str(user.updated_at),
        "exist":True
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
