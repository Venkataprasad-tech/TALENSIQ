import { useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart3,
  Eye,
  EyeOff,
  FileText,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";

import BrandLogo from "../common/BrandLogo";

/* ==========================================================================
   Shared building blocks for AdminLogin.jsx and AdminSignup.jsx
   Path: frontend/src/components/auth/AdminAuthParts.jsx
   Styles: frontend/src/styles/AdminAuth.css  (all classes start with "aa-")
   ========================================================================== */

/* ---------- Header: the same floating pill as the Landing page ---------- */
export const AuthHeader = ({ status = "Recruiter workspace" }) => (
  <header className="aa-header">
    <Link to="/" className="aa-header__brand" aria-label="TalensIQ home">
      <BrandLogo />
    </Link>

    <nav className="aa-nav" aria-label="Site">
      <Link to="/">Home</Link>
      <Link to="/login">Candidate portal</Link>
    </nav>

    <div className="aa-status" role="status">
      <span className="aa-status__dot" />
      {status}
    </div>
  </header>
);

/* ---------- Password input with show / hide ---------- */
export const PasswordField = ({
  id,
  name,
  label,
  placeholder,
  value,
  onChange,
  autoComplete,
  minLength,
  maxLength,
  required = true,
  icon: Icon = LockKeyhole,
}) => {
  const [visible, setVisible] = useState(false);

  return (
    <div className="aa-field">
      <label htmlFor={id}>{label}</label>

      <div className="aa-input">
        <Icon size={18} />
        <input
          id={id}
          name={name}
          type={visible ? "text" : "password"}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          autoComplete={autoComplete}
          minLength={minLength}
          maxLength={maxLength}
          required={required}
        />
        <button
          type="button"
          className="aa-input__toggle"
          onClick={() => setVisible((current) => !current)}
          aria-label={visible ? "Hide password" : "Show password"}
          aria-pressed={visible}
        >
          {visible ? <EyeOff size={17} /> : <Eye size={17} />}
        </button>
      </div>
    </div>
  );
};

/* ---------- Sample data for the decorative dashboard preview ---------- */
const PREVIEW_STATS = [
  { label: "Interviews", value: "128" },
  { label: "Avg. score", value: "76" },
  { label: "Shortlisted", value: "24" },
];

const PREVIEW_ROWS = [
  { initial: "A", name: "Candidate A", role: "Backend Developer", score: 86 },
  { initial: "B", name: "Candidate B", role: "Data Analyst", score: 72 },
  { initial: "C", name: "Candidate C", role: "QA Engineer", score: 64 },
];

const LOGIN_POINTS = [
  {
    icon: FileText,
    title: "Transcript & evidence",
    text: "Every answer saved and reviewable.",
  },
  {
    icon: BarChart3,
    title: "AI evaluation",
    text: "Skill scores backed by evidence.",
  },
  {
    icon: UserCheck,
    title: "Human decision",
    text: "AI recommends. You decide.",
  },
];

/* ---------- Visual for the sign-in page ---------- */
export const LoginVisual = () => (
  <aside className="aa-visual">
    <span className="aa-visual__glow" aria-hidden="true" />

    <span className="aa-chip">
      <Sparkles size={14} />
      RECRUITER WORKSPACE
    </span>

    <h1>
      Review every candidate
      <span> with evidence.</span>
    </h1>

    <p>
      Transcripts, skill scores and AI evaluations in one place, so your
      hiring decisions rest on proof, not guesswork.
    </p>

    {/* decorative preview (sample data only) */}
    <div className="aa-preview" aria-hidden="true">
      <div className="aa-preview__top">
        <span>Candidate pipeline</span>
        <i>Sample preview</i>
      </div>

      <div className="aa-preview__stats">
        {PREVIEW_STATS.map((item) => (
          <div key={item.label}>
            <strong>{item.value}</strong>
            <span>{item.label}</span>
          </div>
        ))}
      </div>

      <ul className="aa-preview__list">
        {PREVIEW_ROWS.map((row, index) => (
          <li key={row.name} style={{ "--i": index, "--w": `${row.score}%` }}>
            <span className="aa-preview__avatar">{row.initial}</span>
            <div className="aa-preview__who">
              <strong>{row.name}</strong>
              <small>{row.role}</small>
            </div>
            <span className="aa-preview__bar">
              <i />
            </span>
            <b>{row.score}</b>
          </li>
        ))}
      </ul>
    </div>

    <ul className="aa-points">
      {LOGIN_POINTS.map(({ icon: Icon, title, text }) => (
        <li key={title}>
          <span className="aa-points__icon">
            <Icon size={17} />
          </span>
          <div>
            <strong>{title}</strong>
            <small>{text}</small>
          </div>
        </li>
      ))}
    </ul>
  </aside>
);

/* ---------- Visual for the sign-up page (and the "closed" state) ---------- */
const SIGNUP_STEPS = [
  { title: "Create your account", text: "Work email and a strong password." },
  { title: "Review interviews", text: "Transcripts, scores and evidence." },
  { title: "Make the decision", text: "Approve results and notify candidates." },
];

export const SignupVisual = ({
  eyebrow = "ADMINISTRATOR ACCESS",
  title = "Set up your",
  highlight = " recruiter workspace.",
  text = "Create the administrator account that reviews candidates, evaluates evidence and makes the final hiring decision.",
}) => (
  <aside className="aa-visual aa-visual--signup">
    <span className="aa-visual__glow" aria-hidden="true" />

    <span className="aa-chip">
      <Sparkles size={14} />
      {eyebrow}
    </span>

    <h1>
      {title}
      <span>{highlight}</span>
    </h1>

    <p>{text}</p>

    {/* shield illustration */}
    <div className="aa-shield" aria-hidden="true">
      <span className="aa-shield__ring aa-shield__ring--1" />
      <span className="aa-shield__ring aa-shield__ring--2" />
      <span className="aa-shield__core">
        <ShieldCheck size={42} strokeWidth={1.7} />
      </span>
    </div>

    <ol className="aa-steps">
      {SIGNUP_STEPS.map((step, index) => (
        <li key={step.title}>
          <span className="aa-steps__num">{index + 1}</span>
          <div>
            <strong>{step.title}</strong>
            <small>{step.text}</small>
          </div>
        </li>
      ))}
    </ol>

    <div className="aa-note">
      <ShieldCheck size={16} />
      Administrator access is restricted and protected.
    </div>
  </aside>
);