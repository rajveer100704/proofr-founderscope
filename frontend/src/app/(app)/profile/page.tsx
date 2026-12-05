"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, FileUp, Plus, Sparkles, Trash2 } from "lucide-react";
import { api, emptyProfile, ParsedCV, ProfileInput, PURPOSE_LABELS } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { useWorkspace } from "@/lib/workspace";
import { ChipSelect, Section, TagInput } from "@/components/FormBits";
import { Button, ErrorBox, PageHeader, Spinner } from "@/components/ui";

const MAX_MB = 5;

function toInput(p: Partial<ProfileInput>): ProfileInput {
  const base = emptyProfile();
  return { ...base, ...Object.fromEntries(Object.entries(p).filter(([k, v]) => k in base && v !== null && v !== undefined)) } as ProfileInput;
}

export default function ProfilePage() {
  const router = useRouter();
  const { profile, setProfile, loading: wsLoading, startDemo, deleteWorkspace } = useWorkspace();
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const meta = useAsync(() => api.meta(), []);
  const demoOnly = !!meta.data?.demo_only;
  const ttl = meta.data?.workspace_ttl_days ?? 0;
  const [form, setForm] = useState<ProfileInput>(emptyProfile());
  const [parsed, setParsed] = useState<ParsedCV["meta"] | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadErr, setUploadErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [savedAt, setSavedAt] = useState<number | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (profile) setForm(toInput(profile));
  }, [profile]);

  const set = <K extends keyof ProfileInput>(k: K, v: ProfileInput[K]) => setForm((f) => ({ ...f, [k]: v }));

  const onFile = async (file: File | undefined) => {
    if (!file) return;
    setUploadErr(null);
    if (!/\.(pdf|docx)$/i.test(file.name)) return setUploadErr("Please upload a PDF or DOCX file.");
    if (file.size > MAX_MB * 1024 * 1024) return setUploadErr(`File is larger than ${MAX_MB} MB.`);
    setUploading(true);
    try {
      const res = await api.parseCv(file);
      const { meta: m, ...fields } = res;
      // Keep the user's existing preferences; replace CV-derived fields with the extracted draft.
      setForm((f) => ({
        ...toInput({ ...f, ...fields }),
        preferred_stages: f.preferred_stages,
        preferred_locations: f.preferred_locations,
        outreach_purpose: f.outreach_purpose,
        test_email: fields.test_email || f.test_email,
      }));
      setParsed(m);
    } catch (e) {
      setUploadErr(e instanceof Error ? e.message : String(e));
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaveErr(null);
    try {
      const body = { ...form, test_email: form.test_email || null };
      const p = profile ? await api.updateProfile(profile.id, body) : await api.createProfile(body);
      setProfile(p);
      setParsed(null);
      setSavedAt(Date.now());
      if (!profile) router.push("/discover");
    } catch (err) {
      setSaveErr(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  };

  if (wsLoading) return <Spinner />;
  const sectors = meta.data?.sectors ?? [];
  const stages = (meta.data?.stages ?? []).filter((s) => s !== "Unknown");
  const locations = [...(meta.data?.locations ?? []), "Remote"];

  if (demoOnly && !profile) {
    return (
      <>
        <PageHeader title="Create your profile" subtitle="Custom profiles are disabled on this public deployment." />
        <div className="rounded-lg border border-line bg-surface px-4 py-4 text-sm text-ink-2" role="status">
          <p>
            This deployment runs in <strong>demo-only mode</strong>: custom profiles and CV upload are turned off so that no
            personal data is stored on the public server. Explore with the fictional demo profile, or run FounderScope
            locally (see the README) to use your own CV.
          </p>
          <Button type="button" className="mt-3" onClick={async () => { await startDemo(); router.push("/dashboard"); }}>
            <Sparkles className="size-4" /> Explore in demo mode
          </Button>
        </div>
      </>
    );
  }

  return (
    <form onSubmit={save} className="space-y-5" noValidate>
      <PageHeader
        title={profile ? "My profile" : "Create your profile"}
        subtitle="Your background drives matching and email personalisation. Upload a CV to pre-fill, then review every field — nothing is saved until you click Save."
        actions={
          !profile && (
            <Button type="button" variant="secondary" onClick={async () => { await startDemo(); router.push("/dashboard"); }}>
              <Sparkles className="size-4" /> Use demo profile instead
            </Button>
          )
        }
      />

      {profile?.is_demo && (
        <div className="rounded-lg border border-[#f0dcb5] bg-warn-soft px-4 py-3 text-sm text-warn">
          This is the fictional demo profile. Edit it freely, or upload your own CV to see how extraction works.
        </div>
      )}

      {demoOnly && !profile?.is_demo && (
        <div className="rounded-lg border border-line bg-surface px-4 py-3 text-sm text-ink-2" role="status">
          This public deployment runs in <strong>demo-only mode</strong>: custom profiles and CV upload are disabled so no
          personal data is stored here. Use the demo profile, or run FounderScope locally to try it with your own CV.
        </div>
      )}

      {!demoOnly && (
      <Section title="Upload CV" hint="PDF or DOCX, up to 5 MB. Parsed locally on the server with PyMuPDF; the file itself is never stored.">
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => { e.preventDefault(); setDragOver(false); void onFile(e.dataTransfer.files[0]); }}
          className={`flex flex-col items-center justify-center rounded-lg border border-dashed px-4 py-8 text-center transition-colors ${dragOver ? "border-accent bg-accent-soft" : "border-line-2 bg-canvas"}`}
        >
          <FileUp className="mb-2 size-6 text-ink-3" aria-hidden />
          <p className="text-sm text-ink-2">Drag a resume here, or</p>
          <Button type="button" variant="secondary" size="sm" className="mt-2" loading={uploading} onClick={() => fileRef.current?.click()}>
            Choose file
          </Button>
          <input ref={fileRef} type="file" accept=".pdf,.docx" className="hidden" aria-label="Upload CV" onChange={(e) => onFile(e.target.files?.[0])} />
        </div>
        {uploadErr && <div className="mt-3"><ErrorBox message={uploadErr} /></div>}
        {parsed && (
          <div className="mt-3 flex items-start gap-2 rounded-lg border border-[#c5e0dc] bg-accent-soft px-4 py-3 text-sm text-accent">
            <CheckCircle2 className="mt-0.5 size-4 shrink-0" />
            <div>
              Extracted sections: {parsed.sections_found.join(", ") || "none detected"} · {parsed.characters.toLocaleString()} characters.{" "}
              {parsed.note}
            </div>
          </div>
        )}
      </Section>
      )}

      <Section title="Basics">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="full_name">Full name *</label>
            <input id="full_name" className="input" required value={form.full_name} onChange={(e) => set("full_name", e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="headline">Headline</label>
            <input id="headline" className="input" placeholder="e.g. Backend engineer — Python, data pipelines" value={form.headline ?? ""} onChange={(e) => set("headline", e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="test_email">Your own test email</label>
            <input id="test_email" type="email" className="input" placeholder="you@example.com" value={form.test_email ?? ""} onChange={(e) => set("test_email", e.target.value)} />
            <p className="mt-1 text-[11px] text-ink-3">The only address test messages can be exported to.</p>
          </div>
          <div>
            <label className="label" htmlFor="purpose">Outreach purpose</label>
            <select id="purpose" className="input" value={form.outreach_purpose} onChange={(e) => set("outreach_purpose", e.target.value)}>
              {Object.entries(PURPOSE_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label" htmlFor="summary">Summary</label>
            <textarea id="summary" rows={3} className="input" value={form.summary ?? ""} onChange={(e) => set("summary", e.target.value)} />
          </div>
        </div>
      </Section>

      <Section title="Skills" hint="Press Enter or comma to add. Used for the 30% skills component of the match score.">
        <TagInput id="skills" value={form.skills} onChange={(v) => set("skills", v)} placeholder="Python, React, Kubernetes…" />
      </Section>

      <Section
        title="Experience"
        action={<Button type="button" size="sm" variant="secondary" onClick={() => set("experience", [...form.experience, { title: "", company: "", period: "", description: "" }])}><Plus className="size-3" /> Add</Button>}
      >
        {form.experience.length === 0 && <p className="text-sm text-ink-3">No experience added.</p>}
        <div className="space-y-4">
          {form.experience.map((x, i) => (
            <div key={i} className="grid gap-2 rounded-lg border border-line p-3 sm:grid-cols-3">
              <input aria-label="Title" className="input" placeholder="Title" value={x.title} onChange={(e) => set("experience", form.experience.map((y, j) => (j === i ? { ...y, title: e.target.value } : y)))} />
              <input aria-label="Company" className="input" placeholder="Company" value={x.company} onChange={(e) => set("experience", form.experience.map((y, j) => (j === i ? { ...y, company: e.target.value } : y)))} />
              <div className="flex gap-2">
                <input aria-label="Period" className="input" placeholder="Period" value={x.period} onChange={(e) => set("experience", form.experience.map((y, j) => (j === i ? { ...y, period: e.target.value } : y)))} />
                <Button type="button" variant="ghost" size="sm" aria-label="Remove experience" onClick={() => set("experience", form.experience.filter((_, j) => j !== i))}><Trash2 className="size-4" /></Button>
              </div>
              <textarea aria-label="Description" rows={2} className="input sm:col-span-3" placeholder="What you did" value={x.description} onChange={(e) => set("experience", form.experience.map((y, j) => (j === i ? { ...y, description: e.target.value } : y)))} />
            </div>
          ))}
        </div>
      </Section>

      <Section
        title="Projects"
        action={<Button type="button" size="sm" variant="secondary" onClick={() => set("projects", [...form.projects, { name: "", description: "" }])}><Plus className="size-3" /> Add</Button>}
      >
        {form.projects.length === 0 && <p className="text-sm text-ink-3">No projects added.</p>}
        <div className="space-y-3">
          {form.projects.map((x, i) => (
            <div key={i} className="grid gap-2 rounded-lg border border-line p-3">
              <div className="flex gap-2">
                <input aria-label="Project name" className="input" placeholder="Project name" value={x.name} onChange={(e) => set("projects", form.projects.map((y, j) => (j === i ? { ...y, name: e.target.value } : y)))} />
                <Button type="button" variant="ghost" size="sm" aria-label="Remove project" onClick={() => set("projects", form.projects.filter((_, j) => j !== i))}><Trash2 className="size-4" /></Button>
              </div>
              <textarea aria-label="Project description" rows={2} className="input" placeholder="What it does" value={x.description} onChange={(e) => set("projects", form.projects.map((y, j) => (j === i ? { ...y, description: e.target.value } : y)))} />
            </div>
          ))}
        </div>
      </Section>

      <Section
        title="Education"
        action={<Button type="button" size="sm" variant="secondary" onClick={() => set("education", [...form.education, { degree: "", institution: "", period: "" }])}><Plus className="size-3" /> Add</Button>}
      >
        {form.education.length === 0 && <p className="text-sm text-ink-3">No education added.</p>}
        <div className="space-y-2">
          {form.education.map((x, i) => (
            <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_160px_auto]">
              <input aria-label="Degree" className="input" placeholder="Degree" value={x.degree} onChange={(e) => set("education", form.education.map((y, j) => (j === i ? { ...y, degree: e.target.value } : y)))} />
              <input aria-label="Institution" className="input" placeholder="Institution" value={x.institution} onChange={(e) => set("education", form.education.map((y, j) => (j === i ? { ...y, institution: e.target.value } : y)))} />
              <input aria-label="Education period" className="input" placeholder="Period" value={x.period} onChange={(e) => set("education", form.education.map((y, j) => (j === i ? { ...y, period: e.target.value } : y)))} />
              <Button type="button" variant="ghost" size="sm" aria-label="Remove education" onClick={() => set("education", form.education.filter((_, j) => j !== i))}><Trash2 className="size-4" /></Button>
            </div>
          ))}
        </div>
      </Section>

      <Section title="Achievements & links" hint="One per line.">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="achievements">Achievements</label>
            <textarea id="achievements" rows={4} className="input" value={form.achievements.join("\n")} onChange={(e) => set("achievements", e.target.value.split("\n"))} />
          </div>
          <div>
            <label className="label" htmlFor="links">Links (portfolio, GitHub…)</label>
            <textarea id="links" rows={4} className="input" value={form.links.join("\n")} onChange={(e) => set("links", e.target.value.split("\n"))} />
          </div>
        </div>
      </Section>

      <Section title="Preferences" hint="Industries drive the 25% domain component; locations and stages feed the 10% fit component.">
        <div className="space-y-4">
          <div>
            <div className="label">Industry interests</div>
            <ChipSelect label="Industry interests" options={sectors} value={form.interests} onChange={(v) => set("interests", v)} />
          </div>
          <div>
            <div className="label">Preferred startup stage</div>
            <ChipSelect label="Preferred startup stage" options={stages} value={form.preferred_stages} onChange={(v) => set("preferred_stages", v)} />
          </div>
          <div>
            <div className="label">Preferred locations</div>
            <ChipSelect label="Preferred locations" options={locations} value={form.preferred_locations} onChange={(v) => set("preferred_locations", v)} />
          </div>
          <div>
            <label className="label" htmlFor="note">Extra line to include in emails (optional)</label>
            <textarea id="note" rows={2} className="input" placeholder="e.g. I'm available from January for a 6-month internship." value={form.outreach_note ?? ""} onChange={(e) => set("outreach_note", e.target.value)} />
          </div>
        </div>
      </Section>

      <div className="sticky bottom-0 -mx-4 flex flex-wrap items-center gap-3 border-t border-line bg-canvas/95 px-4 py-3 backdrop-blur sm:-mx-8 sm:px-8">
        <Button type="submit" loading={saving} disabled={!form.full_name.trim()}>
          {profile ? "Save changes" : "Create profile"}
        </Button>
        {savedAt && !saveErr && <span className="text-sm text-good" role="status">Saved.</span>}
        {saveErr && <div className="flex-1"><ErrorBox message={saveErr} /></div>}
      </div>

      {profile && (
        <Section
          title="Your data"
          hint={`This workspace is private to this browser: the API only accepts requests that carry its secret key, which is stored here and nowhere else.${ttl > 0 ? ` Workspaces inactive for ${ttl} days are deleted automatically.` : ""}`}
        >
          {confirmDelete ? (
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="text-ink-2">Delete this profile, saved founders, drafts and tracker permanently?</span>
              <Button
                type="button"
                variant="danger"
                size="sm"
                loading={deleting}
                onClick={async () => {
                  setDeleting(true);
                  try {
                    await deleteWorkspace();
                    router.push("/");
                  } catch (err) {
                    setSaveErr(err instanceof Error ? err.message : String(err));
                    setDeleting(false);
                  }
                }}
              >
                Yes, delete everything
              </Button>
              <Button type="button" variant="ghost" size="sm" onClick={() => setConfirmDelete(false)}>Cancel</Button>
            </div>
          ) : (
            <Button type="button" variant="secondary" size="sm" onClick={() => setConfirmDelete(true)}>
              <Trash2 className="size-4" /> Delete this workspace
            </Button>
          )}
        </Section>
      )}
    </form>
  );
}
