import redis.asyncio as redis
import json
from typing import Optional
import logging
from utils.config import settings

logger = logging.getLogger(__name__)
class UserCache:
    def __init__(self,redis_url:str,ttl:int=3600):
        self.redis_client=redis.from_url(redis_url,decode_responses=True)
        self.ttl=ttl
    
    async def user_exist(self,user_id:str):
        try:
            result=await self.redis_client.get(f"user:exists:{user_id}")
            if result is None:
                return None
            return result == '1'
        except Exception as e:
            logger.error(f"Error checking user existence: {e}")
            return None
        
    async def set_user_exist(self,user_id:str, exists:bool):
        try:
            await self.redis_client.set(f"user:exists:{user_id}", '1' if exists else '0', ex=self.ttl)
        except Exception as e:
            logger.error(f"Error setting user existence: {e}")
            
    async def delete_user_cache(self, user_id: str):
        """Invalidate user cache"""
        try:
            await self.redis_client.delete(f"user:exists:{user_id}")
        except Exception as e:
            logger.error(f"Redis delete error: {e}")
            
    async def close(self):
        await self.redis_client.close()
        
user_cache=UserCache(settings.redis_url,settings.user_cache_ttl)