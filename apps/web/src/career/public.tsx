"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Panel } from "@/components/ui/surface";
import { Heading, Go } from "@/features/study/shared";

export type Summary = {
  demo: boolean;
  kind: "certificate" | "portfolio";
  outcome: string;
  activity?: string;
  skill?: string;
  evidence?: string[];
  date?: string;
};
export function PublicFields({ data }: { data: Summary }) {
  return (
    <div className="grid gap-2">
      <p className="text-sm text-muted">
        {data.demo ? "Demonstração · " : ""}
        {data.kind === "certificate"
          ? "Certificado interno GDS Academy"
          : "Portfólio de prática sintética"}
      </p>
      <strong>{data.outcome}</strong>
      {data.activity && (
        <>
          <p>
            {data.activity} · {data.skill}
          </p>
          <p>Critérios atendidos · {data.evidence?.join(", ")}</p>
        </>
      )}
      {data.date && <p>Emissão · {data.date}</p>}
      <p>
        Registro educacional interno, sem validade de certificação profissional.
      </p>
    </div>
  );
}
export function Verification() {
  const [data, set] = useState<Summary>();
  const [error, fail] = useState("");
  useEffect(() => {
    let live = true;
    function verify() {
      const code = location.hash.slice(1);
      set(undefined);
      fail("");
      void api
        .verify_grant({ code })
        .then((r) => {
          if (live && code === location.hash.slice(1))
            set(r.result as unknown as Summary);
        })
        .catch((e) => {
          if (live && code === location.hash.slice(1))
            fail(
              e?.status === 404 || e?.status === 400
                ? "Registro indisponível. O código pode ter sido revogado ou estar incorreto."
                : "Não foi possível verificar agora. Tente novamente.",
            );
        });
    }
    verify();
    window.addEventListener("hashchange", verify);
    return () => {
      live = false;
      window.removeEventListener("hashchange", verify);
    };
  }, []);
  return (
    <div className="mx-auto grid max-w-xl gap-6 p-5">
      <Heading label="GDS Academy">Verificação</Heading>
      <Panel>
        {error ? (
          <p role="alert">{error}</p>
        ) : data ? (
          <PublicFields data={data} />
        ) : (
          <p role="status">Verificando…</p>
        )}
      </Panel>
      <Go href="/">Início</Go>
    </div>
  );
}
