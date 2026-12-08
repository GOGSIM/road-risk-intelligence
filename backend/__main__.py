"""Backend-only entry point; no installation, data preparation or frontend build."""
import uvicorn

from .settings import Settings


if __name__ == "__main__":
    settings=Settings.from_env()
    uvicorn.run("backend.app:create_app",factory=True,host=settings.host,port=settings.port,access_log=False)
