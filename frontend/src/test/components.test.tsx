import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { MatchBreakdown } from "@/components/MatchBreakdown";
import { ChipSelect, TagInput } from "@/components/FormBits";
import { FounderCardView } from "@/components/FounderCardView";
import { ScoreRing } from "@/components/ui";
import type { FounderCard, Match } from "@/lib/api";

const match: Match = {
  score: 72,
  explanation: "Alpha (AI Infrastructure) lines up with your skills in Python.",
  matched_keywords: ["Python"],
  implied_by_sector: ["Cloud & DevOps"],
  components: [
    { key: "skills", label: "Skills match", weight: 0.3, score: 100, points: 30, matched: ["Python"], detail: "overlap" },
    { key: "domain", label: "Domain match", weight: 0.25, score: 100, points: 25, matched: [], detail: "sector" },
    { key: "product", label: "Product / interest match", weight: 0.2, score: 0, points: 0, matched: [], detail: "none" },
    { key: "experience", label: "Experience match", weight: 0.15, score: 60, points: 9, matched: [], detail: "some" },
    { key: "location_role", label: "Location & role fit", weight: 0.1, score: 80, points: 8, matched: [], detail: "ok" },
  ],
};

const founder: FounderCard = {
  id: 7,
  name: "Test Founder",
  designation: "Co-founder & CTO",
  background: null,
  linkedin_url: null,
  other_links: [],
  source_url: "https://www.alpha.example.com/about",
  evidence: null,
  last_verified: "2026-12-05",
  startup: {
    id: 1, name: "Alpha", slug: "alpha", website: null, description: "GPU cloud.", sector: "AI Infrastructure", stage: "Unknown",
    headquarters: "Bengaluru", profile_url: null, source_url: "https://alpha.example.com", last_verified: null,
  },
  has_public_email: false,
  has_company_email: false,
  saved: false,
  match,
};

describe("MatchBreakdown", () => {
  it("shows every weighted component and the total", () => {
    render(<MatchBreakdown match={match} />);
    for (const c of match.components) expect(screen.getByText(c.label)).toBeInTheDocument();
    expect(screen.getByText("30.0 pts")).toBeInTheDocument();
    expect(screen.getByText("72/100")).toBeInTheDocument();
    expect(screen.getByText(/implied by the startup's sector/)).toHaveTextContent("Cloud & DevOps");
  });
});

describe("ScoreRing", () => {
  it("exposes an accessible label", () => {
    render(<ScoreRing score={64} />);
    expect(screen.getByRole("img", { name: "Match score 64 out of 100" })).toBeInTheDocument();
  });
});

describe("FounderCardView", () => {
  it("renders sourced fields honestly and toggles save", () => {
    const onToggle = vi.fn();
    render(<FounderCardView f={founder} onToggleSave={onToggle} />);
    expect(screen.getByText("Test Founder")).toHaveAttribute("href", "/founders/7");
    expect(screen.getByText("No public email")).toBeInTheDocument();
    expect(screen.getByText(/Source: alpha.example.com/)).toBeInTheDocument();
    expect(screen.queryByText("Unknown")).not.toBeInTheDocument(); // unknown stage is hidden, not shown as data
    fireEvent.click(screen.getByRole("button", { name: "Save Test Founder" }));
    expect(onToggle).toHaveBeenCalledWith(founder);
  });

  it("never presents a company inbox as a founder email", () => {
    const { rerender } = render(<FounderCardView f={{ ...founder, has_company_email: true }} onToggleSave={() => {}} />);
    expect(screen.getByText("Company inbox only")).toBeInTheDocument();
    expect(screen.queryByText(/Founder-published/)).not.toBeInTheDocument();
    rerender(<FounderCardView f={{ ...founder, has_public_email: true, has_company_email: true }} onToggleSave={() => {}} />);
    expect(screen.getByText("Founder-published email")).toBeInTheDocument();
  });
});

function TagHarness() {
  const [v, setV] = useState<string[]>(["Python"]);
  return <TagInput id="t" value={v} onChange={setV} />;
}
function ChipHarness() {
  const [v, setV] = useState<string[]>([]);
  return <ChipSelect label="Sectors" options={["Fintech", "HR Tech"]} value={v} onChange={setV} />;
}

describe("form controls", () => {
  it("TagInput adds on Enter, de-duplicates case-insensitively and removes", () => {
    render(<TagHarness />);
    const input = document.getElementById("t") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "Go, python" } });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(screen.getByText("Go")).toBeInTheDocument();
    expect(screen.getAllByText(/python/i)).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "Remove Go" }));
    expect(screen.queryByText("Go")).not.toBeInTheDocument();
  });

  it("ChipSelect toggles aria-pressed", () => {
    render(<ChipHarness />);
    const chip = screen.getByRole("button", { name: "Fintech" });
    expect(chip).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(chip);
    expect(chip).toHaveAttribute("aria-pressed", "true");
  });
});
