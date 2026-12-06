"""Canonical HTTP doubles for newly resumed actions, not deployment verification."""
import importlib

import httpx
import pytest

from schemas import InternalDeepSearchDecision, InternalRerunInput
from tests.orchestrator.test_runtime import SECRET, sample_run

orch = importlib.import_module('services.orchestrator.app')


@pytest.mark.asyncio
@pytest.mark.parametrize('approve,created', [(False, True), (True, False)])
async def test_decline_or_replay_never_scouts(monkeypatch, approve, created):
    run = sample_run()
    async def get_run(*args):
        return run
    monkeypatch.setattr(orch, 'get_run', get_run)
    monkeypatch.setattr(orch, 'INTERNAL_TOKEN', SECRET)
    monkeypatch.setattr(orch, 'SCOUTS_URL', 'http://scouts')
    monkeypatch.setattr(orch, 'KB_URL', 'http://kb')
    paths = []
    def handle(req):
        paths.append(req.url.path)
        if req.url.path.endswith('deep-search-decision'):
            return httpx.Response(200, json={'created': created})
        if req.url.path == '/trace':
            return httpx.Response(200, json={})
        pytest.fail('Unexpected egress: ' + req.url.path)
    monkeypatch.setattr(orch, 'client', lambda token: httpx.AsyncClient(transport=httpx.MockTransport(handle)))
    decision = InternalDeepSearchDecision(user_id=run.user_id, approve=approve, max_cards=20)
    if not created:
        with pytest.raises(orch.ServiceError) as exc:
            await orch.deep_search(run.run_id, decision, SECRET)
        assert exc.value.code == 'approval_already_consumed'
    else:
        assert not (await orch.deep_search(run.run_id, decision, SECRET)).approved
    assert all('scout' not in p and 'ingest' not in p for p in paths)


@pytest.mark.asyncio
async def test_version_rerun_is_admitted_for_actual_supervisor(monkeypatch, tmp_path):
    from services.orchestrator.journal import Journal
    prior = sample_run()
    created = prior.model_copy(update={'run_id': 'version_two', 'version': 2,
                                       'idea_text': 'Revised problem and customer'})
    async def get_run(*args):
        return prior
    monkeypatch.setattr(orch, 'get_run', get_run)
    monkeypatch.setattr(orch, 'INTERNAL_TOKEN', SECRET)
    journal = Journal(tmp_path / 'runs.db')
    monkeypatch.setattr(orch, 'journal', lambda: journal)
    def handle(req):
        assert req.headers['Idempotency-Key'] == 'version-key'
        return httpx.Response(201, json=created.model_dump(mode='json'))
    monkeypatch.setattr(orch, 'client', lambda token: httpx.AsyncClient(transport=httpx.MockTransport(handle)))
    result = await orch.rerun(prior.run_id, InternalRerunInput(user_id=prior.user_id,
        idea_text=created.idea_text, profile_version=1, reason='whatif'), 'version-key', SECRET)
    assert result.version == 2 and result.state == 'queued'
    assert journal.get(created.run_id).record.idea_text == created.idea_text
