import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import api, { API_URL, errorMessage } from "../api/client.js";
import { CopyButton, Empty, ErrorNote, PageHeader, fmtTime } from "../components/ui.jsx";

export default function ApiKeys() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [created, setCreated] = useState(null);
  const { data } = useQuery({ queryKey: ["api-keys"], queryFn: () => api.get("/api-keys").then((r) => r.data) });
  const refresh = () => qc.invalidateQueries({ queryKey: ["api-keys"] });
  const create = useMutation({
    mutationFn: () => api.post("/api-keys", { name }).then((r) => r.data),
    onSuccess: (k) => { setCreated(k); setName(""); refresh(); },
  });
  const revoke = useMutation({ mutationFn: (id) => api.delete(`/api-keys/${id}`), onSuccess: refresh });

  const curl = `curl -X POST ${API_URL}/api/v1/events \\\n  -H "X-API-Key: ${created?.key ?? "YOUR_API_KEY"}" \\\n  -H "Content-Type: application/json" \\\n  -d '{"event_type":"order.paid","payload":{"amount":42},"idempotency_key":"order-1042"}'`;

  return (
    <>
      <PageHeader title="API keys" description="Your servers use an API key to send events to Relay. Keys are shown once, so copy yours when you create it." />
      <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="panel mb-6 flex flex-wrap items-end gap-3 p-5">
        <div className="min-w-48 flex-1">
          <label className="label" htmlFor="kname">Key name</label>
          <input id="kname" required className="input" placeholder="Production backend" value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <button className="btn btn-primary" disabled={create.isPending}>Create key</button>
        <div className="w-full"><ErrorNote>{create.isError && errorMessage(create.error)}</ErrorNote></div>
      </form>

      {created && (
        <div className="panel mb-6 border-brand p-5">
          <p className="font-semibold">Copy your new key now</p>
          <p className="mb-3 text-sm text-muted">It won't be shown again.</p>
          <div className="flex flex-wrap items-center gap-2">
            <code className="break-all rounded bg-paper px-2 py-1 font-mono text-sm">{created.key}</code>
            <CopyButton text={created.key} label="Copy key" />
          </div>
        </div>
      )}

      <div className="panel mb-6">
        {data?.length ? (
          <ul className="divide-y divide-line">
            {data.map((k) => (
              <li key={k.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3">
                <div>
                  <div className={`font-medium ${k.revoked ? "text-muted line-through" : ""}`}>{k.name}</div>
                  <div className="font-mono text-xs text-muted">{k.prefix}… · created {fmtTime(k.created_at)}</div>
                </div>
                {k.revoked ? <span className="text-sm text-muted">Revoked</span>
                  : <button className="btn btn-danger" onClick={() => window.confirm("Revoke this key? Requests using it will fail.") && revoke.mutate(k.id)}>Revoke</button>}
              </li>
            ))}
          </ul>
        ) : <Empty title="No API keys yet" hint="Create a key to start sending events from your own code." />}
      </div>

      <div className="panel p-5">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="font-semibold">Send an event</h2>
          <CopyButton text={curl} label="Copy command" />
        </div>
        <pre className="overflow-x-auto rounded-md bg-ink p-3 font-mono text-xs text-white">{curl}</pre>
      </div>
    </>
  );
}
