import pydantic
from pydantic_settings import BaseSettings, SettingsConfigDict
# amqp://guest:guest@localhost/
class Settings(BaseSettings):
    amqp_url: str = "amqp://guest:guest@localhost/"
    debug:bool =True
    db_url:str ='postgresql+asyncpg://postgres:postgres@localhost:5432/fastapi_payment'
    db_sync_url:str ='postgresql://postgres:postgres@localhost:5432/fastapi_payment'
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_nested_delimiter="__"
    )
        
settings=Settings()