"use client";

import { useRef, useState, type KeyboardEvent } from "react";
import Link from "next/link";
import { ArrowRight, Check, CircleDot, MapPin } from "lucide-react";

import { buttonClasses } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page-header";
import { Badge, Panel } from "@/components/ui/surface";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/cn";
import { useDemo } from "@/lib/demo/demo-store";
import { usePageTitle } from "@/lib/use-page-title";

type PointStatus = "completed" | "current" | "upcoming";

export function MapView() {
  const { messages: m } = useI18n();
  const { result, reviewedIds } = useDemo();
  usePageTitle(m.map.title);

  const approved = result ? result.percent > 80 : false;
  const points = [
    {
      id: "least-privilege",
      label: m.map.pointLeast,
      description: m.map.pointLeastDesc,
      status: (approved ? "completed" : "current") as PointStatus,
    },
    {
      id: "access-review",
      label: m.map.pointReview,
      description: m.map.pointReviewDesc,
      status: (approved ? "completed" : "upcoming") as PointStatus,
    },
  ];
  const [selectedIndex, setSelectedIndex] = useState(0);
  const pointRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const selected = points[selectedIndex] ?? points[0];

  const statusLabel = (status: PointStatus) =>
    status === "completed" ? m.map.completed : status === "current" ? m.map.current : m.map.upcoming;

  const moveSelection = (nextIndex: number) => {
    const bounded = (nextIndex + points.length) % points.length;
    setSelectedIndex(bounded);
    pointRefs.current[bounded]?.focus();
  };

  const handleMapKeyDown = (event: KeyboardEvent<HTMLOListElement>) => {
    if (event.key === "ArrowRight" || event.key === "ArrowDown") {
      event.preventDefault();
      moveSelection(selectedIndex + 1);
    } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
      event.preventDefault();
      moveSelection(selectedIndex - 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      moveSelection(0);
    } else if (event.key === "End") {
      event.preventDefault();
      moveSelection(points.length - 1);
    }
  };

  const pendingReviews = result
    ? result.reviewItems.filter((item) => !reviewedIds.includes(item.id)).length
    : 0;

  return (
    <>
      <PageHeader
        kicker={m.map.kicker}
        title={m.map.title}
        description={m.map.keyboardHint}
        actions={<Badge>{m.common.simulated}</Badge>}
      />

      <div className="grid gap-4 xl:grid-cols-12 xl:gap-6">
        <div className="grid content-start gap-4 xl:col-span-7">
          <Panel aria-labelledby="map-objective-title">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2
                id="map-objective-title"
                className="text-[22px] leading-[30px] font-semibold text-ink"
              >
                {m.map.objectiveTitle}
              </h2>
              <Badge>{m.trail.mission1Label}</Badge>
            </div>

            <div className="relative mt-6">
              <div
                aria-hidden
                className="absolute top-[28px] right-[22%] left-[22%] hidden h-px bg-stroke sm:block"
              />
              <ol
                aria-label={m.map.mapLabel}
                onKeyDown={handleMapKeyDown}
                className="relative grid grid-cols-2 gap-3"
              >
                {points.map((point, index) => {
                  const isSelected = index === selectedIndex;
                  const isCompleted = point.status === "completed";
                  return (
                    <li key={point.id} className="flex min-w-0 flex-col items-center text-center">
                      <button
                        ref={(node) => {
                          pointRefs.current[index] = node;
                        }}
                        type="button"
                        tabIndex={isSelected ? 0 : -1}
                        aria-pressed={isSelected}
                        aria-label={`${point.label}, ${statusLabel(point.status)}${isSelected ? `, ${m.map.selectedLabel(point.label)}` : ""}`}
                        onClick={() => setSelectedIndex(index)}
                        onFocus={() => setSelectedIndex(index)}
                        className="group flex min-h-11 w-full min-w-0 flex-col items-center gap-2 rounded-xl p-1.5 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-focus"
                      >
                        <span
                          aria-hidden
                          className={cn(
                            "relative z-10 flex size-14 items-center justify-center rounded-full border-2 bg-surface transition-colors duration-150",
                            point.status === "current"
                              ? "border-action text-action shadow-[0_0_0_4px_var(--bg),0_0_0_5px_var(--action)]"
                              : isCompleted
                                ? "border-action bg-selected text-action"
                                : "border-dashed border-stroke text-muted",
                            isSelected && "ring-2 ring-focus ring-offset-2 ring-offset-surface",
                          )}
                        >
                          {isCompleted ? (
                            <Check aria-hidden className="size-6" strokeWidth={2.5} />
                          ) : (
                            <CircleDot aria-hidden className="size-6" />
                          )}
                        </span>
                        <span className="text-[15px] leading-5 font-medium text-ink">
                          {point.label}
                        </span>
                        <span className="font-mono text-[11px] leading-4 font-semibold tracking-[0.05em] text-muted uppercase">
                          {statusLabel(point.status)}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ol>
            </div>

            <div className="mt-5 rounded-xl border border-line bg-bg p-4" aria-live="polite">
              <p className="flex items-center gap-1.5 font-mono text-xs leading-5 font-semibold tracking-[0.08em] text-action uppercase">
                <MapPin aria-hidden className="size-4" />
                {m.map.nextStepTitle}
              </p>
              <h3 className="mt-1 text-[20px] leading-[30px] font-semibold text-ink">
                {selected?.label}
              </h3>
              <p className="mt-1 max-w-[60ch] text-base leading-6 text-muted">
                {selected?.description}
              </p>
              <p className="mt-2 max-w-[60ch] text-base leading-6 text-ink">
                {m.map.nextStepBody(selected?.label ?? "")}
              </p>
              <Link
                href="/trilha"
                className={buttonClasses({ variant: "primary", className: "mt-4" })}
              >
                {m.map.study}
                <ArrowRight aria-hidden className="size-4" />
              </Link>
            </div>
          </Panel>

          <Panel aria-labelledby="map-list-title">
            <h2
              id="map-list-title"
              className="text-[22px] leading-[30px] font-semibold text-ink"
            >
              {m.map.listTitle}
            </h2>
            <ul className="mt-3 grid gap-2.5">
              {points.map((point) => (
                <li
                  key={point.id}
                  className="rounded-xl border border-line bg-bg p-3.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[15px] leading-6 font-medium text-ink">
                      {point.label}
                    </span>
                    <Badge
                      className={cn(
                        point.status === "completed" && "border-selected-line bg-selected text-ink",
                      )}
                    >
                      {statusLabel(point.status)}
                    </Badge>
                  </div>
                  <p className="mt-1 text-sm leading-5 text-muted">{point.description}</p>
                </li>
              ))}
            </ul>
          </Panel>
        </div>

        <div className="grid content-start gap-4 xl:col-span-5">
          <Panel aria-labelledby="map-performance-title">
            <h2
              id="map-performance-title"
              className="text-[22px] leading-[30px] font-semibold text-ink"
            >
              {m.map.performanceTitle}
            </h2>

            {!result ? (
              <div className="mt-3 rounded-xl border border-dashed border-stroke bg-bg p-4">
                <p className="font-mono text-sm leading-5 font-semibold tracking-[0.04em] text-muted">
                  {m.map.performanceEmpty}
                </p>
                <p className="mt-1.5 max-w-[52ch] text-sm leading-5 text-muted">
                  {m.map.performanceHint}
                </p>
              </div>
            ) : (
              <ul className="mt-3 grid gap-2.5">
                {result.objectives.map((objective) => {
                  const label =
                    objective.id === "access-control"
                      ? m.objectives.accessControl
                      : m.objectives.incidentResponse;
                  const hasSample = objective.accuracy !== null;
                  return (
                    <li key={objective.id} className="rounded-xl border border-line bg-bg p-3.5">
                      <p className="text-[15px] leading-6 font-medium text-ink">{label}</p>
                      <p
                        className={
                          hasSample
                            ? "mt-1 font-mono text-xs leading-5 font-semibold tracking-[0.03em] text-action"
                            : "mt-1 font-mono text-xs leading-5 font-semibold tracking-[0.03em] text-muted"
                        }
                      >
                        {hasSample
                          ? m.map.performanceDetail(
                              objective.accuracy ?? 0,
                              objective.correct,
                              objective.total,
                              m.map.period,
                            )
                          : m.common.objectiveNA}
                      </p>
                    </li>
                  );
                })}
              </ul>
            )}

            {result && pendingReviews > 0 ? (
              <Link href="/revisao" className={buttonClasses({ className: "mt-4 w-full" })}>
                {m.map.reviewCta}
                <ArrowRight aria-hidden className="size-4" />
              </Link>
            ) : null}
          </Panel>
        </div>
      </div>
    </>
  );
}
