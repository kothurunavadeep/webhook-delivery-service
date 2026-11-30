import { useState } from "react";

const STATUS = {
  success: ["Delivered", "bg-ok-soft text-ok"],
  pending: ["Queued", "bg-paper text-muted"],
  retrying: ["Retrying", "bg-warn-soft text-warn"],
  dead: ["Failed", "bg-bad-soft text-bad"],
};

export function StatusBadge({ status }) {
  const [label, cls] = STATUS[status] || [status, "bg-paper text-muted"];
  return <span className={`rounded px-2 py-0.5 text-xs font-semibold ${cls}`}>{label}</span>;
}

/** One square per delivery attempt, so a delivery's history reads at a glance. */
export function AttemptTrail({ attempts, status }) {
  return (
    <div className="flex items-center gap-1" aria-label={`${attempts.length} attempts`}>
      {attempts.map((a) => (
        <span
          key={a.id}
          title={`Attempt ${a.attempt_number}: ${a.status_code ?? "no response"} in ${a.response_ms} ms`}
          className={`h-3.5 w-3.5 rounded-sm ${a.success ? "bg-ok" : "bg-bad"}`}
        />
      ))}
      {status === "retrying" && <span className="h-3.5 w-3.5 rounded-sm border-2 border-dashed border-warn" title="Next retry scheduled" />}
      {attempts.length === 0 && status !== "retrying" && <span className="text-xs text-muted">none yet</span>}
    </div>
  );
}

export function PageHeader({ title, description, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        {description && <p className="mt-1 max-w-prose text-sm text-muted">{description}</p>}
      </div>
      <div className="flex gap-2">{children}</div>
    </div>
  );
}

export function Empty({ title, hint }) {
  return (
    <div className="px-6 py-14 text-center">
      <p className="font-semibold">{title}</p>
      {hint && <p className="mx-auto mt-1 max-w-sm text-sm text-muted">{hint}</p>}
    </div>
  );
}

export function ErrorNote({ children }) {
  if (!children) return null;
  return <p role="alert" className="rounded-md bg-bad-soft px-3 py-2 text-sm text-bad">{children}</p>;
}

export function CopyButton({ text, label = "Copy" }) {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      className="btn"
      onClick={() => navigator.clipboard.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1500); })}
    >
      {done ? "Copied" : label}
    </button>
  );
}

export const fmtTime = (iso) =>
  iso ? new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z").toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "—";
