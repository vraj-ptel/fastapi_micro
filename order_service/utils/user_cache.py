import redis.asyncio as redis
import logging
from utils.config import settings

logger=logging.getLogger(__name__)
class UserCache():
    def __init__(self,redis_url:str,ttl:int=3600):
        self.redis_client=redis.from_url(redis_url,decode_responses=True)
        self.ttl=ttl
    async def user_exist(self,user_id:str):
        result=await self.redis_client.get(f"user:exists:{user_id}")
        if result is None:
            return None
        return result=="1" 
        
    async def set_user_cache(self,user_id:str,exist:bool):
        try:
            await self.redis_client.set(f"user:exists:{user_id}","1" if exist else "0",ex=self.ttl)
        except Exception as e:
            logger.error(f"Redis set error: {e}")
    async def delete_user_cache(self, user_id:str):
        try:
            await self.redis_client.delete(f"user:exists:{user_id}")
        except Exception as e:
            logger.error(f"Redis delete error: {e}")
    async def close(self):
        self.redis_client.close()
    
user_cache=UserCache(settings.redis_url,settings.user_cache_ttl)