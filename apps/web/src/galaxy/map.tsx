import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { field, Go, percent, states } from "@/features/study/shared";

export type Node = {
  book: string;
  chapter: string;
  position: number;
  chapter_title: string;
  edition: string;
  objective: string;
  code: string;
  title: string;
  description: string;
  lessons: { id: string; title: string; read: boolean }[];
  level: number;
  highest: number;
  lab?: string | null;
  state: string;
  sample: number;
  due: number;
  mean: number | null;
  precision: number | null;
  seconds: number | null;
  trend: number | null;
  sources: string[];
};
const levels = [
  "Inexplorado",
  "Descoberto",
  "Iniciante",
  "Familiarizado",
  "Intermediário",
  "Competente",
  "Avançado",
  "Especialista",
  "Domínio demonstrado",
];
const key = (n: Node) => n.chapter + n.objective;
const status = (n: Node) =>
  !n.sample
    ? "○ " + levels[n.level]
    : n.state === "priority"
      ? "△ Dificuldade"
      : n.state === "strength"
        ? "✓ Ponto forte"
        : "◉ Em progresso";

export function Galaxy({ nodes }: { nodes: Node[] }) {
  const [selected, pick] = useState(""),
    [search, filter] = useState(""),
    [zoom, scale] = useState(100),
    [list, toggle] = useState(false);
  const filtered = nodes.filter((n) =>
    [n.book, n.chapter_title, n.title, n.code, status(n)]
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase()),
  );
  const active = filtered.find((n) => key(n) === selected) ?? filtered[0];
  const related = active
    ? nodes.filter(
        (n) => n.objective === active.objective && key(n) !== key(active),
      )
    : [];
  const chapterNodes = filtered.filter((n) => n.chapter === active?.chapter);
  return (
    <Panel className="grid min-w-0 gap-4">
      <p className="eyebrow">Galaxy · Relações entre obras</p>
      <h2>Árvore de habilidades</h2>
      <p>
        Os níveis combinam leitura e evidências. O nível atual considera os
        últimos 90 dias. O maior nível usa o histórico disponível. São
        indicadores internos.
      </p>
      <label>
        Buscar livro, competência ou estado
        <input
          className={field}
          value={search}
          onChange={(e) => filter(e.target.value)}
        />
      </label>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => toggle(!list)}>
          {list ? "Exibir mapa" : "Exibir lista"}
        </Button>
        {!list && (
          <>
            <Button disabled={zoom <= 80} onClick={() => scale(zoom - 10)}>
              Reduzir
            </Button>
            <Button disabled={zoom >= 160} onClick={() => scale(zoom + 10)}>
              Ampliar
            </Button>
            <span className="self-center">{zoom}%</span>
          </>
        )}
      </div>
      {active ? (
        <div className="grid min-w-0 gap-5 lg:grid-cols-2">
          <div
            className="grid min-w-0 content-start gap-3"
            style={{ fontSize: list ? "1rem" : zoom + "%" }}
          >
            {!list && (
              <div
                className="overflow-auto rounded-xl border border-line bg-bg p-3"
                role="region"
                aria-label="Conexões do capítulo"
                tabIndex={0}
              >
                <div style={{ width: zoom + "%", minWidth: "13rem" }}>
                  <div className="rounded-lg border border-stroke p-3 text-center">
                    {active.book}
                  </div>
                  <div className="mx-auto h-6 w-px bg-action" />
                  <div className="rounded-lg bg-raised p-3 text-center">
                    {active.chapter_title}
                  </div>
                  <div className="mx-auto h-6 w-px bg-action" />
                  <div className="flex flex-wrap justify-around gap-2 border-t border-action">
                    {chapterNodes.map((n) => (
                      <div key={key(n)}>
                        <div className="mx-auto h-4 w-px bg-action" />
                        <button
                          className="min-h-12 rounded-full border border-stroke px-3 aria-pressed:border-action aria-pressed:bg-selected"
                          aria-label={"Explorar " + n.title}
                          aria-pressed={n === active}
                          onClick={() => pick(key(n))}
                        >
                          {n.code}
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
            {filtered.map((n) => (
              <div
                key={key(n)}
                className={list ? "" : "border-l-2 border-line pl-3"}
              >
                <p className="text-muted">
                  {n.book} · {n.chapter_title}
                </p>
                <button
                  aria-pressed={n === active}
                  onClick={() => pick(key(n))}
                  className="mt-2 grid w-full gap-1 rounded-xl border border-stroke bg-raised p-3 text-left aria-pressed:border-action"
                >
                  <strong>
                    {n.code} · {n.title}
                  </strong>
                  <span>
                    {status(n)} · {n.sample} famílias
                  </span>
                  {n.due > 0 && <span>Revisão pendente · {n.due}</span>}
                </button>
              </div>
            ))}
          </div>
          <div
            className="grid min-w-0 content-start gap-3 rounded-xl bg-raised p-4"
            aria-live="polite"
          >
            <p className="eyebrow">
              {active.code} · {states[active.state]}
            </p>
            <h3 className="text-xl font-semibold">{active.title}</h3>
            <p>{active.description}</p>
            <p>
              Atual · {levels[active.level]} ({active.level}/8)
              <br />
              Maior nível · {levels[active.highest]} ({active.highest}/8)
            </p>
            <p>
              {active.sample
                ? "Média " +
                  percent(active.mean) +
                  " · Precisão " +
                  percent(active.precision)
                : "Ainda sem dados"}
            </p>
            {active.position > 1 && (
              <p>Pré-requisito · Capítulo {active.position - 1}</p>
            )}
            {active.lessons.map((l) => (
              <Go key={l.id} href={"/licao?id=" + l.id}>
                Estudar · {l.title}
                {l.read ? " ✓" : ""}
              </Go>
            ))}
            <Go href="/jornada">Praticar e revisar</Go>
            {active.lab && (
              <Go href="/laboratorios">
                Aplicar em laboratório ·{" "}
                {
                  (
                    {
                      login: "Acesso suspeito",
                      message: "Mensagem suspeita",
                      access: "Permissões excessivas",
                      recovery: "Continuidade",
                      vendor: "Risco de fornecedor",
                    } as Record<string, string>
                  )[active.lab]
                }
              </Go>
            )}
            {related.map((r) => (
              <Button
                key={key(r)}
                onClick={() => {
                  filter("");
                  pick(key(r));
                }}
              >
                Complementa · {r.book} · {r.chapter_title}
              </Button>
            ))}
            {active.sources.map((id, i) => (
              <Go key={id} href={"/resultado?id=" + id}>
                Consultar prova {i + 1}
              </Go>
            ))}
          </div>
        </div>
      ) : (
        <p>Nenhuma habilidade encontrada.</p>
      )}
    </Panel>
  );
}
