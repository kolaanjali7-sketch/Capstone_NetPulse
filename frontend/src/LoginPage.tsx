import { useState } from "react";
import { useAuth } from "./AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      setPassword("");
    } catch {
      setError("Sign in failed. Check your credentials or try again later.");
      setPassword("");
    } finally {
      setLoading(false);
    }
  }

  return <main className="login-page">
    <div className="login-card">
      <div className="login-brand">NET<span>PULSE</span></div>
      <h1>Welcome back</h1>
      <p>Sign in to monitor your network.</p>
      {error && <div className="form-error" role="alert">{error}</div>}
      <form onSubmit={submit}>
        <div className="form-group">
          <label htmlFor="username">Username</label>
          <input id="username" autoComplete="username" value={username}
            onChange={event => setUsername(event.target.value)} required disabled={loading} />
        </div>
        <div className="form-group">
          <label htmlFor="password">Password</label>
          <input id="password" type={visible ? "text" : "password"} autoComplete="current-password"
            value={password} onChange={event => setPassword(event.target.value)} required disabled={loading} />
          <button type="button" className="show-password" onClick={() => setVisible(!visible)}>
            {visible ? "Hide password" : "Show password"}
          </button>
        </div>
        <button className="login-submit" disabled={loading}>{loading ? "Signing in..." : "Sign in"}</button>
      </form>
    </div>
  </main>;
}
