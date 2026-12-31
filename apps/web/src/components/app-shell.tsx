"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, MoreHorizontal, Moon, Sun } from "lucide-react";

import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/cn";
import { useTheme } from "@/lib/theme/theme-provider";
import { Brand } from "./brand";
import { MoreSheet, type MoreSheetVariant } from "./more-sheet";
import { NAV_ITEMS, NAV_LABEL_KEYS, isNavActive } from "./nav-items";

const MOBILE_ITEMS = NAV_ITEMS.filter((item) => item.key !== "map");
const LOCALE_OPTIONS = [
  { value: "pt-BR" as const, short: "PT", label: "Português (Brasil)" },
  { value: "en" as const, short: "EN", label: "English" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const { messages: m, locale, setLocale } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const pathname = usePathname();
  const [moreOpen, setMoreOpen] = useState(false);
  const [moreVariant, setMoreVariant] = useState<MoreSheetVariant>("sheet");
  const moreTriggerRef = useRef<HTMLElement | null>(null);
  const firstRender = useRef(true);

  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    const heading = document.querySelector<HTMLElement>("#conteudo h1");
    heading?.focus({ preventScroll: true });
  }, [pathname]);

  const hideBottomNav =
    pathname.startsWith("/arena") || pathname.startsWith("/conferencia");

  const openMore = (variant: MoreSheetVariant) => {
    moreTriggerRef.current =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    setMoreVariant(variant);
    setMoreOpen(true);
  };

  return (
    <>
      <a
        href="#conteudo"
        className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[100] focus:inline-flex focus:min-h-11 focus:items-center focus:rounded-[10px] focus:border focus:border-focus focus:bg-surface focus:px-4 focus:py-2 focus:text-ink"
      >
        {m.common.skip}
      </a>
      <div className="desktop min-h-dvh xl:flex">
        <aside className="hidden xl:fixed xl:inset-y-0 xl:left-0 xl:z-30 xl:flex xl:w-[232px] xl:flex-col xl:border-r xl:border-line xl:bg-surface"
        >
          <div className="flex h-16 shrink-0 items-center border-b border-line px-4">
            <Brand />
          </div>
          <nav aria-label={m.nav.label} className="flex-1 overflow-y-auto px-3 py-4">
            <ul className="grid gap-1.5">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = isNavActive(pathname, item.href);
                return (
                  <li key={item.key}>
                    <Link
                      href={item.href}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "flex min-h-11 items-center gap-3 rounded-[10px] border px-3 py-2 text-[15px] leading-5 transition-colors duration-150",
                        active
                          ? "border-selected-line bg-selected font-semibold text-ink"
                          : "border-transparent text-muted hover:bg-raised hover:text-ink",
                      )}
                    >
                      <Icon
                        aria-hidden
                        className={cn("size-[18px] shrink-0", active ? "text-action" : "text-muted")}
                      />
                      {m.nav[NAV_LABEL_KEYS[item.key]]}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
          <div className="shrink-0 border-t border-line p-3">
            <div className="grid gap-2">
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={theme === "light" ? m.common.themeToDark : m.common.themeToLight}
                className="flex min-h-11 items-center gap-2 rounded-[10px] border border-stroke bg-surface px-3 py-2 text-sm text-ink transition-colors duration-150 hover:bg-raised"
              >
                {theme === "light" ? (
                  <Sun aria-hidden className="size-4 text-action" />
                ) : (
                  <Moon aria-hidden className="size-4 text-action" />
                )}
                <span>
                  {m.common.theme}: {theme === "light" ? m.common.themeLight : m.common.themeDark}
                </span>
              </button>
              <div
                role="group"
                aria-label={m.common.language}
                className="grid grid-cols-2 gap-1.5"
              >
                {LOCALE_OPTIONS.map((option) => {
                  const selected = locale === option.value;
                  return (
                    <button
                      key={option.value}
                      type="button"
                      aria-pressed={selected}
                      aria-label={option.label}
                      onClick={() => setLocale(option.value)}
                      className={cn(
                        "min-h-11 rounded-[10px] border px-2 py-2 font-mono text-xs font-semibold tracking-[0.06em] transition-colors duration-150",
                        selected
                          ? "border-selected-line bg-selected text-ink"
                          : "border-stroke bg-surface text-muted hover:bg-raised hover:text-ink",
                      )}
                    >
                      {option.short}
                    </button>
                  );
                })}
              </div>
              <button
                type="button"
                onClick={() => openMore("modal")}
                className="flex min-h-11 items-center gap-2 rounded-[10px] border border-transparent px-3 py-2 text-sm text-muted transition-colors duration-150 hover:bg-raised hover:text-ink"
              >
                <MoreHorizontal aria-hidden className="size-4 text-action" />
                {m.nav.more}
              </button>
            </div>
          </div>
        </aside>

        <div className="workspace flex min-h-dvh min-w-0 flex-1 flex-col xl:pl-[232px]">
          <header className="flex h-14 items-center justify-between border-b border-line bg-bg px-4 md:px-6 xl:hidden">
            <Brand />
            <button type="button" className="entry-theme" onClick={toggleTheme}
              aria-label={m.common.theme + " · " + (theme === "light" ? m.common.themeToDark : m.common.themeToLight)}>
              {theme === "light" ? <Moon size={19}/> : <Sun size={19}/>}
            </button>
            <button
              type="button"
              onClick={() => openMore("drawer")}
              aria-label={m.nav.openMenu}
              className="hidden min-h-11 min-w-11 items-center justify-center gap-2 rounded-[10px] border border-stroke bg-surface px-3 text-sm text-ink transition-colors duration-150 hover:bg-raised md:inline-flex xl:hidden"
            >
              <Menu aria-hidden className="size-5" />
              <span className="hidden lg:inline">{m.nav.openMenu}</span>
            </button>
          </header>

          <main
            id="conteudo"
            tabIndex={-1}
            className="mx-auto w-full max-w-[1200px] flex-1 px-4 pt-5 pb-28 md:px-6 md:pt-6 md:pb-10"
          >
            {children}
          </main>

          {!hideBottomNav ? (
            <nav
              aria-label={m.nav.mobileLabel}
              className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
            >
              <ul className="grid grid-cols-4">
                {MOBILE_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const active = isNavActive(pathname, item.href);
                  return (
                    <li key={item.key}>
                      <Link
                        href={item.href}
                        aria-current={active ? "page" : undefined}
                        className={cn(
                          "flex min-h-14 flex-col items-center justify-center gap-0.5 border-t-2 px-1 py-1.5 text-xs leading-4 font-medium transition-colors duration-150",
                          active
                            ? "border-action bg-raised text-ink"
                            : "border-transparent text-muted hover:bg-raised hover:text-ink",
                        )}
                      >
                        <Icon
                          aria-hidden
                          className={cn("size-5", active ? "text-action" : "text-muted")}
                        />
                        {m.nav[NAV_LABEL_KEYS[item.key]]}
                      </Link>
                    </li>
                  );
                })}
                <li>
                  <button
                    type="button"
                    onClick={() => openMore("sheet")}
                    aria-haspopup="dialog"
                    className="flex min-h-14 w-full flex-col items-center justify-center gap-0.5 border-t-2 border-transparent px-1 py-1.5 text-xs leading-4 font-medium text-muted transition-colors duration-150 hover:bg-raised hover:text-ink"
                  >
                    <MoreHorizontal aria-hidden className="size-5 text-muted" />
                    {m.nav.more}
                  </button>
                </li>
              </ul>
            </nav>
          ) : null}
        </div>

        <MoreSheet
          open={moreOpen}
          onOpenChange={setMoreOpen}
          variant={moreVariant}
          returnFocusRef={moreTriggerRef}
        />
      </div>
    </>
  );
}
