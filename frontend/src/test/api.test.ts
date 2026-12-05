import { describe, expect, it, vi } from "vitest";
import { api, ApiError, qs, setWorkspaceToken } from "@/lib/api";

function mockFetch(status: number, body: unknown) {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(status === 204 ? null : JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }),
  );
}

describe("api client", () => {
  it("builds query strings without empty values", () => {
    expect(qs({ q: "ai", sector: "", profile_id: 3, saved_only: false, x: null })).toBe("?q=ai&profile_id=3");
    expect(qs({})).toBe("");
  });

  it("calls the founders endpoint with filters", async () => {
    const f = mockFetch(200, { total: 0, items: [] });
    await api.founders({ q: "pay", sector: "Fintech Infrastructure", profile_id: 2 });
    expect(String(f.mock.calls[0][0])).toMatch(/\/api\/founders\?q=pay&sector=Fintech\+Infrastructure&profile_id=2$/);
  });

  it("surfaces FastAPI string errors (e.g. the send block policy)", async () => {
    mockFetch(403, { detail: "FounderScope does not send email to founders." });
    await expect(api.sendToFounder(1)).rejects.toMatchObject({ status: 403, message: expect.stringContaining("does not send") });
  });

  it("flattens validation error arrays", async () => {
    mockFetch(422, { detail: [{ loc: ["body", "test_email"], msg: "value is not a valid email address" }] });
    const err = await api.createProfile({} as never).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toBe("test_email: value is not a valid email address");
  });

  it("reports an unreachable backend clearly", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
    await expect(api.meta()).rejects.toMatchObject({ status: 0, message: expect.stringContaining("Cannot reach") });
  });

  it("sends multipart for CV upload without a JSON content type", async () => {
    const f = mockFetch(200, { meta: {} });
    await api.parseCv(new File(["%PDF"], "cv.pdf", { type: "application/pdf" }));
    const init = f.mock.calls[0][1] as RequestInit;
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.headers as Record<string, string>)["Content-Type"]).toBeUndefined(); // browser sets the multipart boundary
  });

  it("sends the workspace token header only when a workspace is active", async () => {
    const f = mockFetch(200, {});
    setWorkspaceToken("secret-token");
    await api.getProfile(7);
    expect((f.mock.calls[0][1]?.headers as Record<string, string>)["X-Workspace-Token"]).toBe("secret-token");
    setWorkspaceToken(null);
    await api.meta();
    expect((f.mock.calls[1][1]?.headers as Record<string, string>)["X-Workspace-Token"]).toBeUndefined();
  });

  it("passes the founder vs company email filter through", async () => {
    const f = mockFetch(200, { total: 0, items: [] });
    await api.founders({ email: "founder" });
    expect(String(f.mock.calls[0][0])).toMatch(/\/api\/founders\?email=founder$/);
  });
});
