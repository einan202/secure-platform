import { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { LogoIcon } from "./Icons";

export default function LoginModal() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  };

  return (
    <main className="auth">
      <div className="auth-card">
        <div className="brand">
          <span className="brand-mark">
            <LogoIcon />
          </span>
          PenguWave
        </div>
        <h1 className="auth-title">Sign in</h1>
        <p className="auth-subtitle">Use your PenguWave account to review security events.</p>
        <form className="form" onSubmit={handleSubmit}>
          <label className="field">
            <span className="field-label">Email</span>
            <input
              className="input"
              type="email"
              required
              autoComplete="username"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setError("");
              }}
              placeholder="you@company.com"
            />
          </label>
          <label className="field">
            <span className="field-label">Password</span>
            <input
              className="input"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                setError("");
              }}
              placeholder="••••••••"
            />
          </label>
          {error && <p role="alert" className="alert">{error}</p>}
          <button type="submit" className="btn btn-primary btn-block" disabled={busy}>
            Sign In
          </button>
        </form>
      </div>
    </main>
  );
}
