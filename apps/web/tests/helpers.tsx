import type { ReactElement, ReactNode } from "react";
import { render } from "@testing-library/react";
import { usePathname } from "next/navigation";

import { DemoProvider } from "@/lib/demo/demo-store";
import { AppProviders } from "@/components/app-providers";
import { AppShell } from "@/components/app-shell";
import { ArenaView } from "@/features/arena/arena-view";
import { ConferenceView } from "@/features/conference/conference-view";
import { HomeView } from "@/features/home/home-view";
import { MapView } from "@/features/map/map-view";
import { ResultView } from "@/features/result/result-view";
import { ReviewView } from "@/features/review/review-view";
import { TrailView } from "@/features/trail/trail-view";
import type { Locale } from "@/i18n/messages";
import { navMock } from "../vitest.setup";

export function TestRoutes() {
  const pathname = usePathname();
  let page: ReactElement;
  if (pathname.startsWith("/trilha")) page = <TrailView />;
  else if (pathname.startsWith("/arena")) page = <ArenaView />;
  else if (pathname.startsWith("/conferencia")) page = <ConferenceView />;
  else if (pathname.startsWith("/resultado")) page = <ResultView />;
  else if (pathname.startsWith("/revisao")) page = <ReviewView />;
  else if (pathname.startsWith("/mapa")) page = <MapView />;
  else page = <HomeView />;
  return <AppShell>{page}</AppShell>;
}

export function Providers({
  children,
  initialLocale = "pt-BR",
}: {
  children: ReactNode;
  initialLocale?: Locale;
}) {
  return (
    <AppProviders initialLocale={initialLocale}>
      <DemoProvider>{children}</DemoProvider>
    </AppProviders>
  );
}

export function renderApp(pathname = "/", initialLocale: Locale = "pt-BR") {
  navMock.reset(pathname);
  return render(
    <AppProviders initialLocale={initialLocale}>
      <DemoProvider>
        <TestRoutes />
      </DemoProvider>
    </AppProviders>,
  );
}

export function renderWithProviders(
  ui: ReactElement,
  initialLocale: Locale = "pt-BR",
) {
  return render(
    <AppProviders initialLocale={initialLocale}>
      <DemoProvider>{ui}</DemoProvider>
    </AppProviders>,
  );
}
