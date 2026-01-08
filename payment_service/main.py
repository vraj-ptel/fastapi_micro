import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status
from utils.rabbitmq_client import RabbitMQClient
from contextlib import asynccontextmanager
from db import create_db_table, get_async_session, Payment, async_session, PaymentStatus
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Select
from schema.payment_schema import Payment_schema, OrderStatus
import uuid

rabbitmq_client = RabbitMQClient()


async def payment_queue(body):
    async with async_session() as session:
        print("get this payment schema body", body)
        user_id = body["user_id"]
        order_id = body["id"]
        payment_status = PaymentStatus.PENDING
        amount = body["product_amount"]
        shipping_fee = body["shipping_fee"]
        product_id = body["product_id"]
        payment = Payment(
            user_id=uuid.UUID(user_id),
            order_id=uuid.UUID(order_id),
            product_id=uuid.UUID(product_id),
            status=payment_status,
            amount=amount,
            shipping_fee=shipping_fee,
        )
        session.add(payment)
        await session.commit()
        await session.refresh(payment)
        print("payment created", payment)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await rabbitmq_client.connect()
    await rabbitmq_client.subscribe_event(
        exchange_name="microservices",
        routing_key="order.created",
        queue_name="payment_queue",
        callback=payment_queue,
    )
    await create_db_table()
    yield
    await rabbitmq_client.close()


app = FastAPI(lifespan=lifespan, title="payment service")


@app.post("/payment", tags=["payment"])
async def create_payment(
    payment_body: Payment_schema, session: AsyncSession = Depends(get_async_session)
):
    result = await session.execute(
        Select(Payment).where(
            Payment.order_id == uuid.UUID(payment_body.order_id),
            Payment.user_id == uuid.UUID(payment_body.user_id),
            Payment.status != PaymentStatus.PENDING,
        )
    )
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(
            detail="Payment not found", status_code=status.HTTP_404_NOT_FOUND
        )
    payment.status = PaymentStatus.SUCCESS
    await session.commit()
    await session.refresh(payment)
    await rabbitmq_client.publish_event(
        exchange_name="microservices",
        routing_key="order.status",
        message={
            "payment_id": str(payment.id),
            "user_id": str(payment.user_id),
            "order_id": str(payment.order_id),
            "status": OrderStatus.SUCCESS.value,
            "detail": "Payment successful",
        },
    )
    return {
        "message": "Payment successful",
        "payment": {
            "payment_id": str(payment.id),
            "user_id": str(payment.user_id),
            "order_id": str(payment.order_id),
            "status": OrderStatus.SUCCESS.value,
            "detail": "Payment successful",
        },
        "status": payment.status,
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8004, reload=True)
