import type { ReactNode } from "react";
import { Inbox, TriangleAlert } from "lucide-react";

import { cn } from "@/lib/cn";

export function PageHeader({
  kicker,
  title,
  description,
  headingRef,
  actions,
  className,
}: {
  kicker: string;
  title: string;
  description?: ReactNode;
  headingRef?: React.Ref<HTMLHeadingElement>;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <header className={cn("mb-5 md:mb-6", className)}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="mb-2 font-mono text-xs font-semibold leading-5 tracking-[0.08em] text-action uppercase">
            {kicker}
          </p>
          <h1
            ref={headingRef}
            tabIndex={-1}
            className="rounded-sm text-[26px] leading-[34px] font-bold tracking-[-0.02em] text-ink md:text-[32px] md:leading-[40px]"
          >
            {title}
          </h1>
        </div>
        {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
      </div>
      {description ? (
        <div className="mt-2 max-w-[72ch] text-base leading-6 text-muted">{description}</div>
      ) : null}
    </header>
  );
}

export function EmptyState({
  title,
  body,
  action,
  icon,
  tone = "neutral",
  headingLevel = 2,
  className,
}: {
  title: string;
  body: ReactNode;
  action?: ReactNode;
  icon?: ReactNode;
  tone?: "neutral" | "warning" | "error";
  headingLevel?: 2 | 3;
  className?: string;
}) {
  const Heading = headingLevel === 2 ? "h2" : "h3";
  const fallbackIcon =
    tone === "neutral" ? (
      <Inbox aria-hidden className="size-5" />
    ) : (
      <TriangleAlert aria-hidden className="size-5" />
    );
  return (
    <div
      className={cn(
        "rounded-2xl border border-dashed p-5 md:p-6",
        tone === "neutral" && "border-stroke bg-surface",
        tone === "warning" && "border-warning bg-surface",
        tone === "error" && "border-error bg-surface",
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <span
          aria-hidden
          className={cn(
            "mt-0.5 inline-flex size-9 shrink-0 items-center justify-center rounded-[10px] border",
            tone === "neutral" && "border-line bg-raised text-action",
            tone === "warning" && "border-warning text-warning",
            tone === "error" && "border-error text-error",
          )}
        >
          {icon ?? fallbackIcon}
        </span>
        <div className="min-w-0">
          <Heading className="text-[22px] leading-[30px] font-semibold text-ink">{title}</Heading>
          <div className="mt-1.5 max-w-[72ch] text-base leading-6 text-muted">{body}</div>
          {action ? <div className="mt-4 flex flex-wrap gap-3">{action}</div> : null}
        </div>
      </div>
    </div>
  );
}
