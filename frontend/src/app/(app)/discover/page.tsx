"use client";

import { useEffect, useState } from "react";
import { Search, SearchX } from "lucide-react";
import { api, FounderCard } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { useWorkspace } from "@/lib/workspace";
import { FounderCardView } from "@/components/FounderCardView";
import { useSaveToggle } from "@/components/useSaveToggle";
import { EmptyState, ErrorBox, PageHeader, Spinner } from "@/components/ui";

export default function DiscoverPage() {
  const { profileId, loading: wsLoading } = useWorkspace();
  const meta = useAsync(() => api.meta(), []);
  const [q, setQ] = useState("");
  const [debounced, setDebounced] = useState("");
  const [sector, setSector] = useState("");
  const [location, setLocation] = useState("");
  const [stage, setStage] = useState("");
  const [email, setEmail] = useState<"" | "any" | "founder" | "company">("");
  const [sort, setSort] = useState<"match" | "name" | "startup">("match");

  useEffect(() => {
    const t = setTimeout(() => setDebounced(q), 250);
    return () => clearTimeout(t);
  }, [q]);

  const list = useAsync(
    () => api.founders({ q: debounced, sector, location, stage, email: email || undefined, profile_id: profileId, sort: profileId ? sort : sort === "match" ? "name" : sort }),
    [debounced, sector, location, stage, email, sort, profileId],
    !wsLoading,
  );
  const { toggle, pending } = useSaveToggle((f: FounderCard) =>
    list.setData((d) => d && { ...d, items: d.items.map((x) => (x.id === f.id ? { ...x, saved: !x.saved } : x)) }),
  );

  const select = "input !w-auto !py-1.5 pr-8";
  const filtersActive = q || sector || location || stage || email;

  return (
    <>
      <PageHeader
        title="Discover founders"
        subtitle={
          profileId
            ? "Ranked by an explainable match score computed from your profile. Every card links to the public source behind it."
            : "Browsing without a profile. Start demo mode or create a profile to see match scores and explanations."
        }
      />
      <div className="mb-5 flex flex-wrap items-center gap-2">
        <label className="relative min-w-[220px] flex-1">
          <span className="sr-only">Search founders or startups</span>
          <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-ink-3" aria-hidden />
          <input className="input !pl-8" placeholder="Search founder, startup or keyword…" value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        <select aria-label="Sector" className={select} value={sector} onChange={(e) => setSector(e.target.value)}>
          <option value="">All sectors</option>
          {meta.data?.sectors.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select aria-label="Location" className={select} value={location} onChange={(e) => setLocation(e.target.value)}>
          <option value="">All locations</option>
          {meta.data?.locations.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select aria-label="Stage" className={select} value={stage} onChange={(e) => setStage(e.target.value)}>
          <option value="">All stages</option>
          {meta.data?.stages.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select aria-label="Sort" className={select} value={sort} onChange={(e) => setSort(e.target.value as typeof sort)}>
          <option value="match" disabled={!profileId}>Sort: best match</option>
          <option value="name">Sort: founder name</option>
          <option value="startup">Sort: startup</option>
        </select>
        <select aria-label="Email availability" className={select} value={email} onChange={(e) => setEmail(e.target.value as typeof email)}>
          <option value="">Any email status</option>
          <option value="any">Has a published address</option>
          <option value="founder">Founder-published email</option>
          <option value="company">Company inbox only</option>
        </select>
      </div>

      {list.error && <ErrorBox message={list.error} onRetry={list.reload} />}
      {list.loading && !list.data && <Spinner />}
      {list.data && (
        <>
          <div className="mb-3 text-xs text-ink-3" aria-live="polite">
            {list.data.total} founder{list.data.total === 1 ? "" : "s"}
            {filtersActive && (
              <button className="ml-2 text-accent hover:underline cursor-pointer" onClick={() => { setQ(""); setSector(""); setLocation(""); setStage(""); setEmail(""); }}>
                Clear filters
              </button>
            )}
          </div>
          {list.data.items.length === 0 ? (
            <EmptyState icon={<SearchX className="size-7" />} title="No founders match these filters">
              Try a broader search or clear a filter.
            </EmptyState>
          ) : (
            <div className={`grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3 ${list.loading ? "opacity-60" : ""}`}>
              {list.data.items.map((f) => (
                <FounderCardView key={f.id} f={f} onToggleSave={profileId ? toggle : undefined} saving={pending === f.id} />
              ))}
            </div>
          )}
        </>
      )}
    </>
  );
}
