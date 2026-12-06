"use client";

import { Bookmark } from "lucide-react";
import { api, FounderCard, Profile } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { RequireProfile } from "@/components/RequireProfile";
import { FounderCardView } from "@/components/FounderCardView";
import { useSaveToggle } from "@/components/useSaveToggle";
import { ButtonLink, EmptyState, ErrorBox, PageHeader, Spinner } from "@/components/ui";

export default function SavedPage() {
  return <RequireProfile what="save founders">{(p) => <Saved profile={p} />}</RequireProfile>;
}

function Saved({ profile }: { profile: Profile }) {
  const { data, setData, error, loading, reload } = useAsync(() => api.saved(profile.id), [profile.id]);
  const { toggle, pending, error: saveErr } = useSaveToggle((f: FounderCard) => setData((d) => d && d.filter((x) => x.id !== f.id)));
  return (
    <>
      <PageHeader title="Saved founders" subtitle="Your shortlist. Saving a founder also adds them to the outreach tracker." />
      {(error || saveErr) && <ErrorBox message={(error || saveErr)!} onRetry={reload} />}
      {loading && !data && <Spinner />}
      {data && data.length === 0 && (
        <EmptyState icon={<Bookmark className="size-7" />} title="No saved founders yet" action={<ButtonLink href="/discover">Discover founders</ButtonLink>}>
          Use the bookmark on any founder card to build your shortlist.
        </EmptyState>
      )}
      {data && data.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {data.map((f) => (
            <div key={f.id} className="flex flex-col">
              <FounderCardView f={f} onToggleSave={toggle} saving={pending === f.id} />
              <ButtonLink href={`/emails?founder=${f.id}`} variant="secondary" className="mt-2">Draft email</ButtonLink>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
