"use client";

import Link from "next/link";
import { ArrowRight, CalendarClock, Compass, Sparkles } from "lucide-react";
import { api, STATUS_LABELS, OutreachStatus } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { useWorkspace } from "@/lib/workspace";
import { ButtonLink, Card, EmptyState, ErrorBox, PageHeader, ScoreRing, Spinner, Stat, timeAgo } from "@/components/ui";

export default function DashboardPage() {
  const { profile, profileId, loading: wsLoading } = useWorkspace();
  const { data, error, loading, reload } = useAsync(() => api.dashboard(profileId), [profileId], !wsLoading);

  return (
    <>
      <PageHeader
        title={profile ? `Welcome back${profile.is_demo ? "" : ", " + profile.full_name.split(" ")[0]}` : "Dashboard"}
        subtitle={
          profile?.is_demo
            ? "You are in demo mode with a fictional sample profile. Everything you do here is saved to an isolated demo workspace."
            : "All figures below are live counts from the FounderScope database."
        }
        actions={<ButtonLink href="/discover"><Compass className="size-4" /> Discover founders</ButtonLink>}
      />
      {error && <ErrorBox message={error} onRetry={reload} />}
      {(loading || wsLoading) && !data && <Spinner />}
      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
            <Stat label="Indian startups" value={data.startups} hint="sourced records" />
            <Stat label="Founders" value={data.founders} hint="with citations" />
            <Stat label="Saved founders" value={data.saved} />
            <Stat label="Email drafts" value={data.drafts} />
            <Stat label="Outreach records" value={data.outreach} />
            <Stat label="Follow-ups due" value={data.follow_ups_due} hint="today or overdue" />
          </div>

          {!profile ? (
            <EmptyState icon={<Sparkles className="size-7" />} title="Start with demo mode or your own profile"
              action={<ButtonLink href="/profile">Set up profile</ButtonLink>}>
              Saved founders, drafts and outreach statistics appear once a workspace is active.
            </EmptyState>
          ) : (
            <div className="grid gap-6 lg:grid-cols-5">
              <Card className="min-w-0 p-5 lg:col-span-3">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="font-medium">Best matches for your profile</h2>
                  <Link href="/discover" className="inline-flex items-center gap-1 text-xs text-accent hover:underline">
                    See all <ArrowRight className="size-3" />
                  </Link>
                </div>
                <ul className="divide-y divide-line">
                  {data.top_matches.map((f) => (
                    <li key={f.id} className="flex items-center gap-3 py-3">
                      <ScoreRing score={f.match?.score ?? 0} size={42} />
                      <div className="min-w-0 flex-1">
                        <Link href={`/founders/${f.id}`} className="font-medium hover:text-accent">{f.name}</Link>
                        <div className="truncate text-xs text-ink-3">
                          {f.designation} · {f.startup.name} · {f.startup.sector}
                        </div>
                      </div>
                      <ButtonLink href={`/emails?founder=${f.id}`} variant="secondary" className="!px-2.5 !py-1.5 !text-xs">
                        Draft email
                      </ButtonLink>
                    </li>
                  ))}
                </ul>
              </Card>

              <div className="min-w-0 space-y-6 lg:col-span-2">
                <Card className="p-5">
                  <h2 className="mb-3 font-medium">Pipeline</h2>
                  {data.outreach === 0 ? (
                    <p className="text-sm text-ink-3">No outreach yet. Save a founder or draft an email to start tracking.</p>
                  ) : (
                    <ul className="space-y-2 text-sm">
                      {(Object.keys(STATUS_LABELS) as OutreachStatus[]).filter((s) => data.by_status[s]).map((s) => (
                        <li key={s} className="flex items-center justify-between">
                          <Link href={`/outreach?status=${s}`} className="text-ink-2 hover:text-accent">{STATUS_LABELS[s]}</Link>
                          <span className="tabular-nums font-medium">{data.by_status[s]}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </Card>
                <Card className="p-5">
                  <h2 className="mb-3 font-medium">Recent activity</h2>
                  {data.recent_activity.length === 0 ? (
                    <p className="text-sm text-ink-3">Nothing yet.</p>
                  ) : (
                    <ul className="space-y-2.5">
                      {data.recent_activity.map((a) => (
                        <li key={a.id} className="flex gap-2 text-sm">
                          <CalendarClock className="mt-0.5 size-3.5 shrink-0 text-ink-3" aria-hidden />
                          <div className="min-w-0">
                            <div className="text-ink-2">{a.message}</div>
                            <div className="text-[11px] text-ink-3">{timeAgo(a.created_at)}</div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </Card>
              </div>
            </div>
          )}
        </div>
      )}
    </>
  );
}
