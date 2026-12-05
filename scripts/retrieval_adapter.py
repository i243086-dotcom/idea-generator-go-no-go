"""Member1's live canonical HTTP adapter for Member2's independently owned evaluator."""

import os

import httpx

from eval.retrieval.harness import Hit, Mode, Query, Retrieved
from schemas import SearchRequest, SearchResponse


def search(query: Query, mode: Mode, k: int) -> Retrieved:
    expected = os.environ["EVAL_CORPUS_VERSION"]
    request = SearchRequest.model_validate(
        {
            "query": query.query,
            "top_k": k,
            "mode": "hybrid_rerank" if mode == "reranked" else mode,
            "filters": {
                "sources": query.filters.sources,
                "niches": query.filters.niches,
                "published_from": query.filters.date_from,
                "published_to": query.filters.date_to,
            },
        }
    )
    token = os.environ["INTERNAL_SERVICE_TOKEN"]
    base = os.environ["KB_URL"].rstrip("/")
    with httpx.Client(timeout=45, trust_env=False, follow_redirects=False) as client:
        response = client.post(
            base + "/search",
            headers={"X-Internal-Token": token},
            json=request.model_dump(mode="json"),
        )
        response.raise_for_status()
        result = SearchResponse.model_validate_json(response.content)
    if result.corpus.corpus_version != expected:
        raise ValueError("Live corpus differs from the fixed evaluation inventory")
    return Retrieved(
        corpus_version=result.corpus.corpus_version,
        hits=[
            Hit(card_id=item.evidence.card_id, evidence_id=item.evidence.evidence_id)
            for item in result.results
        ],
    )
