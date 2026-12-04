import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { VerdictCard } from './VerdictCard';
import type { VerdictResult } from './generated/VerdictResult';
import requestFixture from '../../../tests/schemas/fixtures/abstained.json';
import completeFixture from '../../../tests/schemas/fixtures/complete.json';

// Test doubles only: no real backend or verdict-engine integration is claimed.
const profile = requestFixture.profile;
const result = {
  idea_id: 'idea_ui_test', run_id: 'run_ui_test', version: 1, verdict: 'INSUFFICIENT_EVIDENCE', stability: null, score: null, confidence: null,
  gates: { evidence: 'fail', feasibility: 'unknown', risk: 'unknown', duplicate: 'unknown' },
  gate_reasons: { evidence: 'Test-only missing corpus', feasibility: 'Unknown effort', risk: 'Unknown risk', duplicate: 'No competition check' },
  weights: requestFixture.config.weights, thresholds: requestFixture.config.thresholds, scores: requestFixture.scores,
  weakest_dimension: null, what_would_make_go: [], sensitivity: { runs: 0, flipped: 0, scenarios: [], reason: 'Test-only abstentions' },
  versions: { engine: 'test-v1', rubrics: 'test-v1', profile_weights: 'test-v1' }, missing_evidence: ['Test-only missing corpus'], reason: 'Not enough evidence for this test fixture.',
} as unknown as VerdictResult;
const run = { run_id: result.run_id, user_id: profile.user_id, idea_id: result.idea_id, version: 1, idea_text: 'Test idea', title: 'Test title', profile, state: 'completed', result, error: null, created_at: '2026-12-04T12:00:00Z', updated_at: '2026-12-04T12:00:00Z' };
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
afterEach(() => vi.unstubAllGlobals());

async function fillLogin() {
  await userEvent.type(screen.getByLabelText('Email address'), 'test@example.com');
  await userEvent.type(screen.getByLabelText('Password'), 'test-only-long-password');
}

describe('student workspace', () => {
  it('shows only initial account actions, no fabricated results', () => {
    render(<App/>);
    expect(screen.getByRole('button', { name: 'Register' })).toBeInTheDocument();
    expect(screen.queryByText('INSUFFICIENT EVIDENCE')).not.toBeInTheDocument();
    expect(screen.queryByText('Discover results')).not.toBeInTheDocument();
  });

  it('registers, saves a versioned profile and renders the returned abstention', async () => {
    const calls: { path: string; init: RequestInit | undefined }[] = [];
    let saved = false;
    vi.stubGlobal('fetch', vi.fn(async (path: string, init?: RequestInit) => {
      calls.push({ path, init });
      if (path === '/api/auth/register') return json({ user_id: profile.user_id }, 201);
      if (path === '/api/auth/login') return json({ access_token: 'test-only-session', token_type: 'bearer', expires_in: 3600 });
      if (path === '/api/profile' && init?.method === 'PUT') { saved = true; return json(profile); }
      if (path === '/api/profile') return saved ? json(profile) : json({ error: { message: 'Create a profile first' } }, 404);
      if (path === '/api/validate') return json({ run_id: run.run_id, idea_id: run.idea_id, version: 1, state: 'queued' }, 202);
      if (path.endsWith('/events')) return new Response('id: 1\nevent: done\ndata: {"state":"completed"}\n\n', { headers: { 'Content-Type': 'text/event-stream' } });
      if (path === '/api/runs/run_ui_test') return json(run);
      throw new Error('Unexpected test request ' + path);
    }));
    render(<App/>);
    await userEvent.click(screen.getByRole('button', { name: 'Register' }));
    await fillLogin();
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('heading', { name: 'Builder profile' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Validate idea' })).toBeDisabled();
    await userEvent.type(screen.getByLabelText('Skills'), 'python, react');
    await userEvent.click(screen.getByRole('button', { name: 'Save profile' }));
    await screen.findByText('Profile saved as version 1.');
    const update = JSON.parse(String(calls.find((call) => call.init?.method === 'PUT')?.init?.body));
    expect(update.expected_version).toBe(0); expect(update).not.toHaveProperty('user_id');
    await userEvent.type(screen.getByLabelText('Your idea'), 'A test-only project idea');
    await userEvent.click(screen.getByRole('button', { name: 'Validate idea' }));
    expect(await screen.findByRole('heading', { name: 'INSUFFICIENT EVIDENCE' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What is missing' })).toBeInTheDocument();
    expect(screen.getAllByText('Abstained')).toHaveLength(6);
    const validation = calls.find((call) => call.path === '/api/validate');
    expect(JSON.parse(String(validation?.init?.body))).not.toHaveProperty('user_id');
    expect(validation?.init?.headers).toHaveProperty('Idempotency-Key');
    await userEvent.click(screen.getByRole('button', { name: 'Log out' }));
    expect(screen.getByRole('button', { name: 'Open workspace' })).toBeInTheDocument();
  });

  it('handles authentication expiry without leaving a usable session', async () => {
    vi.stubGlobal('fetch', vi.fn(async (path: string) => path.endsWith('/auth/login') ? json({ access_token: 'expired-test', token_type: 'bearer', expires_in: 60 }) : json({ error: { message: 'Expired' } }, 401)));
    render(<App/>); await fillLogin();
    await userEvent.click(screen.getByRole('button', { name: 'Open workspace' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('session has expired');
    expect(screen.queryByRole('heading', { name: 'Builder profile' })).not.toBeInTheDocument();
  });

  it('shows actual service errors and permits retry', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json({ error: { message: 'Required service is unavailable' } }, 503)));
    render(<App/>); await fillLogin();
    await userEvent.click(screen.getByRole('button', { name: 'Open workspace' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Required service is unavailable');
    await waitFor(() => expect(screen.getByRole('button', { name: 'Open workspace' })).toBeEnabled());
  });

  it('never displays missing aggregate scores as zero', () => {
    render(<VerdictCard result={result}/>);
    expect(screen.getAllByText('Unavailable')).toHaveLength(2);
    expect(screen.getByText('Not calculated')).toBeInTheDocument();
    expect(screen.queryByText('0 / 100')).not.toBeInTheDocument();
  });

  it('displays numerical aggregates only when returned', () => {
    render(<VerdictCard result={{ ...result, verdict: 'GO', score: 70.5, confidence: .74, stability: 'BORDERLINE', scores: completeFixture.scores as unknown as VerdictResult['scores'], weakest_dimension: 'competition', missing_evidence: [] }}/>);
    expect(screen.getByText('70.5 / 100')).toBeInTheDocument();
    expect(screen.getByText('74%')).toBeInTheDocument();

  });
});
