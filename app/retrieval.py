from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from app.matching import cv_lines

MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    return TextEmbedding(model_name=MODEL_NAME)


def embed(texts: list[str]) -> np.ndarray:
    return np.asarray(list(_model().embed(texts)), dtype=np.float32)


def cosine_scores(query: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    query_norm = query / (np.linalg.norm(query) + 1e-9)
    matrix_norm = matrix / (
        np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-9
    )
    return matrix_norm @ query_norm


def top_indices(scores: np.ndarray, k: int) -> list[int]:
    if scores.size == 0:
        return []
    k = min(k, scores.size)
    return [int(index) for index in np.argsort(scores)[::-1][:k]]


class CVRetriever:
    def __init__(self, cv_text: str) -> None:
        self.lines = cv_lines(cv_text)
        self.vectors = (
            embed(self.lines)
            if self.lines
            else np.zeros((0, 1), dtype=np.float32)
        )

    def top_lines(self, requirement_text: str, k: int = 8) -> list[int]:
        if not self.lines:
            return []
        query = embed([requirement_text])[0]
        return top_indices(cosine_scores(query, self.vectors), k)
