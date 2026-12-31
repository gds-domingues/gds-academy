"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { Panel } from "@/components/ui/surface";
import {
  field,
  Go,
  Heading,
  Load,
  percent,
  states,
} from "@/features/study/shared";
import { Galaxy, type Node } from "@/galaxy/map";
import { day } from "@/journey/memory";
type Metric = {
  attempts: number;
  failed: number;
  responses: number;
  families: number;
  mean: number | null;
  ideal: number;
  guesses: number;
  confident_errors: number;
  partial: number;
  zero: number;
  seconds: number | null;
  timed: number;
  recalls: number;
  retention: number | null;
  change: number | null;
  sources: string[];
};
type Data = {
  editions: { id: string; title: string }[];
  zone: string;
  totals: Metric;
  nodes: Node[];
  series: (Metric & { date: string })[];
};
const labels = { day: "Dia", week: "Semana", month: "Mês", year: "Ano" };
function Radar({ nodes }: { nodes: Node[] }) {
  const axes = nodes.filter((n) => n.mean !== null).slice(0, 10);
  if (axes.length < 3)
    return (
      <p>
        O radar precisa de três objetivos avaliados. Consulte os dados na lista.
      </p>
    );
  function point(i: number, r: number) {
    const angle = (Math.PI * 2 * i) / axes.length;
    return [150 + r * Math.sin(angle), 150 - r * Math.cos(angle)];
  }
  return (
    <figure>
      <svg
        viewBox="0 0 300 300"
        className="mx-auto max-w-xs"
        role="img"
        aria-label="Radar das médias por objetivo. Valores na tabela abaixo."
      >
        {[25, 50, 75, 100].map((r) => (
          <polygon
            key={r}
            points={axes.map((_, i) => point(i, r).join(",")).join(" ")}
            fill="none"
            stroke="var(--border)"
          />
        ))}
        <polygon
          fill="var(--action)"
          fillOpacity={0.2}
          stroke="var(--action)"
          strokeWidth={2}
          points={axes.map((n, i) => point(i, n.mean ?? 0).join(",")).join(" ")}
        />
        {axes.map((n, i) => {
          const [x, y] = point(i, 120);
          return (
            <text
              key={i}
              x={x}
              y={y}
              textAnchor="middle"
              fill="currentColor"
              fontSize={14}
            >
              {i + 1}
            </text>
          );
        })}
      </svg>
      <figcaption>
        Escala de 0 a 100. Até dez objetivos com média, na ordem da tabela.
      </figcaption>
    </figure>
  );
}
function Charts({ data }: { data: Data }) {
  const m = data.totals;
  const max = Math.max(1, ...data.series.map((s) => s.responses));
  return (
    <>
      <Panel className="grid min-w-0 grid-cols-1 gap-3">
        <p className="eyebrow">Histórico · {data.zone}</p>
        <h2>
          {m.responses
            ? percent(m.mean) + " de crédito médio"
            : "Ainda sem dados"}
        </h2>
        <p>
          {m.attempts} {m.attempts === 1 ? "prova" : "provas"} · {m.failed}{" "}
          {m.failed === 1 ? "reprovação" : "reprovações"} · {m.responses}{" "}
          {m.responses === 1 ? "decisão" : "decisões"} · {m.families}{" "}
          {m.families === 1 ? "família distinta" : "famílias distintas"}
        </p>
        <p>
          {m.ideal} {m.ideal === 1 ? "ideal" : "ideais"} · {m.partial}{" "}
          {m.partial === 1 ? "parcial" : "parciais"} · {m.zero} sem crédito ·{" "}
          {m.guesses} {m.guesses === 1 ? "chute" : "chutes"} ·{" "}
          {m.confident_errors}{" "}
          {m.confident_errors === 1 ? "erro com certeza" : "erros com certeza"}
        </p>
        <p>
          {m.recalls} {m.recalls === 1 ? "revisão" : "revisões"} · Retenção{" "}
          {percent(m.retention)} · Variação média após revisão{" "}
          {m.change === null ? "—" : m.change + " pontos"}
        </p>
        <p>
          {m.seconds === null
            ? "Tempo ainda não registrado"
            : m.seconds +
              " s em " +
              m.timed +
              " questões · " +
              Math.round(m.seconds / m.timed) +
              " s por questão medida"}
        </p>
        <p className="text-sm text-muted">
          A média histórica inclui cada resposta de prova. O tempo é uma
          estimativa de tela visível até cada salvamento, limitada a 120 s por
          intervalo. As revisões não alteram a nota.
        </p>
      </Panel>
      <Panel className="grid gap-4">
        <h2>Atividade por período</h2>
        <p>
          Quanto mais intensa a cor, mais decisões no período. Só aparecem
          períodos com atividade.
        </p>
        <div className="flex flex-wrap gap-2">
          {data.series.map((s) => (
            <a
              className="grid min-h-12 min-w-12 place-items-center rounded-lg border border-stroke px-2"
              key={s.date}
              href={"#serie-" + s.date}
              style={{
                background:
                  "color-mix(in srgb,var(--action) " +
                  (s.responses / max) * 24 +
                  "%,var(--surface))",
              }}
              aria-label={day(s.date) + " · " + s.responses + " decisões"}
            >
              {s.responses}
            </a>
          ))}
        </div>
        {data.series.map((s) => (
          <details className="comment" key={s.date} id={"serie-" + s.date}>
            <summary>
              {day(s.date)} · {s.responses}{" "}
              {s.responses === 1 ? "decisão" : "decisões"} · {percent(s.mean)}
            </summary>
            <p>
              {s.families} famílias · {s.attempts}{" "}
              {s.attempts === 1 ? "prova" : "provas"} · {s.failed}{" "}
              {s.failed === 1 ? "reprovação" : "reprovações"} · {s.recalls}{" "}
              {s.recalls === 1 ? "revisão" : "revisões"} · {s.ideal}{" "}
              {s.ideal === 1 ? "ideal" : "ideais"}
            </p>
            <p>
              {s.guesses} {s.guesses === 1 ? "chute" : "chutes"} ·{" "}
              {s.confident_errors}{" "}
              {s.confident_errors === 1
                ? "erro com certeza"
                : "erros com certeza"}{" "}
              · Retenção {percent(s.retention)}
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {s.sources.map((id, i) => (
                <Go key={id} href={"/resultado?id=" + id}>
                  Prova {i + 1}
                </Go>
              ))}
            </div>
          </details>
        ))}
      </Panel>
      <Panel className="grid min-w-0 grid-cols-1 gap-3">
        <h2>Radar de objetivos</h2>
        <p>
          Última decisão por família nos últimos 90 dias. Menos de cinco
          famílias indica evidência insuficiente.
        </p>
        <Radar nodes={data.nodes} />
        <div
          className="min-w-0 overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Dados do radar"
        >
          <table className="w-full min-w-[44rem] text-left text-sm [overflow-wrap:normal]">
            <caption className="py-3 text-left">
              Resultados por objetivo e capítulo
            </caption>
            <thead>
              <tr>
                {[
                  "Eixo",
                  "Objetivo",
                  "Famílias",
                  "Média",
                  "Precisão",
                  "Tempo",
                  "Estado",
                ].map((k) => (
                  <th className="p-2" key={k}>
                    {k}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.nodes.map((n, i) => (
                <tr
                  key={n.chapter + n.objective}
                  className="border-t border-line"
                >
                  {[
                    n.mean === null ||
                    data.nodes.slice(0, i).filter((a) => a.mean !== null)
                      .length >= 10
                      ? "—"
                      : data.nodes
                          .slice(0, i + 1)
                          .filter((a) => a.mean !== null).length,
                    n.code +
                      " · " +
                      n.title +
                      " · " +
                      n.book +
                      " · " +
                      n.chapter_title,
                    n.sample,
                    percent(n.mean),
                    percent(n.precision),
                    n.seconds === null ? "—" : n.seconds + " s",
                    states[n.state],
                  ].map((v, j) => (
                    <td className="p-2" key={j}>
                      {v}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  );
}
export function Intelligence() {
  const [period, group] = useState<keyof typeof labels>("week");
  const [edition, select] = useState(""),
    [objective, filter] = useState("");
  return (
    <>
      <Heading label="Intelligence">Evolução e Galaxy</Heading>
      <Go href="/mapa">Voltar às competências</Go>
      <Load load={async () => (await api.intelligence()).result as Data}>
        {(base) => (
          <>
            <Panel className="grid gap-4 md:grid-cols-3">
              <label>
                Agrupar por
                <select
                  className={field}
                  value={period}
                  onChange={(e) => group(e.target.value as keyof typeof labels)}
                >
                  {Object.entries(labels).map(([k, title]) => (
                    <option key={k} value={k}>
                      {title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Obra
                <select
                  className={field}
                  value={edition}
                  onChange={(e) => {
                    select(e.target.value);
                    filter("");
                  }}
                >
                  <option value="">Todas as obras</option>
                  {base.editions.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Objetivo
                <select
                  className={field}
                  value={objective}
                  onChange={(e) => filter(e.target.value)}
                >
                  <option value="">Todos</option>
                  {[
                    ...new Map(
                      base.nodes
                        .filter((n) => !edition || n.edition === edition)
                        .map((n) => [n.objective, n]),
                    ).values(),
                  ].map((n) => (
                    <option key={n.objective} value={n.objective}>
                      {n.code} · {n.title}
                    </option>
                  ))}
                </select>
              </label>
            </Panel>
            <Load
              key={period + edition + objective}
              load={async () =>
                period === "week" && !edition && !objective
                  ? base
                  : ((
                      await api.intelligence({
                        period,
                        edition: edition || undefined,
                        objective: objective || undefined,
                      })
                    ).result as Data)
              }
            >
              {(data) => (
                <>
                  <Galaxy nodes={data.nodes} />
                  <Charts data={data} />
                </>
              )}
            </Load>
          </>
        )}
      </Load>
    </>
  );
}
