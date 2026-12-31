"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as Dialog from "@radix-ui/react-dialog";
import * as RadioGroup from "@radix-ui/react-radio-group";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Cloud,
  Flag,
  Info,
  ListChecks,
  LoaderCircle,
  TriangleAlert,
  WifiOff,
  X,
} from "lucide-react";

import { Button, buttonClasses } from "@/components/ui/button";
import { EmptyState, PageHeader } from "@/components/ui/page-header";
import { Badge, Panel } from "@/components/ui/surface";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/cn";
import { useDemo } from "@/lib/demo/demo-store";
import { TOTAL_QUESTIONS, getQuestion } from "@/lib/demo/questions";
import type { Confidence } from "@/lib/demo/types";
import { usePageTitle } from "@/lib/use-page-title";
import { QuestionIndex } from "./question-index";

const CONFIDENCE_ORDER: readonly Confidence[] = ["sure", "between", "low", "guess"];

export function ArenaView() {
  const { messages: m, locale } = useI18n();
  const router = useRouter();
  const {
    answers,
    currentSlot,
    result,
    saveStatus,
    offline,
    savedCount,
    selectOption,
    setConfidence,
    toggleFlag,
    goToSlot,
    focusStemOnNext,
    consumeStemFocus,
    toggleOffline,
    retryAttempt,
  } = useDemo();

  const paddedSlot = String(currentSlot).padStart(2, "0");
  const title = result ? m.arena.submittedTitle : m.arena.title(paddedSlot, TOTAL_QUESTIONS);
  usePageTitle(title);

  const question = getQuestion(currentSlot);
  const answer = answers[currentSlot] ?? { selected: null, confidence: null, flagged: false };
  const selectedId = answer.selected;

  const stemRef = useRef<HTMLLegendElement>(null);
  const initialSlotRef = useRef(currentSlot);
  const [indexOpen, setIndexOpen] = useState(false);
  const jumpFromIndexRef = useRef(false);
  const focusTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const focusStem = useCallback((delay = 0) => {
    if (focusTimerRef.current) clearTimeout(focusTimerRef.current);
    if (delay > 0) {
      focusTimerRef.current = setTimeout(() => {
        focusTimerRef.current = null;
        stemRef.current?.focus();
      }, delay);
      return;
    }
    stemRef.current?.focus();
  }, []);

  useEffect(
    () => () => {
      if (focusTimerRef.current) clearTimeout(focusTimerRef.current);
    },
    [],
  );

  // Ao avançar ou voltar de questão, o foco vai para o enunciado.
  useEffect(() => {
    if (initialSlotRef.current === currentSlot) return;
    initialSlotRef.current = currentSlot;
    focusStem();
  }, [currentSlot, focusStem]);

  // Ao voltar da conferência, foca o enunciado depois do foco de rota do shell.
  useEffect(() => {
    if (!focusStemOnNext) return;
    consumeStemFocus();
    focusStem(10);
    return undefined;
  }, [focusStemOnNext, consumeStemFocus, focusStem]);

  const answeredCount = Object.values(answers).filter((item) => item.selected !== null).length;
  const blankCount = TOTAL_QUESTIONS - answeredCount;

  const statusText =
    offline || saveStatus === "error"
      ? m.arena.statusFailed
      : saveStatus === "saving"
        ? m.arena.statusSaving
        : saveStatus === "saved"
          ? m.arena.statusSaved
          : m.arena.statusSavedInitial(savedCount);

  const isLast = currentSlot >= TOTAL_QUESTIONS;
  const isFirst = currentSlot <= 1;

  const handlePrevious = () => {
    if (isFirst) return;
    goToSlot(currentSlot - 1);
  };

  const handleNext = () => {
    if (isLast) {
      if (offline) return;
      router.push("/conferencia");
      return;
    }
    goToSlot(currentSlot + 1);
  };

  const handleIndexSelect = (slot: number) => {
    jumpFromIndexRef.current = true;
    setIndexOpen(false);
    goToSlot(slot);
    focusStem(10);
  };

  if (result) {
    const approved = result.percent > 80;
    return (
      <>
        <PageHeader
          kicker={m.arena.kicker}
          title={m.arena.submittedTitle}
          actions={<Badge>{m.common.simulated}</Badge>}
        />
        <EmptyState
          icon={<CheckCircle2 aria-hidden className="size-5" />}
          title={m.trail.mission1Label}
          body={m.arena.submittedBody}
          action={
            <>
              <Link href="/resultado" className={buttonClasses({ variant: "primary" })}>
                {m.trail.viewResult}
                <ArrowRight aria-hidden className="size-4" />
              </Link>
              <Link href="/revisao" className={buttonClasses()}>
                {m.result.reviewLink}
              </Link>
              {!approved ? (
                <Button onClick={() => retryAttempt()}>
                  <ArrowLeft aria-hidden className="size-4" />
                  {m.arena.retryCta}
                </Button>
              ) : null}
            </>
          }
        />
      </>
    );
  }

  return (
    <>
      <PageHeader
        kicker={m.arena.kicker}
        title={title}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_248px] xl:grid-cols-[minmax(0,760px)_248px] xl:justify-between">
        <div className="min-w-0">
          <Panel className="p-4 md:p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm leading-5 text-muted">
                {m.arena.answered(answeredCount)} · {m.arena.blanks(blankCount)}
              </p>
              <div className="flex flex-wrap items-center gap-2">
                <Dialog.Root open={indexOpen} onOpenChange={setIndexOpen}>
                  <Dialog.Trigger asChild>
                    <button
                      type="button"
                      aria-label={m.arena.openIndexAria(currentSlot, TOTAL_QUESTIONS)}
                      className="inline-flex min-h-11 items-center gap-2 rounded-[10px] border border-stroke bg-surface px-3 text-sm font-medium text-ink transition-colors duration-150 hover:bg-raised lg:hidden"
                    >
                      <ListChecks aria-hidden className="size-4 text-action" />
                      {m.arena.openIndex}
                      <span className="font-mono text-xs text-muted">
                        {paddedSlot}/{TOTAL_QUESTIONS}
                      </span>
                    </button>
                  </Dialog.Trigger>
                  <Dialog.Portal>
                    <Dialog.Overlay className="gds-dialog-overlay" />
                    <Dialog.Content
                      className="gds-dialog-content gds-sheet-position p-5 lg:hidden"
                      onCloseAutoFocus={(event) => {
                        if (jumpFromIndexRef.current) {
                          event.preventDefault();
                          jumpFromIndexRef.current = false;
                        }
                      }}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <Dialog.Title className="text-[22px] leading-[30px] font-bold text-ink">
                            {m.arena.indexTitle}
                          </Dialog.Title>
                          <Dialog.Description className="mt-1 max-w-[52ch] text-sm leading-5 text-muted">
                            {m.arena.indexDescription}
                          </Dialog.Description>
                        </div>
                        <Dialog.Close asChild>
                          <button
                            type="button"
                            aria-label={m.common.close}
                            className="inline-flex size-11 shrink-0 items-center justify-center rounded-[10px] border border-stroke bg-surface text-ink transition-colors duration-150 hover:bg-raised"
                          >
                            <X aria-hidden className="size-5" />
                          </button>
                        </Dialog.Close>
                      </div>
                      <div className="mt-4">
                        <QuestionIndex
                          currentSlot={currentSlot}
                          answers={answers}
                          onSelect={handleIndexSelect}
                        />
                      </div>
                    </Dialog.Content>
                  </Dialog.Portal>
                </Dialog.Root>

                <button
                  type="button"
                  aria-pressed={answer.flagged}
                  onClick={() => toggleFlag(currentSlot)}
                  className={cn(
                    "inline-flex min-h-11 items-center gap-2 rounded-[10px] border px-3 text-sm font-medium transition-colors duration-150",
                    answer.flagged
                      ? "border-warning bg-raised text-ink"
                      : "border-stroke bg-surface text-ink hover:bg-raised",
                  )}
                >
                  <Flag
                    aria-hidden
                    className={cn("size-4", answer.flagged ? "text-warning" : "text-muted")}
                  />
                  {answer.flagged ? m.arena.unmarkReview : m.arena.markReview}
                </button>
              </div>
            </div>

            <fieldset className="m-0 min-w-0 border-0 p-0">
              <legend
                ref={stemRef}
                id="arena-stem"
                tabIndex={-1}
                className="mb-4 block max-w-[760px] rounded-sm text-[20px] leading-[30px] font-medium text-ink md:text-[22px] md:leading-[32px]"
              >
                {question.stem[locale]}
              </legend>

              <RadioGroup.Root
                aria-labelledby="arena-stem"
                value={selectedId ?? ""}
                onValueChange={(value) => selectOption(currentSlot, value)}
                className="grid gap-2.5"
              >
                {question.options.map((option, index) => (
                  <RadioGroup.Item
                    key={option.id}
                    value={option.id}
                    className="group flex min-h-12 w-full cursor-pointer items-center gap-3 rounded-[10px] border border-stroke bg-bg px-3.5 py-2.5 text-left text-base leading-6 text-ink transition-colors duration-150 hover:bg-raised focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-focus data-[state=checked]:border-selected-line data-[state=checked]:bg-selected"
                  >
                    <span
                      aria-hidden
                      className="flex size-5 shrink-0 items-center justify-center rounded-full border-2 border-stroke group-data-[state=checked]:border-action"
                    >
                      <RadioGroup.Indicator className="block size-2.5 rounded-full bg-action" />
                    </span>
                    <span aria-hidden className="font-mono text-xs font-semibold text-muted">
                      {m.arena.optionLetter(index)}
                    </span>
                    <span className="min-w-0 flex-1 break-words">{option.text[locale]}</span>
                  </RadioGroup.Item>
                ))}
              </RadioGroup.Root>
            </fieldset>

            <div className="mt-5">
              <p id="confidence-label" className="text-sm leading-5 font-medium text-ink">
                {m.arena.confidenceLabel}
              </p>
              <p id="confidence-hint" className="mt-0.5 text-xs leading-4 text-muted">
                {m.arena.confidenceHint}
              </p>
              <div
                role="group"
                aria-labelledby="confidence-label"
                aria-describedby="confidence-hint"
                className="mt-2 flex flex-wrap gap-2"
              >
                {CONFIDENCE_ORDER.map((confidence) => {
                  const pressed = answer.confidence === confidence;
                  return (
                    <button
                      key={confidence}
                      type="button"
                      aria-pressed={pressed}
                      onClick={() => setConfidence(currentSlot, confidence)}
                      className={cn(
                        "inline-flex min-h-11 items-center justify-center rounded-[10px] border px-3 py-2 text-sm font-medium transition-colors duration-150",
                        pressed
                          ? "border-selected-line bg-selected font-semibold text-ink"
                          : "border-stroke bg-surface text-ink hover:bg-raised",
                      )}
                    >
                      {m.arena.confidence[confidence]}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="mt-5 flex flex-wrap items-center gap-x-3 gap-y-1.5">
              <p
                role="status"
                aria-live="polite"
                className={cn(
                  "flex items-center gap-1.5 text-sm leading-5",
                  offline || saveStatus === "error"
                    ? "font-medium text-warning"
                    : saveStatus === "saved"
                      ? "text-action"
                      : "text-muted",
                )}
              >
                {offline || saveStatus === "error" ? (
                  <TriangleAlert aria-hidden className="size-4 shrink-0" />
                ) : saveStatus === "saved" ? (
                  <Check aria-hidden className="size-4 shrink-0" />
                ) : saveStatus === "saving" ? (
                  <LoaderCircle aria-hidden className="size-4 shrink-0 motion-safe:animate-spin" />
                ) : (
                  <Cloud aria-hidden className="size-4 shrink-0" />
                )}
                {statusText}
              </p>
              {offline ? (
                <p className="flex items-center gap-1.5 text-sm leading-5 text-muted">
                  <WifiOff aria-hidden className="size-4 shrink-0" />
                  {m.arena.offlineHelp}
                </p>
              ) : null}
            </div>

            <div className="arena-footer fixed inset-x-0 bottom-0 z-40 flex items-center justify-between gap-2 border-t border-line bg-surface px-4 pt-3 pb-[calc(12px+env(safe-area-inset-bottom))] shadow-[0_-8px_24px_rgba(0,0,0,0.22)] md:static md:mt-5 md:border-0 md:bg-transparent md:p-0 md:shadow-none">
              <Button
                variant="ghost"
                onClick={toggleOffline}
                aria-pressed={offline}
                className="px-2.5 text-sm md:px-3"
              >
                {offline ? (
                  <WifiOff aria-hidden className="size-4 text-warning" />
                ) : (
                  <Cloud aria-hidden className="size-4" />
                )}
                {offline ? m.arena.retrySave : m.arena.simulateFailure}
              </Button>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  onClick={handlePrevious}
                  disabled={isFirst}
                  aria-label={m.arena.previous}
                >
                  {m.arena.previous}
                </Button>
                <Button
                  variant="primary"
                  onClick={handleNext}
                  disabled={isLast && offline}
                >
                  {isLast ? m.arena.check : m.arena.next}
                  <ArrowRight aria-hidden className="size-4" />
                </Button>
              </div>
            </div>
          </Panel>

          <div className="mt-3 flex items-start gap-2 rounded-xl border border-line bg-bg p-3 text-sm leading-5 text-muted">
            <Info aria-hidden className="mt-0.5 size-4 shrink-0 text-action" />
            <p>
              <span className="font-medium text-ink">{m.common.simulated}.</span>{" "}
              {m.arena.demoSeedNote} {m.arena.backendNote}
            </p>
          </div>
        </div>

        <aside aria-label={m.arena.indexTitle} className="hidden lg:block">
          <div className="sticky top-6 rounded-2xl border border-line bg-surface p-4">
            <h2 className="text-[20px] leading-[30px] font-semibold text-ink">
              {m.arena.indexTitle}
            </h2>
            <p className="mt-1 mb-3 text-sm leading-5 text-muted">
              {m.arena.indexDescription}
            </p>
            <QuestionIndex
              currentSlot={currentSlot}
              answers={answers}
              onSelect={handleIndexSelect}
            />
          </div>
        </aside>
      </div>
    </>
  );
}
