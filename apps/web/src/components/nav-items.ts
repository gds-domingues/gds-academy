import { Home, Map, RotateCcw, Route, type LucideIcon } from "lucide-react";

export type NavKey = "home" | "trail" | "review" | "map";

export type NavItem = {
  key: NavKey;
  href: string;
  icon: LucideIcon;
};

export const NAV_ITEMS: readonly NavItem[] = [
  { key: "home", href: "/", icon: Home },
  { key: "trail", href: "/trilha", icon: Route },
  { key: "review", href: "/revisao", icon: RotateCcw },
  { key: "map", href: "/mapa", icon: Map },
];

export function isNavActive(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  if (href === "/trilha") {
    return (
      pathname === "/trilha" ||
      pathname === "/licao" ||
      pathname.startsWith("/arena") ||
      pathname.startsWith("/conferencia") ||
      pathname.startsWith("/resultado")
    );
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

export const NAV_LABEL_KEYS: Record<NavKey, "home" | "trail" | "review" | "map"> = {
  home: "home",
  trail: "trail",
  review: "review",
  map: "map",
};
