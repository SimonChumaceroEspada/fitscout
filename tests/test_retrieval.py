import numpy as np

from app.matching import Requirement, match_requirements
from app.retrieval import cosine_scores, top_indices


class EmptyRetriever:
    def top_lines(self, requirement_text, k=8):
        return []


def test_cosine_scores_ranks_similar_vector():
    query = np.array([1.0, 0.0], dtype=np.float32)
    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    scores = cosine_scores(query, matrix)
    assert scores[0] > scores[1]


def test_top_indices_returns_best():
    scores = np.array([0.1, 0.9, 0.5], dtype=np.float32)
    assert top_indices(scores, 2) == [1, 2]


def test_exact_proof_survives_empty_retriever():
    requirements = [Requirement(text="NestJS", groups=[["NestJS"]])]
    results = match_requirements(
        "Built RESTful APIs with NestJS and PostgreSQL.",
        requirements,
        retriever=EmptyRetriever(),
    )
    assert results[0].status == "covered"
