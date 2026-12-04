import React from 'react';
import '../landing.css';

const Sparkle = ({size = 12, fill = '#fff'}) => (
  <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill={fill}>
    <path d="M12 1l2.6 8.4L23 12l-8.4 2.6L12 23l-2.6-8.4L1 12l8.4-2.6z" />
  </svg>
);

const Arrow = ({color = '#fff'}) => (
  <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke={color}
       strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
    <path d="M5 12h14M13 6l6 6-6 6" />
  </svg>
);

const Tick = () => (
  <span className="lp-tick" aria-hidden="true">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#1f6b52" strokeWidth="3"
         strokeLinecap="round" strokeLinejoin="round"><path d="M5 12l5 5 9-10" /></svg>
  </span>
);

const icon = paths => (
  <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#0d0a10"
       strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{paths}</svg>
);

const FACTS = [
  {tone: 'pink', label: 'FRESHNESS WINDOW', value: '24 hours',
   text: 'Employer listings drop out of discovery unless they were verified in the last day.'},
  {tone: 'peach', label: 'READ-ONLY ASSISTANT', value: '8 tools',
   text: 'The assistant reads your data to answer. It cannot save jobs or apply for you.'},
  {tone: 'mint', label: 'PAGE-LEVEL EVIDENCE', value: 'Every fact',
   text: 'Each skill pulled from your resume points back to an exact quote and page.'},
];

const FEATURES = [
  {tone: 'pink', title: 'Resume intelligence',
   text: 'Upload a text-based PDF and get structured skills, education, projects and experience, each one tied to the page it came from.',
   icon: icon(<><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" /><path d="M14 3v5h5M9 13h6M9 17h4" /></>)},
  {tone: 'peach', title: 'Semantic discovery',
   text: 'Search by meaning, not just keywords. Filter by location, internships and role family, and see how closely each listing fits you.',
   icon: icon(<><circle cx="11" cy="11" r="7" /><path d="M20 20l-3.5-3.5" /></>)},
  {tone: 'lav', title: 'Skill-gap clarity',
   text: 'Compare your profile with any listing and see what matches and what is missing, with a plain note on how the skills were detected.',
   icon: icon(<path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />)},
  {tone: 'mint', title: 'A grounded assistant',
   text: 'Ask about roles, gaps or how two listings compare. Answers cite the actual jobs retrieved, and unverified references are rejected.',
   icon: icon(<><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" /><path d="M9 11h6M9 14h4" /></>)},
];

const STEPS = [
  {title: 'Upload your resume',
   text: 'A text-based PDF, up to 5 MB and 10 pages. It is read in an isolated process with strict limits.'},
  {title: 'Analyze with your consent',
   text: 'Nothing goes to an AI provider until you agree. Contact details are masked, and every extracted fact is checked against your pages.'},
  {title: 'Explore, save and ask',
   text: 'Browse recommendations, compare skill gaps, keep a shortlist and talk it through with the assistant.'},
];

const CHECKS = [
  'Resume facts need an exact quote from your PDF. Anything that cannot be matched is dropped.',
  'Skills found in employer listings are labeled as mentions, not mandatory requirements.',
  'Scores describe compatibility. They are never presented as hiring odds.',
  'You can export your data, sign out everywhere or delete your account from settings.',
];

function Header({onSignIn, onSignUp}) {
  return (
    <header className="lp-header lp-rise">
      <a className="lp-brand" href="#top" aria-label="StriveLens home">
        <img className="lp-logo-img" src="/strivelens-logo.png" alt="StriveLens, career intelligence" />
      </a>
      <nav className="lp-links" aria-label="Primary" style={{flexDirection: 'row'}}>
        <a href="#features">Features</a>
        <a href="#how">How it works</a>
        <a href="#trust">Why trust it</a>
        <button type="button" className="lp-btn lp-btn-light lp-btn-sm" onClick={onSignIn}>Sign in</button>
        <button type="button" className="lp-btn lp-btn-dark" onClick={onSignUp}>Sign up</button>
      </nav>
    </header>
  );
}

function Hero({onSignUp}) {
  return (
    <section className="lp-hero">
      <div className="lp-orb lp-orb-a" aria-hidden="true" />
      <div className="lp-orb lp-orb-b" aria-hidden="true" />
      <div className="lp-hero-copy">
        <div className="lp-badge lp-rise"><Sparkle fill="#3b2f7a" />CAREER INTELLIGENCE PLATFORM</div>
        <h1 className="lp-h1 lp-rise lp-d1">Find your next opportunity. <span>With clarity.</span></h1>
        <p className="lp-lead lp-rise lp-d2">
          Understand your skills, discover relevant jobs and plan your next move with an AI assistant
          that stays grounded in real data, not guesses.
        </p>
        <div className="lp-cta-row lp-rise lp-d3">
          <button type="button" className="lp-btn lp-btn-dark" onClick={onSignUp}>Get started <Arrow /></button>
          <a className="lp-btn lp-btn-light" href="#how">See how it works</a>
        </div>
        <ul className="lp-chips lp-rise lp-d4">
          <li>Personalized matching</li><li>Semantic discovery</li><li>Resume intelligence</li>
        </ul>
      </div>
      <HeroMock />
    </section>
  );
}

function HeroMock() {
  return (
    <div className="lp-mock lp-rise lp-d2" aria-label="Example of a job match">
      <div className="lp-mock-card lp-bob">
        <div className="lp-mock-top">
          <span className="lp-eyebrow">EXAMPLE MATCH</span>
          <span className="lp-tag lp-tag-green" style={{fontWeight: 700, fontSize: 12, padding: '5px 12px'}}>Internship</span>
        </div>
        <h2 className="lp-mock-title">Python Backend Intern</h2>
        <p className="lp-mock-sub">Practice listing · Remote (example)</p>
        <p className="lp-label">Matched in your resume</p>
        <div className="lp-tags"><span className="lp-tag lp-tag-green">Python</span><span className="lp-tag lp-tag-green">FastAPI</span></div>
        <p className="lp-label">Not found in your profile</p>
        <div className="lp-tags"><span className="lp-tag lp-tag-amber">PostgreSQL</span></div>
        <div className="lp-cover"><span>Detected skill coverage</span><b>66.7%</b></div>
        <div className="lp-track"><div className="lp-fill" /></div>
      </div>
      <div className="lp-say lp-bob2">
        <div className="lp-say-head"><span className="lp-dot"><Sparkle size={16} fill="#0d0a10" /></span><b>StriveLens AI</b></div>
        <p>Skills detected in a listing are mentions, not necessarily requirements. Scores show compatibility, not hiring odds.</p>
      </div>
    </div>
  );
}

function Facts() {
  return (
    <section className="lp-facts" aria-label="At a glance">
      {FACTS.map(f => (
        <div key={f.label} className={`lp-fact lp-fact-${f.tone} lp-lift`}>
          <small>{f.label}</small><strong>{f.value}</strong><span>{f.text}</span>
        </div>
      ))}
    </section>
  );
}

function Features() {
  return (
    <section id="features" className="lp-features">
      <div>
        <div className="lp-eyebrow">WHAT YOU GET</div>
        <h2 className="lp-h2 lp-h2-wide">Everything between your resume and the right role.</h2>
        <p className="lp-sub">One calm workspace for understanding where you stand and where to look next.</p>
      </div>
      <div className="lp-grid">
        {FEATURES.map(f => (
          <article key={f.title} className={`lp-card lp-card-${f.tone} lp-lift`}>
            <span className="lp-icon">{f.icon}</span>
            <h3>{f.title}</h3>
            <p>{f.text}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

function How() {
  return (
    <section id="how" className="lp-how">
      <div>
        <div className="lp-eyebrow">HOW IT WORKS</div>
        <h2 className="lp-h2 lp-h2-wide">From PDF to shortlist in three steps.</h2>
      </div>
      <ol className="lp-steps">
        {STEPS.map((s, i) => (
          <li key={s.title} className="lp-step lp-lift">
            <span className="lp-num">{i + 1}</span>
            <h3>{s.title}</h3>
            <p>{s.text}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Trust() {
  return (
    <section id="trust" className="lp-trust">
      <div className="lp-trust-copy">
        <div className="lp-eyebrow">WHY TRUST IT</div>
        <h2 className="lp-h2">Honest about what it knows.</h2>
        <ul className="lp-checks">
          {CHECKS.map(c => <li key={c}><Tick /><span>{c}</span></li>)}
        </ul>
      </div>
      <div className="lp-chat" aria-label="Example conversation">
        <div className="lp-chat-head">
          <span className="lp-dot"><Sparkle size={18} fill="#3b2f7a" /></span>
          <div><b>StriveLens AI</b><small>Grounded in your profile and job database</small></div>
        </div>
        <div className="lp-msg-user">Recommend 2 live software engineering internships matching my resume.</div>
        <div className="lp-msg-ai">
          I searched current employer listings with your internship and software filters. If nothing
          relevant turns up, I will say so rather than suggest unrelated roles.
        </div>
        <div className="lp-tools"><b>Tools used</b><span className="lp-tag lp-tag-lav">recommend_jobs — Success</span></div>
      </div>
    </section>
  );
}

function Final({onSignIn, onSignUp}) {
  return (
    <section id="cta" className="lp-final">
      <div className="lp-orb lp-orb-a" aria-hidden="true" />
      <div className="lp-orb lp-orb-b" aria-hidden="true" />
      <div className="lp-eyebrow">YOUR CAREER, IN FOCUS</div>
      <h2>Ready to see your next step clearly?</h2>
      <p>Create an account or sign in, then upload your resume to get started.</p>
      <div className="lp-cta-row">
        <button type="button" className="lp-btn lp-btn-mint" onClick={onSignUp}>Sign up <Arrow color="#0d0a10" /></button>
        <button type="button" className="lp-btn lp-btn-ghost" onClick={onSignIn}>Sign in</button>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="lp-footer">
      <a className="lp-brand" href="#top" aria-label="StriveLens home"><img className="lp-logo-img lp-logo-img-sm" src="/strivelens-logo.png" alt="StriveLens" /></a>
      <span>StriveLens • Your career, in focus.</span>
      <a href="/privacy.html" target="_blank" rel="noreferrer">Privacy and demo terms</a>
    </footer>
  );
}

export default function Landing({onSignIn, onSignUp}) {
  return (
    <div className="lp" id="top">
      <Header onSignIn={onSignIn} onSignUp={onSignUp} />
      <main style={{display: 'flex', flexDirection: 'column', gap: 16}}>
        <Hero onSignUp={onSignUp} />
        <Facts />
        <Features />
        <How />
        <Trust />
        <Final onSignIn={onSignIn} onSignUp={onSignUp} />
      </main>
      <Footer />
    </div>
  );
}