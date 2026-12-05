"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  Bookmark,
  Compass,
  Database,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Mail,
  Menu,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";
import { useWorkspace } from "@/lib/workspace";
import { Button, cx } from "./ui";
import { Logo } from "./Logo";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/profile", label: "My Profile", icon: UserRound },
  { href: "/discover", label: "Discover Founders", icon: Compass },
  { href: "/saved", label: "Saved Founders", icon: Bookmark },
  { href: "/emails", label: "Email Workspace", icon: Mail },
  { href: "/outreach", label: "Outreach Tracker", icon: ListChecks },
  { href: "/database", label: "Database & Sources", icon: Database },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { profile, startDemo, signOut } = useWorkspace();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const demo = async () => {
    setBusy(true);
    try {
      await startDemo();
      router.push("/dashboard");
    } finally {
      setBusy(false);
    }
  };

  const nav = (
    <nav className="flex flex-col gap-0.5" aria-label="Main">
      {NAV.map(({ href, label, icon: Icon }) => {
        const active = pathname === href || pathname.startsWith(href + "/") || (href === "/discover" && pathname.startsWith("/founders"));
        return (
          <Link
            key={href}
            href={href}
            onClick={() => setOpen(false)}
            className={cx(
              "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition-colors",
              active ? "bg-surface font-medium text-ink shadow-sm ring-1 ring-line" : "text-ink-2 hover:bg-black/[0.04]",
            )}
            aria-current={active ? "page" : undefined}
          >
            <Icon className={cx("size-4", active ? "text-accent" : "text-ink-3")} aria-hidden />
            {label}
          </Link>
        );
      })}
    </nav>
  );

  const workspace = (
    <div className="rounded-lg border border-line bg-surface p-3 text-xs">
      {profile ? (
        <>
          <div className="text-ink-3">Workspace</div>
          <div className="mt-0.5 truncate font-medium text-ink">{profile.full_name}</div>
          {profile.is_demo && <div className="mt-1 text-[11px] text-warn">Demo mode · fictional sample profile</div>}
          <button
            onClick={() => {
              signOut();
              router.push("/");
            }}
            className="mt-2 inline-flex items-center gap-1 text-ink-3 hover:text-ink cursor-pointer"
          >
            <LogOut className="size-3" aria-hidden /> Leave workspace (this browser forgets it)
          </button>
        </>
      ) : (
        <>
          <div className="text-ink-2">No active profile.</div>
          <Button size="sm" className="mt-2 w-full" onClick={demo} loading={busy}>
            <Sparkles className="size-3" aria-hidden /> Try demo mode
          </Button>
        </>
      )}
    </div>
  );

  return (
    <div className="min-h-screen lg:flex">
      <aside className="hidden w-64 shrink-0 flex-col gap-6 border-r border-line px-4 py-5 lg:flex lg:sticky lg:top-0 lg:h-screen">
        <Link href="/" className="px-1">
          <Logo />
        </Link>
        {nav}
        <div className="mt-auto">{workspace}</div>
      </aside>

      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-canvas/95 px-4 py-3 backdrop-blur lg:hidden">
        <Link href="/">
          <Logo />
        </Link>
        <button onClick={() => setOpen(true)} aria-label="Open menu" className="rounded-md p-1.5 hover:bg-black/5 cursor-pointer">
          <Menu className="size-5" />
        </button>
      </header>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal>
          <div className="absolute inset-0 bg-black/30" onClick={() => setOpen(false)} />
          <div className="absolute inset-y-0 left-0 flex w-72 flex-col gap-6 bg-canvas p-4">
            <div className="flex items-center justify-between">
              <Logo />
              <button onClick={() => setOpen(false)} aria-label="Close menu" className="rounded-md p-1.5 hover:bg-black/5 cursor-pointer">
                <X className="size-5" />
              </button>
            </div>
            {nav}
            <div className="mt-auto">{workspace}</div>
          </div>
        </div>
      )}

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 lg:py-8">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
