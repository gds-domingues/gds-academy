import { Suspense } from "react";
import { Academy } from "@/features/study/academy";

export const metadata = { title: "Conferir respostas" };

export default function Page() {
  return <Suspense fallback={<p role="status">Carregando…</p>}><Academy /></Suspense>;
}
