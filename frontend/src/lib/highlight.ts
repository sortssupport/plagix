// Turns overlapping highlight spans into flat, non-overlapping segments for rendering.

export interface Mark {
  start: number;
  end: number;
  kind: string;
  title?: string;
}

export interface Segment {
  text: string;
  start: number;
  end: number;
  marks: Mark[];
}

/** Priority when spans overlap: the first kind in this list is shown as the segment's color. */
export const KIND_PRIORITY = [
  "identical",
  "minor_changes",
  "related_meaning",
  "exact",
  "near_duplicate",
  "ai",
  "duplicate",
  "grammar",
];

export function segment(text: string, marks: Mark[]): Segment[] {
  const valid = marks
    .map((m) => ({ ...m, start: Math.max(0, m.start), end: Math.min(text.length, m.end) }))
    .filter((m) => m.end > m.start);
  const cuts = new Set<number>([0, text.length]);
  for (const m of valid) {
    cuts.add(m.start);
    cuts.add(m.end);
  }
  const points = [...cuts].sort((a, b) => a - b);
  const out: Segment[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const s = points[i];
    const e = points[i + 1];
    const active = valid.filter((m) => m.start <= s && m.end >= e);
    const prev = out[out.length - 1];
    if (prev && active.length === 0 && prev.marks.length === 0) {
      prev.text += text.slice(s, e);
      prev.end = e;
    } else {
      out.push({ text: text.slice(s, e), start: s, end: e, marks: active });
    }
  }
  return out;
}

export function primaryKind(marks: Mark[]): string | null {
  if (!marks.length) return null;
  return [...marks].sort((a, b) => rank(a.kind) - rank(b.kind))[0].kind;
}

function rank(kind: string): number {
  const i = KIND_PRIORITY.indexOf(kind);
  return i === -1 ? KIND_PRIORITY.length : i;
}

export function countWords(text: string): number {
  const m = text.match(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu);
  return m ? m.length : 0;
}
