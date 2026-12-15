from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///cyber.db"
    session_key: str = ""
    upload_dir: str = "uploads"
    # 登录页「忘记密码」自助重置（课堂演示用；公网部署可设 ALLOW_SELF_RESET=false 关闭）
    allow_self_reset: bool = True


settings = Settings()
