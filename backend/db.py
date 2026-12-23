from fastapi import HTTPException
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from .config import cfg

engine = create_engine(
    cfg.url,
    pool_pre_ping=True,
    pool_recycle=1800,
    hide_parameters=True,
    pool_size=4,
    max_overflow=0,
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")


Session = sessionmaker(engine, expire_on_commit=False)


def session():
    with Session() as db:
        yield db


def owned(db, model, uid, key):
    obj = db.scalar(select(model).where(model.user_id == uid, model.id == key))
    if not obj:
        raise HTTPException(404, "Record unavailable")
    return obj


def rows(db, model, uid, limit=100, offset=0):
    return list(
        db.scalars(
            select(model)
            .where(model.user_id == uid)
            .order_by(model.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )


def public(obj):
    return {
        c.name: getattr(obj, c.name)
        for c in obj.__table__.columns
        if c.name not in ("user_id", "password_hash", "fingerprint", "checkpoint")
    }


def add(db, model, **kw):
    obj = model(**kw)
    db.add(obj)
    db.flush()
    return obj
