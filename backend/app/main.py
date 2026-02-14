from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import SessionLocal
from .routers import auth, billing, bug_reports, catalog, consult_cards, jobs, settings, staff, telemetry, uploads
from .services.seed import seed_default_tenant_user
from .services.storage import ensure_bucket_exists

app = FastAPI(title='Salon AI Style Sheet API')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.on_event('startup')
def startup():
    ensure_bucket_exists()
    db = SessionLocal()
    try:
        seed_default_tenant_user(db)
    finally:
        db.close()


@app.get('/health')
def health():
    return {'ok': True}


app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(settings.router)
app.include_router(staff.router)
app.include_router(uploads.router)
app.include_router(jobs.router)
app.include_router(billing.router)
app.include_router(telemetry.router)
app.include_router(consult_cards.router)
app.include_router(bug_reports.router)
