"""JobTracker's REST API. Local, single-user portfolio demonstration."""
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, Query, Response
from fastapi.responses import HTMLResponse
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .database import Base, database_url, make_engine, make_session_factory
from .models import Application, Status
from .schemas import ApplicationCreate, ApplicationUpdate, ApplicationRead, ApplicationPage, Summary


def key(text: str) -> str:
    return " ".join(text.split()).casefold()


def fields(payload):
    data = payload.model_dump(exclude_unset=isinstance(payload, ApplicationUpdate))
    if data.get("source_url") is not None:
        data["source_url"] = str(data["source_url"])
    if data.get("status") is not None:
        data["status"] = data["status"].value
    return data


def get_application(db: Session, application_id: int) -> Application:
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    return application


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "An application for this company and role already exists") from exc


def create_app(url: str | None = None) -> FastAPI:
    engine = make_engine(url or database_url())
    SessionLocal = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="JobTracker API", version="0.1.0", description="A local, single-user application tracker for a software engineering portfolio.", lifespan=lifespan)

    def session():
        with SessionLocal() as db:
            yield db

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home():
        return Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/applications", response_model=ApplicationRead, status_code=201, tags=["applications"])
    def create_application(payload: ApplicationCreate, response: Response, db: Session = Depends(session)):
        data = fields(payload)
        application = Application(**data, company_key=key(payload.company), role_key=key(payload.role))
        db.add(application)
        commit(db)
        db.refresh(application)
        response.headers["Location"] = f"/applications/{application.id}"
        return application

    @app.get("/applications", response_model=ApplicationPage, tags=["applications"])
    def list_applications(status: Status | None = None,
                          search: Annotated[str | None, Query(max_length=160)] = None,
                          archived: bool = False,
                          limit: Annotated[int, Query(ge=1, le=100)] = 20,
                          offset: Annotated[int, Query(ge=0)] = 0,
                          db: Session = Depends(session)):
        query = select(Application).where(Application.archived == archived)
        if status:
            query = query.where(Application.status == status.value)
        if search and search.strip():
            term = key(search)
            query = query.where(or_(Application.company_key.contains(term, autoescape=True), Application.role_key.contains(term, autoescape=True)))
        total = db.scalar(select(func.count()).select_from(query.subquery()))
        items = db.scalars(query.order_by(Application.id.desc()).offset(offset).limit(limit)).all()
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    @app.get("/applications/{application_id}", response_model=ApplicationRead, tags=["applications"])
    def read_application(application_id: int, db: Session = Depends(session)):
        return get_application(db, application_id)

    @app.patch("/applications/{application_id}", response_model=ApplicationRead, tags=["applications"])
    def update_application(application_id: int, payload: ApplicationUpdate, db: Session = Depends(session)):
        application = get_application(db, application_id)
        if application.archived:
            raise HTTPException(409, "Restore the archived application before editing it")
        for name, value in fields(payload).items():
            setattr(application, name, value)
        application.company_key = key(application.company)
        application.role_key = key(application.role)
        commit(db)
        db.refresh(application)
        return application

    @app.post("/applications/{application_id}/archive", response_model=ApplicationRead, tags=["applications"])
    def archive(application_id: int, db: Session = Depends(session)):
        application = get_application(db, application_id)
        application.archived = True
        commit(db)
        return application

    @app.post("/applications/{application_id}/restore", response_model=ApplicationRead, tags=["applications"])
    def restore(application_id: int, db: Session = Depends(session)):
        application = get_application(db, application_id)
        application.archived = False
        commit(db)
        return application

    @app.get("/summary", response_model=Summary, tags=["analytics"])
    def summary(db: Session = Depends(session)):
        statuses = {status.value: 0 for status in Status}
        statuses.update(dict(db.execute(select(Application.status, func.count()).where(Application.archived.is_(False)).group_by(Application.status)).all()))
        archived = db.scalar(select(func.count()).select_from(Application).where(Application.archived.is_(True)))
        due = db.scalar(select(func.count()).select_from(Application).where(Application.archived.is_(False), Application.follow_up_date <= date.today(), Application.status.in_(["saved", "applied", "interview", "offer"])))
        return {"total_active": sum(statuses.values()), "total_archived": archived, "by_status": statuses, "follow_ups_due": due}

    return app


app = create_app()
