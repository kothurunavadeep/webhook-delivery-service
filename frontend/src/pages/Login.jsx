import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api/client.js";
import { ErrorNote } from "../components/ui.jsx";

export default function Login() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const { data } = await api.post(mode === "login" ? "/auth/login" : "/auth/register", form);
      localStorage.setItem("relay_token", data.access_token);
      navigate("/");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen place-items-center px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 flex items-center gap-2 text-2xl font-bold">
          <span className="grid h-8 w-8 place-items-center rounded bg-brand text-base text-white">R</span> Relay
        </div>
        <h1 className="text-xl font-semibold">{mode === "login" ? "Sign in to your account" : "Create your account"}</h1>
        <p className="mb-6 mt-1 text-sm text-muted">Send an event once. Relay delivers it to every subscriber and keeps the receipts.</p>
        <form onSubmit={submit} className="panel space-y-4 p-5">
          <div>
            <label className="label" htmlFor="email">Email</label>
            <input id="email" type="email" required className="input" value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
          <div>
            <label className="label" htmlFor="password">Password</label>
            <input id="password" type="password" required minLength={8} maxLength={72} className="input" value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })} />
            {mode === "register" && <p className="mt-1 text-xs text-muted">At least 8 characters.</p>}
          </div>
          <ErrorNote>{error}</ErrorNote>
          <button className="btn btn-primary w-full" disabled={busy}>
            {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
        <button className="mt-4 text-sm text-brand hover:underline" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
          {mode === "login" ? "New here? Create an account" : "Already have an account? Sign in"}
        </button>
      </div>
    </div>
  );
}
