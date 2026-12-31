"use client";

import type { ReactNode } from "react";

import type { Locale } from "@/i18n/messages";
import { LocaleProvider } from "@/i18n/provider";

import { ThemeProvider } from "@/lib/theme/theme-provider";

export function AppProviders({
  initialLocale = "pt-BR",
  children,
}: {
  initialLocale?: Locale;
  children: ReactNode;
}) {
  return (
    <ThemeProvider>
      <LocaleProvider initialLocale={initialLocale}>{children}</LocaleProvider>
    </ThemeProvider>
  );
}
