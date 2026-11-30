import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api/client.js";
import { AttemptTrail, Empty, ErrorNote, PageHeader, StatusBadge, fmtTime } from "../components/ui.jsx";

function DeliveryRow({ d }) {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const replay = useMutation({
    mutationFn: () => api.post(`/deliveries/${d.id}/replay`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["deliveries"] }),
  });

  return (
    <>
      <tr className="cursor-pointer hover:bg-paper" onClick={() => setOpen(!open)}>
        <td className="td"><div className="font-medium">{d.event_type}</div><div className="text-xs text-muted">Event #{d.event_id}</div></td>
        <td className="td max-w-xs truncate font-mono text-xs">{d.endpoint_url}</td>
        <td className="td"><AttemptTrail attempts={d.attempts} status={d.status} /></td>
        <td className="td"><StatusBadge status={d.status} /></td>
        <td className="td whitespace-nowrap text-xs text-muted">{fmtTime(d.created_at)}</td>
        <td className="td text-right">
          <button className="btn" disabled={replay.isPending} onClick={(e) => { e.stopPropagation(); replay.mutate(); }}>Replay</button>
        </td>
      </tr>
      {open && (
        <tr>
          <td colSpan={6} className="bg-paper/50 px-5 py-4">
            {d.status === "retrying" && d.next_retry_at && <p className="mb-2 text-sm text-warn">Next retry at {fmtTime(d.next_retry_at)}</p>}
            {replay.isError && <ErrorNote>{errorMessage(replay.error)}</ErrorNote>}
            {d.attempts.length ? (
              <table className="w-full text-left">
                <thead><tr><th className="th">Attempt</th><th className="th">Time</th><th className="th">Status</th><th className="th">Duration</th><th className="th">Response or error</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {d.attempts.map((a) => (
                    <tr key={a.id}>
                      <td className="td">{a.attempt_number}</td>
                      <td className="td whitespace-nowrap">{fmtTime(a.created_at)}</td>
                      <td className={`td font-mono ${a.success ? "text-ok" : "text-bad"}`}>{a.status_code ?? "No response"}</td>
                      <td className="td">{a.response_ms} ms</td>
                      <td className="td break-all font-mono text-xs">{a.error || a.response_body || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : <p className="text-sm text-muted">No attempts yet. A worker will pick this up shortly.</p>}
          </td>
        </tr>
      )}
    </>
  );
}

export default function Deliveries() {
  const [params, setParams] = useSearchParams();
  const status = params.get("status") || "";
  const eventId = params.get("event_id") || "";
  const [page, setPage] = useState(0);
  const limit = 20;

  const { data, isLoading } = useQuery({
    queryKey: ["deliveries", status, eventId, page],
    queryFn: () => api.get("/deliveries", { params: { status: status || undefined, event_id: eventId || undefined, limit, offset: page * limit } }).then((r) => r.data),
    refetchInterval: 5000,
  });
  const setFilter = (key, value) => { const next = new URLSearchParams(params); value ? next.set(key, value) : next.delete(key); setParams(next); setPage(0); };

  return (
    <>
      <PageHeader title="Deliveries" description="Every attempt to reach an endpoint. Select a row to see each attempt, or replay a failed delivery.">
        <select aria-label="Filter by status" className="input w-auto" value={status} onChange={(e) => setFilter("status", e.target.value)}>
          <option value="">All statuses</option>
          <option value="success">Delivered</option>
          <option value="retrying">Retrying</option>
          <option value="dead">Failed</option>
          <option value="pending">Queued</option>
        </select>
        {eventId && <button className="btn" onClick={() => setFilter("event_id", "")}>Clear event #{eventId}</button>}
      </PageHeader>
      <div className="panel overflow-x-auto">
        {isLoading ? <p className="p-6 text-sm text-muted">Loading deliveries…</p>
          : data?.length ? (
            <table className="w-full min-w-[720px]">
              <thead className="border-b border-line"><tr><th className="th">Event</th><th className="th">Endpoint</th><th className="th">Attempts</th><th className="th">Status</th><th className="th">Created</th><th className="th" /></tr></thead>
              <tbody className="divide-y divide-line">{data.map((d) => <DeliveryRow key={d.id} d={d} />)}</tbody>
            </table>
          ) : <Empty title="No deliveries match" hint="Deliveries appear here once an event matches an active endpoint." />}
      </div>
      <div className="mt-4 flex justify-end gap-2">
        <button className="btn" disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button>
        <button className="btn" disabled={!data || data.length < limit} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </>
  );
}
