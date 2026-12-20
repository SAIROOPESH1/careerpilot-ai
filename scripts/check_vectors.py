from tempfile import TemporaryDirectory

from backend.config import cfg
from backend.models import Document
from rag.retrieval import collection, index, remove, retrieve


class Docs:
    def scalars(self, stmt):
        return [a]


with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
    cfg.chroma_persist_directory = temp
    a = Document(
        user_id=11, id=1, kind="Guide", name="A", body="Python backend engineering"
    )
    b = Document(
        user_id=12, id=2, kind="Guide", name="B", body="Python backend engineering"
    )
    index(a)
    index(b)
    assert collection().count() == 2
    assert collection().query(
        query_embeddings=collection()
        .get(include=["embeddings"])["embeddings"][:1]
        .tolist(),
        where={"owner": 11},
        n_results=2,
    )["ids"] == [["11:1:0"]]
    assert retrieve(Docs(), 11, "python", "Guide")[0]["source"] == "A"
    remove(a)
    remove(b)
    assert collection().count() == 0
    print("Real MiniLM + Chroma isolation and deletion passed")
