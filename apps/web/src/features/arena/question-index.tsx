"use client";

import { cn } from "@/lib/cn";
import { useI18n } from "@/i18n/provider";
import { TOTAL_QUESTIONS } from "@/lib/demo/questions";
import type { AnswerMap } from "@/lib/demo/types";

export function QuestionIndex({
  currentSlot,
  answers,
  onSelect,
}: {
  currentSlot: number;
  answers: AnswerMap;
  onSelect: (slot: number) => void;
}) {
  const { messages: m } = useI18n();
  const slots = Array.from({ length: TOTAL_QUESTIONS }, (_, index) => index + 1);

  return (
    <div>
      <ol className="grid grid-cols-4 gap-2">
        {slots.map((slot) => {
          const answer = answers[slot] ?? { selected: null, confidence: null, flagged: false };
          const current = slot === currentSlot;
          const answered = answer.selected !== null;
          const blank = !answered;
          const flagged = answer.flagged;
          const stateLabel = [
            current ? m.arena.stateCurrent : null,
            answered ? m.arena.stateAnswered : null,
            blank ? m.arena.stateBlank : null,
            flagged ? m.arena.stateFlagged : null,
          ]
            .filter((part): part is string => Boolean(part))
            .join(", ");

          return (
            <li key={slot}>
              <button
                type="button"
                onClick={() => onSelect(slot)}
                aria-label={m.arena.questionAria(slot, stateLabel)}
                aria-current={current ? "step" : undefined}
                className={cn(
                  "relative flex size-11 items-center justify-center rounded-[10px] border font-mono text-sm font-semibold transition-colors duration-150",
                  current
                    ? "border-focus bg-raised text-ink shadow-[0_0_0_1px_var(--focus)]"
                    : answered
                      ? "border-stroke bg-surface text-ink hover:bg-raised"
                      : "border-dashed border-stroke bg-bg text-muted hover:bg-raised",
                  flagged &&
                    "after:absolute after:top-1 after:right-1 after:size-2 after:rounded-full after:bg-warning",
                )}
              >
                {String(slot).padStart(2, "0")}
              </button>
            </li>
          );
        })}
      </ol>

      <ul
        aria-label={m.arena.indexLegend}
        className="mt-4 grid grid-cols-2 gap-x-2 gap-y-2 text-xs leading-4 text-muted"
      >
        <li className="flex items-center gap-1.5">
          <span
            aria-hidden
            className="size-3.5 shrink-0 rounded-[4px] border-2 border-focus bg-raised"
          />
          {m.arena.stateCurrent}
        </li>
        <li className="flex items-center gap-1.5">
          <span
            aria-hidden
            className="size-3.5 shrink-0 rounded-[4px] border border-stroke bg-surface"
          />
          {m.arena.stateAnswered}
        </li>
        <li className="flex items-center gap-1.5">
          <span
            aria-hidden
            className="size-3.5 shrink-0 rounded-[4px] border border-dashed border-stroke bg-bg"
          />
          {m.arena.stateBlank}
        </li>
        <li className="flex items-center gap-1.5">
          <span
            aria-hidden
            className="relative size-3.5 shrink-0 rounded-[4px] border border-stroke bg-surface after:absolute after:top-0.5 after:right-0.5 after:size-1.5 after:rounded-full after:bg-warning"
          />
          {m.arena.stateFlagged}
        </li>
      </ul>
    </div>
  );
}
