export function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden>
        <circle cx="12" cy="12" r="10.5" fill="none" stroke="var(--color-accent)" strokeWidth="1.6" />
        <circle cx="12" cy="12" r="5.5" fill="none" stroke="var(--color-accent)" strokeWidth="1.6" opacity="0.55" />
        <circle cx="16.5" cy="7.5" r="2.2" fill="var(--color-accent)" />
      </svg>
      <span className="font-serif text-[19px] tracking-tight text-ink">FounderScope</span>
    </span>
  );
}
