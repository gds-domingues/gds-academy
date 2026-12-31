"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Sparkles, Target, TriangleAlert } from "lucide-react";

import { Button, buttonClasses } from "@/components/ui/button";
import { EmptyState, PageHeader } from "@/components/ui/page-header";
import { Badge, Panel } from "@/components/ui/surface";
import { formatNumber, type Messages } from "@/i18n/messages";
import { useI18n } from "@/i18n/provider";
import { useDemo } from "@/lib/demo/demo-store";
import type { ThemeKey } from "@/lib/demo/types";
import { usePageTitle } from "@/lib/use-page-title";

function themeLabel(m: Messages, locale: "pt-BR" | "en", key: ThemeKey): string {
  switch (key) {
    case "least-privilege":
      return m.map.pointLeast;
    case "access-review":
      return m.map.pointReview;
    case "mfa":
      return "MFA";
    case "session":
      return locale === "pt-BR" ? "Sessão" : "Session";
    case "incident-response":
      return m.objectives.incidentResponse;
    case "backup":
      return "Backup";
    default:
      return key;
  }
}

export function ResultView() {
  const { messages: m, locale } = useI18n();
  const router = useRouter();
  const { result, retryAttempt } = useDemo();
  const approved = result ? result.percent > 80 : false;
  const pageTitle = result
    ? approved
      ? m.result.titleApproved
      : m.result.titleReview
    : m.result.emptyTitle;
  usePageTitle(pageTitle);

  if (!result) {
    return (
      <>
        <PageHeader
          kicker={m.result.kicker}
          title={m.result.emptyTitle}
          actions={<Badge>{m.common.simulated}</Badge>}
        />
        <EmptyState
          title={m.result.emptyTitle}
          body={m.result.emptyBody}
          action={
            <Link href="/trilha" className={buttonClasses({ variant: "primary" })}>
              {m.result.emptyCta}
              <ArrowRight aria-hidden className="size-4" />
            </Link>
          }
        />
      </>
    );
  }

  const message = approved ? m.result.messageApproved : m.result.messageReview;

  return (
    <>
      <PageHeader
        kicker={m.result.kicker}
        title={pageTitle}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <div className="grid gap-4 xl:gap-6">
        <Panel>
          <h2 className="mt-2 text-[22px] leading-[30px] font-bold text-ink md:text-[26px] md:leading-[34px]">
            {m.result.scoreLine(
              formatNumber(locale, result.points),
              formatNumber(locale, result.maxPoints),
              `${result.percent}%`,
              approved ? m.result.titleApproved : m.result.titleReview,
            )}
          </h2>
          <p className="mt-3 max-w-[72ch] text-base leading-6 text-muted">
            {m.result.idealAnswers(result.idealAnswers)} {message}
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <Badge>{m.result.idealAnswersSeparate(result.idealAnswers, result.totalQuestions)}</Badge>
          </div>

          <div className="mt-5 flex flex-wrap gap-3">
            <Link href="/revisao" className={buttonClasses({ variant: "primary" })}>
              {m.result.reviewCta}
              <ArrowRight aria-hidden className="size-4" />
            </Link>
            <Link href="/trilha" className={buttonClasses()}>
              {m.result.trailCta}
            </Link>
            {!approved ? (
              <Button
                onClick={() => {
                  retryAttempt();
                  router.push("/arena");
                }}
              >
                {m.result.retryCta}
              </Button>
            ) : null}
          </div>
        </Panel>

        <div className="grid gap-4 lg:grid-cols-3 xl:gap-6">
          <Panel aria-labelledby="result-objectives" className="lg:col-span-1">
            <div className="flex items-center gap-2">
              <Target aria-hidden className="size-5 text-action" />
              <h2
                id="result-objectives"
                className="text-[22px] leading-[30px] font-semibold text-ink"
              >
                {m.result.objectivesTitle}
              </h2>
            </div>
            <ul className="mt-4 grid gap-3">
              {result.objectives.map((objective) => {
                const label =
                  objective.id === "access-control"
                    ? m.objectives.accessControl
                    : m.objectives.incidentResponse;
                const hasSample = objective.accuracy !== null;
                return (
                  <li key={objective.id} className="rounded-xl border border-line bg-bg p-4">
                    <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                      <span className="text-[15px] leading-6 font-medium text-ink">{label}</span>
                      <span
                        className={
                          hasSample
                            ? "font-mono text-xs leading-5 font-semibold tracking-[0.04em] text-action"
                            : "font-mono text-xs leading-5 font-semibold tracking-[0.04em] text-muted"
                        }
                      >
                        {hasSample
                          ? m.result.objectiveDetail(
                              objective.accuracy ?? 0,
                              objective.correct,
                              objective.total,
                            )
                          : m.common.objectiveNA}
                      </span>
                    </div>
                    {hasSample ? (
                      <div
                        aria-hidden
                        className="mt-3 h-1.5 overflow-hidden rounded-full bg-raised"
                      >
                        <div
                          className="h-full rounded-full bg-action"
                          style={{ width: `${Math.min(100, Math.max(0, objective.accuracy ?? 0))}%` }}
                        />
                      </div>
                    ) : (
                      <p className="mt-1.5 text-sm leading-5 text-muted">{m.home.objectiveEmptyHint}</p>
                    )}
                  </li>
                );
              })}
            </ul>
          </Panel>

          <Panel aria-labelledby="result-xp" className="lg:col-span-1">
            <div className="flex items-center gap-2">
              <Sparkles aria-hidden className="size-5 text-xp" />
              <h2 id="result-xp" className="text-[22px] leading-[30px] font-semibold text-ink">
                {m.result.xpTitle}
              </h2>
            </div>
            <p className="mt-4 font-mono text-[32px] leading-[40px] font-bold text-xp">
              {m.result.xpValue(result.activityXp)}
            </p>
            <p className="mt-2 max-w-[42ch] text-sm leading-5 text-muted">{m.result.xpNote}</p>
            <p className="mt-3 text-sm leading-5 text-muted">{m.result.alreadyNote}</p>
          </Panel>

          <Panel aria-labelledby="result-themes" className="lg:col-span-1">
            <div className="flex items-center gap-2">
              <TriangleAlert aria-hidden className="size-5 text-warning" />
              <h2 id="result-themes" className="text-[22px] leading-[30px] font-semibold text-ink">
                {m.result.themesTitle}
              </h2>
            </div>
            {result.themes.length === 0 ? (
              <p className="mt-4 text-base leading-6 text-muted">{m.result.themesEmpty}</p>
            ) : (
              <ul className="mt-4 grid gap-2.5">
                {result.themes.map((theme) => (
                  <li
                    key={theme.key}
                    className="rounded-xl border border-line bg-bg p-3"
                  >
                    <p className="text-[15px] leading-6 font-medium text-ink">
                      {themeLabel(m, locale, theme.key)}
                    </p>
                    <p className="mt-0.5 text-sm leading-5 text-warning">
                      {m.result.themeErrors(theme.errors, theme.total)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
            <Link href="/revisao" className={buttonClasses({ className: "mt-4 w-full" })}>
              {m.result.reviewLink}
              <ArrowRight aria-hidden className="size-4" />
            </Link>
          </Panel>
        </div>
      </div>
    </>
  );
}
