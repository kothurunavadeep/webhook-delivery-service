import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api/client.js";
import { Empty, ErrorNote, PageHeader, StatusBadge, fmtTime } from "../components/ui.jsx";

function SendTest({ onClose }) {
  const qc = useQueryClient();
  const [type, setType] = useState("order.paid");
  const [payload, setPayload] = useState('{\n  "order_id": 1042,\n  "amount": 49.99\n}');
  const [parseError, setParseError] = useState("");
  const send = useMutation({
    mutationFn: (body) => api.post("/events", body).then((r) => r.data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["events"] }); },
  });

  const submit = (e) => {
    e.preventDefault();
    try {
      setParseError("");
      send.mutate({ event_type: type, payload: JSON.parse(payload) });
    } catch {
      setParseError("Payload must be valid JSON.");
    }
  };

  return (
    <form onSubmit={submit} className="panel mb-6 space-y-4 p-5">
      <h2 className="font-semibold">Send a test event</h2>
      <div>
        <label className="label" htmlFor="etype">Event type</label>
        <input id="etype" required className="input font-mono" value={type} onChange={(e) => setType(e.target.value)} />
      </div>
      <div>
        <label className="label" htmlFor="payload">Payload (JSON)</label>
        <textarea id="payload" rows={6} className="input font-mono text-xs" value={payload} onChange={(e) => setPayload(e.target.value)} />
      </div>
      <ErrorNote>{parseError || (send.isError && errorMessage(send.error))}</ErrorNote>
      {send.isSuccess && (
        <p className="rounded-md bg-ok-soft px-3 py-2 text-sm text-ok">
          {send.data.duplicate ? "Duplicate event ignored." : `Event ${send.data.id} accepted and queued for ${send.data.deliveries} endpoint${send.data.deliveries === 1 ? "" : "s"}.`}
        </p>
      )}
      <div className="flex gap-2">
        <button className="btn btn-primary" disabled={send.isPending}>Send event</button>
        <button type="button" className="btn" onClick={onClose}>Close</button>
      </div>
    </form>
  );
}

function EventRow({ ev }) {
  const [open, setOpen] = useState(false);
  const detail = useQuery({ queryKey: ["event", ev.id], queryFn: () => api.get(`/events/${ev.id}`).then((r) => r.data), enabled: open });
  return (
    <li>
      <button className="flex w-full flex-wrap items-center justify-between gap-2 px-5 py-3 text-left hover:bg-paper" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="font-mono text-sm font-medium">{ev.event_type}</span>
        <span className="text-xs text-muted">#{ev.id} · {fmtTime(ev.created_at)}</span>
      </button>
      {open && (
        <div className="space-y-3 border-t border-line bg-paper/50 px-5 py-4">
          <pre className="overflow-x-auto rounded-md bg-ink p-3 font-mono text-xs text-white">{JSON.stringify(ev.payload, null, 2)}</pre>
          {ev.idempotency_key && <p className="text-xs text-muted">Idempotency key: <code className="font-mono">{ev.idempotency_key}</code></p>}
          <div className="flex flex-wrap items-center gap-2">
            {detail.data?.deliveries.map((d) => <StatusBadge key={d.id} status={d.status} />)}
            {detail.data && !detail.data.deliveries.length && <span className="text-sm text-muted">No endpoint matched this event.</span>}
            <Link className="ml-auto text-sm text-brand hover:underline" to={`/deliveries?event_id=${ev.id}`}>View deliveries</Link>
          </div>
        </div>
      )}
    </li>
  );
}

export default function Events() {
  const [showForm, setShowForm] = useState(false);
  const [type, setType] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["events", type],
    queryFn: () => api.get("/events", { params: { event_type: type || undefined, limit: 50 } }).then((r) => r.data),
    refetchInterval: 10000,
  });

  return (
    <>
      <PageHeader title="Events" description="Everything sent to Relay. Open an event to see its payload and delivery results.">
        <input aria-label="Filter by event type" className="input w-48 font-mono" placeholder="Filter by type" value={type} onChange={(e) => setType(e.target.value)} />
        {!showForm && <button className="btn btn-primary" onClick={() => setShowForm(true)}>Send test event</button>}
      </PageHeader>
      {showForm && <SendTest onClose={() => setShowForm(false)} />}
      <div className="panel">
        {isLoading ? <p className="p-6 text-sm text-muted">Loading events…</p>
          : data?.length ? <ul className="divide-y divide-line">{data.map((ev) => <EventRow key={ev.id} ev={ev} />)}</ul>
          : <Empty title="No events yet" hint="Send a test event here, or POST to /api/v1/events with an API key." />}
      </div>
    </>
  );
}
