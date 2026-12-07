import React, { useEffect, useState } from 'react';
import { request } from '../api.js';
import useTask from '../hooks/useTask.js';
import Brand from '../components/Brand.jsx';

const CREDENTIALS_MESSAGE = 'Check your email and password, then try again.';
const TOO_MANY_MESSAGE = 'Too many attempts. Please wait a minute and try again.';

function FieldError({ message }) {
  if (!message) return null;
  return (
    <p className="field-error" role="alert">
      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none"
           stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="9" /><path d="M12 7.5v5.5M12 16.5h.01" />
      </svg>
      <span>{message}</span>
    </p>
  );
}

export default function Auth({ onLogin, onBack, mode }) {
  const [register, setRegister] = useState(mode === 'register');
  const [signup, setSignup] = useState('loading');
  const [attempt, setAttempt] = useState(0);
  const [invalid, setInvalid] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const task = useTask();

  useEffect(() => {
    let active = true;
    request('/config')
      .then(config => {
        if (!active) return;
        const open = config?.registration_open;
        setSignup(typeof open === 'boolean' ? (open ? 'open' : 'closed') : 'error');
      })
      .catch(() => {
        if (active) setSignup('error');
      });
    return () => { active = false; };
  }, [attempt]);

  function retry() {
    setSignup('loading');
    setAttempt(n => n + 1);
  }

  function switchMode() {
    setRegister(!register);
    setPassword('');
    setInvalid(false);
    task.setError('');
  }

  function edit(setter) {
    return event => {
      setter(event.target.value);
      if (invalid) setInvalid(false);
    };
  }

  // Allow the form to open immediately. Only the server can enable registration.
  const signupBlocked = register && signup !== 'open';
  const closedForm = register && signup === 'closed';

  function submit(event) {
    event.preventDefault();
    if (task.busy || signupBlocked) return;
    task.run(async () => {
      if (register) {
        try {
          await request('/auth/register', { method: 'POST', body: { name, email, password } });
        } catch (error) {
          if (error.status !== 403) throw error;
          setSignup('closed');
          setPassword('');
          return;
        }
      }
      let result;
      try {
        result = await request('/auth/login', { method: 'POST', body: { email, password } });
      } catch (error) {
        if (error.status === 401) {
          setInvalid(true);
          throw new Error(CREDENTIALS_MESSAGE);
        }
        if (error.status === 429) throw new Error(TOO_MANY_MESSAGE);
        throw error;
      }
      await onLogin(result.access_token);
    });
  }

  return (
    <div className="auth">
      <section className="auth-hero">
        <Brand />
        <div>
          <div className="eyebrow">CAREER INTELLIGENCE PLATFORM</div>
          <h1>Find your next<br />opportunity.<br /><span>With clarity.</span></h1>
          <p>Understand your skills, discover relevant jobs and build your next career move with an AI assistant grounded in real data.</p>
          <div className="auth-features">
            <span>✧ Personalized matching</span>
            <span>⌕ Semantic discovery</span>
            <span>▤ Resume intelligence</span>
          </div>
        </div>
        <small>StriveLens • Your career, in focus.</small>
      </section>
      <section className="auth-form">
        <form className="panel" onSubmit={submit}>
          <div className="eyebrow">GET STARTED</div>
          <h2>{closedForm ? 'Sign-up is closed' : register ? 'Create your account' : 'Welcome back'}</h2>
          {!closedForm && (
            <>
              <p className="muted">
                {register ? 'Start discovering opportunities tailored to you.' : 'Sign in to your StriveLens workspace.'}
              </p>
              {register && (
                <label>Full name
                  <input required minLength={2} maxLength={100} value={name}
                    onChange={e => setName(e.target.value)} autoComplete="name" />
                </label>
              )}
              <label>Email
                <input required type="email" value={email}
                  onChange={edit(setEmail)} autoComplete="email" aria-invalid={invalid || undefined} />
              </label>
              <label>Password
                <input required type="password" minLength={register ? 8 : 1} maxLength={128}
                  value={password} onChange={edit(setPassword)} aria-invalid={invalid || undefined}
                  autoComplete={register ? 'new-password' : 'current-password'} />
              </label>
              <FieldError message={task.error} />
              <button type="submit" className="primary wide" disabled={task.busy || signupBlocked}>
                {task.busy ? 'Connecting… the server may be waking up' : register ? 'Create account' : 'Sign in'}
              </button>
            </>
          )}
          {(register || signup !== 'closed') && (
            <button type="button" className="link wide" onClick={switchMode} disabled={task.busy}>
              {register ? 'Already have an account? Sign in' : 'New to StriveLens? Sign up'}
            </button>
          )}
          <div role="status" className="muted">
            {signup === 'loading' && 'Checking sign-up availability…'}
            {signup === 'closed' && 'New registrations are closed. Existing users can still sign in.'}
            {signup === 'error' && (
              <>
                Couldn’t check sign-up availability.{' '}
                <button type="button" className="link" onClick={retry}>Retry</button>
              </>
            )}
          </div>
          {onBack && <button type="button" className="link wide" onClick={onBack}>← Back to home</button>}
          <p><a href="/privacy.html" target="_blank" rel="noreferrer">Privacy and demo terms</a></p>
        </form>
      </section>
    </div>
  );
}