from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import create_db_and_tables
from .routers import users, trains, bookings


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(
    title="RailConnect API",
    description="Mini railway ticket booking backend built with FastAPI, SQLModel, and SQLite",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(trains.router)
app.include_router(bookings.router)


@app.get("/", tags=["Root"])
def home():
    return {
        "project": "RailConnect",
        "status": "online",
        "message": "Welcome to RailConnect API. Visit /docs for Swagger UI.",
    }
