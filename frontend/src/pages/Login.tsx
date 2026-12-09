
import { useState } from "react";
import { ArrowUpRight, BookOpen, CheckCircle2, GraduationCap, ShieldCheck, Sparkles } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "../auth.css";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const message = location.state?.message as string | undefined;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const loggedInStudent = await login(email, password);
      if (loggedInStudent.role === "student") {
        // Preserve the existing one-shot student dashboard entrance animation.
        sessionStorage.setItem("exammate-login-arrival", "1");
        navigate("/", { replace: true });
      } else {
        navigate("/admin", { replace: true });
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Login failed. Check your credentials."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page auth-login-page">
      <div className="auth-background-grain" aria-hidden="true" />
      <section className="auth-login-shell">
        <div className="auth-brand-panel">
          <div className="auth-brand-lockup">
            <span className="auth-brand-icon"><GraduationCap size={25} /></span>
            <span><strong>ICSE ExamMate</strong><small>LEARN · PRACTICE · EXCEL</small></span>
          </div>

          <div className="auth-portal-stage" aria-hidden="true">
            <span className="auth-portal-ring auth-portal-ring-one" />
            <span className="auth-portal-ring auth-portal-ring-two" />
            <span className="auth-portal-orbit auth-portal-orbit-one" />
            <span className="auth-portal-orbit auth-portal-orbit-two" />
            <span className="auth-portal-spark auth-portal-spark-one"><Sparkles size={17} /></span>
            <span className="auth-portal-spark auth-portal-spark-two"><BookOpen size={18} /></span>
            <div className="auth-portal-core"><BookOpen size={39} strokeWidth={1.5} /><span>YOUR STUDY SPACE</span></div>
          </div>

          <div className="auth-brand-copy">
            <span className="auth-overline">YOUR ICSE CLASS X LEARNING SPACE</span>
            <h1 className="letter-portal">Open the door to <em>better learning.</em></h1>
            <p>Bring your syllabus, uploaded papers and daily practice together in one calm workspace.</p>
          </div>
          <div className="auth-feature-row">
            <span><CheckCircle2 size={15} /> Syllabus-led learning</span>
            <span><CheckCircle2 size={15} /> Your own study papers</span>
          </div>
        </div>

        <form className="auth-card auth-login-card" onSubmit={handleSubmit}>
          <div className="auth-form-symbol"><ShieldCheck size={21} /></div>
          <span className="auth-form-kicker">STUDENT PORTAL</span>
          <h2>Welcome back</h2>
          <p className="auth-form-description">Sign in to continue your preparation.</p>

          {message && <div className="auth-success" role="status">{message}</div>}
          {error && <div className="auth-error" role="alert">{error}</div>}

          <label htmlFor="login-email">Email address</label>
          <input
            id="login-email"
            type="email"
            autoComplete="username"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Enter your email"
            required
          />

          <label htmlFor="login-password">Password</label>
          <input
            id="login-password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            required
          />

          <button type="submit" disabled={loading}>
            {loading ? "Opening your workspace…" : "Enter ExamMate"}
            {!loading && <ArrowUpRight size={17} />}
          </button>

          <p className="auth-footer">New student? <Link to="/register">Create an account</Link></p>
          <div className="auth-private-note"><ShieldCheck size={14} /> Your study workspace is private to your account.</div>
        </form>
      </section>
    </main>
  );
}
