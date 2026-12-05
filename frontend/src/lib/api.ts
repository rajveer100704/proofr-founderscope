// Typed client for the FounderScope FastAPI backend.

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export type Experience = { title: string; company: string; period: string; description: string };
export type Education = { degree: string; institution: string; period: string };
export type Project = { name: string; description: string };

export type ProfileInput = {
  full_name: string;
  headline: string | null;
  test_email: string | null;
  summary: string | null;
  skills: string[];
  experience: Experience[];
  education: Education[];
  projects: Project[];
  achievements: string[];
  links: string[];
  interests: string[];
  preferred_stages: string[];
  preferred_locations: string[];
  outreach_purpose: string;
  outreach_note: string | null;
};
export type Profile = ProfileInput & { id: number; is_demo: boolean; created_at: string; updated_at: string };
export type CreatedProfile = Profile & { workspace_token: string };
export type ParsedCV = Partial<ProfileInput> & {
  meta: { characters: number; sections_found: string[]; detected_skill_concepts: string[]; note: string };
};

export type Startup = {
  id: number;
  name: string;
  slug: string;
  website: string | null;
  description: string | null;
  sector: string;
  stage: string;
  headquarters: string | null;
  profile_url: string | null;
  source_url: string;
  last_verified: string | null;
};
export type Contact = {
  id: number;
  founder_id: number | null;
  email: string;
  contact_type: "founder_public" | "company_general";
  source_url: string;
  evidence: string | null;
  verification_status: string;
  confidence: "high" | "medium" | "low";
  checks: Record<string, boolean | string | null>;
  last_verified: string | null;
};
export type Source = {
  id: number;
  founder_id: number | null;
  source_name: string;
  url: string;
  supports: string | null;
  evidence: string | null;
  date_checked: string | null;
  notes: string | null;
};
export type MatchComponent = {
  key: string;
  label: string;
  weight: number;
  score: number;
  points: number;
  matched: string[];
  detail: string;
};
export type Match = {
  score: number;
  components: MatchComponent[];
  matched_keywords: string[];
  implied_by_sector: string[];
  explanation: string;
};
export type FounderCard = {
  id: number;
  name: string;
  designation: string | null;
  background: string | null;
  linkedin_url: string | null;
  other_links: string[];
  source_url: string;
  evidence: string | null;
  last_verified: string | null;
  startup: Startup;
  has_public_email: boolean;
  has_company_email: boolean;
  saved: boolean;
  match: Match | null;
};
export type FounderDetail = FounderCard & {
  contacts: Contact[];
  company_contacts: Contact[];
  sources: Source[];
  outreach_status: string | null;
};
export type Fact = { claim: string; source: "profile" | "founder" | "startup" | "match"; url: string | null };
export type Draft = {
  id: number;
  profile_id: number;
  founder_id: number;
  subject: string;
  body: string;
  facts_used: Fact[];
  variant: number;
  edited: boolean;
  created_at: string;
  updated_at: string;
  founder: Omit<FounderCard, "startup" | "match" | "saved" | "has_public_email" | "has_company_email"> | null;
  startup_name: string | null;
};
export type TestSend = { ok: boolean; mode: string; to_address: string; mailto: string; eml_filename: string; eml: string; notice: string };
export type OutreachStatus = "saved" | "draft" | "test_prepared" | "test_sent" | "contacted" | "replied" | "follow_up" | "closed";
export type Outreach = {
  id: number;
  profile_id: number;
  founder_id: number;
  draft_id: number | null;
  subject: string | null;
  status: OutreachStatus;
  next_follow_up: string | null;
  notes: string | null;
  last_activity: string;
  created_at: string;
  founder_name: string;
  founder_designation: string | null;
  startup_name: string;
  startup_id: number;
};
export type Activity = { id: number; founder_id: number | null; kind: string; message: string; created_at: string };
export type Dashboard = {
  startups: number;
  founders: number;
  saved: number;
  drafts: number;
  outreach: number;
  by_status: Partial<Record<OutreachStatus, number>>;
  follow_ups_due: number;
  recent_activity: Activity[];
  top_matches: FounderCard[];
};
export type Meta = {
  demo_only?: boolean;
  workspace_ttl_days?: number;
  sectors: string[];
  stages: string[];
  locations: string[];
  outreach_statuses: OutreachStatus[];
  purposes: Record<string, string>;
  match_weights: Record<string, number>;
  contact_status_labels: Record<string, string>;
};
export type DbStats = {
  startups: number;
  founders: number;
  sources: number;
  distinct_source_domains: number;
  founders_with_public_email: number;
  startups_with_company_email: number;
  founders_with_linkedin: number;
  founders_with_background: number;
  contacts: number;
  contacts_by_status: Record<string, number>;
  by_sector: Record<string, number>;
  by_city: Record<string, number>;
  by_stage: Record<string, number>;
  last_verified: string | null;
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

function errorMessage(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown })?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: (string | number)[]; msg?: string }) => `${(d.loc || []).filter((x) => x !== "body").join(".")}: ${d.msg}`)
      .join("; ");
  }
  return `Request failed (${status})`;
}

/** Capability token for the current workspace. Sent on every request; the API only stores its hash. */
let workspaceToken: string | null = null;
export function setWorkspaceToken(token: string | null) {
  workspaceToken = token;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  const headers: Record<string, string> = { ...(init?.headers as Record<string, string> | undefined) };
  if (!(init?.body instanceof FormData)) headers["Content-Type"] = "application/json";
  if (workspaceToken) headers["X-Workspace-Token"] = workspaceToken;
  try {
    res = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, `Cannot reach the FounderScope API at ${API_URL}. Is the backend running?`);
  }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, errorMessage(res.status, body));
  return body as T;
}

export function qs(params: Record<string, string | number | boolean | null | undefined>): string {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "" && v !== false) p.set(k, String(v));
  });
  const s = p.toString();
  return s ? `?${s}` : "";
}

const json = (b: unknown) => JSON.stringify(b);

export const api = {
  meta: () => request<Meta>("/api/meta"),
  dbStats: () => request<DbStats>("/api/database/stats"),
  startups: () => request<Startup[]>("/api/startups"),
  dashboard: (profileId?: number | null) => request<Dashboard>(`/api/dashboard${qs({ profile_id: profileId })}`),

  startDemo: () => request<CreatedProfile>("/api/demo", { method: "POST" }),
  getProfile: (id: number) => request<Profile>(`/api/profiles/${id}`),
  createProfile: (p: ProfileInput) => request<CreatedProfile>("/api/profiles", { method: "POST", body: json(p) }),
  deleteProfile: (id: number) => request<void>(`/api/profiles/${id}`, { method: "DELETE" }),
  updateProfile: (id: number, p: ProfileInput) => request<Profile>(`/api/profiles/${id}`, { method: "PUT", body: json(p) }),
  parseCv: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<ParsedCV>("/api/profiles/parse-cv", { method: "POST", body: fd });
  },

  founders: (params: Record<string, string | number | boolean | null | undefined>) =>
    request<{ total: number; items: FounderCard[] }>(`/api/founders${qs(params)}`),
  founder: (id: number, profileId?: number | null) => request<FounderDetail>(`/api/founders/${id}${qs({ profile_id: profileId })}`),

  saved: (profileId: number) => request<FounderCard[]>(`/api/saved?profile_id=${profileId}`),
  save: (profileId: number, founderId: number) =>
    request<{ saved: boolean }>("/api/saved", { method: "POST", body: json({ profile_id: profileId, founder_id: founderId }) }),
  unsave: (profileId: number, founderId: number) => request<{ saved: boolean }>(`/api/saved/${profileId}/${founderId}`, { method: "DELETE" }),

  drafts: (profileId: number) => request<Draft[]>(`/api/drafts?profile_id=${profileId}`),
  generateDraft: (profileId: number, founderId: number, regenerate = false) =>
    request<Draft>("/api/drafts/generate", { method: "POST", body: json({ profile_id: profileId, founder_id: founderId, regenerate }) }),
  updateDraft: (id: number, subject: string, body: string) =>
    request<Draft>(`/api/drafts/${id}`, { method: "PUT", body: json({ subject, body }) }),
  deleteDraft: (id: number) => request<void>(`/api/drafts/${id}`, { method: "DELETE" }),
  testSend: (id: number, to: string) => request<TestSend>(`/api/drafts/${id}/test-send`, { method: "POST", body: json({ to_address: to }) }),
  sendToFounder: (id: number) => request<never>(`/api/drafts/${id}/send`, { method: "POST" }),

  outreach: (profileId: number, status?: string, q?: string) => request<Outreach[]>(`/api/outreach${qs({ profile_id: profileId, status, q })}`),
  createOutreach: (profileId: number, founderId: number, status: OutreachStatus) =>
    request<Outreach>("/api/outreach", { method: "POST", body: json({ profile_id: profileId, founder_id: founderId, status }) }),
  updateOutreach: (id: number, patch: { status?: OutreachStatus; notes?: string; next_follow_up?: string | null; clear_follow_up?: boolean }) =>
    request<Outreach>(`/api/outreach/${id}`, { method: "PATCH", body: json(patch) }),
  deleteOutreach: (id: number) => request<void>(`/api/outreach/${id}`, { method: "DELETE" }),
};

export const STATUS_LABELS: Record<OutreachStatus, string> = {
  saved: "Saved",
  draft: "Draft",
  test_prepared: "Test prepared",
  test_sent: "Test sent",
  contacted: "Contacted (manual)",
  replied: "Replied",
  follow_up: "Follow-up required",
  closed: "Closed",
};

export const PURPOSE_LABELS: Record<string, string> = {
  job: "Explore full-time roles",
  internship: "Explore internships",
  collaboration: "Explore a collaboration",
  advice: "Ask for advice",
  partnership: "Explore a partnership",
  feedback: "Get product feedback",
};

export function emptyProfile(): ProfileInput {
  return {
    full_name: "", headline: "", test_email: "", summary: "", skills: [], experience: [], education: [], projects: [],
    achievements: [], links: [], interests: [], preferred_stages: [], preferred_locations: [], outreach_purpose: "job",
    outreach_note: "",
  };
}
