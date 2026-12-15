from fastapi import FastAPI, Depends

from app.core.config import Settings, get_settings
from app.api.routes import sessions, replay, meetings, tracks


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

    app.include_router(sessions.router)
    app.include_router(replay.router)
    app.include_router(meetings.router)
    app.include_router(tracks.router)

    return app


app = create_app()