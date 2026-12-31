import Link from "next/link";


import { useI18n } from "@/i18n/provider";

export function Brand({ onNavigate }: { onNavigate?: () => void }) {
  const { messages } = useI18n();
  return (
    <Link
      href="/"
      onClick={onNavigate}
      className="inline-flex min-h-11 items-center gap-1.5 rounded-[10px] text-[19px] leading-6 font-semibold tracking-[-0.02em] text-ink"
    >
      <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true" className="mr-1">
        <path fill="#24204e" stroke="currentColor" d="M2 4h28v21H2zM11 28h10v2H11z"/>
        <path fill="#ff72ac" d="M10 16a6 6 0 0 1 12 0z"/>
        <path stroke="#5cf3ee" strokeWidth="2" d="M5 18h22M8 21h16"/>
      </svg>
      <span>
        <span className="font-mono font-bold text-action">{messages.common.brand}</span>{" "}
        {messages.common.brandRest}
      </span>
    </Link>
  );
}
