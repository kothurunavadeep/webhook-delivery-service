import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import api, { errorMessage } from "../api/client.js";
import { CopyButton, Empty, ErrorNote, PageHeader } from "../components/ui.jsx";

const blank = { url: "", description: "", event_types: "" };
const parseTypes = (s) => s.split(",").map((t) => t.trim()).filter(Boolean);

function EndpointForm({ initial, editingId, onDone }) {
  const qc = useQueryClient();
  const [form, setForm] = useState(initial);
  const save = useMutation({
    mutationFn: () => {
      const body = { url: form.url, description: form.description || null, event_types: parseTypes(form.event_types) };
      return editingId ? api.patch(`/endpoints/${editingId}`, body) : api.post("/endpoints", body);
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["endpoints"] }); onDone(); },
  });

  return (
    <form onSubmit={(e) => { e.preventDefault(); save.mutate(); }} className="panel mb-6 space-y-4 p-5">
      <h2 className="font-semibold">{editingId ? "Edit endpoint" : "Add an endpoint"}</h2>
      <div>
        <label className="label" htmlFor="url">URL that receives events</label>
        <input id="url" required type="url" className="input font-mono" placeholder="https://example.com/webhooks" value={form.url}
          onChange={(e) => setForm({ ...form, url: e.target.value })} />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <label className="label" htmlFor="desc">Description</label>
          <input id="desc" className="input" placeholder="Billing service" value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </div>
        <div>
          <label className="label" htmlFor="types">Event types</label>
          <input id="types" className="input font-mono" placeholder="order.paid, user.created" value={form.event_types}
            onChange={(e) => setForm({ ...form, event_types: e.target.value })} />
          <p className="mt-1 text-xs text-muted">Separate with commas. Leave empty to receive every event.</p>
        </div>
      </div>
      <ErrorNote>{save.isError && errorMessage(save.error)}</ErrorNote>
      <div className="flex gap-2">
        <button className="btn btn-primary" disabled={save.isPending}>{editingId ? "Save changes" : "Add endpoint"}</button>
        <button type="button" className="btn" onClick={onDone}>Cancel</button>
      </div>
    </form>
  );
}

function EndpointRow({ ep, onEdit }) {
  const qc = useQueryClient();
  const [reveal, setReveal] = useState(false);
  const refresh = () => qc.invalidateQueries({ queryKey: ["endpoints"] });
  const toggle = useMutation({ mutationFn: () => api.patch(`/endpoints/${ep.id}`, { is_active: !ep.is_active }), onSuccess: refresh });
  const rotate = useMutation({ mutationFn: () => api.post(`/endpoints/${ep.id}/rotate-secret`), onSuccess: refresh });
  const remove = useMutation({ mutationFn: () => api.delete(`/endpoints/${ep.id}`), onSuccess: refresh });

  return (
    <li className="px-5 py-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className={`h-2.5 w-2.5 rounded-full ${ep.is_active ? "bg-ok" : "bg-bad"}`} aria-hidden />
            <span className="truncate font-mono text-sm font-medium">{ep.url}</span>
          </div>
          <p className="mt-1 text-sm text-muted">
            {ep.description || "No description"} · {ep.event_types.length ? ep.event_types.join(", ") : "All events"}
          </p>
          {!ep.is_active && ep.disabled_reason && <p className="mt-1 text-sm text-bad">{ep.disabled_reason}. Re-enable it to resume deliveries.</p>}
          {ep.is_active && ep.consecutive_failures > 0 && <p className="mt-1 text-sm text-warn">{ep.consecutive_failures} failed deliveries in a row</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn" onClick={() => onEdit(ep)}>Edit</button>
          <button className="btn" onClick={() => toggle.mutate()}>{ep.is_active ? "Disable" : "Enable"}</button>
          <button className="btn btn-danger" onClick={() => window.confirm("Delete this endpoint and its delivery history?") && remove.mutate()}>Delete</button>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <code className="rounded bg-paper px-2 py-1 font-mono text-xs">{reveal ? ep.secret : "whsec_••••••••••••••••"}</code>
        <button className="btn" onClick={() => setReveal(!reveal)}>{reveal ? "Hide secret" : "Show secret"}</button>
        <CopyButton text={ep.secret} label="Copy secret" />
        <button className="btn" onClick={() => window.confirm("Rotate the signing secret? Receivers must update it.") && rotate.mutate()}>Rotate secret</button>
      </div>
    </li>
  );
}

export default function Endpoints() {
  const [formState, setFormState] = useState(null); // null | {initial, editingId}
  const { data, isLoading, isError, error } = useQuery({ queryKey: ["endpoints"], queryFn: () => api.get("/endpoints").then((r) => r.data) });

  return (
    <>
      <PageHeader title="Endpoints" description="The URLs that receive your events. Each delivery is signed with the endpoint's secret.">
        {!formState && <button className="btn btn-primary" onClick={() => setFormState({ initial: blank })}>Add endpoint</button>}
      </PageHeader>
      {formState && <EndpointForm key={formState.editingId ?? "new"} {...formState} onDone={() => setFormState(null)} />}
      <div className="panel">
        <ErrorNote>{isError && errorMessage(error)}</ErrorNote>
        {isLoading ? <p className="p-6 text-sm text-muted">Loading endpoints…</p>
          : data?.length ? (
            <ul className="divide-y divide-line">
              {data.map((ep) => (
                <EndpointRow key={ep.id} ep={ep}
                  onEdit={(e) => setFormState({ editingId: e.id, initial: { url: e.url, description: e.description || "", event_types: e.event_types.join(", ") } })} />
              ))}
            </ul>
          ) : <Empty title="No endpoints yet" hint="Add the URL of a service that should receive your events." />}
      </div>
    </>
  );
}
