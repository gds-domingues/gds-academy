"use client";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Button, buttonClasses } from "@/components/ui/button";
import { ApiError } from "@/lib/api";

export function message(e: unknown) {
  return e instanceof ApiError
    ? e.message
    : "Falha de conexão. Confira a rede e tente outra vez.";
}
export function useAction() {
  const pending = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(job: () => Promise<unknown>) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError("");
    try {
      await job();
    } catch (e) {
      setError(message(e));
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  const notice = error ? (
    <p role="alert" className="rounded-lg border border-error p-3 text-error">
      {error}{" "}
      <Button size="sm" onClick={() => location.reload()}>
        Recarregar
      </Button>
    </p>
  ) : null;
  return { run, busy, notice };
}
export function Load<T>({
  load,
  children,
}: {
  load: () => Promise<T>;
  children: (data: T) => ReactNode;
}) {
  const [job] = useState(() => load);
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    job()
      .then((v) => {
        if (live) setData(v);
      })
      .catch((e) => {
        if (live) setError(message(e));
      });
    return () => {
      live = false;
    };
  }, [job]);
  if (error)
    return (
      <div role="alert" className="grid gap-4">
        <p>{error}</p>
        <Button onClick={() => location.reload()}>Tentar novamente</Button>
        <Go href="/">Voltar ao início</Go>
      </div>
    );
  if (!data)
    return (
      <p role="status" className="py-8 text-muted">
        Carregando…
      </p>
    );
  return children(data);
}
export function Go({
  href,
  children,
  primary = false,
}: {
  href: string;
  children: ReactNode;
  primary?: boolean;
}) {
  return (
    <Link
      href={href}
      className={buttonClasses({ variant: primary ? "primary" : "secondary" })}
    >
      {children}
    </Link>
  );
}
export function Heading({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <div>
      <p className="eyebrow">{label}</p>
      <h1
        tabIndex={-1}
        className="mt-2 text-3xl font-bold tracking-tight md:text-4xl"
      >
        {children}
      </h1>
    </div>
  );
}
export const field =
  "min-h-11 w-full rounded-lg border border-stroke bg-bg px-3 py-2 text-ink";
export const states: Record<string, string> = {
  strength: "Ponto forte",
  reinforce: "Reforço",
  insufficient: "Evidência insuficiente",
  priority: "Prioridade",
};
export function percent(value: number | null) {
  return value === null
    ? "—"
    : value.toLocaleString("pt-BR", { maximumFractionDigits: 2 }) + "%";
}
