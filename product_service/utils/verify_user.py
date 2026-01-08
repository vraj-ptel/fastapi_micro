import httpx
from circuitbreaker import circuit
import logging
from utils.config import settings
from fastapi import HTTPException,status

logger = logging.getLogger(__name__)


class Userverificationservice:
    def __init__(self, base_url: str, timeout: float = 2.0):
        self.base_url = base_url
        self.time_out = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

    @circuit(
        failure_threshold=5, recovery_timeout=60, expected_exception=httpx.RequestError
    )
    async def verify_user_exist(self, user_id: str) -> bool:
            try:
                response =await self.client.get(f"{self.base_url}/user/{user_id}",timeout=self.time_out) 
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    return False
                else:
                    # response.raise_for_status()
                    raise httpx.RequestError(
                        f"Unexpected status: {response.status_code}"
                    )
            except httpx.TimeoutException:
                logger.error(f"User service timeout for user {user_id}")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="User verification service timeout",
                )


user_verification = Userverificationservice(settings.user_service_url)
