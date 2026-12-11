import { useState } from "react";
import { useAuth } from "../useAuth";

// Mirrors the server's rule, which stays the one that decides.
const REQUIREMENTS: [string, (p: string) => boolean][] = [
  ["at least 8 characters", (p) => p.length >= 8],
  ["a lowercase letter", (p) => /[a-z]/.test(p)],
  ["an uppercase letter", (p) => /[A-Z]/.test(p)],
  ["a number", (p) => /[0-9]/.test(p)],
  ["a special character, such as # or @", (p) => /[^A-Za-z0-9]/.test(p)],
];

export default function ChangePassword() {
  const { changePassword, logout } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!REQUIREMENTS.every(([, met]) => met(next))) return setError("Your new password does not meet all the requirements yet.");
    if (next === current) return setError("Choose a password that differs from the temporary one.");
    if (next !== confirm) return setError("The new passwords do not match.");
    setError("");
    setBusy(true);
    try {
      await changePassword(current, next);
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  };

  const field = (label: string, value: string, onChange: (v: string) => void, autoComplete: string) => (
    <div style={{ marginBottom: 12 }}>
      <label>
        {label}
        <input
          type="password"
          required
          maxLength={128}
          autoComplete={autoComplete}
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
      </label>
    </div>
  );

  return (
    <div className="modal-backdrop">
      <div className="modal">
        <h2>Set a new password</h2>
        <p style={{ marginBottom: 12 }}>Your password is temporary. Choose a new one to continue.</p>
        <p style={{ fontWeight: 600, marginBottom: 4 }}>The new password needs:</p>
        <ul style={{ listStyle: "none", marginBottom: 16, lineHeight: 1.7 }}>
          {REQUIREMENTS.map(([label, met]) => (
            <li key={label} style={{ color: met(next) ? "green" : "#666" }}>
              <span aria-hidden="true">{met(next) ? "✓" : "○"}</span> {label}
              <span className="visually-hidden">{met(next) ? " (done)" : " (missing)"}</span>
            </li>
          ))}
        </ul>
        <form onSubmit={handleSubmit}>
          {field("Current password", current, setCurrent, "current-password")}
          {field("New password", next, setNext, "new-password")}
          {field("Repeat new password", confirm, setConfirm, "new-password")}
          {error && <p role="alert" style={{ color: "red", marginBottom: 12 }}>{error}</p>}
          <button type="submit" className="btn-primary" style={{ width: "100%" }} disabled={busy}>
            Set password
          </button>
        </form>
        <button onClick={logout} className="navbar-login-btn" style={{ marginTop: 12 }}>
          Logout
        </button>
      </div>
    </div>
  );
}
