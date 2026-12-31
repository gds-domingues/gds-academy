"use client";

import { useEffect } from "react";

export function usePageTitle(title: string): void {
  useEffect(() => {
    document.title = `${title} · GDS Academy`;
  }, [title]);
}
