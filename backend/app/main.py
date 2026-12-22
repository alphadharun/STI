from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import NullPool

from app.api.v1 import (
    activities,
    admin,
    allocations,
    analytics,
    auth,
    events,
    files,
    matching,
    notifications,
    skills,
    students,
    verification,
)
from app.core.config import get_settings
from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Use direct (non-pooled) connection for DDL when configured (e.g., Neon Postgres)
    ddl_engine = engine
    created_ddl_engine = False
    if settings.DATABASE_URL_UNPOOLED and not settings.DATABASE_URL_UNPOOLED.startswith("sqlite"):
        ddl_engine = create_engine(
            settings.DATABASE_URL_UNPOOLED,
            poolclass=NullPool,
            pool_pre_ping=True,
            future=True,
        )
        created_ddl_engine = True
    try:
        # Ensure database schema exists and seed idempotent defaults / clearly labeled demo data
        Base.metadata.create_all(bind=ddl_engine)
        # Lightweight additive column check for existing dev SQLite DBs
        if "poster_url" not in {c["name"] for c in inspect(ddl_engine).get_columns("events")}:
            with ddl_engine.begin() as conn:
                conn.execute(text("ALTER TABLE events ADD COLUMN poster_url VARCHAR(500)"))
    finally:
        if created_ddl_engine:
            ddl_engine.dispose()
    if settings.AUTO_SEED_DEMO_DATA:
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Modular AI-powered Student Talent Intelligence & Event Allocation System (3 Roles: Student, Faculty, Admin).",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_origin_regex=r"https://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(students.router, prefix=prefix)
app.include_router(skills.router, prefix=prefix)
app.include_router(activities.router, prefix=prefix)
app.include_router(verification.router, prefix=prefix)
app.include_router(events.router, prefix=prefix)
app.include_router(matching.router, prefix=prefix)
app.include_router(allocations.router, prefix=prefix)
app.include_router(notifications.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)
app.include_router(files.router, prefix=prefix)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "short_name": settings.APP_SHORT_NAME,
        "tagline": "Right Student. Right Opportunity. Better Outcomes.",
        "roles": ["STUDENT", "FACULTY", "ADMIN"],
        "api_prefix": prefix,
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
