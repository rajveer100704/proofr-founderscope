"use client";

import { useState } from "react";
import { Download } from "lucide-react";
import { API_URL, api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Badge, Card, ErrorBox, ExternalLink, PageHeader, Spinner, Stat, hostOf } from "@/components/ui";

function Bars({ data }: { data: Record<string, number> }) {
  const max = Math.max(1, ...Object.values(data));
  return (
    <ul className="space-y-2">
      {Object.entries(data).map(([k, v]) => (
        <li key={k} className="grid grid-cols-[130px_1fr_28px] items-center gap-2 text-sm">
          <span className="truncate text-ink-2" title={k}>{k}</span>
          <span className="h-2 rounded-full bg-[#ece9e2]">
            <span className="block h-2 rounded-full bg-accent" style={{ width: `${(v / max) * 100}%` }} />
          </span>
          <span className="text-right tabular-nums text-ink">{v}</span>
        </li>
      ))}
    </ul>
  );
}

export default function DatabasePage() {
  const stats = useAsync(() => api.dbStats(), []);
  const startups = useAsync(() => api.startups(), []);
  const [q, setQ] = useState("");

  if (stats.error) return <ErrorBox message={stats.error} onRetry={stats.reload} />;
  if (!stats.data) return <Spinner />;
  const s = stats.data;
  const pct = (n: number) => (s.founders ? Math.round((n / s.founders) * 100) : 0);
  const rows = (startups.data ?? []).filter((x) => !q || `${x.name} ${x.sector} ${x.headquarters}`.toLowerCase().includes(q.toLowerCase()));

  return (
    <>
      <PageHeader
        title="Database & sources"
        subtitle="An India-first dataset researched from public, official sources. Every startup and founder carries a citation; unknown values are left blank rather than guessed."
        actions={
          <a href={`${API_URL}/api/database/export`} target="_blank" rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-line-2 bg-surface px-3.5 py-2 text-sm font-medium shadow-sm hover:border-ink-3">
            <Download className="size-4" /> Export JSON
          </a>
        }
      />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Startups" value={s.startups} />
        <Stat label="Founders" value={s.founders} />
        <Stat label="Source citations" value={s.sources} hint={`${s.distinct_source_domains} distinct domains`} />
        <Stat label="Last verified" value={<span className="text-xl">{s.last_verified ?? "—"}</span>} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="p-5"><h2 className="mb-3 font-medium">By sector</h2><Bars data={s.by_sector} /></Card>
        <Card className="p-5"><h2 className="mb-3 font-medium">By city</h2><Bars data={s.by_city} /></Card>
        <Card className="p-5"><h2 className="mb-3 font-medium">By stage</h2><Bars data={s.by_stage} />
          <p className="mt-3 text-xs text-ink-3">“Unknown” means no fetched source stated the latest round.</p>
        </Card>
      </div>

      <Card className="mt-6 p-5">
        <h2 className="font-medium">Contact coverage — honest numbers</h2>
        <div className="mt-3 grid gap-4 text-sm sm:grid-cols-4">
          <div><div className="font-serif text-2xl">{s.founders_with_public_email}</div><div className="text-ink-3">founders with a self-published email ({pct(s.founders_with_public_email)}%)</div></div>
          <div><div className="font-serif text-2xl">{s.startups_with_company_email}</div><div className="text-ink-3">startups with an official company inbox</div></div>
          <div><div className="font-serif text-2xl">{s.founders_with_linkedin}</div><div className="text-ink-3">founders with a LinkedIn URL linked from an official page</div></div>
          <div><div className="font-serif text-2xl">{s.founders_with_background}</div><div className="text-ink-3">founders with a sourced background</div></div>
        </div>
        <p className="mt-4 text-xs text-ink-3">
          No email address in this database was guessed from a pattern (e.g. firstname@company). Checks applied: syntax, domain matches the
          startup’s website, published on an official page with an evidence quote. These cannot confirm that a mailbox exists or is read.
        </p>
      </Card>

      <Card className="mt-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3">
          <h2 className="font-medium">All startups</h2>
          <input aria-label="Filter startups" className="input !w-60 !py-1.5" placeholder="Filter…" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        {!startups.data ? <Spinner /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-ink-3">
                <tr className="border-b border-line">
                  <th className="px-4 py-2 font-medium">Startup</th><th className="px-4 py-2 font-medium">Sector</th>
                  <th className="px-4 py-2 font-medium">HQ</th><th className="px-4 py-2 font-medium">Stage</th><th className="px-4 py-2 font-medium">Primary source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((x) => (
                  <tr key={x.id}>
                    <td className="px-4 py-2.5">
                      <div className="font-medium">{x.website ? <ExternalLink href={x.website} className="!text-ink">{x.name}</ExternalLink> : x.name}</div>
                      <div className="line-clamp-1 max-w-sm text-xs text-ink-3">{x.description}</div>
                    </td>
                    <td className="px-4 py-2.5"><Badge>{x.sector}</Badge></td>
                    <td className="px-4 py-2.5 text-ink-2">{x.headquarters}</td>
                    <td className="px-4 py-2.5 text-ink-2">{x.stage === "Unknown" ? <span className="text-ink-3">Not sourced</span> : x.stage}</td>
                    <td className="px-4 py-2.5"><ExternalLink href={x.source_url}>{hostOf(x.source_url)}</ExternalLink></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
