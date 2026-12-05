import type { Match } from "@/lib/api";
import { Badge, cx } from "./ui";

/** Shows exactly how a match score is computed: weight × component score = points. */
export function MatchBreakdown({ match, compact = false }: { match: Match; compact?: boolean }) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-ink-2">{match.explanation}</p>
      <div className="space-y-2.5" data-testid="match-breakdown">
        {match.components.map((c) => (
          <div key={c.key}>
            <div className="flex items-baseline justify-between gap-3 text-xs">
              <span className="font-medium text-ink">
                {c.label} <span className="font-normal text-ink-3">· weight {Math.round(c.weight * 100)}%</span>
              </span>
              <span className="tabular-nums text-ink-2">
                {c.score}/100 → <span className="font-semibold text-ink">{c.points.toFixed(1)} pts</span>
              </span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-[#ece9e2]">
              <div
                className={cx("h-full rounded-full", c.score >= 70 ? "bg-accent" : c.score >= 40 ? "bg-[#c48a1f]" : "bg-[#b9b5ab]")}
                style={{ width: `${c.score}%` }}
              />
            </div>
            {!compact && (
              <div className="mt-1 flex flex-wrap items-center gap-1 text-[11px] text-ink-3">
                <span>{c.detail}</span>
                {c.matched.map((m) => (
                  <Badge key={m} tone="accent">
                    {m}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
      <div className="border-t border-line pt-2 text-xs text-ink-3">
        Total = Σ weight × component = <span className="font-semibold text-ink">{match.score}/100</span>.
        {match.implied_by_sector.length > 0 && (
          <> Concepts implied by the startup&apos;s sector (not its description): {match.implied_by_sector.join(", ")}.</>
        )}
      </div>
    </div>
  );
}
