import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine
from starlette.middleware.sessions import SessionMiddleware

from app.config import Settings, get_settings
from app.database import create_database_engine
from app.initialization import initialize_database
from app.pairing import PairSelector
from app.routes import comparison, dashboard

APP_DIR = Path(__file__).parent


def create_app(settings: Settings | None = None, engine: Engine | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    app_engine = engine or create_database_engine(app_settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        initialize_database(app_engine, app_settings)
        yield
        app_engine.dispose()

    application = FastAPI(title="Baby Name Ranker", lifespan=lifespan)
    application.add_middleware(SessionMiddleware, secret_key=app_settings.secret_key)
    application.state.settings = app_settings
    application.state.engine = app_engine
    application.state.logger = logging.getLogger("baby_name_ranker")
    application.state.templates = Jinja2Templates(directory=APP_DIR / "templates")
    application.state.pair_selector = PairSelector(
        similarity_window=app_settings.elo_similarity_window,
        random_pair_probability=app_settings.random_pair_probability,
        recent_name_cooldown=app_settings.recent_name_cooldown,
    )
    application.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
    application.include_router(dashboard.router)
    application.include_router(comparison.router)
    return application


app = create_app()
