"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";

import { simulateSubmit } from "./simulated-grading";
import { TOTAL_QUESTIONS, getQuestion } from "./questions";
import type {
  AnswerMap,
  AnswerState,
  Confidence,
  SaveStatus,
  SimulatedResult,
} from "./types";

export const DEMO_STORAGE_KEY = "gds-demo-v1";
export const SAVE_DELAY_MS = 150;

type PersistedDemo = {
  answers: AnswerMap;
  result: SimulatedResult | null;
  currentSlot: number;
  reviewedIds: string[];
};

type DemoContextValue = {
  answers: AnswerMap;
  result: SimulatedResult | null;
  currentSlot: number;
  reviewedIds: string[];
  saveStatus: SaveStatus;
  offline: boolean;
  submitting: boolean;
  savedCount: number;
  selectOption: (slot: number, optionId: string) => void;
  setConfidence: (slot: number, confidence: Confidence) => void;
  toggleFlag: (slot: number) => void;
  goToSlot: (slot: number) => void;
  focusStemOnNext: boolean;
  requestStemFocus: () => void;
  consumeStemFocus: () => void;
  toggleOffline: () => void;
  submitAttempt: () => Promise<SimulatedResult>;
  retryAttempt: () => void;
  registerReview: (id: string) => void;
  resetDemo: () => void;
};

const DemoContext = createContext<DemoContextValue | null>(null);

function clampSlot(slot: number): number {
  if (!Number.isFinite(slot)) return TOTAL_QUESTIONS;
  return Math.min(TOTAL_QUESTIONS, Math.max(1, Math.round(slot)));
}

function emptyAnswer(): AnswerState {
  return { selected: null, confidence: null, flagged: false };
}

/**
 * Estado inicial da demonstração: espelha a amostra compacta do protótipo
 * (19 respostas simuladas já salvas e a questão 20 em aberto).
 */
export function createInitialAnswers(): AnswerMap {
  const answers: AnswerMap = {};
  for (let slot = 1; slot <= TOTAL_QUESTIONS; slot += 1) {
    answers[slot] = {
      selected: slot < 20 ? (slot === 18 ? "b" : "a") : null,
      confidence: null,
      flagged: false,
    };
  }
  return answers;
}

function createDefaultState(): PersistedDemo {
  return {
    answers: createInitialAnswers(),
    result: null,
    currentSlot: TOTAL_QUESTIONS,
    reviewedIds: [],
  };
}

function readStoredState(): PersistedDemo | null {
  try {
    const raw = window.localStorage.getItem(DEMO_STORAGE_KEY);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    const candidate = parsed as Partial<PersistedDemo>;
    if (!candidate.answers || typeof candidate.answers !== "object") return null;
    const answers: AnswerMap = {};
    for (let slot = 1; slot <= TOTAL_QUESTIONS; slot += 1) {
      const stored = (candidate.answers as AnswerMap)[slot];
      answers[slot] = stored
        ? {
            selected: typeof stored.selected === "string" ? stored.selected : null,
            confidence:
              stored.confidence === "sure" ||
              stored.confidence === "between" ||
              stored.confidence === "low" ||
              stored.confidence === "guess"
                ? stored.confidence
                : null,
            flagged: Boolean(stored.flagged),
          }
        : emptyAnswer();
    }
    const result =
      candidate.result && typeof candidate.result === "object" && "points" in candidate.result
        ? (candidate.result as SimulatedResult)
        : null;
    const currentSlot = clampSlot(
      typeof candidate.currentSlot === "number" ? candidate.currentSlot : TOTAL_QUESTIONS,
    );
    const reviewedIds = Array.isArray(candidate.reviewedIds)
      ? candidate.reviewedIds.filter((id): id is string => typeof id === "string")
      : [];
    return { answers, result, currentSlot, reviewedIds };
  } catch {
    return null;
  }
}

function persist(state: PersistedDemo) {
  try {
    window.localStorage.setItem(DEMO_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Sem armazenamento local: a demonstração continua apenas em memória.
  }
}

/**
 * Estado persistido da demonstração vive fora da árvore React para ser lido
 * de forma segura na hidratação (snapshot do servidor = estado inicial) e
 * gravado no localStorage a cada alteração.
 */
const listeners = new Set<() => void>();
let clientState: PersistedDemo | null = null;
const serverState: PersistedDemo = createDefaultState();

function loadClientState(): PersistedDemo {
  if (clientState === null) {
    clientState = readStoredState() ?? createDefaultState();
  }
  return clientState;
}

function getServerState(): PersistedDemo {
  return serverState;
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) clientState = null;
  };
}

function commitState(updater: (current: PersistedDemo) => PersistedDemo) {
  const current = loadClientState();
  const next = updater(current);
  if (next === current) return;
  clientState = next;
  persist(next);
  for (const listener of listeners) listener();
}

export function DemoProvider({ children }: { children: ReactNode }) {
  const state = useSyncExternalStore(subscribe, loadClientState, getServerState);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [offline, setOffline] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [focusStemOnNext, setFocusStemOnNext] = useState(false);

  const offlineRef = useRef(false);
  const saveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const submitTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingSubmitRef = useRef<Promise<SimulatedResult> | null>(null);

  useEffect(
    () => () => {
      if (saveTimerRef.current) clearTimeout(saveTimerRef.current);
      if (submitTimerRef.current) clearTimeout(submitTimerRef.current);
    },
    [],
  );

  const startSave = useCallback(() => {
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current);
    if (offlineRef.current) {
      setSaveStatus("error");
      return;
    }
    setSaveStatus("saving");
    saveTimerRef.current = setTimeout(() => {
      saveTimerRef.current = null;
      setSaveStatus(offlineRef.current ? "error" : "saved");
    }, SAVE_DELAY_MS);
  }, []);

  const selectOption = useCallback(
    (slot: number, optionId: string) => {
      commitState((current) => ({
        ...current,
        answers: {
          ...current.answers,
          [slot]: { ...(current.answers[slot] ?? emptyAnswer()), selected: optionId },
        },
      }));
      startSave();
    },
    [startSave],
  );

  const setConfidence = useCallback(
    (slot: number, confidence: Confidence) => {
      commitState((current) => {
        const answer = current.answers[slot] ?? emptyAnswer();
        return {
          ...current,
          answers: {
            ...current.answers,
            [slot]: { ...answer, confidence: answer.confidence === confidence ? null : confidence },
          },
        };
      });
      startSave();
    },
    [startSave],
  );

  const toggleFlag = useCallback(
    (slot: number) => {
      commitState((current) => {
        const answer = current.answers[slot] ?? emptyAnswer();
        return {
          ...current,
          answers: {
            ...current.answers,
            [slot]: { ...answer, flagged: !answer.flagged },
          },
        };
      });
      startSave();
    },
    [startSave],
  );

  const goToSlot = useCallback((slot: number) => {
    const clamped = clampSlot(slot);
    commitState((current) =>
      current.currentSlot === clamped ? current : { ...current, currentSlot: clamped },
    );
  }, []);

  const requestStemFocus = useCallback(() => setFocusStemOnNext(true), []);
  const consumeStemFocus = useCallback(() => setFocusStemOnNext(false), []);

  const toggleOffline = useCallback(() => {
    if (offlineRef.current) {
      offlineRef.current = false;
      setOffline(false);
      startSave();
      return;
    }
    offlineRef.current = true;
    setOffline(true);
    if (saveTimerRef.current) {
      clearTimeout(saveTimerRef.current);
      saveTimerRef.current = null;
    }
    setSaveStatus("error");
  }, [startSave]);

  const submitAttempt = useCallback((): Promise<SimulatedResult> => {
    const existing = loadClientState().result;
    if (existing) return Promise.resolve(existing);
    if (pendingSubmitRef.current) return pendingSubmitRef.current;

    setSubmitting(true);
    const { answers } = loadClientState();
    const promise = Promise.all([
      simulateSubmit(answers[18]?.selected ?? null, answers[20]?.selected ?? null),
      new Promise<void>((resolve) => {
        submitTimerRef.current = setTimeout(resolve, SAVE_DELAY_MS);
      }),
    ]).then(([result]) => {
      if (pendingSubmitRef.current === promise) {
        commitState((current) => ({ ...current, result }));
        setSaveStatus("saved");
      }
      return result;
    }).finally(() => {
      if (pendingSubmitRef.current === promise) {
        setSubmitting(false);
        pendingSubmitRef.current = null;
        if (submitTimerRef.current) clearTimeout(submitTimerRef.current);
        submitTimerRef.current = null;
      }
    });
    pendingSubmitRef.current = promise;
    return promise;
  }, []);

  const retryAttempt = useCallback(() => {
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current);
    if (submitTimerRef.current) clearTimeout(submitTimerRef.current);
    saveTimerRef.current = null;
    submitTimerRef.current = null;
    pendingSubmitRef.current = null;
    setSubmitting(false);
    offlineRef.current = false;
    setOffline(false);
    setSaveStatus("idle");
    commitState(() => createDefaultState());
  }, []);

  const registerReview = useCallback((id: string) => {
    commitState((current) =>
      current.reviewedIds.includes(id)
        ? current
        : { ...current, reviewedIds: [...current.reviewedIds, id] },
    );
  }, []);

  const resetDemo = useCallback(() => {
    retryAttempt();
    try {
      window.localStorage.removeItem(DEMO_STORAGE_KEY);
    } catch {
      // Ignora armazenamento indisponível.
    }
  }, [retryAttempt]);

  const savedCount = useMemo(
    () => Object.values(state.answers).filter((answer) => answer.selected !== null).length,
    [state.answers],
  );

  const value = useMemo<DemoContextValue>(
    () => ({
      answers: state.answers,
      result: state.result,
      currentSlot: state.currentSlot,
      reviewedIds: state.reviewedIds,
      saveStatus,
      offline,
      submitting,
      savedCount,
      selectOption,
      setConfidence,
      toggleFlag,
      goToSlot,
      focusStemOnNext,
      requestStemFocus,
      consumeStemFocus,
      toggleOffline,
      submitAttempt,
      retryAttempt,
      registerReview,
      resetDemo,
    }),
    [
      state,
      saveStatus,
      offline,
      submitting,
      savedCount,
      selectOption,
      setConfidence,
      toggleFlag,
      goToSlot,
      focusStemOnNext,
      requestStemFocus,
      consumeStemFocus,
      toggleOffline,
      submitAttempt,
      retryAttempt,
      registerReview,
      resetDemo,
    ],
  );

  return <DemoContext.Provider value={value}>{children}</DemoContext.Provider>;
}

export function useDemo(): DemoContextValue {
  const context = useContext(DemoContext);
  if (!context) {
    throw new Error("useDemo precisa estar dentro de DemoProvider");
  }
  return context;
}

/** Acesso auxiliar para telas que precisam de uma questão específica. */
export function useCurrentQuestion() {
  const { currentSlot } = useDemo();
  return getQuestion(currentSlot);
}
