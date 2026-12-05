"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, ApiError, Profile } from "./api";

const KEY = "founderscope.profileId";

type Ctx = {
  profile: Profile | null;
  profileId: number | null;
  loading: boolean;
  error: string | null;
  setProfile: (p: Profile | null) => void;
  startDemo: () => Promise<Profile>;
  signOut: () => void;
};

const WorkspaceContext = createContext<Ctx | null>(null);

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [profile, setProfileState] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const stored = typeof window !== "undefined" ? window.localStorage.getItem(KEY) : null;
    if (!stored) {
      setLoading(false);
      return;
    }
    api
      .getProfile(Number(stored))
      .then(setProfileState)
      .catch((e: ApiError) => {
        if (e.status === 404) window.localStorage.removeItem(KEY);
        else setError(e.message);
      })
      .finally(() => setLoading(false));
  }, []);

  const setProfile = useCallback((p: Profile | null) => {
    setProfileState(p);
    if (p) window.localStorage.setItem(KEY, String(p.id));
    else window.localStorage.removeItem(KEY);
  }, []);

  const startDemo = useCallback(async () => {
    const p = await api.startDemo();
    setProfile(p);
    return p;
  }, [setProfile]);

  const signOut = useCallback(() => setProfile(null), [setProfile]);

  return (
    <WorkspaceContext.Provider value={{ profile, profileId: profile?.id ?? null, loading, error, setProfile, startDemo, signOut }}>
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace(): Ctx {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error("useWorkspace must be used inside WorkspaceProvider");
  return ctx;
}
