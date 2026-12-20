import re
import unicodedata

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from rag.embeddings import encode

ALIASES = {
    "Python": ["python3", "py"],
    "JavaScript": ["js"],
    "TypeScript": ["ts"],
    "PostgreSQL": ["postgres"],
    "Machine Learning": ["ml"],
    "Deep Learning": ["dl"],
    "Scikit-learn": ["sklearn", "scikit learn"],
    "C++": ["cpp"],
    "C#": ["c sharp"],
    "Kubernetes": ["k8s"],
    "AWS": ["amazon web services"],
    "GCP": ["google cloud"],
    "REST": ["restful"],
    "Node.js": ["nodejs"],
    "React": ["reactjs"],
    "NLP": ["natural language processing"],
    "DSA": ["data structures", "algorithms"],
    "Power BI": ["powerbi"],
    "Git": ["github"],
}
for name in "Java|SQL|HTML|CSS|Go|Rust|Django|FastAPI|Flask|Spring Boot|Docker|Linux|Azure|MySQL|MongoDB|Redis|Spark|Airflow|Excel|Tableau|Pandas|NumPy|PyTorch|TensorFlow|LLM|RAG|LangChain|LangGraph|Streamlit|CI/CD|Agile|Figma|Scala|Kotlin|Swift|Android|Testing|pytest|Statistics|Communication|Leadership|OOP|C|Bash|Kafka|Jenkins|Terraform|Angular|Vue|GraphQL|Ruby|PHP|Selenium|Jira".split(
    "|"
):
    ALIASES[name] = []


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def skills(text):
    text = normalize(text)
    return sorted(
        k
        for k, v in ALIASES.items()
        if any(
            re.search(r"(?<![\w+#])" + re.escape(x.lower()) + r"(?![\w+#])", text)
            for x in [k, *v]
        )
    )


def requirements(job):
    required, preferred = set(), set()
    optional = False
    for part in re.split(
        r"[\n;]|(?<=\.)\s+|(?i:(?=\b(?:preferred|nice to have|bonus|required|must have)\b))",
        job,
    ):
        if re.search(r"preferred|nice to have|bonus|optional|a plus", part, re.I):
            optional = True
        if re.search(r"required|must have|mandatory", part, re.I):
            optional = False
        (preferred if optional else required).update(skills(part))
    return required, preferred - required


def compare(resume, job, extra=(), *, vectors=None):
    have = set(skills(resume)) | set(extra)
    req, opt = requirements(job)
    targets = req | opt
    weights = {k: 2 if k in req else 1 for k in targets}
    coverage = sum(weights[k] for k in targets & have) / max(1, sum(weights.values()))
    docs = [normalize(t) for t in (resume, job)]
    keywords = []
    lexical = 0
    try:
        vec = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        mat = vec.fit_transform(docs)
        lexical = float(cosine_similarity(mat[0], mat[1])[0, 0])
        delta = mat[1].toarray()[0] * (mat[0].toarray()[0] == 0)
        keywords = [
            str(vec.get_feature_names_out()[i])
            for i in np.argsort(-delta)[:8]
            if delta[i] > 0
        ]
    except ValueError:
        pass
    emb = encode(docs) if vectors is None else vectors
    semantic = None if emb is None else float(np.clip(np.dot(emb[0], emb[1]), 0, 1))
    components = [("TF-IDF", 0.25, lexical)]
    if targets:
        components.append(("Skills", 0.45, coverage))
    if semantic is not None:
        components.append(("Semantic", 0.30, semantic))
    total = sum(w for _, w, _ in components)
    missing = sorted(req - have) + sorted(opt - have)
    return dict(
        score=round(100 * sum(w * v for _, w, v in components) / total, 1),
        weights={k: round(w / total, 3) for k, w, _ in components},
        tfidf=round(100 * lexical, 2),
        semantic=None if semantic is None else round(100 * semantic, 2),
        coverage=round(100 * coverage, 1) if targets else None,
        required=sorted(req),
        preferred=sorted(opt),
        matched=sorted(have & targets),
        missing=missing,
        keywords=keywords,
        recommendation="Build a demonstrable project using " + ", ".join(missing[:3])
        if missing
        else "Describe your contribution and a verified result for each relevant project.",
    )
