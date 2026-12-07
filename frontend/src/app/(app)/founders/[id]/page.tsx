"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, Bookmark, BookmarkCheck, CheckCircle2, CircleDashed, ExternalLink as ExtIcon, Globe, Mail, ShieldAlert } from "lucide-react";
import { api, Contact, STATUS_LABELS, OutreachStatus } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { useWorkspace } from "@/lib/workspace";
import { MatchBreakdown } from "@/components/MatchBreakdown";
import { Badge, Button, ButtonLink, Card, ErrorBox, ExternalLink, ScoreRing, Spinner, hostOf } from "@/components/ui";

function Field({ label, value, source, missing = "Not publicly available" }: {
  label: string; value: React.ReactNode | null; source?: string | null; missing?: string;
}) {
  const present = value !== null && value !== undefined && value !== "";
  return (
    <div className="grid grid-cols-[120px_1fr] gap-3 border-b border-line py-2.5 text-sm last:border-0 sm:grid-cols-[150px_1fr]">
      <div className="text-ink-3">{label}</div>
      <div className="min-w-0">
        {present ? (
          <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
            <span className="text-ink">{value}</span>
            {source && (
              <a href={source} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-0.5 text-[11px] text-good hover:underline">
                <CheckCircle2 className="size-3" aria-hidden /> Sourced · {hostOf(source)}
              </a>
            )}
          </div>
        ) : (
          <span className="inline-flex items-center gap-1 text-ink-3">
            <CircleDashed className="size-3.5 shrink-0" aria-hidden /> {missing}
          </span>
        )}
      </div>
    </div>
  );
}

function ContactRow({ c, labels }: { c: Contact; labels: Record<string, string> }) {
  const verified = c.verification_status === "verified_public_source";
  return (
    <li className="rounded-lg border border-line p-3">
      <div className="flex flex-wrap items-center gap-2">
        <Mail className="size-4 text-ink-3" aria-hidden />
        <span className="font-mono text-sm">{c.email}</span>
        <Badge tone={c.contact_type === "founder_public" ? "accent" : "neutral"}>
          {c.contact_type === "founder_public" ? "Founder's published address" : "Company general inbox"}
        </Badge>
        <Badge tone={verified ? "good" : "warn"}>{labels[c.verification_status] || c.verification_status}</Badge>
        <Badge tone={c.confidence === "high" ? "good" : c.confidence === "medium" ? "warn" : "bad"}>confidence: {c.confidence}</Badge>
      </div>
      <div className="mt-2 grid gap-1 text-xs text-ink-3">
        {c.contact_type === "company_general" && (
          <div>Shared company address published by the startup. It is not this founder&apos;s personal email.</div>
        )}
        {c.evidence && <div>Evidence: “{c.evidence}”</div>}
        <div>
          Checks: syntax {c.checks.syntax_valid ? "✓" : "✗"} · domain matches website {c.checks.domain_matches_website ? "✓" : "✗"} · on official site{" "}
          {c.checks.published_on_official_site ? "✓" : "✗"} · mailbox existence not verifiable
        </div>
        {typeof c.checks.review_note === "string" && <div className="text-warn">Review note: {c.checks.review_note}</div>}
        <ExternalLink href={c.source_url} className="w-fit">Source: {hostOf(c.source_url)}</ExternalLink>
      </div>
    </li>
  );
}

export default function FounderPage() {
  const { id } = useParams<{ id: string }>();
  const { profileId, loading: wsLoading } = useWorkspace();
  const { data: f, setData, error, loading, reload } = useAsync(() => api.founder(Number(id), profileId), [id, profileId], !wsLoading);
  const meta = useAsync(() => api.meta(), []);
  const [saving, setSaving] = useState(false);

  if (error) return <ErrorBox message={error} onRetry={reload} />;
  if (loading || !f) return <Spinner />;
  const s = f.startup;
  const labels = meta.data?.contact_status_labels || {};

  const toggleSave = async () => {
    if (!profileId) return;
    setSaving(true);
    try {
      if (f.saved) await api.unsave(profileId, f.id);
      else await api.save(profileId, f.id);
      setData({ ...f, saved: !f.saved, outreach_status: f.outreach_status ?? (f.saved ? null : "saved") });
    } finally {
      setSaving(false);
    }
  };

  const startupSources = f.sources.filter((x) => x.founder_id === null);
  const founderSources = f.sources.filter((x) => x.founder_id === f.id);
  // Background citations: founder-linked "… — background" sources; older records cite backgrounds on a startup source.
  const backgroundSources = founderSources.filter((x) => x.supports?.endsWith("— background"));
  const backgroundSource =
    backgroundSources[0]?.url ?? startupSources.find((x) => x.supports?.toLowerCase().includes("background"))?.url ?? null;

  return (
    <div className="space-y-6">
      <Link href="/discover" className="inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink">
        <ArrowLeft className="size-4" /> Discover
      </Link>

      <Card className="p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          {f.match && <ScoreRing score={f.match.score} size={72} />}
          <div className="min-w-0 flex-1">
            <h1 className="font-serif text-3xl tracking-tight">{f.name}</h1>
            <p className="mt-0.5 text-ink-2">
              {f.designation || "Founder"} at <span className="font-medium text-ink">{s.name}</span>
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              <Badge>{s.sector}</Badge>
              {s.headquarters && <Badge>{s.headquarters}</Badge>}
              <Badge>{s.stage === "Unknown" ? "Stage not sourced" : s.stage}</Badge>
              {f.outreach_status && <Badge tone="accent">Tracker: {STATUS_LABELS[f.outreach_status as OutreachStatus]}</Badge>}
            </div>
          </div>
          {profileId && (
            <div className="flex gap-2">
              <Button variant="secondary" onClick={toggleSave} loading={saving}>
                {!saving && (f.saved ? <BookmarkCheck className="size-4 text-accent" /> : <Bookmark className="size-4" />)}
                {f.saved ? "Saved" : "Save"}
              </Button>
              <ButtonLink href={`/emails?founder=${f.id}`}>
                <Mail className="size-4" /> Draft email
              </ButtonLink>
            </div>
          )}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="min-w-0 space-y-6 lg:col-span-3">
          <Card className="p-5">
            <h2 className="mb-3 font-medium">Why this founder matches your profile</h2>
            {f.match ? (
              <MatchBreakdown match={f.match} />
            ) : (
              <p className="text-sm text-ink-3">Start demo mode or create a profile to see a personalised, explainable match.</p>
            )}
          </Card>

          <Card className="p-5">
            <h2 className="mb-1 font-medium">Founder</h2>
            <Field label="Name" value={f.name} source={f.source_url} />
            <Field label="Designation" value={f.designation} source={f.source_url} />
            <Field
              label="Background"
              value={f.background}
              source={f.background ? backgroundSource : null}
              missing="Not publicly documented in the sources we checked (no biography is written without a source)"
            />
            {f.background && !backgroundSource && (
              <p className="border-b border-line pb-2.5 text-xs text-ink-3">
                From the original research pass; no single page is linked to this background (see Sources &amp; provenance).
              </p>
            )}
            {backgroundSources.some((x) => x.evidence) && (
              <ul className="mt-1 space-y-1 border-b border-line pb-2.5 text-xs text-ink-3">
                {backgroundSources.map((x) => x.evidence && (
                  <li key={x.id}>
                    Background evidence ({hostOf(x.url)}): “{x.evidence}”
                  </li>
                ))}
              </ul>
            )}
            <Field label="LinkedIn" value={f.linkedin_url && <ExternalLink href={f.linkedin_url}>Profile linked from official site</ExternalLink>} />
            <Field
              label="Other links"
              value={f.other_links.length ? (
                <span className="flex flex-wrap gap-x-3 gap-y-1">
                  {f.other_links.map((l) => <ExternalLink key={l} href={l} className="break-all">{hostOf(l)}</ExternalLink>)}
                </span>
              ) : null}
            />
            {f.evidence && <p className="mt-2 text-xs text-ink-3">Evidence quote: “{f.evidence}”</p>}
            <p className="mt-2 text-xs text-ink-3">
              Experience and education are shown only as far as the cited sources state them in the background above; FounderScope does not
              store a separate work history or degree list it could not source.
            </p>
          </Card>

          <Card className="p-5">
            <h2 className="mb-1 font-medium">Startup</h2>
            <Field label="Company" value={s.name} source={s.source_url} />
            <Field label="Website" value={s.website && <ExternalLink href={s.website}><Globe className="mr-1 inline size-3.5" />{hostOf(s.website)}</ExternalLink>} />
            <Field label="What they do" value={s.description} source={s.source_url} />
            <Field label="Sector" value={s.sector} />
            <Field label="Headquarters" value={s.headquarters} />
            <Field label="Stage" value={s.stage === "Unknown" ? null : s.stage} />
            <Field label="Profile" value={s.profile_url && <ExternalLink href={s.profile_url}>{hostOf(s.profile_url)}</ExternalLink>} />
            <Field label="Last verified" value={f.last_verified} />
          </Card>
        </div>

        <div className="min-w-0 space-y-6 lg:col-span-2">
          <Card className="p-5">
            <h2 className="mb-3 font-medium">Contact availability</h2>
            {f.contacts.length === 0 && f.company_contacts.length === 0 && (
              <p className="flex items-start gap-2 text-sm text-ink-3">
                <ShieldAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
                No email address is published on the sources we checked. FounderScope never guesses addresses.
              </p>
            )}
            {f.contacts.length === 0 && f.company_contacts.length > 0 && (
              <p className="mb-3 text-sm text-ink-3">No personal address published for {f.name.split(" ")[0]}; only the company inbox below.</p>
            )}
            <ul className="space-y-2">
              {[...f.contacts, ...f.company_contacts].map((c) => <ContactRow key={c.id} c={c} labels={labels} />)}
            </ul>
          </Card>

          <Card className="p-5">
            <h2 className="mb-3 font-medium">Sources & provenance</h2>
            <ul className="space-y-3 text-sm">
              {[...founderSources, ...startupSources].map((src) => (
                <li key={src.id} className="border-l-2 border-line pl-3">
                  <a href={src.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 font-medium text-ink hover:text-accent">
                    {src.source_name} <ExtIcon className="size-3" aria-hidden />
                  </a>
                  <div className="text-xs text-ink-3">{hostOf(src.url)} · checked {src.date_checked ?? "—"}</div>
                  {src.supports && <div className="mt-0.5 text-xs text-ink-2">Supports: {src.supports}</div>}
                  {src.evidence && <div className="mt-0.5 text-xs italic text-ink-3">“{src.evidence}”</div>}
                  {src.notes && <div className="mt-1 rounded bg-warn-soft px-2 py-1 text-xs text-warn">Note: {src.notes}</div>}
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
