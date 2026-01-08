import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status
from utils.rabbitmq_client import RabbitMQClient
from contextlib import asynccontextmanager
from db import create_db_table, get_async_session, Product, async_session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Select
from schema.product import Product_schema, Product_response, User_token, OrderStatus
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import uuid
from typing import Annotated, Optional
import jwt
from utils.user_cache import user_cache
from utils.verify_user import user_verification
import logging

logger = logging.getLogger(__name__)

rabbitmq_client = RabbitMQClient()
secret = "273a1c26a07d3abb6cd65d1891ae8677430417e7e17481220fab979bea799eaa"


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
            user_response = await user_verification.verify_user_exist(user_id=user_id)

            if user_response is not False:
                await user_cache.set_user_exist(
                    user_id=user_id, exists=user_response["exist"]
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


async def order_created(body):
    async with async_session() as session:
        product_id = body["order_data"]["product_id"]
        print("order received and this is body", body)
        logger.info("order received and this is body", body)
        result = await session.execute(
            Select(Product).where(Product.id == uuid.UUID(product_id))
        )
        product = result.scalar_one_or_none()
        if product:
           
                product.quantity -= body["order_data"]["quantity"]
                await session.commit()
                await session.refresh(product)
                await rabbitmq_client.publish_event(
                    exchange_name="microservices",
                    routing_key="order.status",
                    message={
                        "event_type": "order_cancelled",
                        "order_id": body["order_id"],
                        "status": OrderStatus.SHIPPING.value,
                        "detail": "Product is shipped",
                    },
                )

        else:
            # here should be logic to cancel order
            await rabbitmq_client.publish_event(
                exchange_name="microservices",
                routing_key="order.status",
                message={
                    "event_type": "order_cancelled",
                    "order_id": body["order_id"],
                    "status": OrderStatus.CANCELED.value,
                    "detail": "Product not found",
                },
            )
            logger.error(f"Product not found: {product_id}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await rabbitmq_client.connect()
    await rabbitmq_client.subscribe_event(
        "microservices",
        routing_key="quantaty.reduse",
        queue_name="product-quantity.queue",
        callback=order_created,
    )
    await create_db_table()
    yield
    await rabbitmq_client.close()


app = FastAPI(lifespan=lifespan)


@app.post("/product/add", tags=["Product"])
async def add_product(
    product: Product_schema,
    user: User_token = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    product_to_add = Product(
        name=product.name, price=product.price, quantity=product.quantity
    )
    session.add(product_to_add)
    await session.commit()
    await session.refresh(product_to_add)
    return {
        "id": str(product_to_add.id),
        "name": product_to_add.name,
        "price": product_to_add.price,
        "quantity": product_to_add.quantity,
        "created_at": str(product_to_add.created_at),
        "updated_at": str(product_to_add.updated_at),
    }


@app.get("/product/{product_id}", tags=["Product"])
async def get_product(
    product_id: uuid.UUID,
    user: User_token = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(Select(Product).where(Product.id == product_id))
    product = result.scalars().first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    return {
        "id": str(product.id),
        "name": product.name,
        "price": product.price,
        "quantity": product.quantity,
        "created_at": str(product.created_at),
        "updated_at": str(product.updated_at),
    }


@app.get("/products", tags=["Product"])
async def get_products(
    user: User_token = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(Select(Product))
    products = result.scalars().all()
    return [
        {
            "id": str(product.id),
            "name": product.name,
            "price": product.price,
            "quantity": product.quantity,
            "created_at": str(product.created_at),
            "updated_at": str(product.updated_at),
        }
        for product in products
    ]


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)
