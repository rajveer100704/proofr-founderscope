"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, ApiError, CreatedProfile, Profile, setWorkspaceToken } from "./api";

/** This browser's workspace: its id plus the secret token the API issued at creation. */
const KEY = "founderscope.workspace";
const LEGACY_KEY = "founderscope.profileId"; // pre-token builds; such workspaces cannot be reopened

type Stored = { id: number; token: string };

type Ctx = {
  profile: Profile | null;
  profileId: number | null;
  loading: boolean;
  error: string | null;
  /** Store a freshly created workspace (carries its token) or an updated profile of the current one. */
  setProfile: (p: Profile | CreatedProfile | null) => void;
  startDemo: () => Promise<Profile>;
  signOut: () => void;
  deleteWorkspace: () => Promise<void>;
};

const WorkspaceContext = createContext<Ctx | null>(null);

function readStored(): Stored | null {
  try {
    const raw = window.localStorage.getItem(KEY);
    const v = raw ? (JSON.parse(raw) as Stored) : null;
    return v && typeof v.id === "number" && typeof v.token === "string" ? v : null;
  } catch {
    return null;
  }
}

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [profile, setProfileState] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const clear = useCallback(() => {
    window.localStorage.removeItem(KEY);
    setWorkspaceToken(null);
    setProfileState(null);
  }, []);

  useEffect(() => {
    window.localStorage.removeItem(LEGACY_KEY);
    const stored = readStored();
    if (!stored) {
      setLoading(false);
      return;
    }
    setWorkspaceToken(stored.token);
    api
      .getProfile(stored.id)
      .then(setProfileState)
      .catch((e: ApiError) => {
        if (e.status === 404) clear();
        else setError(e.message);
      })
      .finally(() => setLoading(false));
  }, [clear]);

  const setProfile = useCallback(
    (p: Profile | CreatedProfile | null) => {
      if (!p) return clear();
      if ("workspace_token" in p && p.workspace_token) {
        window.localStorage.setItem(KEY, JSON.stringify({ id: p.id, token: p.workspace_token }));
        setWorkspaceToken(p.workspace_token);
        const { workspace_token: _omit, ...rest } = p;
        void _omit;
        setProfileState(rest);
      } else {
        setProfileState(p);
      }
    },
    [clear],
  );

  const startDemo = useCallback(async () => {
    const p = await api.startDemo();
    setProfile(p);
    return p;
  }, [setProfile]);

  const signOut = useCallback(() => clear(), [clear]);

  const deleteWorkspace = useCallback(async () => {
    if (profile) await api.deleteProfile(profile.id);
    clear();
  }, [profile, clear]);

  return (
    <WorkspaceContext.Provider
      value={{ profile, profileId: profile?.id ?? null, loading, error, setProfile, startDemo, signOut, deleteWorkspace }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace(): Ctx {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error("useWorkspace must be used inside WorkspaceProvider");
  return ctx;
}
