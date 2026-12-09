"use client";

import Script from "next/script";
import { useEffect, useRef } from "react";

const client = process.env.NEXT_PUBLIC_ADSENSE_CLIENT_ID || process.env.NEXT_PUBLIC_ADSENSE_CLIENT || "";
const homeSlot = process.env.NEXT_PUBLIC_ADSENSE_SLOT_HOME_MID || "";
const toolSlot = process.env.NEXT_PUBLIC_ADSENSE_SLOT_TOOL || "";
const hasSlots = /^\d+$/u.test(homeSlot) || /^\d+$/u.test(toolSlot);

declare global {
  interface Window {
    adsbygoogle?: Record<string, unknown>[];
  }
}

export function AdSenseScript() {
  if (!client || !hasSlots) return null;
  return (
    <Script
      async
      src={`https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${encodeURIComponent(client)}`}
      crossOrigin="anonymous"
      strategy="afterInteractive"
    />
  );
}

/**
 * Reusable AdSense placement — disabled unless a publisher ID is configured.
 * Never place inside the editor, uploader, analysis controls or highlighted results.
 */
export function AdSlot({ slot, className }: { slot: string; className?: string }) {
  const adRef = useRef<HTMLElement>(null);
  const slotId = slot === "home-mid" ? homeSlot : toolSlot;

  useEffect(() => {
    if (!client || !/^\d+$/u.test(slotId) || !adRef.current) return;
    try {
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    } catch (error) {
      console.error("Could not initialize the configured AdSense slot.", error);
    }
  }, [slotId]);

  if (!client || !/^\d+$/u.test(slotId)) return null;
  return (
    <aside ref={adRef} aria-label="Advertisement" className={`min-h-24 ${className ?? ""}`}>
      <p className="mb-1 text-center text-[10px] uppercase tracking-wider text-muted">Advertisement</p>
      <ins
        className="adsbygoogle block min-h-20"
        data-ad-client={client}
        data-ad-slot={slotId}
        data-ad-format="auto"
        data-full-width-responsive="true"
      />
    </aside>
  );
}
