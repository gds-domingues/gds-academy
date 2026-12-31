import type { Localized } from "@/i18n/messages";

export type ThemeKey =
  | "least-privilege"
  | "access-review"
  | "mfa"
  | "session"
  | "incident-response"
  | "backup";

export type DemoOption = {
  id: string;
  text: Localized;
};

/**
 * Contrato público pré-envio (espelha o formato opaco da API no piloto).
 * Não contém créditos, alternativas corretas, ordem canônica nem justificativas.
 */
export type DemoQuestion = {
  slot: number;
  themeKey: ThemeKey;
  stem: Localized;
  options: readonly DemoOption[];
};

export type Confidence = "sure" | "between" | "low" | "guess";

export type AnswerState = {
  selected: string | null;
  confidence: Confidence | null;
  flagged: boolean;
};

export type AnswerMap = Record<number, AnswerState>;

export type ResultScenario = "approved" | "review";

export type SimulatedObjective = {
  id: "access-control" | "incident-response";
  accuracy: number | null;
  correct: number;
  total: number;
};

export type SimulatedTheme = {
  key: ThemeKey;
  errors: number;
  total: number;
};

export type SimulatedReviewItem = {
  id: string;
  slot: number;
  themeKey: ThemeKey;
  selectedOptionId: string | null;
  idealOptionId: string;
  explanation: Localized;
  source: Localized;
};

export type SimulatedResult = {
  id: string;
  scenario: ResultScenario;
  points: number;
  maxPoints: number;
  percent: number;
  idealAnswers: number;
  totalQuestions: number;
  submittedAt: string;
  activityXp: number;
  objectives: SimulatedObjective[];
  themes: SimulatedTheme[];
  reviewItems: SimulatedReviewItem[];
};

export type SaveStatus = "idle" | "saving" | "saved" | "error";
