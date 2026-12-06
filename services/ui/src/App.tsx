import { useEffect, useRef, useState, type FormEvent } from 'react';
import { api, ApiError, consumeEvents } from './api';
import type { StudentProfile } from './generated/StudentProfile';
import type { ProfileUpdate } from './generated/ProfileUpdate';
import type { LoginResponse } from './generated/LoginResponse';
import type { RunStart } from './generated/RunStart';
import type { RunRecord } from './generated/RunRecord';
import { VerdictCard } from './VerdictCard';
import { EvidencePanel } from './EvidencePanel';
import type { SearchResponse } from './generated/SearchResponse';
import type { DiscoverResponse } from './generated/DiscoverResponse';
import { progressMessage } from './progress';

const emptyProfile: ProfileUpdate = { skills: [], interests: [], hours_per_week: 10, weeks_available: 12, team_size: 1, compute: 'laptop', goal: 'course_project', expected_version: 0 };
const split = (text: string) => text.split(',').map((item) => item.trim()).filter(Boolean);
const terminal = (state: string) => ['completed', 'failed', 'cancelled'].includes(state);

export default function App() {
  const [token, setToken] = useState('');
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState(''); const [password, setPassword] = useState('');
  const [error, setError] = useState(''); const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState('');
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [editable, setEditable] = useState<ProfileUpdate>(emptyProfile);
  const [skills, setSkills] = useState(''); const [interests, setInterests] = useState('');
  const [title, setTitle] = useState(''); const [ideaText, setIdeaText] = useState('');
  const [discoverQuery, setDiscoverQuery] = useState('');
  const [discoverResult, setDiscoverResult] = useState<DiscoverResponse | null>(null);
  const [run, setRun] = useState<RunRecord | null>(null);
  const [history, setHistory] = useState<RunRecord[]>([]);
  const [events, setEvents] = useState<{ name: string; detail: string }[]>([]);
  const [retrieval, setRetrieval] = useState<SearchResponse | null>(null);
  const [retrievalError, setRetrievalError] = useState('');
  const [challengeResult, setChallengeResult] = useState('');
  const [whatifResult, setWhatifResult] = useState<{ reason?: string; suggestions?: { change: string }[] } | null>(null);
  const [clarificationAnswer, setClarificationAnswer] = useState('');
  const [revisedIdea, setRevisedIdea] = useState('');
  const [deepSearchResult, setDeepSearchResult] = useState('');
  const [streaming, setStreaming] = useState(false);
  const streamController = useRef<AbortController | null>(null);
  const lastEventId = useRef('');
  const submission = useRef({ signature: '', key: '' });

  useEffect(() => () => streamController.current?.abort(), []);

  function report(cause: unknown) {
    if (cause instanceof ApiError && cause.status === 401) {
      setToken(''); setProfile(null); streamController.current?.abort();
      setError('Your session has expired. Please log in again.');
    } else setError(cause instanceof Error ? cause.message : 'Something went wrong. Please try again.');
  }

  async function loadProfile(accessToken: string) {
    try {
      const saved = await api<StudentProfile>('/profile', accessToken);
      setProfile(saved); setEditable({ ...saved, expected_version: saved.profile_version });
      // Only explicit editable fields are sent later; user_id is never browser authority.
      setSkills(saved.skills.join(', ')); setInterests(saved.interests.join(', '));
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 404) { setProfile(null); setEditable(emptyProfile); }
      else throw cause;
    }
  }

  async function authenticate(event: FormEvent) {
    event.preventDefault(); setBusy('auth'); setError('');
    try {
      if (mode === 'register') await api('/auth/register', '', { method: 'POST', body: JSON.stringify({ email, password }) });
      const session = await api<LoginResponse>('/auth/login', '', { method: 'POST', body: JSON.stringify({ email, password }) });
      setToken(session.access_token); setPassword(''); setRun(null); setEvents([]);
      await loadProfile(session.access_token);
      setNotice(mode === 'register' ? 'Account created. Tell us about your skills and time.' : 'Welcome back. Your workspace is ready.');
    } catch (cause) { report(cause); } finally { setBusy(''); }
  }

  async function saveProfile(event: FormEvent) {
    event.preventDefault(); setBusy('profile'); setError(''); setNotice('');
    try {
      const payload: ProfileUpdate = { skills: split(skills), interests: split(interests), hours_per_week: editable.hours_per_week, weeks_available: editable.weeks_available, team_size: editable.team_size, compute: editable.compute, goal: editable.goal, expected_version: editable.expected_version };
      const saved = await api<StudentProfile>('/profile', token, { method: 'PUT', body: JSON.stringify(payload) });
      setProfile(saved); setEditable({ ...payload, expected_version: saved.profile_version });
      setNotice(`Profile saved as version ${saved.profile_version}.`);
    } catch (cause) { report(cause); } finally { setBusy(''); }
  }

  async function refresh(id: string, accessToken = token): Promise<RunRecord> {
    const current = await api<RunRecord>(`/runs/${encodeURIComponent(id)}`, accessToken);
    setRun(current); return current;
  }

  async function watch(id: string, accessToken = token) {
    streamController.current?.abort();
    const controller = new AbortController(); streamController.current = controller; setStreaming(true);
    try {
      const response = await fetch(`/api/runs/${encodeURIComponent(id)}/events`, { headers: { Authorization: `Bearer ${accessToken}`, ...(lastEventId.current ? { 'Last-Event-ID': lastEventId.current } : {}) }, signal: controller.signal });
      if (!response.ok) { const body = await response.json().catch(() => ({})); throw new ApiError(response.status, body.error?.message ?? 'Live progress is unavailable. Refresh the run status.'); }
      await consumeEvents(response, (name, data) => {
        if (name === 'evidence_ready') {
          void api<SearchResponse>(`/runs/${encodeURIComponent(id)}/evidence`, accessToken)
            .then(setRetrieval).catch(() => setRetrievalError('Evidence could not be loaded.'));
        }
        setEvents((previous) => [...previous.slice(-19), { name: name.replaceAll('_', ' '), detail: progressMessage(name, data) }]);
        if (['done', 'error', 'state', 'completed', 'verdict_ready'].includes(name)) void refresh(id, accessToken).catch(report);
      }, (id) => { lastEventId.current = id; });
      if (!controller.signal.aborted) await refresh(id, accessToken);
    } catch (cause) { if (!controller.signal.aborted) report(cause); }
    finally { if (streamController.current === controller) setStreaming(false); }
  }

  async function validate(event: FormEvent) {
    event.preventDefault(); if (!profile) return;
    setBusy('validate'); setError(''); setNotice('');
    const payload = { idea_text: ideaText, ...(title.trim() ? { title: title.trim() } : {}), profile_version: profile.profile_version };
    const signature = JSON.stringify(payload);
    if (signature !== submission.current.signature) submission.current = { signature, key: crypto.randomUUID() };
    try {
      const started = await api<RunStart>('/validate', token, { method: 'POST', headers: { 'Idempotency-Key': submission.current.key }, body: signature });
      lastEventId.current = ''; setEvents([]); setRetrieval(null); setRetrievalError(''); await refresh(started.run_id);
      void watch(started.run_id);
    } catch (cause) { report(cause); } finally { setBusy(''); }
  }

  function logout() { streamController.current?.abort(); setToken(''); setMode('login'); setProfile(null); setPassword(''); setRun(null); setError(''); setNotice(''); setEvents([]); setRetrieval(null); setRetrievalError(''); }

  async function discover(event: FormEvent) {
    event.preventDefault(); if (!profile) return;
    setBusy('discover'); setError('');
    try { setDiscoverResult(await api<DiscoverResponse>('/discover', token, { method: 'POST', body: JSON.stringify({ query: discoverQuery, profile_version: profile.profile_version }) })); }
    catch (cause) { report(cause); } finally { setBusy(''); }
  }

  async function loadHistory() {
    try { setHistory(await api<RunRecord[]>('/history', token)); }
    catch (cause) { report(cause); }
  }

  async function challengeFirstCitation() {
    if (!run || !retrieval?.results.length) return;
    const cited = retrieval.results[0].evidence;
    try {
      const result = await api<{ findings: { status: string; reason: string }[] }>(`/runs/${encodeURIComponent(run.run_id)}/challenge`, token, {
        method: 'POST', body: JSON.stringify({ text: cited.quote, evidence_ids: [cited.evidence_id] }),
      });
      setChallengeResult(`${result.findings[0].status}: ${result.findings[0].reason}`);
    } catch (cause) { report(cause); }
  }

  async function explainWhatIf() {
    if (!run) return;
    try { setWhatifResult(await api(`/runs/${encodeURIComponent(run.run_id)}/whatif`, token)); }
    catch (cause) { report(cause); }
  }

  async function revise(reason: 'clarification' | 'whatif') {
    if (!run || !profile) return;
    const text = reason === 'clarification'
      ? `${run.idea_text}\nClarification from the student: ${clarificationAnswer.trim()}`
      : revisedIdea.trim();
    if (!text || text.length > 10000) { setError('The revised idea must be between 1 and 10,000 characters.'); return; }
    setBusy(reason); setError('');
    try {
      const started = await api<RunStart>(`/runs/${encodeURIComponent(run.run_id)}/rerun`, token, {
        method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() },
        body: JSON.stringify({ idea_text: text, profile_version: profile.profile_version, reason }),
      });
      setIdeaText(text); setClarificationAnswer(''); setRevisedIdea('');
      await loadHistory(); await refresh(started.run_id);
      lastEventId.current = ''; setEvents([]); void watch(started.run_id);
    } catch (cause) { report(cause); } finally { setBusy(''); }
  }

  async function decideDeepSearch(approve: boolean) {
    if (!run) return;
    setBusy('deep-search'); setError('');
    try {
      const outcome = await api<{ approved: boolean; fetched: number; ingested: number; reason: string }>(
        `/runs/${encodeURIComponent(run.run_id)}/deep-search`, token,
        { method: 'POST', body: JSON.stringify({ approve, max_cards: 20 }) },
      );
      setDeepSearchResult(`${outcome.reason} Fetched ${outcome.fetched}; added or updated ${outcome.ingested}.`);
    } catch (cause) { report(cause); } finally { setBusy(''); }
  }

  const discoverPanel = <section className="card idea-card"><span className="eyebrow">DISCOVER</span><h2>Explore a problem</h2><form onSubmit={discover}><label>Niche or problem<input required maxLength={2000} value={discoverQuery} onChange={(event) => setDiscoverQuery(event.target.value)}/></label><button className="primary" disabled={!profile || !!busy}>Search evidence</button></form>{discoverResult && <div role="region" aria-label="Discovery results">{discoverResult.reason && <p>{discoverResult.reason}</p>}{discoverResult.proposals.map((idea) => <article key={idea.idea_id}><p>{idea.rank}. {idea.text}</p><strong>{idea.verdict?.verdict ?? "Verdict pending"}</strong><small>{idea.verdict?.reason ?? idea.reason}</small><ul>{idea.evidence_ids.map((id) => { const source = discoverResult.evidence?.find((item) => item.evidence_id === id); return <li key={id}>{source ? <a href={source.url} target="_blank" rel="noopener noreferrer">{source.source}: {source.quote.slice(0, 180)}</a> : id}</li>; })}</ul><button className="secondary" onClick={() => setIdeaText(idea.text)}>Validate this idea</button></article>)}{discoverResult.rejected.length > 0 && <details><summary>Rejected candidates</summary>{discoverResult.rejected.map((item) => <p key={item.idea_id}>{item.reason}</p>)}</details>}</div>}</section>;

  const revisionPanel = run?.result && profile && <section className="card"><h3>Clarify or revise this result</h3><p>Answers create a new idea version and rerun evidence search, all six validators and the verdict engine. The verdict may remain insufficient when scoring evidence is unavailable.</p><label>What specific user, problem or evidence detail should be added?<textarea value={clarificationAnswer} maxLength={4000} onChange={(event) => setClarificationAnswer(event.target.value)}/></label><button className="secondary" disabled={!!busy || !clarificationAnswer.trim()} onClick={() => void revise('clarification')}>Answer and rerun</button><label>Apply a changed idea for a what-if rerun<textarea value={revisedIdea} maxLength={10000} onChange={(event) => setRevisedIdea(event.target.value)}/></label><button className="secondary" disabled={!!busy || !revisedIdea.trim()} onClick={() => void revise('whatif')}>Apply as next version</button><p>Current version: {run.version}. Open History to compare versions.</p></section>;
  const approvalPanel = run?.state === 'completed' && <section className="card"><h3>Optional deeper search</h3><p>One GitHub source batch, up to 20 cards, uses API quota and local processing. No paid model call. Your choice is stored and cannot be changed for this run.</p><button className="secondary" disabled={!!busy} onClick={() => void decideDeepSearch(true)}>Approve one batch</button><button className="secondary" disabled={!!busy} onClick={() => void decideDeepSearch(false)}>Decline</button>{deepSearchResult && <p role="status">{deepSearchResult}</p>}</section>;

  return <div className="app-shell">
    <header className="topbar"><a className="brand" href="/" aria-label="Idea Lab home"><span className="brand-icon">i</span><span>idea<span className="brand-light">lab</span><small>GO / NO-GO</small></span></a><div className="topbar-right"><span className="workspace-tag">Student workspace</span>{token && <button className="text-button" onClick={logout}>Log out</button>}</div></header>
    <main>
      <div className="intro"><span className="eyebrow">FROM A FIRST THOUGHT TO A CLEARER DECISION</span><h1>Make room for a<br/><em>worthwhile idea.</em></h1><p>Bring your skills, your time and a problem you care about.<br className="desktop-break"/> Let evidence guide what comes next.</p></div>
      {error && <div className="alert error" role="alert">{error}</div>}
      {notice && <div className="alert notice" role="status">{notice}</div>}
      {!token ? <div className="welcome-grid"><section className="card auth-card"><span className="eyebrow">YOUR NEXT PROJECT STARTS HERE</span><h2>{mode === 'login' ? 'Welcome back.' : 'Create your workspace.'}</h2><p className="muted">Save a profile and explore your own project ideas.</p><div className="tabs" role="group" aria-label="Account action"><button className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setError(''); }}>Log in</button><button className={mode === 'register' ? 'active' : ''} onClick={() => { setMode('register'); setError(''); }}>Register</button></div><form onSubmit={authenticate}><label>Email address<input type="email" autoComplete="email" value={email} required maxLength={254} onChange={(event) => setEmail(event.target.value)}/></label><label>Password<input type="password" autoComplete={mode === 'register' ? 'new-password' : 'current-password'} value={password} required minLength={12} maxLength={128} onChange={(event) => setPassword(event.target.value)}/></label><small>Use 12 or more characters.</small><button className="primary" disabled={!!busy}>{busy === 'auth' ? 'Opening workspace...' : mode === 'login' ? 'Open workspace' : 'Create account'}</button></form></section><aside className="welcome-note"><div className="orbit-art" aria-hidden="true"><span className="orbit one"/><span className="orbit two"/><span className="idea-mark">idea</span><span className="orbit-label">A little clarity goes a long way.</span></div><h2>Your context matters.</h2><p>A promising project should fit the person building it. Start with your goals, skills and available time.</p><p className="honesty-note">When evidence is missing, the verdict should say so. No invented scores. No false certainty.</p></aside></div> : <div className="workspace-grid">
        <aside className="profile-panel card"><div className="section-top"><span className="eyebrow">YOUR STARTING POINT</span><span className="pill">{profile ? `v${profile.profile_version}` : 'Unsaved'}</span></div><h2>Builder profile</h2><p className="muted">A project needs to fit your life.</p><form onSubmit={saveProfile}><label>Skills<input value={skills} placeholder="Python, React, design" maxLength={2000} onChange={(event) => setSkills(event.target.value)}/></label><small>Separate skills with commas.</small><label>Interests<input value={interests} placeholder="Education, developer tools" maxLength={2000} onChange={(event) => setInterests(event.target.value)}/></label><div className="form-row"><label>Hours / week<input type="number" min="0" max="168" step="0.5" required value={editable.hours_per_week} onChange={(event) => setEditable({ ...editable, hours_per_week: Number(event.target.value) })}/></label><label>Weeks available<input type="number" min="1" max="520" step="1" required value={editable.weeks_available} onChange={(event) => setEditable({ ...editable, weeks_available: Number(event.target.value) })}/></label></div><small>Weekly hours are per team member.</small><label>Team size<input type="number" min="1" max="100" step="1" required value={editable.team_size} onChange={(event) => setEditable({ ...editable, team_size: Number(event.target.value) })}/></label><label>Available compute<select value={editable.compute} onChange={(event) => setEditable({ ...editable, compute: event.target.value as ProfileUpdate['compute'] })}><option value="laptop">Laptop</option><option value="free_gpu">Free GPU</option><option value="paid">Paid compute</option></select></label><label>Project goal<select value={editable.goal} onChange={(event) => setEditable({ ...editable, goal: event.target.value as ProfileUpdate['goal'] })}><option value="course_project">Course project</option><option value="portfolio">Portfolio</option><option value="startup">Startup</option></select></label><button className="primary" disabled={!!busy}>{busy === 'profile' ? 'Saving...' : 'Save profile'}</button><button type="button" className="text-button" disabled={!!busy} onClick={() => { setError(''); void loadProfile(token).then(() => setNotice('Latest profile loaded.')).catch(report); }}>Reload profile</button></form></aside>
        <div className="main-panel">{discoverPanel}<section className="card"><h2>History and comparison</h2><button className="secondary" onClick={() => void loadHistory()}>Load my runs</button>{history.map((item) => <article key={item.run_id}><strong>{item.title}</strong> — {item.state} — {item.result?.verdict ?? "No verdict"}<button className="text-button" onClick={() => void refresh(item.run_id).catch(report)}>Open</button></article>)}{history.length >= 2 && <div><p>Compare: {history[0].result?.verdict ?? "Pending"} versus {history[1].result?.verdict ?? "Pending"}.</p>{history[0].result?.scores.map((score, index) => <p key={score.dimension}>{score.dimension}: {score.status === "scored" ? score.score : "abstained"} versus {history[1].result?.scores[index]?.status === "scored" ? history[1].result.scores[index].score : "abstained"}</p>)}</div>}</section><section className="card idea-card"><div className="section-top"><span className="eyebrow">PUT AN IDEA ON THE TABLE</span><span className="pill subtle">Validate</span></div><h2>What would you build?</h2><p className="muted">Describe the problem, who it affects and your proposed solution.</p><form onSubmit={validate}><label>Idea title <span className="optional">(optional)</span><input value={title} maxLength={256} placeholder="A short name for your idea" onChange={(event) => setTitle(event.target.value)}/></label><label>Your idea<textarea value={ideaText} required maxLength={10000} rows={5} placeholder="I want to help..." onChange={(event) => setIdeaText(event.target.value)}/></label><div className="idea-footer"><small>{profile ? `Uses saved profile v${profile.profile_version}.` : 'Save your profile before starting.'}</small><button className="primary" disabled={!profile || !!busy || streaming}>{busy === 'validate' ? 'Starting run...' : 'Validate idea'}</button></div></form></section>
          {run && <section className="card progress-card" aria-labelledby="progress-title"><div className="section-top"><span className="eyebrow">RUN PROGRESS</span><span className="pill">{run.state.replaceAll('_', ' ')}</span></div><h2 id="progress-title">{run.title}</h2><p className="muted">{streaming ? 'Connected to live progress.' : terminal(run.state) ? 'Run has reached a terminal state.' : 'Refresh or reconnect for the latest status.'}</p>{run.error && <p role="alert" className="error-text">{run.error.message}</p>}{events.length > 0 && <ol className="event-list">{events.map((event, index) => <li key={index}><strong>{event.name}</strong><p>{event.detail}</p></li>)}</ol>}<div className="button-row"><button className="secondary" onClick={() => void refresh(run.run_id).catch(report)}>Refresh status</button>{!streaming && !terminal(run.state) && <button className="secondary" onClick={() => void watch(run.run_id)}>Reconnect progress</button>}</div><small>Run {run.run_id}</small></section>}
          {run?.result && <><VerdictCard result={run.result}/><section className="card"><h3>What would make this GO?</h3><button className="secondary" onClick={() => void explainWhatIf()}>Ask the verdict engine</button>{whatifResult && <><p>{whatifResult.reason}</p>{whatifResult.suggestions?.map((item, index) => <p key={index}>{item.change}</p>)}</>}</section></>}
          {revisionPanel}{approvalPanel}{retrievalError && <p role="status">{retrievalError}</p>}
          {retrieval && <><EvidencePanel retrieval={retrieval}/><button className="secondary" onClick={() => void challengeFirstCitation()} disabled={!retrieval.results.length}>Challenge first citation</button>{challengeResult && <p role="status">{challengeResult}</p>}</>}
          {!run && <div className="empty-state"><span className="empty-symbol" aria-hidden="true">+</span><h3>A clear decision starts with a question.</h3><p>Your run status and returned verdict will appear here.</p></div>}
        </div>
      </div>}
    </main><footer><span>Idea Lab</span><p>Decision support for the projects you care about.</p><span>Built around evidence.</span></footer>
  </div>;
}
