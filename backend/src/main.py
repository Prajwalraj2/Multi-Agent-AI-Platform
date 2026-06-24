"""Application entry point."""

import uvicorn

from src.app import create_app
from src.config.settings import get_settings

# Create FastAPI application
app = create_app()

if __name__ == "__main__":
    settings = get_settings()
    
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        workers=settings.workers if not settings.reload else 1,
        log_level=settings.log_level.lower(),
    )
