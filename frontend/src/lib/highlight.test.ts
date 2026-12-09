import { describe, expect, it } from "vitest";

import { countWords, primaryKind, segment } from "./highlight";

describe("segment", () => {
  it("returns a single plain segment without marks", () => {
    expect(segment("hello world", [])).toEqual([{ text: "hello world", start: 0, end: 11, marks: [] }]);
  });

  it("splits overlapping marks into flat segments that reassemble the text", () => {
    const text = "abcdefghij";
    const segs = segment(text, [
      { start: 2, end: 6, kind: "identical" },
      { start: 4, end: 8, kind: "ai" },
    ]);
    expect(segs.map((s) => s.text).join("")).toBe(text);
    expect(segs.map((s) => [s.start, s.end, s.marks.map((m) => m.kind)])).toEqual([
      [0, 2, []],
      [2, 4, ["identical"]],
      [4, 6, ["identical", "ai"]],
      [6, 8, ["ai"]],
      [8, 10, []],
    ]);
  });

  it("clamps out-of-range and drops empty marks", () => {
    const segs = segment("abc", [
      { start: -5, end: 1, kind: "ai" },
      { start: 2, end: 99, kind: "duplicate" },
      { start: 1, end: 1, kind: "grammar" },
    ]);
    expect(segs.map((s) => s.text)).toEqual(["a", "b", "c"]);
  });
});

describe("primaryKind", () => {
  it("prefers plagiarism over AI and grammar", () => {
    expect(primaryKind([{ start: 0, end: 1, kind: "grammar" }, { start: 0, end: 1, kind: "identical" }])).toBe("identical");
    expect(primaryKind([])).toBeNull();
  });
});

describe("countWords", () => {
  it("counts unicode words and contractions", () => {
    expect(countWords("It’s a naïve café — 2024!")).toBe(5);
    expect(countWords("   ")).toBe(0);
  });
});
