"use client";

import { useRef, type RefObject } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as Dialog from "@radix-ui/react-dialog";
import * as Switch from "@radix-ui/react-switch";
import { Info, Languages, Moon, Sun, X } from "lucide-react";

import { useI18n } from "@/i18n/provider";
import { type Locale } from "@/i18n/messages";
import { cn } from "@/lib/cn";

import { useTheme } from "@/lib/theme/theme-provider";
import { NAV_ITEMS, NAV_LABEL_KEYS, isNavActive } from "./nav-items";

export type MoreSheetVariant = "sheet" | "drawer" | "modal";

export function MoreSheet({
  open,
  onOpenChange,
  variant,
  returnFocusRef,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  variant: MoreSheetVariant;
  /** Acionador externo que abriu o diálogo; recebe o foco ao fechar sem navegar. */
  returnFocusRef?: RefObject<HTMLElement | null>;
}) {
  const { messages: m, locale, setLocale } = useI18n();
  const { theme, setTheme } = useTheme();

  const pathname = usePathname();
  const navigatedRef = useRef(false);

  const localeOptions: Array<{ value: Locale; label: string }> = [
    { value: "pt-BR", label: "Português (BR)" },
    { value: "en", label: "English" },
  ];

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="gds-dialog-overlay" />
        <Dialog.Content
          className={cn(
            "gds-dialog-content p-5 focus:outline-none",
            variant === "sheet" && "gds-sheet-position",
            variant === "drawer" && "gds-drawer-position",
            variant === "modal" && "gds-modal-position",
          )}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            if (navigatedRef.current) {
              navigatedRef.current = false;
              return;
            }
            const trigger = returnFocusRef?.current;
            if (trigger?.isConnected) {
              trigger.focus();
            }
          }}
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <Dialog.Title className="text-[22px] leading-[30px] font-bold text-ink">
                {m.common.moreTitle}
              </Dialog.Title>
              <Dialog.Description className="mt-1 max-w-[52ch] text-sm leading-5 text-muted">
                {m.common.moreDescription}
              </Dialog.Description>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label={m.common.close}
                className="inline-flex size-11 shrink-0 items-center justify-center rounded-[10px] border border-stroke bg-surface text-ink transition-colors duration-150 hover:bg-raised"
              >
                <X aria-hidden className="size-5" />
              </button>
            </Dialog.Close>
          </div>

          <nav aria-label={m.nav.label} className="mt-5">
            <h2 className="mb-2 font-mono text-xs font-semibold tracking-[0.08em] text-muted uppercase">
              {m.more.navigation}
            </h2>
            <ul className="grid gap-1.5">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = isNavActive(pathname, item.href);
                return (
                  <li key={item.key}>
                    <Dialog.Close asChild>
                      <Link
                        href={item.href}
                        aria-current={active ? "page" : undefined}
                        onClick={() => {
                          navigatedRef.current = true;
                        }}
                        className={cn(
                          "flex min-h-11 items-center gap-3 rounded-[10px] border px-3 py-2 text-[15px] transition-colors duration-150",
                          active
                            ? "border-selected-line bg-selected font-semibold text-ink"
                            : "border-transparent text-ink hover:bg-raised",
                        )}
                      >
                        <Icon
                          aria-hidden
                          className="size-[18px] shrink-0 text-action"
                        />
                        {m.nav[NAV_LABEL_KEYS[item.key]]}
                      </Link>
                    </Dialog.Close>
                  </li>
                );
              })}
            </ul>
          </nav>

          <section className="mt-5" aria-labelledby="more-appearance">
            <h2
              id="more-appearance"
              className="mb-2 font-mono text-xs font-semibold tracking-[0.08em] text-muted uppercase"
            >
              {m.more.appearance}
            </h2>
            <div className="flex min-h-14 items-center justify-between gap-3 rounded-xl border border-line bg-bg px-3 py-2">
              <span className="flex items-center gap-2 text-[15px] text-ink">
                {theme === "dark" ? (
                  <Moon aria-hidden className="size-[18px] text-action" />
                ) : (
                  <Sun aria-hidden className="size-[18px] text-action" />
                )}
                <span>{m.common.theme}</span>
                <span className="text-muted">
                  ·{" "}
                  {theme === "dark" ? m.common.themeDark : m.common.themeLight}
                </span>
              </span>
              <Switch.Root
                checked={theme === "light"}
                onCheckedChange={(checked) =>
                  setTheme(checked ? "light" : "dark")
                }
                aria-label={
                  theme === "light"
                    ? m.common.themeToDark
                    : m.common.themeToLight
                }
                className="relative inline-flex h-11 w-14 shrink-0 items-center rounded-full focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-focus"
              >
                <span
                  aria-hidden
                  className={cn(
                    "absolute inset-x-1 top-1/2 h-7 -translate-y-1/2 rounded-full border transition-colors duration-150",
                    theme === "light"
                      ? "border-transparent bg-action"
                      : "border-stroke bg-raised",
                  )}
                />
                <Switch.Thumb
                  className={cn(
                    "relative block size-6 translate-x-2 rounded-full shadow-sm transition-transform duration-150",
                    theme === "light"
                      ? "translate-x-[1.75rem] bg-on-action"
                      : "bg-muted",
                  )}
                />
              </Switch.Root>
            </div>
          </section>

          <section className="mt-5" aria-labelledby="more-language">
            <h2
              id="more-language"
              className="mb-2 flex items-center gap-2 font-mono text-xs font-semibold tracking-[0.08em] text-muted uppercase"
            >
              <Languages aria-hidden className="size-4 text-action" />
              {m.more.language}
            </h2>
            <div
              role="group"
              aria-label={m.common.language}
              className="grid grid-cols-2 gap-2"
            >
              {localeOptions.map((option) => {
                const selected = locale === option.value;
                return (
                  <button
                    key={option.value}
                    type="button"
                    aria-pressed={selected}
                    onClick={() => setLocale(option.value)}
                    className={cn(
                      "min-h-11 rounded-[10px] border px-3 py-2 text-sm font-medium transition-colors duration-150",
                      selected
                        ? "border-selected-line bg-selected font-semibold text-ink"
                        : "border-stroke bg-surface text-ink hover:bg-raised",
                    )}
                  >
                    {option.label}
                  </button>
                );
              })}
            </div>
          </section>

          <section className="mt-5" aria-labelledby="more-demo">
            <h2
              id="more-demo"
              className="mb-2 flex items-center gap-2 font-mono text-xs font-semibold tracking-[0.08em] text-muted uppercase"
            >
              <Info aria-hidden className="size-4 text-action" />
              {m.more.demo}
            </h2>
            <div className="rounded-xl border border-line bg-bg p-3">
              <p className="text-sm leading-5 text-muted">
                {locale === "en"
                  ? "The pilot lessons are in Brazilian Portuguese. Progress is saved on this device’s local server."
                  : "O piloto usa conteúdo fictício em português. Seu progresso fica salvo no servidor local."}
              </p>
            </div>
          </section>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
