from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.api.routes import auth, notes
from app.db.session import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="The Notes App", lifespan=lifespan)
app.include_router(notes.router)
app.include_router(auth.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
