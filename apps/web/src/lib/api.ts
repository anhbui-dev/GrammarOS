// shortcut: response types are hand-written to mirror apps/api/app/main.py; generate them with
// openapi-typescript once the API declares response models.

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, init?: RequestInit & { json?: unknown }): Promise<T> {
  const { json, ...rest } = init ?? {};
  const res = await fetch(`/api/v1${path}`, {
    credentials: "same-origin",
    ...rest,
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...rest.headers },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  const onAuthPage = typeof window !== "undefined" && /^\/(login|register)/.test(location.pathname);
  if (res.status === 401 && typeof window !== "undefined" && !onAuthPage) {
    location.href = "/login";
  }
  if (!res.ok) {
    let title = res.statusText;
    try {
      title = (await res.json()).title ?? title;
    } catch {}
    throw new ApiError(res.status, title);
  }
  return res.json() as Promise<T>;
}

export type Result = "correct" | "correct_alt" | "incorrect" | "unclear";

export type Exercise = {
  id: string;
  type: "mcq" | "gap_fill" | "error_correction" | "transformation" | "production" | "concept";
  phase: string;
  prompt: string;
  sentence: string | null;
  options: string[];
  hint_count: number;
  /** Situation written by AI because the authored ones were used up. */
  ai?: boolean;
};

export type Issue = {
  span: string;
  tag: string;
  severity: string;
  certainty: "error" | "unnatural" | "needs_context";
  correction: string;
  explanation_vi: string;
  rule_id: string | null;
};

export type Feedback = {
  message?: string;
  ai_generated?: boolean;
  ai_failed?: boolean;
  verdict?: string;
  issues?: Issue[];
  alternatives_ok?: string[];
  praise_vi?: string;
  naturalness?: { level: "natural" | "ok" | "awkward"; comment_vi: string; better: string; tips_vi: string[] };
  sources?: { id: string; title: string; url: string }[];
};

export type AttemptOut = {
  attempt_id: string;
  result: Result;
  feedback: Feedback;
  max_rating: number;
  suggested_rating?: number | null;
};

export type Answer = {
  answer: string | null;
  accepted_answers: string[];
  explanation: string;
  model_answer: string | null;
  hints: string[];
};

export type GrammarListItem = {
  id: string;
  title: string;
  category: string;
  cefr_level: string;
  review_status: string;
  state: string;
};

export type Lesson = GrammarListItem & {
  content_version: number;
  last_verified_at: string | null;
  quick_rule: string;
  sections: Record<string, string>;
  examples: { sentence: string; why_it_works: string; context?: string }[];
  mistakes: { incorrect: string; correct: string; explanation: string; cause: string }[];
  contrast_pair: { a?: string; b?: string; question?: string };
  sources: { id: string; publisher: string; title: string; url: string; retrieved_at: string | null }[];
  diagnostic: Exercise[];
  practice: Exercise[];
  production: Exercise[];
  last_attempts: Record<string, LastAttempt>;
};

/** A saved attempt, so a lesson step reopens with the learner's answer and feedback. */
export type LastAttempt = AttemptOut & { response: string };

export type RoadmapItem = { id: string; title: string; why_vi?: string; available: boolean; cefr_level: string | null; state: string; parts_done: number };
export type StageTestStatus = { unlocked: boolean; best: { score: number; total: number } | null; passed: boolean };
export type Roadmap = { stages: { id: string; title_vi: string; goal_vi: string; items: RoadmapItem[]; test: StageTestStatus }[] };

export type QueueItem = {
  id: string;
  item_type: "concept" | "skill" | "error";
  facet: "recognition" | "production" | null;
  recurring: boolean;
  next_in: Record<string, string>;
  exercise?: Exercise;
  error?: { id: string; source_text: string; corrected_text: string; tag: string; tag_label: string; explanation: string };
};

export type ErrorRow = {
  id: string;
  source_text: string;
  corrected_text: string;
  span: string;
  tag: string;
  tag_label: string;
  certainty: "error" | "unnatural" | "needs_context";
  explanation: string;
  status: string;
  rewrite_sentence: string | null;
  recurring: boolean;
  occurrences: number;
};

export type Component = { value: number | null; n: number };
export type ProgressPoint = {
  id: string;
  title: string;
  state: string;
  score: number | null;
  confidence: string | null;
  components: Record<string, Component>;
};

export type AiUsage = {
  configured: boolean;
  calls_today: number;
};

export type Collocation = { id: string; phrase: string; meaning_vi: string; pattern?: string; example?: string; favorite: boolean };
export type SentencePattern = { id: string; function: string; pattern: string; example?: string; favorite: boolean };

export type Cluster = {
  id: string;
  topic_id: string;
  essay_types: string[];
  grammar: { id: string; title: string }[];
  favorite: boolean;
  claim: string;
  explanation: string;
  mechanism: string;
  consequence: string;
  example: string;
  limitation: string;
  counterargument: string;
  planning_frame: string[];
  questions: string[];
  confidence: string;
  collocations: Collocation[];
  sentence_patterns: SentencePattern[];
};

export type Issue2 = Omit<Issue, "correction"> & { correction?: string };

/** Task 1 data drawn as a chart, table or process (content/writing/prompts.yaml). */
export type Visual =
  | { type: "line" | "bar"; title: string; y_label?: string; unit?: string; categories: string[]; series: { name: string; values: number[] }[] }
  | { type: "pie"; title: string; unit?: string; pies: { label: string; slices: { name: string; value: number }[] }[] }
  | { type: "table"; title: string; columns: string[]; rows: (string | number)[][] }
  | { type: "process"; title: string; steps: string[] }
  | { type: "map"; title: string; panels: { label: string; features: string[] }[] };

/** Method and tips for a task kind (content/writing/guides.yaml), general + kind merged by the API. */
export type Guide = {
  id: string;
  title_vi: string;
  summary_vi: string;
  steps_vi?: string[];
  structure?: { part: string; how_vi: string; example?: string }[];
  language?: { use_vi: string; phrases: string[]; example?: string }[];
  mistakes_vi?: string[];
  tips_vi?: string[];
};

export type Draft = {
  id: string;
  mode: "essay" | "paragraph";
  task: "task1" | "task2";
  prompt_id: string | null;
  prompt_text: string;
  kind: string | null;
  visual: Visual | null;
  guide: Guide | null;
  min_words: number;
  cluster: { id: string; claim: string; topic_id: string; planning_frame: string[] } | null;
  analysis: Record<string, string>;
  ideas: string[];
  stance: string;
  plan: Record<string, string>[];
  text: string;
  words: number;
  hint_level: number;
  hints: { questions?: { question_vi: string; angle: string }[]; ai_generated?: boolean };
  kb_ideas: { id: string; claim: string; topic_id: string }[];
  feedback: {
    grammar?: {
      issues: Issue2[];
      used_well?: { rule_id: string; span: string }[];
      summary_vi?: string;
      text: string;
      revised: boolean;
    };
    rubric?: {
      criteria: { id: string; name: string; strengths_vi: string; improve_vi: string[]; evidence: string[] }[];
      priority_vi: string;
      words: number;
    };
  };
  revealed: boolean;
  checked_at: string | null;
};
