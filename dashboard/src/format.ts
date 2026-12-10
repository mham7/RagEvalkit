import type { RunConfig } from "./types";

export const pct = (v: number | null) => (v === null ? "n/a" : `${(v * 100).toFixed(1)}%`);
export const seconds = (ms: number | null) => (ms === null ? "n/a" : `${(ms / 1000).toFixed(1)} s`);
export const usd = (v: number) => `$${v.toFixed(4)}`;
export const when = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
export const configLabel = (c: RunConfig) =>
  `${c.framework} · chunk ${c.chunk_size}/${c.chunk_overlap} · k=${c.k} · ${c.llm_model}${c.guardrails ? "" : " · no guardrails"}`;
