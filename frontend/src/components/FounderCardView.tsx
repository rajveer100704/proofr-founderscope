"use client";

import Link from "next/link";
import { Bookmark, BookmarkCheck, ExternalLink as ExtIcon, Mail, MapPin } from "lucide-react";
import type { FounderCard } from "@/lib/api";
import { Badge, Button, Card, ScoreRing, hostOf } from "./ui";

export function FounderCardView({
  f,
  onToggleSave,
  saving,
}: {
  f: FounderCard;
  onToggleSave?: (f: FounderCard) => void;
  saving?: boolean;
}) {
  const s = f.startup;
  return (
    <Card className="flex flex-col p-4 transition-shadow hover:shadow-[0_2px_12px_rgba(0,0,0,0.05)]">
      <div className="flex items-start gap-3">
        {f.match ? <ScoreRing score={f.match.score} /> : null}
        <div className="min-w-0 flex-1">
          <Link href={`/founders/${f.id}`} className="font-medium text-ink hover:text-accent">
            {f.name}
          </Link>
          <div className="truncate text-xs text-ink-3">
            {f.designation || "Founder"} · <span className="text-ink-2">{s.name}</span>
          </div>
          <div className="mt-1.5 flex flex-wrap gap-1">
            <Badge>{s.sector}</Badge>
            {s.headquarters && (
              <Badge>
                <MapPin className="size-3" aria-hidden /> {s.headquarters.split(" (")[0]}
              </Badge>
            )}
            {s.stage !== "Unknown" && <Badge>{s.stage}</Badge>}
          </div>
        </div>
        {onToggleSave && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onToggleSave(f)}
            loading={saving}
            aria-label={f.saved ? `Remove ${f.name} from saved` : `Save ${f.name}`}
            title={f.saved ? "Saved" : "Save founder"}
          >
            {!saving && (f.saved ? <BookmarkCheck className="size-4 text-accent" /> : <Bookmark className="size-4" />)}
          </Button>
        )}
      </div>

      <p className="mt-3 line-clamp-2 text-sm text-ink-2">{f.background || s.description || "No public background sourced."}</p>

      {f.match && (
        <div className="mt-3 rounded-lg bg-canvas px-3 py-2 text-xs text-ink-2">
          <span className="font-medium text-ink">Why: </span>
          {f.match.explanation}
          {f.match.matched_keywords.length > 0 && (
            <div className="mt-1.5 flex flex-wrap gap-1">
              {f.match.matched_keywords.slice(0, 5).map((k) => (
                <Badge key={k} tone="accent">
                  {k}
                </Badge>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="mt-auto flex items-center justify-between gap-2 pt-3 text-xs">
        <a href={f.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-ink-3 hover:text-accent">
          <ExtIcon className="size-3" aria-hidden /> Source: {hostOf(f.source_url)}
        </a>
        <span className="inline-flex items-center gap-1 text-ink-3">
          <Mail className="size-3" aria-hidden />
          {f.has_public_email ? "Founder-published email" : f.has_company_email ? "Company inbox only" : "No public email"}
        </span>
      </div>
    </Card>
  );
}
