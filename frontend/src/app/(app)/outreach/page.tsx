"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ListChecks, Search } from "lucide-react";
import { api, Outreach, OutreachStatus, Profile, STATUS_LABELS } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { RequireProfile } from "@/components/RequireProfile";
import { Badge, Button, ButtonLink, Card, EmptyState, ErrorBox, PageHeader, Spinner, timeAgo } from "@/components/ui";

const STATUSES = Object.keys(STATUS_LABELS) as OutreachStatus[];
const TONE: Partial<Record<OutreachStatus, "accent" | "good" | "warn" | "bad" | "neutral">> = {
  draft: "neutral", test_prepared: "warn", test_sent: "warn", contacted: "accent", replied: "good", follow_up: "bad", closed: "neutral",
};

export default function OutreachPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <RequireProfile what="track outreach">{(p) => <Tracker profile={p} />}</RequireProfile>
    </Suspense>
  );
}

function Row({ o, onChange }: { o: Outreach; onChange: (o: Outreach) => void }) {
  const [notes, setNotes] = useState(o.notes ?? "");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => setNotes(o.notes ?? ""), [o.notes]);

  const patch = async (p: Parameters<typeof api.updateOutreach>[1]) => {
    setBusy(true);
    setErr(null);
    try {
      onChange(await api.updateOutreach(o.id, p));
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const overdue = o.next_follow_up && o.status !== "closed" && new Date(o.next_follow_up) <= new Date(new Date().toDateString());

  return (
    <li className="px-4 py-3.5">
      <div className="grid items-center gap-3 md:grid-cols-[1.4fr_1.4fr_170px_150px_80px]">
        <div className="min-w-0">
          <Link href={`/founders/${o.founder_id}`} className="font-medium hover:text-accent">{o.founder_name}</Link>
          <div className="truncate text-xs text-ink-3">{o.founder_designation} · {o.startup_name}</div>
        </div>
        <div className="min-w-0 text-sm">
          {o.subject ? <span className="line-clamp-1 text-ink-2">{o.subject}</span> : <span className="text-ink-3">No draft yet</span>}
          <div className="text-[11px] text-ink-3">Last activity {timeAgo(o.last_activity)}</div>
        </div>
        <div>
          <label className="sr-only" htmlFor={`status-${o.id}`}>Status for {o.founder_name}</label>
          <select id={`status-${o.id}`} className="input !py-1.5" value={o.status} disabled={busy} onChange={(e) => patch({ status: e.target.value as OutreachStatus })}>
            {STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
          </select>
        </div>
        <div>
          <label className="sr-only" htmlFor={`fu-${o.id}`}>Next follow-up for {o.founder_name}</label>
          <input id={`fu-${o.id}`} type="date" className={`input !py-1.5 ${overdue ? "!border-bad !text-bad" : ""}`} value={o.next_follow_up ?? ""} disabled={busy}
            onChange={(e) => patch(e.target.value ? { next_follow_up: e.target.value } : { clear_follow_up: true })} />
        </div>
        <Button size="sm" variant="ghost" onClick={() => setOpen((v) => !v)} aria-expanded={open}>{open ? "Close" : "Notes"}{o.notes && !open ? " •" : ""}</Button>
      </div>
      {open && (
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <textarea aria-label={`Notes for ${o.founder_name}`} className="input" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. Replied on 12 Dec — suggested a call next week" />
          <div className="flex gap-2 sm:flex-col">
            <Button size="sm" onClick={() => patch({ notes })} loading={busy} disabled={notes === (o.notes ?? "")}>Save note</Button>
            {o.draft_id && <ButtonLink href={`/emails?founder=${o.founder_id}`} variant="secondary" className="!px-2.5 !py-1.5 !text-xs">Open draft</ButtonLink>}
          </div>
        </div>
      )}
      {err && <div className="mt-2"><ErrorBox message={err} /></div>}
    </li>
  );
}

function Tracker({ profile }: { profile: Profile }) {
  const params = useSearchParams();
  const [status, setStatus] = useState(params.get("status") ?? "");
  const [q, setQ] = useState("");
  const [dq, setDq] = useState("");
  useEffect(() => {
    const t = setTimeout(() => setDq(q), 250);
    return () => clearTimeout(t);
  }, [q]);
  const { data, setData, error, loading, reload } = useAsync(() => api.outreach(profile.id, status || undefined, dq || undefined), [profile.id, status, dq]);
  const all = useAsync(() => api.outreach(profile.id), [profile.id, data]);
  const counts = (all.data ?? []).reduce<Record<string, number>>((acc, o) => ({ ...acc, [o.status]: (acc[o.status] || 0) + 1 }), {});

  return (
    <>
      <PageHeader title="Outreach tracker" subtitle="A lightweight CRM for every founder you have saved, drafted or contacted. “Contacted” is a manual record — FounderScope never sends email." />
      <div className="mb-4 flex flex-wrap gap-1.5">
        <button onClick={() => setStatus("")} className={`rounded-full border px-3 py-1 text-xs cursor-pointer ${!status ? "border-ink bg-ink text-white" : "border-line-2 bg-surface text-ink-2"}`}>
          All <span className="tabular-nums opacity-70">{all.data?.length ?? ""}</span>
        </button>
        {STATUSES.map((s) => (
          <button key={s} onClick={() => setStatus(s)} className={`rounded-full border px-3 py-1 text-xs cursor-pointer ${status === s ? "border-ink bg-ink text-white" : "border-line-2 bg-surface text-ink-2"}`}>
            {STATUS_LABELS[s]} <span className="tabular-nums opacity-70">{counts[s] ?? 0}</span>
          </button>
        ))}
      </div>
      <label className="relative mb-4 block max-w-sm">
        <span className="sr-only">Search outreach</span>
        <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-ink-3" aria-hidden />
        <input className="input !pl-8" placeholder="Search founder, startup or notes…" value={q} onChange={(e) => setQ(e.target.value)} />
      </label>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {loading && !data && <Spinner />}
      {data && data.length === 0 && (
        <EmptyState icon={<ListChecks className="size-7" />} title={status || q ? "Nothing matches this filter" : "No outreach yet"}
          action={!status && !q ? <ButtonLink href="/discover">Find founders</ButtonLink> : undefined}>
          Saving a founder or generating a draft creates a tracker entry automatically.
        </EmptyState>
      )}
      {data && data.length > 0 && (
        <Card>
          <div className="hidden grid-cols-[1.4fr_1.4fr_170px_150px_80px] gap-3 border-b border-line px-4 py-2 text-xs font-medium text-ink-3 md:grid">
            <span>Founder</span><span>Email subject</span><span>Status</span><span>Next follow-up</span><span />
          </div>
          <ul className="divide-y divide-line">
            {data.map((o) => (
              <Row key={o.id} o={o} onChange={(n) => setData((d) => d && (status && n.status !== status ? d.filter((x) => x.id !== n.id) : d.map((x) => (x.id === n.id ? n : x))))} />
            ))}
          </ul>
        </Card>
      )}
      <p className="mt-3 text-xs text-ink-3">
        Status legend:{" "}
        {STATUSES.map((s) => <Badge key={s} tone={TONE[s] ?? "neutral"} className="mr-1">{STATUS_LABELS[s]}</Badge>)}
      </p>
    </>
  );
}
