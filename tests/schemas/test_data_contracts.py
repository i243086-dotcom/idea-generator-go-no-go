import pytest
from pydantic import ValidationError

from schemas import FetchRequest, RetrievalFilters, ScoutRequest, SearchRequest


@pytest.mark.parametrize('payload', [
    {'query': ' '}, {'query': 'abc', 'top_k': 0}, {'query': 'abc', 'top_k': 21},
    {'query': 'abc', 'mode': 'fake'}, {'query': 'abc', 'user_id': 'browser'},
    {'query': 'abc', 'profile_version': True},
])
def test_search_rejects_invalid_bounds_or_browser_authority(payload):
    with pytest.raises(ValidationError):
        SearchRequest.model_validate(payload)


@pytest.mark.parametrize('mode', ['lexical', 'semantic', 'hybrid', 'hybrid_rerank'])
def test_four_evaluation_modes_have_same_filter_contract(mode):
    request = SearchRequest(query='  student planning  ', mode=mode,
                            filters={'sources': ['github'], 'published_from': '2025-01-01'})
    assert request.query == 'student planning'
    assert request.filters.published_from.year == 2025


def test_filter_validation_and_controlled_connector():
    with pytest.raises(ValidationError):
        RetrievalFilters(sources=['github', 'github'])
    with pytest.raises(ValidationError):
        RetrievalFilters(published_from='2026-01-01', published_to='2025-01-01')
    with pytest.raises(ValidationError):
        FetchRequest(source='github', operation='hn_item', run_id='test', step_id=10)
    with pytest.raises(ValidationError):
        FetchRequest(source='github', operation='github_search', url='http://localhost',
                     run_id='test', step_id=10)
    with pytest.raises(ValidationError):
        ScoutRequest(source='github', run_id='test', limit=101)
