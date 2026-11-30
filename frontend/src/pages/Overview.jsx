import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../api/client.js";
import { AttemptTrail, Empty, PageHeader, StatusBadge, fmtTime } from "../components/ui.jsx";

function Stat({ label, value, tone = "" }) {
  return (
    <div className="px-5 py-4">
      <div className={`text-3xl font-bold tabular-nums ${tone}`}>{value}</div>
      <div className="mt-1 text-sm text-muted">{label}</div>
    </div>
  );
}

export default function Overview() {
  const [days, setDays] = useState(7);
  const stats = useQuery({ queryKey: ["stats", days], queryFn: () => api.get("/stats/overview", { params: { days } }).then((r) => r.data), refetchInterval: 10000 });
  const failed = useQuery({ queryKey: ["failed-deliveries"], queryFn: () => api.get("/deliveries", { params: { status: "dead", limit: 5 } }).then((r) => r.data), refetchInterval: 10000 });
  const s = stats.data;

  return (
    <>
      <PageHeader title="Overview" description="How your events are being delivered. Refreshes every 10 seconds.">
        <select aria-label="Time range" className="input w-auto" value={days} onChange={(e) => setDays(Number(e.target.value))}>
          <option value={7}>Last 7 days</option>
          <option value={14}>Last 14 days</option>
          <option value={30}>Last 30 days</option>
        </select>
      </PageHeader>

      <div className="panel grid grid-cols-2 divide-line md:grid-cols-5 md:divide-x">
        <Stat label="Events received" value={s?.events ?? "–"} />
        <Stat label="Delivered" value={s?.success ?? "–"} tone="text-ok" />
        <Stat label="Success rate" value={s?.success_rate != null ? `${s.success_rate}%` : "–"} />
        <Stat label="Retrying" value={s?.retrying ?? "–"} tone="text-warn" />
        <Stat label="Avg response" value={s?.avg_response_ms != null ? `${s.avg_response_ms} ms` : "–"} />
      </div>

      <div className="panel mt-6 p-5">
        <h2 className="mb-4 font-semibold">Deliveries per day</h2>
        <div className="h-64">
          <ResponsiveContainer>
            <BarChart data={s?.daily ?? []}>
              <CartesianGrid vertical={false} stroke="#D8DDE6" />
              <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} tick={{ fontSize: 12 }} stroke="#5B6577" />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} stroke="#5B6577" width={32} />
              <Tooltip />
              <Bar dataKey="success" name="Delivered" stackId="a" fill="#138A5B" />
              <Bar dataKey="failed" name="Failed or retrying" stackId="a" fill="#C2362E" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="panel mt-6">
        <div className="flex items-center justify-between border-b border-line px-5 py-3">
          <h2 className="font-semibold">Recent failures</h2>
          <Link to="/deliveries" className="text-sm text-brand hover:underline">View all deliveries</Link>
        </div>
        {failed.data?.length ? (
          <ul className="divide-y divide-line">
            {failed.data.map((d) => (
              <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 text-sm">
                <div className="min-w-0">
                  <div className="font-medium">{d.event_type}</div>
                  <div className="truncate font-mono text-xs text-muted">{d.endpoint_url}</div>
                </div>
                <AttemptTrail attempts={d.attempts} status={d.status} />
                <StatusBadge status={d.status} />
                <span className="text-xs text-muted">{fmtTime(d.created_at)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <Empty title="No failed deliveries" hint="Deliveries that fail every retry show up here so you can replay them." />
        )}
      </div>
    </>
  );
}
