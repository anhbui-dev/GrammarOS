import { STICKERS } from "@/lib/stickers";

export type StickerName = keyof typeof STICKERS;

/** Die-cut white edge shared by every sticker; mounted once in the root layout. */
export function StickerDefs() {
  return (
    <svg width="0" height="0" className="absolute" aria-hidden="true">
      <filter id="die" x="-20%" y="-20%" width="140%" height="145%">
        <feMorphology in="SourceAlpha" operator="dilate" radius="4" result="d" />
        <feFlood floodColor="white" />
        <feComposite in2="d" operator="in" result="edge" />
        <feDropShadow in="edge" dx="0" dy="2" stdDeviation="1.2" floodColor="black" floodOpacity=".22" result="s" />
        <feMerge><feMergeNode in="s" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
    </svg>
  );
}

/** Decoration beside text that already says the same thing, so it is hidden from screen readers. */
export function Sticker({ name, className = "size-24" }: { name: StickerName; className?: string }) {
  return (
    <svg viewBox="-8 -10 136 138" aria-hidden="true" className={`shrink-0 ${className}`}>
      <g filter="url(#die)" dangerouslySetInnerHTML={{ __html: STICKERS[name] }} />
    </svg>
  );
}
