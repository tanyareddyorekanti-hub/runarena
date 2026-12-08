import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { api, starterFor } from './api';

const Icon = ({ name, size = 18, stroke = 1.8 }) => {
  const paths = {
    logo: <><path d="M5 5.5 12 2l7 3.5v13L12 22l-7-3.5z"/><path d="m8.5 9 3.5-2 3.5 2v6L12 17l-3.5-2z"/><path d="m5 5.5 3.5 3.5M19 5.5 15.5 9M5 18.5 8.5 15M19 18.5 15.5 15"/></>,
    search: <><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></>,
    code: <><path d="m8 8-4 4 4 4M16 8l4 4-4 4M14 5l-4 14"/></>,
    chevron: <path d="m7 10 5 5 5-5"/>,
    check: <path d="m5 12 4.2 4.2L19 6.5"/>,
    clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    play: <path d="m8 5 11 7-11 7z"/>,
    terminal: <><path d="m4 7 5 5-5 5M12 17h8"/><path d="M3 3h18v18H3z"/></>,
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h8"/></>,
    history: <><path d="M3 12a9 9 0 1 0 2.6-6.4L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/></>,
    user: <><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3"/><path d="M12 3h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"/></>,
    refresh: <><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.6 9A7 7 0 0 1 18 6l2 1M4 17l2 1a7 7 0 0 0 12.4-3"/></>,
    close: <path d="m6 6 12 12M18 6 6 18"/>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11"/><path d="m9 12 2 2 4-4"/></>,
    zap: <path d="m13 2-3 8h7l-6 12 1-9H5z"/>,
    arrow: <path d="M5 12h14m-6-6 6 6-6 6"/>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.code}</svg>;
};

function AuthModal({ mode, setMode, onClose, onAuth }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const submit = async (event) => {
    event.preventDefault(); setBusy(true); setError('');
    try {
      const result = await api(`/api/auth/${mode}`, { method: 'POST', body: JSON.stringify({ username, password }) });
      onAuth(result); onClose();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };
  return <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
    <section className="auth-modal">
      <button className="icon-button modal-close" onClick={onClose} aria-label="Close"><Icon name="close" /></button>
      <div className="modal-mark"><Icon name="logo" size={27} /></div>
      <div className="eyebrow">YOUR NEXT ACCEPTED SUBMISSION</div>
      <h2>{mode === 'register' ? 'Create your account' : 'Welcome back'}</h2>
      <p className="muted">{mode === 'register' ? 'Save your progress and keep every attempt in one place.' : 'Pick up where your last session ended.'}</p>
      <form onSubmit={submit} className="auth-form">
        <label>Username<input autoFocus autoComplete="username" value={username} onChange={e => setUsername(e.target.value)} placeholder="e.g. codepilot" minLength={3} maxLength={24} required /></label>
        <label>Password<input autoComplete={mode === 'register' ? 'new-password' : 'current-password'} type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder={mode === 'register' ? 'At least 10 characters' : 'Your password'} minLength={mode === 'register' ? 10 : 1} required /></label>
        {error && <div className="inline-error">{error}</div>}
        <button className="primary-button full-button" disabled={busy}>{busy ? <span className="spinner" /> : mode === 'register' ? 'Create account' : 'Sign in'} <Icon name="arrow" size={16} /></button>
      </form>
      <div className="auth-switch">{mode === 'register' ? 'Already have an account?' : 'New to RunArena?'} <button onClick={() => { setMode(mode === 'register' ? 'login' : 'register'); setError(''); }}>{mode === 'register' ? 'Sign in' : 'Create account'}</button></div>
    </section>
  </div>;
}

function ResultPanel({ submission, onDismiss }) {
  if (!submission) return <div className="result-empty"><div className="result-icon"><Icon name="terminal" size={21} /></div><div><strong>Ready when you are</strong><span>Submit your code to see the judge result here.</span></div></div>;
  const pending = submission.status === 'queued' || submission.status === 'running';
  const accepted = submission.verdict === 'Accepted';
  return <div className="result-panel">
    <div className="result-head">
      <div className="result-title"><span className={`result-indicator ${pending ? 'is-pending' : accepted ? 'is-good' : 'is-bad'}`}>{pending ? <span className="pulse-dot" /> : <Icon name={accepted ? 'check' : 'close'} size={13} />}</span><strong>{pending ? (submission.status === 'queued' ? 'In queue' : 'Judging…') : submission.verdict}</strong></div>
      <button className="quiet-button" onClick={onDismiss}>Clear</button>
    </div>
    {pending ? <div className="judge-progress"><div className="progress-track"><div className="progress-fill" /></div><p>{submission.status === 'queued' ? 'Your submission is waiting for an available judge.' : 'Your code is running inside an isolated container.'}</p></div> : <>
      <div className="result-stats"><div><strong>{submission.passed_count}/{submission.total_count}</strong><span>Test cases passed</span></div><div><strong>{submission.runtime_ms ?? '—'}<small> ms</small></strong><span>Judge time</span></div></div>
      {submission.error && <pre className="result-output error-output">{submission.error}</pre>}
      {submission.verdict !== 'Accepted' && submission.output && <><div className="output-label">PROGRAM OUTPUT</div><pre className="result-output">{submission.output}</pre></>}
      {accepted && <div className="accepted-note"><Icon name="shield" size={16} /> All hidden test cases passed. Nice work.</div>}
    </>}
  </div>;
}

function App() {
  const [problems, setProblems] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState('two-sum');
  const [problem, setProblem] = useState(null);
  const [search, setSearch] = useState('');
  const [difficulty, setDifficulty] = useState('All');
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState(() => starterFor('two-sum', 'python'));
  const [token, setToken] = useState(() => sessionStorage.getItem('runarena_token'));
  const [user, setUser] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [authMode, setAuthMode] = useState('login');
  const [submission, setSubmission] = useState(null);
  const [history, setHistory] = useState([]);
  const [activeTab, setActiveTab] = useState('description');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState('');
  const editorRef = useRef(null);

  const loadProblems = useCallback(async () => {
    const query = new URLSearchParams();
    if (search.trim()) query.set('search', search.trim());
    if (difficulty !== 'All') query.set('difficulty', difficulty);
    try {
      const data = await api(`/api/problems?${query.toString()}`);
      setProblems(data.items);
      if (data.items.length && !data.items.some(p => p.slug === selectedSlug)) setSelectedSlug(data.items[0].slug);
    } catch (err) { setNotice(err.message); }
  }, [search, difficulty, selectedSlug]);

  useEffect(() => { loadProblems(); }, [loadProblems]);

  useEffect(() => {
    let live = true;
    setLoading(true);
    api(`/api/problems/${selectedSlug}`).then(p => { if (live) { setProblem(p); setCode(starterFor(p.slug, language)); } }).catch(err => setNotice(err.message)).finally(() => { if (live) setLoading(false); });
    setSubmission(null);
    return () => { live = false; };
  }, [selectedSlug]);

  useEffect(() => {
    if (!token) { setUser(null); return; }
    let live = true;
    api('/api/auth/me', {}, token).then(data => { if (live) setUser(data); }).catch(() => { sessionStorage.removeItem('runarena_token'); setToken(null); }).finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  const loadHistory = useCallback(async () => {
    if (!token) { setHistory([]); return; }
    try { const data = await api('/api/submissions?limit=12', {}, token); setHistory(data.items); }
    catch (err) { setNotice(err.message); }
  }, [token]);
  useEffect(() => { loadHistory(); }, [loadHistory]);

  useEffect(() => {
    if (!submission?.id || !['queued', 'running'].includes(submission.status) || !token) return undefined;
    const timer = window.setInterval(async () => {
      try {
        const next = await api(`/api/submissions/${submission.id}`, {}, token);
        setSubmission(next);
        if (!['queued', 'running'].includes(next.status)) loadHistory();
      } catch (err) { setNotice(err.message); }
    }, 1200);
    return () => window.clearInterval(timer);
  }, [submission?.id, submission?.status, token, loadHistory]);

  const filteredCount = problems.length;
  const acceptRate = useMemo(() => {
    if (!history.length) return '—';
    const done = history.filter(h => h.status === 'finished');
    if (!done.length) return '—';
    return `${Math.round(done.filter(h => h.verdict === 'Accepted').length / done.length * 100)}%`;
  }, [history]);

  const chooseProblem = (slug) => { setSelectedSlug(slug); setActiveTab('description'); };
  const changeLanguage = (next) => { setLanguage(next); setCode(starterFor(problem?.slug || 'two-sum', next)); setSubmission(null); };
  const submitCode = async () => {
    if (!problem || submitting) return;
    if (!token) { setAuthMode('login'); setAuthOpen(true); return; }
    setSubmitting(true); setNotice('');
    try {
      const created = await api('/api/submissions', { method: 'POST', body: JSON.stringify({ problem_slug: problem.slug, language, source_code: code }) }, token);
      setSubmission({ ...created, verdict: null, passed_count: 0, total_count: 0 });
      loadHistory();
    } catch (err) { setNotice(err.message); }
    finally { setSubmitting(false); }
  };

  const onEditorKeyDown = (event) => {
    if (event.key === 'Tab') {
      event.preventDefault();
      const area = event.currentTarget;
      const start = area.selectionStart, end = area.selectionEnd;
      setCode(code.slice(0, start) + '    ' + code.slice(end));
      requestAnimationFrame(() => { area.selectionStart = area.selectionEnd = start + 4; });
    }
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') { event.preventDefault(); submitCode(); }
  };

  const handleAuth = (result) => {
    sessionStorage.setItem('runarena_token', result.access_token);
    setToken(result.access_token); setUser(result.user); loadHistory();
  };
  const signOut = () => { sessionStorage.removeItem('runarena_token'); setToken(null); setUser(null); setHistory([]); setSubmission(null); };
  const lines = code.split('\n').length;

  return <div className="app-shell">
    <header className="topbar">
      <a className="brand" href="#top" aria-label="RunArena home"><span className="brand-icon"><Icon name="logo" size={25} /></span><span>run<span className="brand-accent">arena</span><small>CODE EVALUATION</small></span></a>
      <div className="topbar-center"><span className="live-dot" /> JUDGE SYSTEM <span className="topbar-divider">/</span> <span className="topbar-muted">ONLINE</span></div>
      <div className="topbar-actions">
        {user ? <><span className="user-chip"><span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span>{user.username}</span><button className="icon-button" title="Sign out" onClick={signOut}><Icon name="logout" /></button></> : <><button className="text-button" onClick={() => { setAuthMode('login'); setAuthOpen(true); }}>Sign in</button><button className="primary-button nav-cta" onClick={() => { setAuthMode('register'); setAuthOpen(true); }}>Get started <Icon name="arrow" size={15} /></button></>}
      </div>
    </header>

    <main className="main-layout" id="top">
      <section className="welcome-strip">
        <div><div className="eyebrow"><span className="eyebrow-line" /> THE DEVELOPER ARENA</div><h1>Think it. <span>Code it.</span> Prove it.</h1><p>Sharpen your logic, challenge the edge cases, and earn your accepted verdict.</p></div>
        <div className="welcome-metrics"><div><strong>{String(problems.length).padStart(2, '0')}</strong><span>CHALLENGES</span></div><i /><div><strong>{acceptRate}</strong><span>YOUR ACCEPT RATE</span></div><i /><div className="secure-metric"><Icon name="shield" size={17} /><span>ISOLATED<br/>EXECUTION</span></div></div>
        <div className="hero-orbit orbit-one" /><div className="hero-orbit orbit-two" />
      </section>

      <section className="workspace-heading"><div><div className="eyebrow">WORKSPACE <span className="heading-slash">/</span> PROBLEM SET</div><h2>Practice arena</h2></div><div className="workspace-hint"><kbd>Ctrl</kbd> <span>+</span> <kbd>Enter</kbd> <span>to submit</span></div></section>

      <section className="workspace-grid">
        <aside className="problem-sidebar panel">
          <div className="sidebar-head"><div><span className="section-kicker">LIBRARY</span><h3>Challenges <span className="count-badge">{filteredCount}</span></h3></div><button className="icon-button small" title="Refresh" onClick={loadProblems}><Icon name="refresh" size={16} /></button></div>
          <div className="search-box"><Icon name="search" size={16} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search problems..." /></div>
          <div className="filter-row">{['All', 'Easy', 'Medium', 'Hard'].map(d => <button key={d} className={`filter-chip ${difficulty === d ? 'selected' : ''}`} onClick={() => setDifficulty(d)}>{d}</button>)}</div>
          <div className="problem-list">
            {problems.map((p, i) => <button key={p.slug} className={`problem-row ${selectedSlug === p.slug ? 'active' : ''}`} onClick={() => chooseProblem(p.slug)}>
              <span className="problem-index">{String(i + 1).padStart(2, '0')}</span><span className="problem-row-main"><strong>{p.title}</strong><small>{p.category}</small></span><span className={`difficulty-dot ${p.difficulty.toLowerCase()}`} title={p.difficulty} /><span className={`row-difficulty ${p.difficulty.toLowerCase()}`}>{p.difficulty}</span>
            </button>)}
            {!problems.length && <div className="no-results"><Icon name="search" size={22} /><span>No challenges match that search.</span><button onClick={() => { setSearch(''); setDifficulty('All'); }}>Clear filters</button></div>}
          </div>
          <div className="sidebar-footer"><span className="tiny-shield"><Icon name="shield" size={14} /></span><div><strong>Sandbox protected</strong><span>Every run gets a fresh container.</span></div></div>
        </aside>

        <section className="problem-column panel">
          {loading && !problem ? <div className="loading-state"><span className="spinner" /> Loading challenge</div> : problem ? <>
            <div className="problem-meta"><span className={`difficulty-pill ${problem.difficulty.toLowerCase()}`}>{problem.difficulty}</span><span className="category-label">{problem.category}</span><span className="meta-spacer" /><span className="limit-chip"><Icon name="clock" size={13} /> {problem.time_limit_ms} ms</span><span className="limit-chip"><Icon name="zap" size={13} /> {problem.memory_limit_mb} MB</span></div>
            <div className="problem-title-line"><div><h2>{problem.title}</h2><div className="tag-list">{problem.tags.map(tag => <span key={tag}>{tag}</span>)}</div></div><span className="problem-id">#{problem.id.toUpperCase().replaceAll('-', '-')}</span></div>
            <div className="problem-tabs"><button className={activeTab === 'description' ? 'active' : ''} onClick={() => setActiveTab('description')}><Icon name="file" size={15} /> Description</button><button className={activeTab === 'submissions' ? 'active' : ''} onClick={() => setActiveTab('submissions')}><Icon name="history" size={15} /> Submissions</button></div>
            {activeTab === 'description' ? <div className="problem-content">
              <p className="statement">{problem.description.split(/(\*\*.*?\*\*|`.*?`)/g).map((part, i) => part.startsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> : part.startsWith('`') ? <code key={i}>{part.slice(1, -1)}</code> : part)}</p>
              <div className="content-block"><h4>INPUT FORMAT</h4><p>{problem.input_format}</p></div>
              <div className="content-block"><h4>OUTPUT FORMAT</h4><p>{problem.output_format}</p></div>
              <div className="content-block"><h4>CONSTRAINTS</h4><ul>{problem.constraints.map(c => <li key={c}>{c}</li>)}</ul></div>
              <div className="content-block example-block"><h4>EXAMPLE 01 <span className="example-label">SAMPLE CASE</span></h4><div className="example-grid"><div><span className="example-caption">INPUT</span><pre>{problem.examples[0]?.input}</pre></div><div><span className="example-caption">OUTPUT</span><pre>{problem.examples[0]?.output}</pre></div></div>{problem.examples[0]?.explanation && <p className="explanation"><strong>Explanation:</strong> {problem.examples[0].explanation}</p>}</div>
            </div> : <div className="history-list in-problem-history">{history.filter(h => h.problem_id === problem.id).length ? history.filter(h => h.problem_id === problem.id).map(item => <div className="history-row" key={item.id}><span className={`history-verdict ${item.verdict === 'Accepted' ? 'accepted' : item.status !== 'finished' ? 'pending' : 'rejected'}`}>{item.status === 'finished' ? item.verdict : item.status}</span><span>{item.language.toUpperCase()}</span><time>{new Date(item.created_at).toLocaleString()}</time></div>) : <div className="no-results"><Icon name="history" size={22} /><span>No submissions for this challenge yet.</span></div>}</div>}
          </> : <div className="loading-state">Choose a challenge to begin.</div>}
        </section>

        <section className="editor-column panel">
          <div className="editor-topline"><div><span className="section-kicker">CODE EDITOR</span><h3>Solution <span className="unsaved-dot" title="Local draft" /></h3></div><button className="quiet-button reset-button" onClick={() => { setCode(starterFor(problem?.slug || 'two-sum', language)); setSubmission(null); }}> <Icon name="refresh" size={14} /> Reset</button></div>
          <div className="editor-toolbar"><div className="language-select-wrap"><Icon name="code" size={16} /><select value={language} onChange={e => changeLanguage(e.target.value)} aria-label="Programming language"><option value="python">Python 3.12</option><option value="cpp">C++ 20</option><option value="java">Java 17</option></select><Icon name="chevron" size={13} /></div><span className="editor-status"><span className="live-dot" /> LOCAL DRAFT</span></div>
          <div className="code-editor" ref={editorRef}><div className="line-numbers" aria-hidden="true">{Array.from({ length: lines }, (_, i) => <span key={i}>{i + 1}</span>)}</div><textarea spellCheck="false" autoCapitalize="off" autoCorrect="off" value={code} onChange={e => setCode(e.target.value)} onKeyDown={onEditorKeyDown} aria-label="Source code editor" /></div>
          <div className="editor-bottomline"><span>{code.length.toLocaleString()} characters</span><span>{language === 'python' ? 'Python 3.12' : language === 'cpp' ? 'GNU C++20' : 'OpenJDK 17'}</span></div>
          <div className="submit-area"><div className="submit-note"><Icon name="shield" size={15} /><span>Runs in an isolated, network-disabled container.</span></div><button className="submit-button" onClick={submitCode} disabled={submitting || !problem || !code.trim()}>{submitting ? <span className="spinner" /> : <Icon name="play" size={16} />} {submitting ? 'Sending…' : 'Submit solution'} <span className="submit-arrow"><Icon name="arrow" size={15} /></span></button></div>
          <div className="results-wrap"><div className="results-top"><span className="section-kicker">JUDGE OUTPUT</span><span className="results-live"><span className="live-dot" /> LIVE</span></div><ResultPanel submission={submission} onDismiss={() => setSubmission(null)} /></div>
        </section>
      </section>

      <section className="bottom-status"><div><span className="status-led" /> ALL SYSTEMS OPERATIONAL</div><div><span>RUNARENA</span><span className="status-separator">·</span><span>BUILT FOR THE NEXT GENERATION OF PROBLEM SOLVERS</span></div><div>v1.0.0 <span className="status-separator">·</span> <a href="https://github.com/" target="_blank" rel="noreferrer">GITHUB <Icon name="arrow" size={11} /></a></div></section>
    </main>

    {notice && <div className="toast" role="status"><span>{notice}</span><button onClick={() => setNotice('')}><Icon name="close" size={15} /></button></div>}
    {authOpen && <AuthModal mode={authMode} setMode={setAuthMode} onClose={() => setAuthOpen(false)} onAuth={handleAuth} />}
  </div>;
}

export default App;
