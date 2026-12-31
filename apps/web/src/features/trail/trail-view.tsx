"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Check, CircleDot, Lock, Play } from "lucide-react";

import { Button, buttonClasses } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page-header";
import { Badge, Panel } from "@/components/ui/surface";
import { useI18n } from "@/i18n/provider";
import { useDemo } from "@/lib/demo/demo-store";
import { usePageTitle } from "@/lib/use-page-title";
import { cn } from "@/lib/cn";

export function TrailView() {
  const { messages: m } = useI18n();
  const { result, retryAttempt, savedCount, currentSlot } = useDemo();
  const router = useRouter();
  usePageTitle(m.trail.title);

  const approved = result ? result.percent > 80 : false;
  const mission1State = result ? (approved ? "completed" : "current") : "current";
  const mission1Label =
    mission1State === "completed" ? m.trail.completed : m.trail.current;
  const mission2State = approved ? "available" : "locked";

  return (
    <>
      <PageHeader
        kicker={m.trail.kicker}
        title={m.trail.title}
        description={m.trail.demoNote}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <Panel>
        <ol aria-label={m.trail.lineLabel} className="grid">
          <li className="relative flex gap-4 pb-6">
            <div className="flex flex-col items-center">
              <span
                className={cn(
                  "flex size-10 shrink-0 items-center justify-center rounded-full border-2 bg-surface",
                  mission1State === "completed" || mission1State === "current"
                    ? "border-action text-action"
                    : "border-stroke text-muted",
                )}
              >
                {mission1State === "completed" ? (
                  <Check aria-hidden className="size-5" strokeWidth={2.5} />
                ) : (
                  <CircleDot aria-hidden className="size-5" />
                )}
              </span>
              <span aria-hidden className="mt-1 w-px flex-1 bg-line" />
            </div>
            <section
              aria-labelledby="mission-1-title"
              className="min-w-0 flex-1 rounded-2xl border border-line bg-bg p-4 md:p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2
                  id="mission-1-title"
                  className="text-[20px] leading-[30px] font-semibold text-ink"
                >
                  {m.trail.mission1Label}
                </h2>
                <Badge
                  className={cn(
                    mission1State === "completed" && "border-selected-line bg-selected text-ink",
                  )}
                >
                  {mission1State === "completed" ? <Check aria-hidden className="size-3.5" /> : null}
                  {mission1Label}
                </Badge>
              </div>
              <p className="mt-2 max-w-[68ch] text-base leading-6 text-muted">
                {m.trail.mission1Description}
              </p>
              <p className="mt-2 max-w-[68ch] text-sm leading-5 text-muted">
                {m.trail.mission1Objective}
              </p>

              {result && approved ? (
                <p className="mt-3 text-base leading-6 text-action">{m.result.messageApproved}</p>
              ) : null}
              {result && !approved ? (
                <p className="mt-3 text-base leading-6 text-warning">{m.trail.reviewNeeded}</p>
              ) : null}
              {!result ? (
                <p className="mt-3 text-sm leading-5 text-muted">
                  {m.home.resumeBody(savedCount, currentSlot)}
                </p>
              ) : null}

              <div className="mt-4 flex flex-wrap gap-3">
                {!result ? (
                  <Link href="/arena" className={buttonClasses({ variant: "primary" })}>
                    <Play aria-hidden className="size-4" />
                    {m.trail.startExam}
                    <ArrowRight aria-hidden className="size-4" />
                  </Link>
                ) : approved ? (
                  <Link href="/resultado" className={buttonClasses({ variant: "primary" })}>
                    {m.trail.viewResult}
                    <ArrowRight aria-hidden className="size-4" />
                  </Link>
                ) : (
                  <>
                    <Button
                      variant="primary"
                      onClick={() => {
                        retryAttempt();
                        router.push("/arena");
                      }}
                    >
                      <Play aria-hidden className="size-4" />
                      {m.trail.retryExam}
                    </Button>
                    <Link href="/resultado" className={buttonClasses()}>
                      {m.trail.viewResult}
                    </Link>
                  </>
                )}
              </div>
            </section>
          </li>

          <li className="relative flex gap-4">
            <div className="flex flex-col items-center">
              <span
                className={cn(
                  "flex size-10 shrink-0 items-center justify-center rounded-full border-2 bg-surface",
                  mission2State === "available"
                    ? "border-action text-action"
                    : "border-stroke text-muted",
                )}
              >
                {mission2State === "available" ? (
                  <CircleDot aria-hidden className="size-5" />
                ) : (
                  <Lock aria-hidden className="size-[18px]" />
                )}
              </span>
            </div>
            <section
              aria-labelledby="mission-2-title"
              className={cn(
                "min-w-0 flex-1 rounded-2xl border p-4 md:p-5",
                mission2State === "available"
                  ? "border-line bg-bg"
                  : "border-dashed border-stroke bg-bg",
              )}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2
                  id="mission-2-title"
                  className="text-[20px] leading-[30px] font-semibold text-ink"
                >
                  {m.trail.mission2Label}
                </h2>
                <Badge
                  className={cn(
                    mission2State === "available" && "border-selected-line bg-selected text-ink",
                  )}
                >
                  {mission2State === "available" ? m.trail.available : m.trail.locked}
                </Badge>
              </div>
              <p className="mt-2 max-w-[68ch] text-base leading-6 text-muted">
                {m.trail.mission2Description}
              </p>
              <p
                className={cn(
                  "mt-3 max-w-[68ch] text-base leading-6",
                  mission2State === "available" ? "text-action" : "text-warning",
                )}
              >
                {mission2State === "available"
                  ? m.trail.mission2Available
                  : m.trail.lockedUntil}
              </p>
              {mission2State === "locked" ? (
                <p className="mt-1 text-sm leading-5 text-muted">{m.trail.mission2LockedHint}</p>
              ) : (
                <p className="mt-1 text-sm leading-5 text-muted">{m.trail.nextGoal}</p>
              )}
            </section>
          </li>
        </ol>
      </Panel>
    </>
  );
}
