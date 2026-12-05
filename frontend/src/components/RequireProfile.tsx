"use client";

import { useState } from "react";
import { Sparkles, UserRound } from "lucide-react";
import { useWorkspace } from "@/lib/workspace";
import { Button, ButtonLink, EmptyState, ErrorBox, Spinner } from "./ui";
import type { Profile } from "@/lib/api";

/** Renders children only when a workspace profile is active; otherwise offers demo mode / profile creation. */
export function RequireProfile({ children, what }: { children: (p: Profile) => React.ReactNode; what: string }) {
  const { profile, loading, error, startDemo } = useWorkspace();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (loading) return <Spinner />;
  if (error) return <ErrorBox message={error} onRetry={() => location.reload()} />;
  if (profile) return <>{children(profile)}</>;
  return (
    <EmptyState
      icon={<UserRound className="size-7" />}
      title={`A profile is needed to ${what}`}
      action={
        <div className="flex flex-col items-center gap-3">
          <div className="flex gap-2">
            <Button
              loading={busy}
              onClick={async () => {
                setBusy(true);
                setErr(null);
                try {
                  await startDemo();
                } catch (e) {
                  setErr(e instanceof Error ? e.message : String(e));
                } finally {
                  setBusy(false);
                }
              }}
            >
              <Sparkles className="size-4" /> Start demo mode
            </Button>
            <ButtonLink href="/profile" variant="secondary">
              Create my profile
            </ButtonLink>
          </div>
          {err && <ErrorBox message={err} />}
        </div>
      }
    >
      Demo mode loads a clearly labelled fictional sample profile so you can explore every feature. Or upload your CV
      to build your own.
    </EmptyState>
  );
}
