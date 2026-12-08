from fastapi import Depends, FastAPI

from app.core.config import Settings, get_settings


def create_app() -> FastAPI:
    # Instantiate FastAPI app inside a function to keep startup isolated.
    # This lets me build fresh app instances in integration tests for example
    # to avoid state leaking.
    settings = get_settings()
    app = FastAPI(title=settings.app_name)

    @app.get("/health")
    def healthcheck(cfg: Settings = Depends(get_settings)) -> dict[str, str]:
        # 'Depends() uses FastAPI's dependency injection system.
        return {
            "status": "ok",
            "environment": cfg.environment,
        }

    return app


app = create_app()