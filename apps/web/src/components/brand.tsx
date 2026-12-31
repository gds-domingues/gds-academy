import Link from "next/link";
import { Diamond } from "lucide-react";

import { useI18n } from "@/i18n/provider";

export function Brand({ onNavigate }: { onNavigate?: () => void }) {
  const { messages } = useI18n();
  return (
    <Link
      href="/"
      onClick={onNavigate}
      className="inline-flex min-h-11 items-center gap-1.5 rounded-[10px] text-[19px] leading-6 font-semibold tracking-[-0.02em] text-ink"
    >
      <Diamond aria-hidden className="size-4 text-action" strokeWidth={2.5} />
      <span>
        <span className="font-mono font-bold text-action">{messages.common.brand}</span>{" "}
        {messages.common.brandRest}
      </span>
    </Link>
  );
}
