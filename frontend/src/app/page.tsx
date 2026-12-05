"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ArrowRight, FileSearch, FileText, ListChecks, Scale, ShieldCheck, Sparkles, UserRound } from "lucide-react";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { useWorkspace } from "@/lib/workspace";
import { Logo } from "@/components/Logo";
import { Button, ErrorBox } from "@/components/ui";

const STEPS = [
  { icon: UserRound, title: "Add your background", body: "Upload a CV (parsed locally, never stored) or fill in a profile. Edit anything the parser got wrong." },
  { icon: FileSearch, title: "Find relevant founders", body: "Search a sourced database of Indian startups. Every founder is ranked with a transparent five-part score." },
  { icon: FileText, title: "Draft honest emails", body: "Drafts are built only from facts in your profile and the cited sources — with the facts listed beside the draft." },
  { icon: ListChecks, title: "Track what happens", body: "A lightweight CRM for saved, drafted, contacted and replied founders, with notes and follow-up dates." },
];

const PRINCIPLES = [
  { icon: ShieldCheck, title: "Sourced, not scraped", body: "Each startup and founder links to the public page that supports it. Unknown means unknown — we never guess emails." },
  { icon: Scale, title: "Explainable matching", body: "30% skills · 25% domain · 20% product · 15% experience · 10% location & role. You can see every point." },
  { icon: Sparkles, title: "Zero paid APIs", body: "Deterministic matching and fact-grounded templates. Runs on free tiers; no LLM keys required." },
];

export default function Landing() {
  const router = useRouter();
  const { profile, startDemo } = useWorkspace();
  const stats = useAsync(() => api.dbStats(), []);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const demo = async () => {
    setBusy(true);
    setErr(null);
    try {
      await startDemo();
      router.push("/dashboard");
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
      setBusy(false);
    }
  };

  const s = stats.data;
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Logo />
        <nav className="flex items-center gap-1 text-sm">
          <Link href="/database" className="hidden rounded-lg px-3 py-2 text-ink-2 hover:bg-black/5 sm:inline">Database</Link>
          <Link href="/discover" className="hidden rounded-lg px-3 py-2 text-ink-2 hover:bg-black/5 sm:inline">Discover</Link>
          {profile ? (
            <Link href="/dashboard" className="rounded-lg bg-ink px-3.5 py-2 font-medium text-white hover:bg-black">Open workspace</Link>
          ) : (
            <Link href="/profile" className="rounded-lg border border-line-2 bg-surface px-3.5 py-2 font-medium hover:border-ink-3">Create profile</Link>
          )}
        </nav>
      </header>

      <section className="mx-auto max-w-6xl px-5 pb-16 pt-12 sm:pt-20">
        <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs text-ink-2">
          <span className="size-1.5 rounded-full bg-accent" /> India-first founder intelligence
        </p>
        <h1 className="max-w-3xl font-serif text-5xl leading-[1.05] tracking-tight text-ink sm:text-6xl">
          Reach the right Indian founders — <em className="text-accent">for reasons you can explain.</em>
        </h1>
        <p className="mt-6 max-w-2xl text-lg leading-relaxed text-ink-2">
          FounderScope matches your background against a hand-sourced database of Indian startups, shows exactly why each founder is
          relevant, and helps you write outreach that only says things that are true.
        </p>
        <div className="mt-8 flex flex-wrap items-center gap-3">
          <Button onClick={demo} loading={busy} className="!px-5 !py-2.5 !text-[15px]">
            <Sparkles className="size-4" /> Explore in demo mode
          </Button>
          <Link href="/profile" className="inline-flex items-center gap-1.5 rounded-lg border border-line-2 bg-surface px-5 py-2.5 text-[15px] font-medium hover:border-ink-3">
            Start with my CV <ArrowRight className="size-4" />
          </Link>
        </div>
        <p className="mt-3 text-xs text-ink-3">Demo mode uses a clearly labelled fictional profile. No sign-up, no email is ever sent to a founder.</p>
        {err && <div className="mt-4 max-w-xl"><ErrorBox message={err} /></div>}

        <div className="mt-14 grid max-w-3xl grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-4">
          {[
            [s?.startups, "Indian startups"],
            [s?.founders, "founders, each cited"],
            [s?.sources, "source citations"],
            [s ? Object.keys(s.by_city).length : undefined, "cities covered"],
          ].map(([v, l]) => (
            <div key={l as string} className="bg-surface px-5 py-4">
              <div className="font-serif text-3xl tabular-nums">{v ?? "—"}</div>
              <div className="text-xs text-ink-3">{l}</div>
            </div>
          ))}
        </div>
        {stats.error && <p className="mt-2 text-xs text-bad">Live statistics unavailable: {stats.error}</p>}
      </section>

      <section className="border-y border-line bg-surface">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <h2 className="font-serif text-3xl tracking-tight">How it works</h2>
          <div className="mt-8 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(({ icon: Icon, title, body }, i) => (
              <div key={title}>
                <div className="flex items-center gap-2 text-xs font-medium text-ink-3">
                  <span className="flex size-6 items-center justify-center rounded-full bg-accent-soft text-accent">{i + 1}</span>
                  <Icon className="size-4" aria-hidden />
                </div>
                <h3 className="mt-3 font-medium">{title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-ink-2">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-16">
        <div className="grid gap-10 lg:grid-cols-[1fr_1.3fr]">
          <div>
            <h2 className="font-serif text-3xl tracking-tight">Why an India-first database</h2>
            <p className="mt-3 text-ink-2">
              Global tools are thin on Indian founders, and what they do have is often stale or guessed. FounderScope starts from official
              team pages, accelerator listings and reputable Indian business press, and records the source and an evidence quote for
              every claim.
            </p>
            <p className="mt-3 text-sm text-ink-3">For students and engineers looking for roles, builders seeking collaborators, and anyone who wants a short, honest list over a long, noisy one.</p>
          </div>
          <div className="grid gap-3">
            {PRINCIPLES.map(({ icon: Icon, title, body }) => (
              <div key={title} className="flex gap-4 rounded-xl border border-line bg-surface p-5">
                <Icon className="mt-0.5 size-5 shrink-0 text-accent" aria-hidden />
                <div>
                  <h3 className="font-medium">{title}</h3>
                  <p className="mt-1 text-sm text-ink-2">{body}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-5 py-6 text-xs text-ink-3 sm:flex-row sm:justify-between">
          <span>FounderScope — built for the Proofr founding engineer assignment. Test-only outreach; data from public sources.</span>
          <Link href="/database" className="hover:text-ink">Data provenance →</Link>
        </div>
      </footer>
    </div>
  );
}
