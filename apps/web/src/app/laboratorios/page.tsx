import { Suspense } from "react";
import { Academy } from "@/features/study/academy";
export const metadata = { title: "Laboratórios" };
export default function Page() {
  return (
    <Suspense fallback={<p role="status">Carregando…</p>}>
      <Academy />
    </Suspense>
  );
}
