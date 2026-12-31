"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight, CalendarClock, PlayCircle } from "lucide-react";

import { Badge, Panel } from "@/components/ui/surface";
import { buttonClasses } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page-header";
import { formatNumber } from "@/i18n/messages";
import { useI18n } from "@/i18n/provider";
import { useDemo } from "@/lib/demo/demo-store";
import { usePageTitle } from "@/lib/use-page-title";

export function HomeView() {
  const { messages: m, locale } = useI18n();
  const { result, reviewedIds, currentSlot, savedCount } = useDemo();
  usePageTitle(m.home.title);

  const access = result?.objectives.find((objective) => objective.id === "access-control");
  const incident = result?.objectives.find((objective) => objective.id === "incident-response");
  const pendingReviews = result
    ? result.reviewItems.filter((item) => !reviewedIds.includes(item.id)).length
    : 0;

  const objectives = [
    { id: "access-control", label: m.objectives.accessControl, data: access },
    { id: "incident-response", label: m.objectives.incidentResponse, data: incident },
  ];

  return (
    <>
      <PageHeader
        kicker={m.home.kicker}
        title={m.home.title}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <div className="grid gap-4 xl:grid-cols-12 xl:gap-6">
        <div className="contents xl:col-span-8 xl:grid xl:content-start xl:gap-6">
          <section
            aria-labelledby="hero-title"
            className="hero-panel relative isolate overflow-hidden rounded-2xl border border-line p-5 md:p-9"
          >
            <div className="relative z-10 md:max-w-[58%]">
              <p className="font-mono text-xs leading-5 font-semibold tracking-[0.08em] text-action uppercase">
                {m.home.heroMission}
              </p>
              <h2
                id="hero-title"
                className="mt-3 max-w-[58%] text-[26px] leading-[34px] font-bold tracking-[-0.02em] text-ink md:max-w-none md:text-[32px] md:leading-[40px]"
              >
                {m.home.heroTitle}
              </h2>
              <p className="mt-3 max-w-[46ch] text-base leading-6 text-muted">
                {m.home.heroDescription}
              </p>
              <Link
                href="/trilha"
                className={buttonClasses({ variant: "primary", className: "mt-5" })}
              >
                {m.home.heroCta}
                <ArrowRight aria-hidden className="size-4" />
              </Link>
            </div>
            <Image
              src="/shield.svg"
              alt={m.home.heroImageAlt}
              width={360}
              height={300}
              priority
              unoptimized
              className="pointer-events-none absolute top-4 right-2 h-[122px] w-auto opacity-95 md:top-1/2 md:right-6 md:h-[230px] md:-translate-y-1/2"
            />
          </section>

          <Panel aria-labelledby="objectives-title" className="order-last xl:order-none">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 id="objectives-title" className="text-[22px] leading-[30px] font-semibold text-ink">
                {m.home.objectivesTitle}
              </h2>
            </div>
            <ul className="mt-4 grid gap-3 md:grid-cols-2">
              {objectives.map((objective) => {
                const data = objective.data;
                const evidence =
                  data && data.accuracy !== null
                    ? m.home.objectiveEvidence(data.accuracy, data.correct, data.total)
                    : null;
                return (
                  <li
                    key={objective.id}
                    className="rounded-xl border border-line bg-bg p-4"
                  >
                    <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                      <span className="text-[15px] leading-6 font-medium text-ink">
                        {objective.label}
                      </span>
                      <span
                        className={
                          evidence
                            ? "font-mono text-xs leading-5 font-semibold tracking-[0.04em] text-action"
                            : "font-mono text-xs leading-5 font-semibold tracking-[0.04em] text-muted"
                        }
                      >
                        {evidence ?? m.common.objectiveNA}
                      </span>
                    </div>
                  </li>
                );
              })}
            </ul>
            <p className="mt-4 text-sm leading-5 text-muted">{m.common.demoNote}</p>
          </Panel>
        </div>

        <div className="contents xl:col-span-4 xl:grid xl:content-start xl:gap-6">
          <Panel aria-labelledby="review-title">
            <div className="flex items-center gap-2">
              <CalendarClock aria-hidden className="size-5 text-action" />
              <h2 id="review-title" className="text-[22px] leading-[30px] font-semibold text-ink">
                {m.home.reviewTitle}
              </h2>
            </div>
            {!result ? (
              <p className="mt-3 text-base leading-6 text-muted">{m.home.reviewEmpty}</p>
            ) : pendingReviews > 0 ? (
              <>
                <p className="mt-3 text-base leading-6 text-muted">
                  {m.home.reviewPending(pendingReviews)}
                </p>
                <Link
                  href="/revisao"
                  className={buttonClasses({ variant: "primary", className: "mt-4 w-full" })}
                >
                  {m.home.reviewCta}
                  <ArrowRight aria-hidden className="size-4" />
                </Link>
              </>
            ) : (
              <>
                <p className="mt-3 text-base leading-6 text-muted">{m.home.reviewDone}</p>
                <Link
                  href="/revisao"
                  className={buttonClasses({ className: "mt-4 w-full" })}
                >
                  {m.home.reviewCta}
                </Link>
              </>
            )}
          </Panel>

          <Panel aria-labelledby="resume-title">
            <div className="flex items-center gap-2">
              <PlayCircle aria-hidden className="size-5 text-action" />
              <h2 id="resume-title" className="text-[22px] leading-[30px] font-semibold text-ink">
                {result ? m.home.latestResult : m.home.resumeTitle}
              </h2>
            </div>
            {result ? (
              <>
                <p className="mt-3 text-base leading-6 text-muted">
                  {m.result.scoreLine(
                    formatNumber(locale, result.points),
                    formatNumber(locale, result.maxPoints),
                    `${result.percent}%`,
                    result.scenario === "approved" ? m.home.resultApproved : m.home.resultReview,
                  )}
                </p>
                <Link
                  href="/resultado"
                  className={buttonClasses({ className: "mt-4 w-full" })}
                >
                  {m.trail.viewResult}
                  <ArrowRight aria-hidden className="size-4" />
                </Link>
              </>
            ) : (
              <>
                <p className="mt-3 text-base leading-6 text-muted">{m.home.resumeBody(savedCount, currentSlot)}</p>
                <Link
                  href="/arena"
                  className={buttonClasses({ className: "mt-4 w-full" })}
                >
                  {m.home.resumeCta}
                  <ArrowRight aria-hidden className="size-4" />
                </Link>
              </>
            )}
          </Panel>
        </div>
      </div>
    </>
  );
}
