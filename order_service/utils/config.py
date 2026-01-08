import pydantic
from pydantic_settings import BaseSettings, SettingsConfigDict
# amqp://guest:guest@localhost/
class Settings(BaseSettings):
    amqp_url: str = "amqp://guest:guest@localhost/"
    db_url:str ='postgresql+asyncpg://postgres:postgres@localhost:5432/fastapi_order'
    db_sync_url:str ='postgresql://postgres:postgres@localhost:5432/fastapi_order'
    debug:bool =True
    redis_url:str='redis://localhost:6379'
    user_service_url:str='http://localhost:8001'
    user_cache_ttl:int=3600
    debug:bool =True
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_nested_delimiter="__"
    )
        
settings=Settings()