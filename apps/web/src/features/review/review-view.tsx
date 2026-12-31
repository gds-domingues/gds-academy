"use client";

import { useState } from "react";
import Link from "next/link";
import * as Collapsible from "@radix-ui/react-collapsible";
import {
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronDown,
  RotateCcw,
  TriangleAlert,
} from "lucide-react";

import { Button, buttonClasses } from "@/components/ui/button";
import { EmptyState, PageHeader } from "@/components/ui/page-header";
import { Badge, Panel } from "@/components/ui/surface";
import type { Messages } from "@/i18n/messages";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/cn";
import { useDemo } from "@/lib/demo/demo-store";
import { findOptionText, getQuestion } from "@/lib/demo/questions";
import type { SimulatedReviewItem } from "@/lib/demo/types";
import { usePageTitle } from "@/lib/use-page-title";

function reviewThemeLabel(m: Messages, theme: SimulatedReviewItem["themeKey"]): string {
  if (theme === "access-review") return m.map.pointReview;
  if (theme === "least-privilege") return m.map.pointLeast;
  if (theme === "incident-response") return m.objectives.incidentResponse;
  return m.map.pointLeast;
}

export function ReviewView() {
  const { messages: m } = useI18n();
  const { result, reviewedIds, registerReview } = useDemo();
  const title = result ? m.review.titleWithResult : m.review.title;
  usePageTitle(title);
  const [announcement, setAnnouncement] = useState("");

  if (!result) {
    return (
      <>
        <PageHeader
          kicker={m.review.kicker}
          title={m.review.title}
          actions={<Badge>{m.common.simulated}</Badge>}
        />
        <EmptyState
          icon={<RotateCcw aria-hidden className="size-5" />}
          title={m.review.emptyTitle}
          body={m.review.emptyBody}
          action={
            <Link href="/trilha" className={buttonClasses({ variant: "primary" })}>
              {m.review.emptyCta}
              <ArrowRight aria-hidden className="size-4" />
            </Link>
          }
        />
      </>
    );
  }

  const pending = result.reviewItems.filter((item) => !reviewedIds.includes(item.id));

  return (
    <>
      <PageHeader
        kicker={m.review.kicker}
        title={title}
        description={m.review.intro}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <p role="status" aria-live="polite" className="mb-3 min-h-5 text-sm font-medium text-action">
        {announcement}
      </p>

      {pending.length === 0 ? (
        <EmptyState
          icon={<CheckCircle2 aria-hidden className="size-5" />}
          title={m.review.allDoneTitle}
          body={m.review.allDoneBody}
          action={
            <>
              <Link href="/trilha" className={buttonClasses({ variant: "primary" })}>
                {m.review.allDoneCta}
                <ArrowRight aria-hidden className="size-4" />
              </Link>
              <Link href="/resultado" className={buttonClasses()}>
                {m.review.resultCta}
              </Link>
            </>
          }
          className="mb-4"
        />
      ) : (
        <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1.5 font-mono text-xs font-semibold tracking-[0.05em] text-muted uppercase">
          <RotateCcw aria-hidden className="size-3.5 text-action" />
          {m.review.pendingCount(pending.length)}
        </p>
      )}

      <ol className="grid gap-4">
        {result.reviewItems.map((item) => (
          <li key={item.id}>
            <ReviewCard
              item={item}
              done={reviewedIds.includes(item.id)}
              onRegister={() => {
                registerReview(item.id);
                setAnnouncement(m.review.registeredStatus);
              }}
            />
          </li>
        ))}
      </ol>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Link href="/resultado" className={buttonClasses()}>
          {m.review.resultCta}
        </Link>
        <Link href="/trilha" className={buttonClasses()}>
          {m.review.trailCta}
        </Link>
        <p className="text-sm leading-5 text-muted">{m.review.demoNote}</p>
      </div>
    </>
  );
}

function ReviewCard({
  item,
  done,
  onRegister,
}: {
  item: SimulatedReviewItem;
  done: boolean;
  onRegister: () => void;
}) {
  const { messages: m, locale } = useI18n();
  const [open, setOpen] = useState(false);
  const question = getQuestion(item.slot);
  const theme = reviewThemeLabel(m, item.themeKey);
  const selectedText = findOptionText(question, item.selectedOptionId, locale);
  const idealText = findOptionText(question, item.idealOptionId, locale);
  const correct = item.selectedOptionId === item.idealOptionId;
  const contentId = `review-explanation-${item.id}`;

  return (
    <Panel
      className={cn("p-4 md:p-5", done && "border-selected-line")}
      aria-labelledby={`${contentId}-title`}
    >
      <div className="flex flex-wrap items-center gap-2">
        <Badge
          className={correct ? "border-selected-line bg-selected text-ink" : "border-warning text-warning"}
        >
          {correct ? (
            <Check aria-hidden className="size-3.5" />
          ) : (
            <TriangleAlert aria-hidden className="size-3.5" />
          )}
          {correct ? m.review.correctBadge : m.review.wrongBadge}
        </Badge>
        {done ? (
          <Badge className="border-selected-line bg-selected text-ink">
            <Check aria-hidden className="size-3.5" />
            {m.review.registered}
          </Badge>
        ) : null}
      </div>

      <p className="mt-3 font-mono text-xs leading-5 font-semibold tracking-[0.08em] text-action uppercase">
        {m.review.themeLabel}
      </p>
      <h2
        id={`${contentId}-title`}
        className="mt-1 text-[22px] leading-[30px] font-semibold text-ink"
      >
        {theme}
      </h2>

      <div className="mt-3 rounded-xl border border-line bg-bg p-3.5">
        <p className="font-mono text-xs font-semibold tracking-[0.06em] text-muted uppercase">
          {m.review.stemLabel} {String(item.slot).padStart(2, "0")}
        </p>
        <p className="mt-1 max-w-[72ch] text-base leading-6 text-ink">
          {question.stem[locale]}
        </p>
        <p className="mt-3 text-sm leading-5 text-muted">
          {m.review.yourAnswer(selectedText ?? m.review.blankAnswer)}
        </p>
      </div>

      <Collapsible.Root open={open} onOpenChange={setOpen} className="mt-4">
        <Collapsible.Trigger asChild>
          <Button
            variant="secondary"
            aria-expanded={open}
            aria-controls={contentId}
            className="group"
          >
            {open ? m.review.hide : m.review.reveal}
            <ChevronDown
              aria-hidden
              className="size-4 transition-transform duration-150 group-data-[state=open]:rotate-180"
            />
          </Button>
        </Collapsible.Trigger>
        <Collapsible.Content id={contentId} className="mt-3">
          <div className="rounded-xl border border-line bg-bg p-4">
            <p className="text-base leading-6 font-semibold text-ink">
              {m.review.idealAnswer(idealText ?? m.review.blankAnswer)}
            </p>
            <p className="mt-2 max-w-[72ch] text-base leading-6 text-ink">
              {item.explanation[locale]}
            </p>
            <p className="mt-3 text-sm leading-5 text-muted">
              {m.review.source(item.source[locale])}
            </p>
            <div className="mt-4">
              <Button
                variant={done ? "secondary" : "primary"}
                aria-disabled={done}
                onClick={() => {
                  if (done) return;
                  onRegister();
                }}
                className={cn(done && "border-selected-line bg-selected text-ink")}
              >
                {done ? <Check aria-hidden className="size-4" /> : <RotateCcw aria-hidden className="size-4" />}
                {done ? m.review.registered : m.review.register}
              </Button>
            </div>
          </div>
        </Collapsible.Content>
      </Collapsible.Root>
    </Panel>
  );
}
