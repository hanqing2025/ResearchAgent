from __future__ import annotations

from collections.abc import Iterable

import numpy as np

from ..cache import PaperCache
from ..models import Paper, RankedPaper
from ..providers.embedding import EmbeddingClient


def rank_papers(
    *,
    cache: PaperCache,
    conf: str,
    topic: str,
    embedding_client: EmbeddingClient,
    top_k: int,
    batch_size: int = 64,
) -> tuple[list[RankedPaper], int]:
    papers = cache.list_papers(conf)
    if not papers:
        return [], 0

    model_key = embedding_client.model
    paper_vectors = _paper_embeddings(cache, papers, embedding_client, model_key, batch_size)
    topic_vector = embedding_client.embed([topic])[0]

    scores = _cosine_similarity(topic_vector, paper_vectors)
    ranked = [
        RankedPaper(paper=paper, score=float(score))
        for paper, score in zip(papers, scores, strict=True)
    ]
    ranked.sort(key=lambda item: item.score, reverse=True)
    return ranked[:top_k], len(papers)


def _paper_embeddings(
    cache: PaperCache,
    papers: list[Paper],
    embedding_client: EmbeddingClient,
    model_key: str,
    batch_size: int,
) -> np.ndarray:
    vectors: list[np.ndarray | None] = []
    missing: list[tuple[int, Paper]] = []

    for idx, paper in enumerate(papers):
        vector = cache.get_embedding(paper.uid, model_key)
        vectors.append(vector)
        if vector is None:
            missing.append((idx, paper))

    for batch in _batched(missing, batch_size):
        texts = [_paper_text(paper) for _, paper in batch]
        batch_vectors = embedding_client.embed(texts)
        for (idx, paper), vector in zip(batch, batch_vectors, strict=True):
            cache.set_embedding(paper.uid, model_key, vector)
            vectors[idx] = vector

    return np.vstack([vec for vec in vectors if vec is not None])


def _paper_text(paper: Paper) -> str:
    parts = [paper.title]
    if paper.abstract:
        parts.append(paper.abstract)
    return "\n\n".join(parts)


def _cosine_similarity(query: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    query = np.asarray(query, dtype=np.float32)
    matrix = np.asarray(matrix, dtype=np.float32)
    query_norm = np.linalg.norm(query)
    matrix_norms = np.linalg.norm(matrix, axis=1)
    denom = matrix_norms * query_norm
    denom[denom == 0] = 1.0
    return matrix @ query / denom


def _batched(items: list, size: int) -> Iterable[list]:
    size = max(1, size)
    for idx in range(0, len(items), size):
        yield items[idx : idx + size]
