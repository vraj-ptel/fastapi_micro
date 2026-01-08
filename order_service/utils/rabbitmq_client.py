import aio_pika
from .config import settings
import json
from typing import Callable

class RabbitMQClient:
    def __init__(self, amqp_url: str = settings.amqp_url):
        self.amqp_url = amqp_url
        self.connection = None
        self.channel = None

    async def connect(self):
        """Establish connection to RabbitMQ"""
        self.connection = await aio_pika.connect_robust(self.amqp_url)
        self.channel = await self.connection.channel()
        print("✓ Connected to RabbitMQ")

    async def publish_event(self, exchange_name: str, routing_key: str, message: dict):
        if not self.channel:
            await self.connect()
        exchange = await self.channel.declare_exchange(
            exchange_name, aio_pika.ExchangeType.TOPIC, durable=True
        )

        await exchange.publish(
            aio_pika.Message(
                body=json.dumps(message).encode(),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=routing_key,
        )
    async def subscribe_event(self,exchange_name:str,routing_key:str, queue_name: str, callback: Callable):
        if not self.channel:
            await self.connect()
        exchange=await self.channel.declare_exchange(exchange_name, aio_pika.ExchangeType.TOPIC, durable=True)
        queue=await self.channel.declare_queue(queue_name,durable=True)
        await queue.bind(exchange, routing_key)
        async def process_message(message:aio_pika.IncomingMessage):
            async with message.process():
                body=json.loads(message.body.decode())
                print(f"📥 Received event: {routing_key} -> {body}")
                await callback(body)
        await queue.consume(process_message)
    async def close(self):
        if self.connection:
            self.connection.close()
