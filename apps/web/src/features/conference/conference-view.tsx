"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as AlertDialog from "@radix-ui/react-alert-dialog";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Flag,
  Lock,
  TriangleAlert,
} from "lucide-react";

import { Button, buttonClasses } from "@/components/ui/button";
import { EmptyState, PageHeader } from "@/components/ui/page-header";
import { Badge, Panel } from "@/components/ui/surface";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/cn";
import { useDemo } from "@/lib/demo/demo-store";
import {
  DEMO_QUESTIONS,
  TOTAL_QUESTIONS,
  findOptionText,
} from "@/lib/demo/questions";
import { usePageTitle } from "@/lib/use-page-title";

export function ConferenceView() {
  const { messages: m, locale } = useI18n();
  const router = useRouter();
  const {
    answers,
    result,
    currentSlot,
    goToSlot,
    requestStemFocus,
    submitAttempt,
    submitting,
  } = useDemo();
  usePageTitle(m.conference.title);

  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmBlank, setConfirmBlank] = useState(false);
  const [submitError, setSubmitError] = useState(false);
  const submittingRef = useRef(false);

  if (result) {
    return (
      <>
        <PageHeader
          kicker={m.conference.kicker}
          title={m.conference.title}
          actions={<Badge>{m.common.simulated}</Badge>}
        />
        <EmptyState
          icon={<CheckCircle2 aria-hidden className="size-5" />}
          title={m.conference.alreadySubmitted}
          body={m.arena.submittedBody}
          action={
            <>
              <Link href="/resultado" className={buttonClasses({ variant: "primary" })}>
                {m.conference.viewResult}
                <ArrowRight aria-hidden className="size-4" />
              </Link>
              <Link href="/revisao" className={buttonClasses()}>
                {m.result.reviewLink}
              </Link>
            </>
          }
        />
      </>
    );
  }

  const rows = DEMO_QUESTIONS.map((question) => {
    const answer = answers[question.slot] ?? { selected: null, confidence: null, flagged: false };
    const answerText = findOptionText(question, answer.selected, locale);
    return {
      question,
      selected: answer.selected,
      answerText,
      flagged: answer.flagged,
    };
  });

  const answeredCount = rows.filter((row) => row.selected !== null).length;
  const blankRows = rows.filter((row) => row.selected === null);
  const flaggedRows = rows.filter((row) => row.flagged);

  const goToQuestion = (slot: number) => {
    goToSlot(slot);
    requestStemFocus();
    router.push("/arena");
  };

  const handleOpenChange = (open: boolean) => {
    if (submittingRef.current) return;
    setSubmitError(false);
    setConfirmOpen(open);
    if (!open) setConfirmBlank(false);
  };

  const handleConfirm = async () => {
    if (submittingRef.current) return;
    if (blankRows.length > 0 && !confirmBlank) return;
    submittingRef.current = true;
    setSubmitError(false);
    try {
      await submitAttempt();
      setConfirmOpen(false);
      setConfirmBlank(false);
      router.push("/resultado");
    } catch {
      setSubmitError(true);
    } finally {
      submittingRef.current = false;
    }
  };

  return (
    <>
      <PageHeader
        kicker={m.conference.kicker}
        title={m.conference.title}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <div className="grid gap-4">
        <Panel>
          <h2 className="text-[22px] leading-[30px] font-semibold text-ink">
            {m.conference.answeredCount(answeredCount, TOTAL_QUESTIONS)}
          </h2>
          <p className="mt-1 max-w-[72ch] text-base leading-6 text-muted">
            {m.conference.dialogNoHints}
          </p>

          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <section
              aria-labelledby="conference-blanks"
              className={cn(
                "rounded-xl border p-4",
                blankRows.length > 0 ? "border-warning bg-bg" : "border-line bg-bg",
              )}
            >
              <h3
                id="conference-blanks"
                className="flex items-center gap-2 text-base leading-6 font-semibold text-ink"
              >
                <TriangleAlert
                  aria-hidden
                  className={cn(
                    "size-4 shrink-0",
                    blankRows.length > 0 ? "text-warning" : "text-muted",
                  )}
                />
                {m.conference.blankTitle} ({blankRows.length})
              </h3>
              <p className="mt-1 text-sm leading-5 text-muted">{m.conference.blankHelp}</p>
              {blankRows.length > 0 ? (
                <ul className="mt-3 flex flex-wrap gap-2">
                  {blankRows.map((row) => (
                    <li key={row.question.slot}>
                      <button
                        type="button"
                        onClick={() => goToQuestion(row.question.slot)}
                        aria-label={m.conference.goToQuestionAria(row.question.slot)}
                        className="inline-flex min-h-11 items-center gap-2 rounded-[10px] border border-stroke bg-surface px-3 text-sm font-medium text-ink transition-colors duration-150 hover:bg-raised"
                      >
                        <span className="font-mono text-xs font-semibold text-warning">
                          {String(row.question.slot).padStart(2, "0")}
                        </span>
                        {m.arena.previous}
                      </button>
                    </li>
                  ))}
                </ul>
              ) : null}
            </section>

            <section
              aria-labelledby="conference-flagged"
              className="rounded-xl border border-line bg-bg p-4"
            >
              <h3
                id="conference-flagged"
                className="flex items-center gap-2 text-base leading-6 font-semibold text-ink"
              >
                <Flag aria-hidden className="size-4 shrink-0 text-muted" />
                {m.conference.flaggedTitle} ({flaggedRows.length})
              </h3>
              {flaggedRows.length === 0 ? (
                <p className="mt-1 text-sm leading-5 text-muted">{m.conference.flaggedNone}</p>
              ) : (
                <ul className="mt-3 flex flex-wrap gap-2">
                  {flaggedRows.map((row) => (
                    <li key={row.question.slot}>
                      <button
                        type="button"
                        onClick={() => goToQuestion(row.question.slot)}
                        aria-label={m.conference.goToQuestionAria(row.question.slot)}
                        className="inline-flex min-h-11 items-center gap-2 rounded-[10px] border border-stroke bg-surface px-3 text-sm font-medium text-ink transition-colors duration-150 hover:bg-raised"
                      >
                        <span className="font-mono text-xs font-semibold text-warning">
                          {String(row.question.slot).padStart(2, "0")}
                        </span>
                        {m.arena.previous}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </Panel>

        <Panel>
          <h2 className="text-[22px] leading-[30px] font-semibold text-ink">
            {m.conference.listTitle}
          </h2>
          <ol className="mt-4 grid gap-2.5">
            {rows.map(({ question, selected, answerText, flagged }) => (
              <li
                key={question.slot}
                className="flex flex-wrap items-start gap-3 rounded-xl border border-line bg-bg p-3 md:flex-nowrap md:items-center"
              >
                <span
                  className={cn(
                    "inline-flex size-10 shrink-0 items-center justify-center rounded-[10px] border font-mono text-sm font-semibold",
                    selected
                      ? "border-stroke bg-surface text-ink"
                      : "border-dashed border-warning bg-surface text-warning",
                  )}
                  aria-hidden
                >
                  {String(question.slot).padStart(2, "0")}
                </span>
                <div className="order-last min-w-0 basis-full break-words md:order-none md:flex-1">
                  <p className="text-sm leading-5 text-muted">{question.stem[locale]}</p>
                  <p
                    className={cn(
                      "mt-0.5 text-base leading-6",
                      selected ? "text-ink" : "font-medium text-warning",
                    )}
                  >
                    {answerText ?? m.conference.blankAnswer}
                  </p>
                  {flagged ? (
                    <p className="mt-1 inline-flex items-center gap-1.5 rounded-full border border-warning px-2 py-0.5 text-xs leading-4 font-medium text-warning">
                      <Flag aria-hidden className="size-3.5" />
                      {m.conference.flaggedTag}
                    </p>
                  ) : null}
                </div>
                <Button
                  variant="secondary"
                  size="sm"
                  className="ml-auto shrink-0 md:ml-0"
                  aria-label={m.conference.goToQuestionAria(question.slot)}
                  onClick={() => goToQuestion(question.slot)}
                >
                  <ArrowLeft aria-hidden className="size-4" />
                  {m.arena.previous}
                </Button>
              </li>
            ))}
          </ol>
        </Panel>
      </div>

      <div className="arena-footer fixed inset-x-0 bottom-0 z-40 mt-4 flex items-center justify-between gap-2 border-t border-line bg-surface px-4 pt-3 pb-[calc(12px+env(safe-area-inset-bottom))] shadow-[0_-8px_24px_rgba(0,0,0,0.22)] md:static md:border-0 md:bg-transparent md:p-0 md:shadow-none">
        <Button variant="secondary" onClick={() => goToQuestion(currentSlot)}>
          <ArrowLeft aria-hidden className="size-4" />
          {m.conference.backToArena}
        </Button>

        <AlertDialog.Root open={confirmOpen} onOpenChange={handleOpenChange}>
          <AlertDialog.Trigger asChild>
            <Button variant="primary" disabled={submitting}>
              {submitting ? m.conference.dialogSending : m.conference.submit}
              <ArrowRight aria-hidden className="size-4" />
            </Button>
          </AlertDialog.Trigger>
          <AlertDialog.Portal>
            <AlertDialog.Overlay className="gds-dialog-overlay" />
            <AlertDialog.Content className="gds-dialog-content gds-modal-position p-5">
              <AlertDialog.Title className="text-[22px] leading-[30px] font-bold text-ink">
                {m.conference.dialogTitle}
              </AlertDialog.Title>
              <AlertDialog.Description className="mt-2 max-w-[58ch] text-base leading-6 text-muted">
                {m.conference.dialogDescription}
              </AlertDialog.Description>

              <div className="mt-3 rounded-xl border border-line bg-bg p-3 text-sm leading-5">
                <p className="font-medium text-ink">
                  {m.conference.answeredCount(answeredCount, TOTAL_QUESTIONS)}
                </p>
                {blankRows.length > 0 ? (
                  <p className="mt-1 flex items-start gap-1.5 text-warning">
                    <TriangleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
                    {m.arena.blanks(blankRows.length)}
                  </p>
                ) : null}
              </div>

              {blankRows.length > 0 ? (
                <label className="mt-3 flex min-h-11 cursor-pointer items-start gap-3 rounded-[10px] border border-stroke bg-bg p-3 text-sm leading-5 text-ink">
                  <input
                    type="checkbox"
                    checked={confirmBlank}
                    onChange={(event) => setConfirmBlank(event.target.checked)}
                    className="mt-0.5 size-5 shrink-0 accent-[var(--action)]"
                  />
                  <span>{m.conference.dialogBlankConfirm(blankRows.length)}</span>
                </label>
              ) : null}

              <p className="mt-3 flex items-start gap-1.5 text-sm leading-5 text-muted">
                <Lock aria-hidden className="mt-0.5 size-4 shrink-0 text-action" />
                {m.conference.dialogNoHints}
              </p>

              {submitError && (
                <p role="alert" className="mt-3 text-error">{m.conference.submitError}</p>
              )}
              <div className="mt-5 flex flex-wrap justify-end gap-3">
                <AlertDialog.Cancel asChild>
                  <Button disabled={submitting}>{m.conference.dialogCancel}</Button>
                </AlertDialog.Cancel>
                <Button
                  variant="primary"
                  onClick={() => void handleConfirm()}
                  disabled={submitting || (blankRows.length > 0 && !confirmBlank)}
                >
                  {submitting ? m.conference.dialogSending : m.conference.dialogConfirm}
                </Button>
              </div>
            </AlertDialog.Content>
          </AlertDialog.Portal>
        </AlertDialog.Root>
      </div>
    </>
  );
}
