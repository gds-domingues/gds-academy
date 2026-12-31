import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

export function Panel({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLElement> & { children: ReactNode }) {
  return (
    <section
      className={cn("panel rounded-2xl border border-line bg-surface p-5 md:p-7", className)}
      {...props}
    >
      {children}
    </section>
  );
}

export function Badge({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLSpanElement> & { children: ReactNode }) {
  return (
    <span
      className={cn(
        "badge inline-flex items-center gap-1.5 rounded-full border border-line bg-raised px-2.5 py-1 font-mono text-xs font-semibold leading-4 tracking-[0.06em] text-muted uppercase",
        className,
      )}
      {...props}
    >
      {children}
    </span>
  );
}
