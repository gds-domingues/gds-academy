"use server";

import type {
  SimulatedResult,
  SimulatedReviewItem,
  SimulatedTheme,
} from "./types";
import { TOTAL_QUESTIONS } from "./questions";

const MAX_POINTS = 2000;

function createId(): string {
  return `sim-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

const REVIEW_ITEMS = {
  leastPrivilege: {
    explanation: {
      "pt-BR":
        "O perfil de leitor permite consultar relatórios sem modificar os dados. Os demais perfis concedem permissões além do necessário.",
      en: "The reader role can consult reports without changing data. The other roles grant permissions beyond what is needed.",
    },
    source: { "pt-BR": "Missão 01, seção 1", en: "Mission 01, section 1" },
  },
  accessReview: {
    explanation: {
      "pt-BR":
        "O log de acessos registra data, usuário e ação. Sem esse registro fica difícil auditar quem acessou o sistema e quando.",
      en: "The access log records date, user and action. Without that record it is hard to audit who accessed the system and when.",
    },
    source: { "pt-BR": "Missão 01, seção 2", en: "Mission 01, section 2" },
  },
} as const;

function buildThemes(scenario: SimulatedResult["scenario"], q20Selected: string | null): SimulatedTheme[] {
  if (scenario === "approved") {
    return [{ key: "access-review", errors: 1, total: 4 }];
  }
  const themes: SimulatedTheme[] = [{ key: "access-review", errors: 1, total: 4 }];
  if (q20Selected !== "a") {
    themes.unshift({ key: "least-privilege", errors: 1, total: 5 });
  }
  return themes;
}

/**
 * Correção ilustrativa do protótipo (T04). Não há cálculo real nem gabarito
 * no cliente: os cenários fixos reproduzem os limites de 80% e 81% do design.
 * Na integração (T09) somente a resposta do servidor após o envio define o resultado.
 */
export async function simulateSubmit(
  q18Selected: string | null,
  q20Selected: string | null,
): Promise<SimulatedResult> {
  for (const value of [q18Selected, q20Selected]) {
    if (value !== null && (typeof value !== "string" || !/^[a-e]$/.test(value))) {
      throw new Error("Alternativa inválida.");
    }
  }
  let scenario: SimulatedResult["scenario"];
  let points: number;
  let percent: number;
  let idealAnswers: number;
  let activityXp: number;

  if (q20Selected === "a") {
    scenario = "approved";
    points = 1620;
    percent = 81;
    idealAnswers = 16;
    activityXp = 180;
  } else if (q20Selected === "b") {
    scenario = "review";
    points = 1600;
    percent = 80;
    idealAnswers = 16;
    activityXp = 140;
  } else {
    scenario = "review";
    points = 1400;
    percent = 70;
    idealAnswers = 13;
    activityXp = 90;
  }

  const reviewItems: SimulatedReviewItem[] = [
    {
      id: "review-20",
      slot: 20,
      themeKey: "least-privilege",
      selectedOptionId: q20Selected,
      idealOptionId: "a",
      ...REVIEW_ITEMS.leastPrivilege,
    },
    {
      id: "review-18",
      slot: 18,
      themeKey: "access-review",
      selectedOptionId: q18Selected,
      idealOptionId: "a",
      ...REVIEW_ITEMS.accessReview,
    },
  ];

  return {
    id: createId(),
    scenario,
    points,
    maxPoints: MAX_POINTS,
    percent,
    idealAnswers,
    totalQuestions: TOTAL_QUESTIONS,
    submittedAt: new Date().toISOString(),
    activityXp,
    objectives: [
      { id: "access-control", accuracy: percent, correct: idealAnswers, total: TOTAL_QUESTIONS },
      { id: "incident-response", accuracy: null, correct: 0, total: 0 },
    ],
    themes: buildThemes(scenario, q20Selected),
    reviewItems,
  };
}
