from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine, Base
from app.routers import notes, auth


@asynccontextmanager
async def lifespan(app: FastAPI) -> None:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="The Notes App", lifespan=lifespan)
app.include_router(notes.router)
app.include_router(auth.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}