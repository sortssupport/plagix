/**
 * Reusable AdSense placement — DISABLED unless NEXT_PUBLIC_ADSENSE_CLIENT is set.
 * Never place inside the editor, uploader, analysis controls or highlighted results.
 * Loading the AdSense script and showing a consent banner (where legally required) must be
 * added together when ads are enabled.
 */
export function AdSlot({ slot, className }: { slot: string; className?: string }) {
  const client = process.env.NEXT_PUBLIC_ADSENSE_CLIENT;
  if (!client) return null;
  return (
    <aside aria-label="Advertisement" className={className}>
      <p className="mb-1 text-center text-[10px] uppercase tracking-wider text-muted">Advertisement</p>
      <ins className="adsbygoogle block" data-ad-client={client} data-ad-slot={slot} data-ad-format="auto" data-full-width-responsive="true" />
    </aside>
  );
}
