from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.routers.auth import router as auth_router
from backend.app.routers.projects import router as projects_router
from backend.app.database import get_db
from backend.app.routers.test_runs import router as test_runs_router


app = FastAPI(
    title="WebProbe API",
    description="Automated website testing platform",
    version="0.1.0"
)


app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(test_runs_router)



@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {"database": "connected"}