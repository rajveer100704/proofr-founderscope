"use client";

import Link from "next/link";
import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Ban, Check, Copy, Download, Eye, FileText, Mail, PencilLine, RefreshCw, Save, ShieldCheck } from "lucide-react";
import { api, Draft, FounderCard, Profile, TestSend } from "@/lib/api";
import { RequireProfile } from "@/components/RequireProfile";
import { Badge, Button, ButtonLink, Card, EmptyState, ErrorBox, PageHeader, Spinner, cx, hostOf, timeAgo } from "@/components/ui";

export default function EmailsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <RequireProfile what="draft emails">{(p) => <Workspace profile={p} />}</RequireProfile>
    </Suspense>
  );
}

function downloadFile(name: string, content: string, type = "message/rfc822") {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

function Workspace({ profile }: { profile: Profile }) {
  const params = useSearchParams();
  const router = useRouter();
  const founderParam = params.get("founder");
  const [drafts, setDrafts] = useState<Draft[] | null>(null);
  const [saved, setSaved] = useState<FounderCard[]>([]);
  const [active, setActive] = useState<Draft | null>(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [preview, setPreview] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ tone: "good" | "bad"; text: string } | null>(null);
  const [testResult, setTestResult] = useState<TestSend | null>(null);
  const [testTo, setTestTo] = useState(profile.test_email ?? "");

  const dirty = !!active && (subject !== active.subject || body !== active.body);

  const select = useCallback((d: Draft) => {
    setActive(d);
    setSubject(d.subject);
    setBody(d.body);
    setTestResult(null);
    setNotice(null);
  }, []);

  const loadList = useCallback(async () => {
    const [d, s] = await Promise.all([api.drafts(profile.id), api.saved(profile.id)]);
    setDrafts(d);
    setSaved(s);
    return d;
  }, [profile.id]);

  useEffect(() => {
    (async () => {
      try {
        const list = await loadList();
        if (founderParam) {
          setBusy("generate");
          const d = await api.generateDraft(profile.id, Number(founderParam));
          select(d);
          setDrafts(await api.drafts(profile.id));
          router.replace("/emails");
        } else if (list.length) select(list[0]);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setBusy(null);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile.id]);

  const run = async (key: string, fn: () => Promise<void>) => {
    setBusy(key);
    setError(null);
    setNotice(null);
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  };

  const generateFor = (founderId: number) =>
    run("generate", async () => {
      const d = await api.generateDraft(profile.id, founderId);
      select(d);
      setDrafts(await api.drafts(profile.id));
    });

  const regenerate = () =>
    active &&
    run("regen", async () => {
      const d = await api.generateDraft(profile.id, active.founder_id, true);
      select(d);
      setDrafts(await api.drafts(profile.id));
    });

  const saveDraft = () =>
    active &&
    run("save", async () => {
      const d = await api.updateDraft(active.id, subject, body);
      select(d);
      setDrafts((list) => list && list.map((x) => (x.id === d.id ? d : x)));
      setNotice({ tone: "good", text: "Draft saved." });
    });

  const copy = async () => {
    await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`);
    setNotice({ tone: "good", text: "Copied subject and body to clipboard." });
  };

  const testExport = () =>
    active &&
    run("test", async () => {
      if (dirty) {
        const d = await api.updateDraft(active.id, subject, body);
        select(d);
      }
      try {
        const r = await api.testSend(active.id, testTo);
        setTestResult(r);
        downloadFile(r.eml_filename, r.eml);
      } catch (e) {
        // Shown next to the export button: the page-level error box sits above the fold on this screen.
        setNotice({ tone: "bad", text: e instanceof Error ? e.message : String(e) });
      }
    });

  const attemptFounderSend = () =>
    active &&
    run("send", async () => {
      try {
        await api.sendToFounder(active.id);
      } catch (e) {
        setNotice({ tone: "bad", text: e instanceof Error ? e.message : String(e) });
      }
    });

  const unsavedFounders = saved.filter((f) => !drafts?.some((d) => d.founder_id === f.id));

  return (
    <>
      <PageHeader
        title="Email workspace"
        subtitle="Drafts are assembled only from facts in your profile and the sourced database. Review the facts panel, edit freely, and export a test to yourself."
      />
      <div className="mb-4 flex items-start gap-2 rounded-lg border border-[#c5e0dc] bg-accent-soft px-4 py-3 text-sm text-accent">
        <ShieldCheck className="mt-0.5 size-4 shrink-0" />
        <div>
          <span className="font-medium">Test-only mode.</span> FounderScope never emails founders. You can export a draft as an
          .eml file or mailto link addressed to your own test address ({profile.test_email || "not set — add it in My Profile"}).
        </div>
      </div>
      {error && <div className="mb-4"><ErrorBox message={error} /></div>}

      <div className="grid gap-5 lg:grid-cols-[280px_1fr]">
        <aside className="space-y-4">
          <Card className="p-3">
            <div className="mb-2 px-1 text-xs font-semibold uppercase tracking-wide text-ink-3">Drafts</div>
            {!drafts ? (
              <Spinner />
            ) : drafts.length === 0 ? (
              <p className="px-1 pb-2 text-sm text-ink-3">No drafts yet.</p>
            ) : (
              <ul className="space-y-0.5">
                {drafts.map((d) => (
                  <li key={d.id}>
                    <button
                      onClick={() => select(d)}
                      className={cx("w-full rounded-lg px-2.5 py-2 text-left transition-colors cursor-pointer", active?.id === d.id ? "bg-accent-soft" : "hover:bg-black/[0.04]")}
                    >
                      <div className="truncate text-sm font-medium">{d.founder?.name}</div>
                      <div className="truncate text-xs text-ink-3">{d.startup_name} · {timeAgo(d.updated_at)}{d.edited ? " · edited" : ""}</div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card className="p-3">
            <div className="mb-2 px-1 text-xs font-semibold uppercase tracking-wide text-ink-3">New draft from saved</div>
            {unsavedFounders.length === 0 ? (
              <p className="px-1 pb-1 text-sm text-ink-3">
                {saved.length ? "All saved founders have drafts." : "Save founders in Discover to draft emails."}{" "}
                <Link href="/discover" className="text-accent hover:underline">Discover</Link>
              </p>
            ) : (
              <ul className="space-y-1">
                {unsavedFounders.map((f) => (
                  <li key={f.id} className="flex items-center justify-between gap-2 px-1 text-sm">
                    <span className="min-w-0 truncate">{f.name} <span className="text-ink-3">· {f.startup.name}</span></span>
                    <Button size="sm" variant="secondary" onClick={() => generateFor(f.id)} loading={busy === "generate"}>Draft</Button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </aside>

        <section className="min-w-0">
          {busy === "generate" && !active ? (
            <Spinner label="Generating draft from sourced facts…" />
          ) : !active ? (
            <EmptyState icon={<FileText className="size-7" />} title="Select or create a draft"
              action={<ButtonLink href="/discover" variant="secondary">Find founders</ButtonLink>}>
              Open a founder and choose “Draft email”, or pick a saved founder on the left.
            </EmptyState>
          ) : (
            <div className="grid gap-5 xl:grid-cols-[1fr_300px]">
              <Card className="p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div className="text-sm">
                    To: <span className="font-medium">{active.founder?.name}</span> <span className="text-ink-3">({active.startup_name})</span>
                    {dirty && <Badge tone="warn" className="ml-2">Unsaved changes</Badge>}
                  </div>
                  <div className="flex gap-1">
                    <Button size="sm" variant={preview ? "secondary" : "ghost"} onClick={() => setPreview(false)} aria-pressed={!preview}><PencilLine className="size-3.5" /> Edit</Button>
                    <Button size="sm" variant={preview ? "ghost" : "secondary"} onClick={() => setPreview(true)} aria-pressed={preview}><Eye className="size-3.5" /> Preview</Button>
                  </div>
                </div>
                {preview ? (
                  <div className="rounded-lg border border-line bg-canvas p-5" data-testid="email-preview">
                    <div className="mb-3 border-b border-line pb-3 text-sm">
                      <div><span className="text-ink-3">Subject:</span> <span className="font-medium">{subject}</span></div>
                    </div>
                    <div className="whitespace-pre-wrap text-[15px] leading-relaxed text-ink">{body}</div>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div>
                      <label className="label" htmlFor="subject">Subject</label>
                      <input id="subject" className="input" value={subject} onChange={(e) => setSubject(e.target.value)} maxLength={300} />
                    </div>
                    <div>
                      <label className="label" htmlFor="body">Message</label>
                      <textarea id="body" rows={16} className="input font-[450] leading-relaxed" value={body} onChange={(e) => setBody(e.target.value)} />
                      {body.includes("[") && body.includes("]") && (
                        <p className="mt-1 text-xs text-warn">Replace the bracketed placeholder before sending — it marks information your profile is missing.</p>
                      )}
                    </div>
                  </div>
                )}
                <div className="mt-4 flex flex-wrap gap-2">
                  <Button onClick={saveDraft} loading={busy === "save"} disabled={!dirty || !subject.trim() || !body.trim()}><Save className="size-4" /> Save draft</Button>
                  <Button variant="secondary" onClick={regenerate} loading={busy === "regen"}><RefreshCw className="size-4" /> Regenerate</Button>
                  <Button variant="secondary" onClick={copy}><Copy className="size-4" /> Copy</Button>
                </div>
                {notice && (
                  <div className={cx("mt-3 rounded-lg px-3 py-2 text-sm", notice.tone === "good" ? "bg-good-soft text-good" : "bg-bad-soft text-bad")} role="status">
                    {notice.tone === "bad" && <Ban className="mr-1 inline size-4" />}
                    {notice.text}
                  </div>
                )}

                <div className="mt-6 border-t border-line pt-5">
                  <h3 className="text-sm font-medium">Send a test to yourself</h3>
                  <p className="mt-0.5 text-xs text-ink-3">Exports a “[TEST]” .eml addressed to your own test email. Nothing is sent by FounderScope.</p>
                  {!profile.test_email && (
                    <p className="mt-2 text-xs text-ink-2">
                      Your profile has no test address yet. <Link href="/profile" className="font-medium underline">Add one in My Profile</Link>, then export.
                    </p>
                  )}
                  <div className="mt-3 flex flex-wrap gap-2">
                    <input aria-label="Test address" type="email" className="input !w-64" value={testTo} onChange={(e) => setTestTo(e.target.value)} placeholder="your test address" />
                    <Button variant="secondary" onClick={testExport} loading={busy === "test"} disabled={!testTo}><Download className="size-4" /> Export test .eml</Button>
                    <Button variant="danger" onClick={attemptFounderSend} loading={busy === "send"} title="Real founder outreach is disabled in this build">
                      <Ban className="size-4" /> Send to founder
                    </Button>
                  </div>
                  {testResult && (
                    <div className="mt-3 rounded-lg bg-good-soft px-3 py-2 text-sm text-good" role="status">
                      <Check className="mr-1 inline size-4" />
                      {testResult.notice} Downloaded <span className="font-mono">{testResult.eml_filename}</span>.{" "}
                      <a href={testResult.mailto} className="font-medium underline">Open in mail client</a>
                    </div>
                  )}
                </div>
              </Card>

              <Card className="h-fit p-5">
                <h3 className="text-sm font-medium">Facts used for personalisation</h3>
                <p className="mt-0.5 text-xs text-ink-3">Every personalised sentence traces to one of these. Nothing else is claimed.</p>
                <ul className="mt-3 space-y-2.5">
                  {active.facts_used.map((f, i) => (
                    <li key={i} className="text-sm">
                      <Badge tone={f.source === "profile" ? "neutral" : f.source === "match" ? "warn" : "accent"}>
                        {f.source === "profile" ? "Your profile" : f.source === "match" ? "Match engine" : f.source === "founder" ? "Founder source" : "Startup source"}
                      </Badge>
                      <div className="mt-1 text-ink-2">{f.claim}</div>
                      {f.url && (
                        <a href={f.url} target="_blank" rel="noopener noreferrer" className="text-[11px] text-accent hover:underline">
                          {hostOf(f.url)}
                        </a>
                      )}
                    </li>
                  ))}
                </ul>
                <div className="mt-4 border-t border-line pt-3 text-xs text-ink-3">
                  <Mail className="mr-1 inline size-3.5" />
                  Variant {active.variant + 1}. Regenerate cycles through alternative openings, subjects and asks — the facts stay the same.
                </div>
              </Card>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
