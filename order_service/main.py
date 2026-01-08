import uvicorn
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi import FastAPI, Depends, HTTPException, status
from utils.rabbitmq_client import RabbitMQClient
from contextlib import asynccontextmanager
from db import create_db_table, get_async_session, Order, async_session, OrderStatus
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Select
from schema.order_schema import Orderschema, User_token
import uuid
import jwt
from utils.user_cache import user_cache
from utils.verify_user import user_verify


secret = "273a1c26a07d3abb6cd65d1891ae8677430417e7e17481220fab979bea799eaa"
rabbitmq_client = RabbitMQClient()

bearer = HTTPBearer(auto_error=False)


async def get_current_user(token: HTTPAuthorizationCredentials = Depends(bearer)):
    if not token:
        raise HTTPException(
            detail="Access token is missing or invalid",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        payload = jwt.decode(token.credentials, secret, algorithms=["HS256"])
        user_id = payload.get("id")
        if user_id is None:
            raise HTTPException(
                detail="Invalid token",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        check_user = await user_cache.user_exist(user_id=user_id)
        if check_user is None:
            verify_user_res = await user_verify.verify_user(user_id=user_id)
            if verify_user_res:
                await user_cache.set_user_cache(
                    user_id=user_id, exist=verify_user_res["exist"]
                )
            else:
                raise HTTPException(
                    detail="Invalid token",
                    status_code=status.HTTP_401_UNAUTHORIZED,
                )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            detail="Token has expired",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            detail="Invalid token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


async def order_queue(body):
    async with async_session() as session:
        order_id = body["order_id"]
        order_status = body["status"]
        order_detail = body["detail"]
        result = await session.execute(
            Select(Order).where(Order.id == uuid.UUID(order_id))
        )
        order = result.scalar_one_or_none()
        if order_status == OrderStatus.SUCCESS.value:
            await rabbitmq_client.publish_event(
                exchange_name="microservices",
                routing_key="quantaty.reduse",
                message={
                    "order_data": {
                        "id": str(order.id),
                        "product_id": str(order.product_id),
                        "quantity": order.quantity,
                    },
                    "order_id": order_id,
                },
            )
        if order:
            order.status = OrderStatus(order_status)
            order.detail = order_detail
            await session.commit()
            await session.refresh(order)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await rabbitmq_client.connect()
    await rabbitmq_client.subscribe_event(
        exchange_name="microservices",
        routing_key="order.status",
        queue_name="order-status.update",
        callback=order_queue,
    )
    await create_db_table()
    yield
    await rabbitmq_client.close()


app = FastAPI(lifespan=lifespan)


@app.post("/order/create", tags=["Order"])
async def create_order(
    order: Orderschema,
    user: User_token = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    basic_amount = order.amount * order.quantity
    shipping_fee = 99 if order.quantity > 10 else 0
    order_to_create = Order(
        user_id=uuid.UUID(user["id"]),
        product_id=uuid.UUID(order.product_id),
        quantity=order.quantity,
        product_amount=float(basic_amount),
        shipping_fee=float(shipping_fee),
    )
    session.add(order_to_create)
    await session.commit()
    await session.refresh(order_to_create)
    await rabbitmq_client.publish_event(
        exchange_name="microservices",
        routing_key="order.created",
        message={
            "id": str(order_to_create.id),
            "user_id": str(order_to_create.user_id),
            "product_id": str(order_to_create.product_id),
            "product_amount": order_to_create.product_amount,
            "shipping_fee": order_to_create.shipping_fee,
            "quantity": order_to_create.quantity,
            "created_at": str(order_to_create.created_at),
            "updated_at": str(order_to_create.updated_at),
        },
    )
    return {
        "id": str(order_to_create.id),
        "user_id": str(order_to_create.user_id),
        "product_id": str(order_to_create.product_id),
        "quantity": order_to_create.quantity,
        "product_amount": order_to_create.product_amount,
        "shipping_fee": order_to_create.shipping_fee,
        "created_at": str(order_to_create.created_at),
        "updated_at": str(order_to_create.updated_at),
    }


@app.get("/orders", tags=["Order"])
async def get_all_my_orders(
    order_type: str = "",
    session: AsyncSession = Depends(get_async_session),
    user: User_token = Depends(get_current_user),
):
    if order_type == "":
        result = await session.execute(
            Select(Order).where(Order.user_id == uuid.UUID(user["id"]))
        )
    else:
        try:
            status_enum = OrderStatus(order_type)
            result = await session.execute(
                Select(Order).where(
                    (Order.user_id == uuid.UUID(user["id"]))
                    & (Order.status == status_enum)
                )
            )
        except ValueError:
            # Invalid status type, return empty result
            result = await session.execute(
                Select(Order).where(
                    Order.id == uuid.UUID("00000000-0000-0000-0000-000000000000")
                )  # Non-existent ID
            )
    orders = result.scalars().all()
    return [
        {
            "id": str(order.id),
            "created_at": str(order.created_at),
            "updated_at": str(order.updated_at),
            "product_id": str(order.product_id),
            "user_id": str(order.user_id),
            "quantity": order.quantity,
            "status": order.status,
            "detail": order.detail,
        }
        for order in orders
    ]


@app.get("/orders/{order_id}", tags=["Order"])
async def get_order(
    order_id: uuid.UUID,
    user: User_token = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(
        Select(Order).where(
            Order.id == order_id, Order.user_id == uuid.UUID(user["id"])
        )
    )
    order = result.scalar_one_or_none()
    if order:
        return {
            "id": str(order.id),
            "created_at": str(order.created_at),
            "updated_at": str(order.updated_at),
            "product_id": str(order.product_id),
            "user_id": str(order.user_id),
            "quantity": order.quantity,
            "status": order.status,
            "detail": order.detail,
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8003, reload=True)
