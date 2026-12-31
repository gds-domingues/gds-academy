import { forwardRef, type ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export type ButtonVariant = "primary" | "secondary" | "ghost";
export type ButtonSize = "md" | "sm";

export function buttonClasses({
  variant = "secondary",
  size = "md",
  className,
}: {
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
} = {}): string {
  return cn(
    "control inline-flex min-h-11 items-center justify-center gap-2 rounded-[10px] border px-4 py-2 text-[15px] font-medium leading-5 transition-colors duration-150 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-focus disabled:cursor-not-allowed disabled:border-line disabled:bg-raised disabled:text-muted",
    size === "sm" && "min-h-11 px-3 text-sm",
    variant === "primary" &&
      "border-transparent bg-action font-semibold text-on-action hover:bg-action-hover disabled:border-line",
    variant === "secondary" && "border-stroke bg-surface text-ink hover:bg-raised",
    variant === "ghost" && "border-transparent bg-transparent text-ink hover:bg-raised",
    className,
  );
}

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", size = "md", className, type = "button", ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={buttonClasses({ variant, size, className })}
      {...props}
    />
  );
});
