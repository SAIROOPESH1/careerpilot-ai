import json
from pathlib import Path

from ml.matching import compare


def evaluate():
    dataset = json.loads(Path("data/demo/evaluation.json").read_text())
    results = []
    for query, docs, label in dataset:
        scores = [compare(query, d) for d in docs]
        results.append((scores, label))
    for key in ("tfidf", "semantic", "score"):
        ranks = []
        for scores, label in results:
            values = [s[key] for s in scores]
            if None in values:
                break
            ranks.append(
                sorted(range(len(values)), key=lambda i: -values[i]).index(label) + 1
            )
        print(
            key,
            dict(
                top1=ranks.count(1) / len(ranks),
                mrr=sum(1 / r for r in ranks) / len(ranks),
                ranks=ranks,
            )
            if ranks
            else "unavailable",
        )


if __name__ == "__main__":
    evaluate()
