import React from "react";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";
import "@testing-library/jest-dom/vitest";

const navMock = vi.hoisted(() => {
  const listeners = new Set<() => void>();
  const state = { path: "/" };
  const notify = () => {
    for (const listener of listeners) listener();
  };
  return {
    state,
    push(path: string) {
      state.path = path;
      notify();
    },
    replace(path: string) {
      state.path = path;
      notify();
    },
    back() {},
    forward() {},
    refresh() {},
    prefetch() {},
    subscribe(listener: () => void) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    getPath() {
      return state.path;
    },
    reset(path = "/") {
      state.path = path;
      notify();
    },
  };
});

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: navMock.push,
    replace: navMock.replace,
    back: navMock.back,
    forward: navMock.forward,
    refresh: navMock.refresh,
    prefetch: navMock.prefetch,
  }),
  usePathname: () =>
    React.useSyncExternalStore(navMock.subscribe, navMock.getPath, navMock.getPath),
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
}));

vi.mock("next/link", () => ({
  default: function MockLink({
    href,
    children,
    onClick,
    ...rest
  }: {
    href: string | { pathname?: string };
    children?: React.ReactNode;
    onClick?: (event: React.MouseEvent<HTMLAnchorElement>) => void;
  } & Record<string, unknown>) {
    const url = typeof href === "string" ? href : (href?.pathname ?? "/");
    return React.createElement(
      "a",
      {
        ...rest,
        href: url,
        onClick: (event: React.MouseEvent<HTMLAnchorElement>) => {
          onClick?.(event);
          if (!event.defaultPrevented) {
            event.preventDefault();
            navMock.push(url);
          }
        },
      },
      children,
    );
  },
}));

vi.mock("next/image", () => ({
  default: function MockImage({
    src,
    alt,
    width,
    height,
    className,
    priority,
    unoptimized,
    ...rest
  }: Record<string, unknown>) {
    void priority;
    void unoptimized;
    return React.createElement("img", {
      ...rest,
      src: typeof src === "string" ? src : "",
      alt: typeof alt === "string" ? alt : "",
      width: typeof width === "number" ? width : undefined,
      height: typeof height === "number" ? height : undefined,
      className: typeof className === "string" ? className : undefined,
    });
  },
}));

if (!window.matchMedia) {
  Object.defineProperty(window, "matchMedia", {
    writable: true,
    value: (query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => false,
    }),
  });
}

if (!Element.prototype.hasPointerCapture) {
  Element.prototype.hasPointerCapture = () => false;
}
if (!Element.prototype.setPointerCapture) {
  Element.prototype.setPointerCapture = () => {};
}
if (!Element.prototype.releasePointerCapture) {
  Element.prototype.releasePointerCapture = () => {};
}
if (!Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = () => {};
}
if (!globalThis.ResizeObserver) {
  globalThis.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}

afterEach(() => {
  cleanup();
});

beforeEach(() => {
  navMock.reset("/");
  window.localStorage.clear();
  document.documentElement.removeAttribute("data-theme");
  document.documentElement.lang = "pt-BR";
  document.cookie = "gds_locale=; path=/; max-age=0";
  document.title = "";
});

export { navMock };
