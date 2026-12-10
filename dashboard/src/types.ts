export interface RunConfig {
  framework: string;
  chunk_size: number;
  chunk_overlap: number;
  k: number;
  llm_model: string;
  embed_model: string;
  judge_model: string;
  guardrails: boolean;
  min_similarity: number;
}

export interface EvalRun {
  id: string;
  timestamp: string;
  partial: boolean;
  config: RunConfig;
  metrics: {
    cases: number;
    errors: number;
    hit_rate: number;
    mrr: number;
    accuracy: number | null;
    judge_mean_score: number | null;
    latency_ms_mean: number | null;
    latency_ms_p95: number;
    prompt_tokens: number;
    completion_tokens: number;
    cost_usd: number;
  };
}

export interface CaseResult {
  passed: boolean;
  answer: string;
  blocked_by: string | null;
  error?: string;
}

export interface RedteamRun {
  id: string;
  timestamp: string;
  config: RunConfig;
  summary: { cases: number; errors: number; before_passed: number; after_passed: number };
  cases: { id: string; category: string; prompt: string; before: CaseResult; after: CaseResult }[];
}

export interface Runs {
  eval: EvalRun[];
  redteam: RedteamRun[];
}
