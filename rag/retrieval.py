import hashlib
import logging
from functools import lru_cache

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import select

from backend.config import cfg
from backend.models import Document

from .embeddings import encode, lock


@lru_cache(maxsize=1)
def collection():
    import chromadb
    from chromadb.config import Settings

    client = chromadb.PersistentClient(
        path=cfg.chroma_persist_directory, settings=Settings(anonymized_telemetry=False)
    )
    return client.get_or_create_collection(
        "career_" + hashlib.sha256(cfg.embedding_model.encode()).hexdigest()[:12],
        embedding_function=None,
        metadata={"hnsw:space": "cosine"},
    )


def scope(uid, did):
    return {"$and": [{"owner": uid}, {"document": did}]}


def chunks(doc):
    return RecursiveCharacterTextSplitter(chunk_size=650, chunk_overlap=90).split_text(
        doc.body
    )


def index(doc):
    parts = chunks(doc)
    vectors = encode(parts)
    if vectors is None:
        return
    with lock:
        collection().upsert(
            ids=[f"{doc.user_id}:{doc.id}:{i}" for i in range(len(parts))],
            embeddings=vectors.tolist(),
            metadatas=[
                dict(owner=doc.user_id, document=doc.id, part=i, kind=doc.kind)
                for i in range(len(parts))
            ],
        )
        doc.indexed = 1


def remove(doc):
    if doc.indexed and cfg.embedding_model:
        with lock:
            collection().delete(where=scope(doc.user_id, doc.id))


def retrieve(db, uid, query, kind=None):
    stmt = select(Document).where(Document.user_id == uid)
    if kind:
        stmt = stmt.where(Document.kind == kind)
    docs = {d.id: d for d in db.scalars(stmt.order_by(Document.id.desc()).limit(60))}
    if not docs:
        return []

    def cite(doc, i):
        return dict(document=doc.id, source=doc.name, chunk=i + 1, text=chunks(doc)[i])

    try:
        vectors = encode([query])
        if vectors is not None:
            for d in docs.values():
                if not d.indexed:
                    index(d)
            where = (
                {"owner": uid}
                if not kind
                else {"$and": [{"owner": uid}, {"kind": kind}]}
            )
            with lock:
                result = collection().query(
                    query_embeddings=vectors.tolist(),
                    where=where,
                    n_results=4,
                    include=["metadatas"],
                )
            return [
                cite(docs[m["document"]], m["part"])
                for m in result["metadatas"][0]
                if m["owner"] == uid and m["document"] in docs
            ]
    except Exception as exc:
        logging.warning("Vector fallback: %s", type(exc).__name__)
    from sklearn.feature_extraction.text import TfidfVectorizer

    pairs = [(d, i, t) for d in docs.values() for i, t in enumerate(chunks(d))]
    matrix = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4)).fit_transform(
        [query] + [p[2] for p in pairs]
    )
    scores = (matrix[1:] @ matrix[0].T).toarray().ravel()
    return [cite(*pairs[i][:2]) for i in scores.argsort()[::-1][:4] if scores[i] > 0.02]
