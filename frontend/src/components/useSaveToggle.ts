"use client";

import { useState } from "react";
import { api, FounderCard } from "@/lib/api";
import { useWorkspace } from "@/lib/workspace";

/** Save / unsave a founder for the active profile, then let the caller update its local state. */
export function useSaveToggle(onDone: (f: FounderCard) => void) {
  const { profileId } = useWorkspace();
  const [pending, setPending] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const toggle = async (f: FounderCard) => {
    if (!profileId) return;
    setPending(f.id);
    setError(null);
    try {
      if (f.saved) await api.unsave(profileId, f.id);
      else await api.save(profileId, f.id);
      onDone(f);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setPending(null);
    }
  };
  return { toggle, pending, error };
}
