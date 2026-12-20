from sqlalchemy import select

from backend.db import add
from backend.llm import advise
from backend.models import Answer, Interview, Question

BANK = {
    "Technical": [
        ("How would you speed up a slow database query?", "index,query plan,measure"),
        (
            "Explain API reliability during temporary failures.",
            "timeout,retry,idempotency",
        ),
        ("How would you validate a classifier?", "test,precision,recall"),
    ],
    "HR": [
        ("Why are you interested in this role?", "role,experience,learn"),
        ("What is one area you are improving?", "feedback,practice,progress"),
        ("How do you prefer to work?", "team,communication,example"),
    ],
    "Behavioral": [
        ("Describe a team conflict you resolved.", "situation,action,result"),
        ("Describe learning from a mistake.", "mistake,action,learn"),
        ("Tell me about a tight deadline.", "priority,communication,result"),
    ],
    "Aptitude": [
        ("A price of 100 rises 20% then falls 20%. What is the final price?", "120,96"),
        ("Two fair coins are tossed. Probability of two heads as a fraction?", "1/4"),
        (
            "If 3 workers finish in 12 days, how many days for 6 equally productive workers?",
            "6",
        ),
    ],
    "Programming": [
        ("Compare a stack with a queue.", "lifo,fifo"),
        ("Explain binary search.", "sorted,middle,log"),
        ("How do you prevent infinite recursion?", "base case,progress"),
    ],
    "Coding": [
        ("Write pseudocode to detect duplicates in one pass.", "set,return,for"),
        ("Implement iterative binary search.", "while,mid,return"),
        ("Write a function reversing a list in place.", "while,swap,index"),
    ],
}


def start(db, uid, role, level, category, focus=""):
    interview = add(
        db, Interview, user_id=uid, role=role, level=level, category=category
    )
    depth = {
        "Beginner": "Explain in plain language.",
        "Intermediate": "Include an example and explain your steps.",
        "Advanced": "Justify assumptions and discuss edge cases or alternatives.",
    }[level]
    for i, (q, terms) in enumerate(BANK[category]):
        prompt = f"{role} · {q} {depth}"
        if i == 0:
            generated = advise(
                "Adapt this question to the role without changing its answer or rubric. Return only the question.",
                [prompt, focus, terms],
                prompt,
            )
            if not generated.startswith("[Local]"):
                prompt = generated
        add(
            db,
            Question,
            interview_id=interview.id,
            prompt=prompt,
            rubric={"terms": terms.split(",")},
        )
    return interview.id


def report(db, interview):
    questions = []
    scores = []
    for q in db.scalars(
        select(Question)
        .where(Question.interview_id == interview.id)
        .order_by(Question.id)
    ):
        a = db.scalar(select(Answer).where(Answer.question_id == q.id))
        if a:
            scores.append(a.feedback["score"])
        questions.append(
            dict(
                id=q.id,
                prompt=q.prompt,
                answer=a.body if a else None,
                feedback=a.feedback if a else None,
            )
        )
    return dict(
        id=interview.id,
        role=interview.role,
        level=interview.level,
        category=interview.category,
        questions=questions,
        score=round(sum(scores) / len(scores)) if scores else None,
        complete=len(scores) == len(questions),
    )


def evaluate(db, q, body):
    import re

    terms = q.rubric["terms"]
    missing = [
        term
        for term in terms
        if not re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", body.lower())
    ]
    score = round(100 * (1 - len(missing) / len(terms)))
    feedback = advise(
        "Explain errors and offer an improved sample answer. Use placeholders for personal facts.",
        [q.prompt, body, terms],
        "Address "
        + ", ".join(missing or terms)
        + ". Give a concrete example, explain why it works and check your conclusion.",
    )
    result = dict(score=score, rubric=terms, missing=missing, feedback=feedback)
    add(db, Answer, question_id=q.id, body=body, feedback=result)
    return result
