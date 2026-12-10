import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, inspect, or_, text
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import Author, Notification, Paper, Review, Status, User
from app.schemas import (
    AuthResponse,
    AuthorCreate,
    AuthorOut,
    AuthorUpdate,
    LoginRequest,
    NotificationOut,
    NotificationTrigger,
    PaperCreate,
    PaperDetailOut,
    PaperOut,
    PaperStatusChange,
    PaperUpdate,
    RegisterRequest,
    RegisterResponse,
    ReviewCreate,
    ReviewOut,
    ReviewUpdate,
    StatusCreate,
    StatusOut,
    StatusUpdate,
    UserOut,
)
from app.seed import seed_database
from app.services.auth_service import (
    create_access_token,
    decode_access_token,
    generate_secure_password,
    generate_username,
    hash_password,
    verify_password,
)
from app.services.email_service import send_credentials_email
from app.services.notification_service import send_paper_acceptance_notification

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


def ensure_paper_file_columns():
    """Mavjud Neon PostgreSQL yoki SQLite bazasiga fayl va havola ustunlarini xavfsiz qo‘shadi."""
    insp = inspect(engine)
    if "papers" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("papers")}
    is_pg = engine.dialect.name == "postgresql"
    binary_type = "BYTEA" if is_pg else "BLOB"
    cols = {
        "paper_url": "VARCHAR(500)",
        "file_name": "VARCHAR(260)",
        "file_mime": "VARCHAR(120)",
        "file_data": binary_type,
    }
    with engine.begin() as conn:
        for col_name, col_type in cols.items():
            if col_name not in existing:
                conn.execute(text(f"ALTER TABLE papers ADD COLUMN {col_name} {col_type}"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_paper_file_columns()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "23-variant: Konferensiyaga maqola qabul qilish tizimi (1-bosqich: Monolit arxitektura). "
        "Mualliflar, maqolalar, taqrizlar, holatlar va qabul xabarnomalarini boshqarish."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response


def serialize_paper(paper: Paper) -> PaperOut:
    avg_score = None
    if paper.reviews:
        avg_score = round(sum(r.score for r in paper.reviews) / len(paper.reviews), 2)
    return PaperOut(
        id=paper.id,
        title=paper.title,
        abstract=paper.abstract,
        keywords=paper.keywords,
        track=paper.track,
        page_count=paper.page_count,
        doi=paper.doi,
        paper_url=paper.paper_url,
        file_name=paper.file_name,
        has_file=bool(paper.file_name and paper.file_data),
        author_id=paper.author_id,
        author_name=paper.author.full_name,
        author_email=paper.author.email,
        author_affiliation=paper.author.affiliation,
        status_id=paper.status_id,
        status_code=paper.status.code,
        status_name=paper.status.name,
        status_color=paper.status.color,
        avg_score=avg_score,
        review_count=len(paper.reviews),
        notification_count=len(paper.notifications),
        submitted_at=paper.submitted_at,
        updated_at=paper.updated_at,
    )


def serialize_review(review: Review) -> ReviewOut:
    return ReviewOut(
        id=review.id,
        paper_id=review.paper_id,
        paper_title=review.paper.title if review.paper else None,
        reviewer_name=review.reviewer_name,
        reviewer_affiliation=review.reviewer_affiliation,
        score=review.score,
        originality=review.originality,
        clarity=review.clarity,
        recommendation=review.recommendation,
        comment=review.comment,
        created_at=review.created_at,
    )


def serialize_notification(notif: Notification) -> NotificationOut:
    return NotificationOut(
        id=notif.id,
        paper_id=notif.paper_id,
        paper_title=notif.paper.title if notif.paper else None,
        recipient_name=notif.recipient_name,
        recipient_email=notif.recipient_email,
        event_type=notif.event_type,
        subject=notif.subject,
        message=notif.message,
        channel=notif.channel,
        delivery_status=notif.delivery_status,
        created_at=notif.created_at,
    )


# ==================== AUTH (Ro'yxatdan o'tish va Kirish) ====================
@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(func.lower(User.username) == payload.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu login allaqachon band! Iltimos, boshqa yagona login tanlang.",
        )
    if db.query(User).filter(func.lower(User.email) == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu elektron pochta manzili bilan foydalanuvchi allaqachon ro‘yxatdan o‘tgan.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        role="author",
        affiliation=payload.affiliation,
    )
    db.add(user)

    # Muallif profilini ham avtomatik yaratib qo'yamiz
    if not db.query(Author).filter(Author.email == payload.email).first():
        db.add(
            Author(
                full_name=payload.full_name,
                email=payload.email,
                affiliation=payload.affiliation,
                academic_title=payload.academic_title,
                country="O‘zbekiston",
            )
        )

    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.username, user.role)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@app.post("/api/auth/login", response_model=AuthResponse, tags=["Auth"])
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.login.strip().lower()
    user = (
        db.query(User)
        .filter(or_(func.lower(User.username) == ident, func.lower(User.email) == ident))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Login (yoki email) yoxud parol noto‘g‘ri",
        )
    token = create_access_token(user.id, user.username, user.role)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@app.get("/api/auth/me", response_model=UserOut, tags=["Auth"])
def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Avtorizatsiya tokeni topilmadi")
    token = authorization.split(" ", 1)[1].strip()
    data = decode_access_token(token)
    if not data:
        raise HTTPException(status_code=401, detail="Token yaroqsiz yoki muddati tugagan")
    user = db.query(User).filter(User.id == data["uid"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="Foydalanuvchi topilmadi")
    return UserOut.model_validate(user)


@app.get("/api/portal/my-data", tags=["Portal"])
def get_my_portal_data(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Kirgan foydalanuvchining shaxsiy kabineti uchun muallif profili, maqolalari va xabarnomalari."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Avval tizimga kiring")
    token = authorization.split(" ", 1)[1].strip()
    data = decode_access_token(token)
    if not data:
        raise HTTPException(status_code=401, detail="Sessiya muddati tugagan, qayta kiring")

    user = db.query(User).filter(User.id == data["uid"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="Foydalanuvchi topilmadi")

    author = db.query(Author).filter(Author.email == user.email).first()
    if not author:
        author = Author(
            full_name=user.full_name,
            email=user.email,
            affiliation=user.affiliation,
            academic_title="Tadqiqotchi",
            country="O‘zbekiston",
        )
        db.add(author)
        db.commit()
        db.refresh(author)

    papers = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.author_id == author.id)
        .order_by(Paper.submitted_at.desc())
        .all()
    )

    my_paper_ids = [p.id for p in papers]
    notifications = []
    if my_paper_ids:
        notifs = (
            db.query(Notification)
            .options(joinedload(Notification.paper))
            .filter(Notification.paper_id.in_(my_paper_ids))
            .order_by(Notification.created_at.desc())
            .all()
        )
        notifications = [serialize_notification(n) for n in notifs]

    accepted_public = (
        db.query(Paper)
        .join(Paper.status)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Status.code == "accepted")
        .order_by(Paper.submitted_at.desc())
        .all()
    )

    return {
        "user": UserOut.model_validate(user),
        "author": {
            "id": author.id,
            "full_name": author.full_name,
            "email": author.email,
            "affiliation": author.affiliation,
            "academic_title": author.academic_title,
        },
        "my_papers": [serialize_paper(p) for p in papers],
        "my_notifications": notifications,
        "accepted_papers": [serialize_paper(p) for p in accepted_public],
    }


# ==================== HEALTH & ANALYTICS ====================
@app.get("/api/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    db_ok = True
    try:
        db.query(func.count(Status.id)).scalar()
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "architecture": "monolith",
        "notification_mode": settings.NOTIFICATION_MODE,
        "database_connected": db_ok,
        "env": settings.APP_ENV,
    }


@app.get("/api/stats", tags=["System"])
def get_dashboard_stats(db: Session = Depends(get_db)):
    total_authors = db.query(func.count(Author.id)).scalar() or 0
    total_papers = db.query(func.count(Paper.id)).scalar() or 0
    total_reviews = db.query(func.count(Review.id)).scalar() or 0
    total_notifications = db.query(func.count(Notification.id)).scalar() or 0
    avg_score_val = db.query(func.avg(Review.score)).scalar()
    avg_score = round(float(avg_score_val), 2) if avg_score_val is not None else 0.0

    statuses = db.query(Status).order_by(Status.sort_order.asc()).all()
    by_status = []
    accepted_count = 0
    for st in statuses:
        cnt = db.query(func.count(Paper.id)).filter(Paper.status_id == st.id).scalar() or 0
        if st.code == "accepted":
            accepted_count = cnt
        by_status.append(
            {
                "id": st.id,
                "code": st.code,
                "name": st.name,
                "color": st.color,
                "count": cnt,
            }
        )

    track_rows = (
        db.query(Paper.track, func.count(Paper.id))
        .group_by(Paper.track)
        .order_by(func.count(Paper.id).desc())
        .all()
    )
    by_track = [{"track": row[0], "count": row[1]} for row in track_rows]

    acceptance_rate = round((accepted_count / total_papers) * 100, 1) if total_papers else 0.0

    return {
        "totals": {
            "authors": total_authors,
            "papers": total_papers,
            "reviews": total_reviews,
            "notifications": total_notifications,
            "accepted_papers": accepted_count,
            "acceptance_rate": acceptance_rate,
            "avg_review_score": avg_score,
        },
        "by_status": by_status,
        "by_track": by_track,
    }


# ==================== AUTHORS CRUD ====================
@app.get("/api/authors", response_model=list[AuthorOut], tags=["Authors"])
def list_authors(
    q: Optional[str] = Query(default=None, description="Ism, email yoki tashkilot bo‘yicha qidirish"),
    db: Session = Depends(get_db),
):
    query = db.query(Author).options(joinedload(Author.papers))
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Author.full_name.ilike(pattern),
                Author.email.ilike(pattern),
                Author.affiliation.ilike(pattern),
                Author.academic_title.ilike(pattern),
            )
        )
    authors = query.order_by(Author.created_at.desc()).all()
    return [
        AuthorOut(
            id=a.id,
            full_name=a.full_name,
            email=a.email,
            affiliation=a.affiliation,
            academic_title=a.academic_title,
            orcid=a.orcid,
            country=a.country,
            created_at=a.created_at,
            paper_count=len(a.papers),
        )
        for a in authors
    ]


@app.post("/api/authors", response_model=AuthorOut, status_code=status.HTTP_201_CREATED, tags=["Authors"])
def create_author(payload: AuthorCreate, db: Session = Depends(get_db)):
    existing = db.query(Author).filter(Author.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu elektron pochta manzili bilan muallif allaqachon ro‘yxatdan o‘tgan",
        )
    author = Author(**payload.model_dump())
    db.add(author)
    db.commit()
    db.refresh(author)
    return AuthorOut(
        id=author.id,
        full_name=author.full_name,
        email=author.email,
        affiliation=author.affiliation,
        academic_title=author.academic_title,
        orcid=author.orcid,
        country=author.country,
        created_at=author.created_at,
        paper_count=0,
    )


@app.put("/api/authors/{author_id}", response_model=AuthorOut, tags=["Authors"])
def update_author(author_id: int, payload: AuthorUpdate, db: Session = Depends(get_db)):
    author = db.query(Author).options(joinedload(Author.papers)).filter(Author.id == author_id).first()
    if not author:
        raise HTTPException(status_code=404, detail="Muallif topilmadi")

    data = payload.model_dump(exclude_unset=True)
    if "email" in data and data["email"] != author.email:
        clash = db.query(Author).filter(Author.email == data["email"]).first()
        if clash:
            raise HTTPException(status_code=409, detail="Bu email boshqa muallifga tegishli")

    for k, v in data.items():
        setattr(author, k, v)
    db.commit()
    db.refresh(author)
    return AuthorOut(
        id=author.id,
        full_name=author.full_name,
        email=author.email,
        affiliation=author.affiliation,
        academic_title=author.academic_title,
        orcid=author.orcid,
        country=author.country,
        created_at=author.created_at,
        paper_count=len(author.papers),
    )


@app.delete("/api/authors/{author_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Authors"])
def delete_author(author_id: int, db: Session = Depends(get_db)):
    author = db.query(Author).filter(Author.id == author_id).first()
    if not author:
        raise HTTPException(status_code=404, detail="Muallif topilmadi")
    db.delete(author)
    db.commit()


# ==================== STATUSES CRUD ====================
@app.get("/api/statuses", response_model=list[StatusOut], tags=["Statuses"])
def list_statuses(db: Session = Depends(get_db)):
    statuses = db.query(Status).options(joinedload(Status.papers)).order_by(Status.sort_order.asc()).all()
    return [
        StatusOut(
            id=s.id,
            code=s.code,
            name=s.name,
            color=s.color,
            description=s.description,
            sort_order=s.sort_order,
            paper_count=len(s.papers),
        )
        for s in statuses
    ]


@app.post("/api/statuses", response_model=StatusOut, status_code=status.HTTP_201_CREATED, tags=["Statuses"])
def create_status(payload: StatusCreate, db: Session = Depends(get_db)):
    if db.query(Status).filter(Status.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Bunday kodli holat allaqachon mavjud")
    st = Status(**payload.model_dump())
    db.add(st)
    db.commit()
    db.refresh(st)
    return StatusOut(
        id=st.id,
        code=st.code,
        name=st.name,
        color=st.color,
        description=st.description,
        sort_order=st.sort_order,
        paper_count=0,
    )


@app.put("/api/statuses/{status_id}", response_model=StatusOut, tags=["Statuses"])
def update_status(status_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    st = db.query(Status).options(joinedload(Status.papers)).filter(Status.id == status_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Holat topilmadi")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(st, k, v)
    db.commit()
    db.refresh(st)
    return StatusOut(
        id=st.id,
        code=st.code,
        name=st.name,
        color=st.color,
        description=st.description,
        sort_order=st.sort_order,
        paper_count=len(st.papers),
    )


@app.delete("/api/statuses/{status_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Statuses"])
def delete_status(status_id: int, db: Session = Depends(get_db)):
    st = db.query(Status).options(joinedload(Status.papers)).filter(Status.id == status_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Holat topilmadi")
    if len(st.papers) > 0:
        raise HTTPException(
            status_code=400,
            detail="Bu holatga biriktirilgan maqolalar mavjud. Avval ularning holatini o‘zgartiring.",
        )
    db.delete(st)
    db.commit()


# ==================== PAPERS CRUD & SEARCH ====================
@app.get("/api/papers", response_model=list[PaperOut], tags=["Papers"])
def list_papers(
    q: Optional[str] = Query(default=None, description="Sarlavha, annotatsiya, kalit so‘z yoki muallif bo‘yicha qidirish"),
    status_id: Optional[int] = Query(default=None),
    author_id: Optional[int] = Query(default=None),
    track: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Paper)
        .join(Paper.author)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
    )
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Paper.title.ilike(pattern),
                Paper.abstract.ilike(pattern),
                Paper.keywords.ilike(pattern),
                Paper.track.ilike(pattern),
                Author.full_name.ilike(pattern),
            )
        )
    if status_id:
        query = query.filter(Paper.status_id == status_id)
    if author_id:
        query = query.filter(Paper.author_id == author_id)
    if track:
        query = query.filter(Paper.track == track)

    papers = query.order_by(Paper.submitted_at.desc()).all()
    return [serialize_paper(p) for p in papers]


@app.get("/api/papers/{paper_id}", response_model=PaperDetailOut, tags=["Papers"])
def get_paper_detail(paper_id: int, db: Session = Depends(get_db)):
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")

    base = serialize_paper(paper)
    return PaperDetailOut(
        **base.model_dump(),
        reviews=[serialize_review(r) for r in sorted(paper.reviews, key=lambda x: x.created_at, reverse=True)],
        notifications=[
            serialize_notification(n)
            for n in sorted(paper.notifications, key=lambda x: x.created_at, reverse=True)
        ],
    )


@app.post("/api/papers", response_model=PaperOut, status_code=status.HTTP_201_CREATED, tags=["Papers"])
def create_paper(payload: PaperCreate, db: Session = Depends(get_db)):
    author = db.query(Author).filter(Author.id == payload.author_id).first()
    if not author:
        raise HTTPException(status_code=404, detail="Tanlangan muallif topilmadi")

    if payload.status_id:
        st = db.query(Status).filter(Status.id == payload.status_id).first()
        if not st:
            raise HTTPException(status_code=404, detail="Tanlangan holat topilmadi")
    else:
        st = db.query(Status).filter(Status.code == "submitted").first()
        if not st:
            st = db.query(Status).order_by(Status.sort_order.asc()).first()

    paper = Paper(
        title=payload.title,
        abstract=payload.abstract,
        keywords=payload.keywords,
        track=payload.track,
        page_count=payload.page_count,
        doi=payload.doi,
        paper_url=payload.paper_url,
        author_id=payload.author_id,
        status_id=st.id,
    )
    db.add(paper)
    db.commit()

    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper.id)
        .first()
    )

    if paper.status.code == "accepted":
        send_paper_acceptance_notification(db, paper)
        db.refresh(paper)

    return serialize_paper(paper)


@app.put("/api/papers/{paper_id}", response_model=PaperOut, tags=["Papers"])
def update_paper(paper_id: int, payload: PaperUpdate, db: Session = Depends(get_db)):
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")

    old_status_code = paper.status.code
    data = payload.model_dump(exclude_unset=True)

    if "author_id" in data:
        if not db.query(Author).filter(Author.id == data["author_id"]).first():
            raise HTTPException(status_code=404, detail="Tanlangan muallif topilmadi")
    if "status_id" in data:
        if not db.query(Status).filter(Status.id == data["status_id"]).first():
            raise HTTPException(status_code=404, detail="Tanlangan holat topilmadi")

    for k, v in data.items():
        setattr(paper, k, v)
    db.commit()

    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if old_status_code != "accepted" and paper.status.code == "accepted":
        send_paper_acceptance_notification(db, paper)
        db.refresh(paper)

    return serialize_paper(paper)


@app.patch("/api/papers/{paper_id}/status", response_model=PaperOut, tags=["Papers"])
def change_paper_status(paper_id: int, payload: PaperStatusChange, db: Session = Depends(get_db)):
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")

    new_status = db.query(Status).filter(Status.id == payload.status_id).first()
    if not new_status:
        raise HTTPException(status_code=404, detail="Holat topilmadi")

    paper.status_id = new_status.id
    if new_status.code == "accepted" and not paper.doi:
        paper.doi = f"10.5281/sciconf.2026.{paper.id:03d}"
    db.commit()

    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper_id)
        .first()
    )

    if new_status.code == "accepted" and payload.notify:
        send_paper_acceptance_notification(db, paper, channel=payload.channel)
        db.refresh(paper)

    return serialize_paper(paper)


@app.post("/api/papers/{paper_id}/upload", response_model=PaperOut, tags=["Papers"])
async def upload_paper_file(
    paper_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
            joinedload(Paper.notifications),
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")

    content = await file.read()
    max_bytes = 5 * 1024 * 1024  # 5 MB
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Yuklangan fayl bo‘sh")
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="Fayl hajmi 5 MB dan oshmasligi kerak")

    safe_name = Path(file.filename or "maqola.pdf").name
    paper.file_name = safe_name
    paper.file_mime = file.content_type or "application/octet-stream"
    paper.file_data = content
    db.commit()
    db.refresh(paper)
    return serialize_paper(paper)


@app.get("/api/papers/{paper_id}/file", tags=["Papers"])
def view_paper_file(paper_id: int, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper or not paper.file_data:
        raise HTTPException(status_code=404, detail="Ushbu maqolaga fayl biriktirilmagan")

    from urllib.parse import quote
    encoded_name = quote(paper.file_name or "maqola.pdf")
    headers = {
        "Content-Disposition": f"inline; filename*=UTF-8''{encoded_name}",
    }
    return Response(
        content=paper.file_data,
        media_type=paper.file_mime or "application/octet-stream",
        headers=headers,
    )


@app.delete("/api/papers/{paper_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Papers"])
def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")
    db.delete(paper)
    db.commit()


# ==================== REVIEWS CRUD ====================
@app.get("/api/reviews", response_model=list[ReviewOut], tags=["Reviews"])
def list_reviews(
    paper_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Review).options(joinedload(Review.paper))
    if paper_id:
        query = query.filter(Review.paper_id == paper_id)
    reviews = query.order_by(Review.created_at.desc()).all()
    return [serialize_review(r) for r in reviews]


@app.post("/api/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED, tags=["Reviews"])
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    paper = db.query(Paper).options(joinedload(Paper.status)).filter(Paper.id == payload.paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")

    review = Review(**payload.model_dump())
    db.add(review)

    # Agar maqola hali "Yuborilgan" holatida bo'lsa, taqriz qo'shilganda avtomatik "Taqrizda" holatiga o'tkaziladi
    if paper.status.code == "submitted":
        under_review = db.query(Status).filter(Status.code == "under_review").first()
        if under_review:
            paper.status_id = under_review.id

    db.commit()
    review = db.query(Review).options(joinedload(Review.paper)).filter(Review.id == review.id).first()
    return serialize_review(review)


@app.put("/api/reviews/{review_id}", response_model=ReviewOut, tags=["Reviews"])
def update_review(review_id: int, payload: ReviewUpdate, db: Session = Depends(get_db)):
    review = db.query(Review).options(joinedload(Review.paper)).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Taqriz topilmadi")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(review, k, v)
    db.commit()
    db.refresh(review)
    return serialize_review(review)


@app.delete("/api/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Reviews"])
def delete_review(review_id: int, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Taqriz topilmadi")
    db.delete(review)
    db.commit()


# ==================== NOTIFICATIONS (Stage 3 Extractable Module) ====================
@app.get("/api/notifications", response_model=list[NotificationOut], tags=["Notifications"])
def list_notifications(
    paper_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Notification).options(joinedload(Notification.paper))
    if paper_id:
        query = query.filter(Notification.paper_id == paper_id)
    items = query.order_by(Notification.created_at.desc()).all()
    return [serialize_notification(n) for n in items]


@app.post(
    "/api/notifications/send/{paper_id}",
    response_model=NotificationOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Notifications"],
)
def trigger_acceptance_notification(
    paper_id: int,
    payload: NotificationTrigger,
    db: Session = Depends(get_db),
):
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.author),
            joinedload(Paper.status),
            joinedload(Paper.reviews),
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Maqola topilmadi")

    notif = send_paper_acceptance_notification(
        db,
        paper,
        channel=payload.channel,
        custom_note=payload.custom_note,
    )
    notif = (
        db.query(Notification)
        .options(joinedload(Notification.paper))
        .filter(Notification.id == notif.id)
        .first()
    )
    return serialize_notification(notif)


@app.delete("/api/notifications/{notif_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Notifications"])
def delete_notification(notif_id: int, db: Session = Depends(get_db)):
    notif = db.query(Notification).filter(Notification.id == notif_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Xabarnoma topilmadi")
    db.delete(notif)
    db.commit()


# ==================== STATIC FRONTEND ====================
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_user_portal():
    """Foydalanuvchilar (Mualliflar) uchun alohida kirish va shaxsiy kabinet sahifasi."""
    return FileResponse(str(STATIC_DIR / "portal.html"))


@app.get("/admin", include_in_schema=False)
def serve_admin_panel():
    """Tashkiliy qo'mita (Admin) boshqaruv paneli."""
    return FileResponse(str(STATIC_DIR / "index.html"))
