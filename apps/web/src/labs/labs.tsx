"use client";
import { useState } from "react";
import {
  api,
  type LabCommandRequest,
  type ScenarioEnum,
  type VariantEnum,
} from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { field, Go, Heading, Load, useAction } from "@/features/study/shared";

type Home = {
  editions: { id: string; title: string }[];
  cases: { key: ScenarioEnum; title: string; brief: string }[];
  reports: {
    id: string;
    scenario: string;
    variant: string;
    score: number;
    finished: string;
    enrollment__edition_id: string;
  }[];
};
type Step = {
  label: string;
  weight: number;
  prompt: string;
  options: string[];
};
type CaseRun = {
  id: string;
  revision: number;
  title: string;
  brief: string;
  timeline: string[];
  asset: string;
  panel: string;
  inbox: string;
  steps: Step[];
  choices: number[];
  report: null | {
    score: number;
    passed: boolean;
    details: {
      label: string;
      points: number;
      weight: number;
      decision: string;
      reason: string;
    }[];
  };
};

function Board({ home }: { home: Home }) {
  const [edition, select] = useState(home.editions[0]?.id ?? "");
  const [current, set] = useState<CaseRun>();
  const [i, move] = useState(0);
  const { busy, notice, run } = useAction();
  function send(data: LabCommandRequest) {
    void run(async () => {
      const next = (await api.labs_command(data)).result as unknown as CaseRun;
      set(next);
      move(next.choices.length);
    });
  }
  function start(scenario: ScenarioEnum, variant?: VariantEnum) {
    send({ action: "start", scenario, edition, variant });
  }
  const step = current?.steps[i];
  const reports = home.reports.filter(
    (r) => r.enrollment__edition_id === edition,
  );
  return (
    <>
      <Heading label="Estação Aurora · Simulação isolada">
        {current?.title ?? "Laboratórios"}
      </Heading>
      <div className="flex flex-wrap gap-3">
        <Go href="/">Início</Go>
        {current && (
          <Button variant="secondary" onClick={() => location.reload()}>
            Todos os casos
          </Button>
        )}
      </div>
      {notice}
      {!current ? (
        <>
          <p>
            Cinco casos fictícios. Cada escolha é salva e pode ser revista antes
            da entrega. Acima de 80 pontos você recebe 750 XP uma única vez por
            caso.
          </p>
          {!home.editions.length ? (
            <p>Matricule-se em uma edição para iniciar.</p>
          ) : (
            <>
              <label>
                Edição
                <select
                  className={field}
                  value={edition}
                  onChange={(e) => select(e.target.value)}
                >
                  {home.editions.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.title}
                    </option>
                  ))}
                </select>
              </label>
              <div className="grid gap-4 md:grid-cols-2">
                {home.cases.map((c, n) => (
                  <Panel key={c.key} className="grid gap-3">
                    <p className="eyebrow">Caso 0{n + 1} · 6 decisões</p>
                    <h2>{c.title}</h2>
                    <p>{c.brief}</p>
                    <div className="flex flex-wrap items-end gap-3">
                      {c.key === "login" ? (
                        <>
                          <Button
                            disabled={busy}
                            onClick={() => start(c.key, "confirm")}
                          >
                            Titular confirma
                          </Button>
                          <Button
                            disabled={busy}
                            variant="secondary"
                            onClick={() => start(c.key, "deny")}
                          >
                            Titular nega
                          </Button>
                        </>
                      ) : (
                        <Button disabled={busy} onClick={() => start(c.key)}>
                          Abrir caso {n + 1}
                        </Button>
                      )}
                    </div>
                  </Panel>
                ))}
              </div>
              <h2>Relatórios recentes</h2>
              {reports.length === 0 ? (
                <p>Nenhuma simulação concluída nesta edição.</p>
              ) : (
                reports.map((r) => (
                  <Panel
                    className="flex flex-wrap items-center justify-between gap-2"
                    key={r.id}
                  >
                    <strong>
                      {home.cases.find((c) => c.key === r.scenario)?.title} ·{" "}
                      {r.score}/100
                    </strong>
                    {new Date(r.finished).toLocaleString("pt-BR")}
                    <Button
                      disabled={busy}
                      onClick={() => send({ action: "open", id: r.id })}
                    >
                      Ver relatório
                    </Button>
                  </Panel>
                ))
              )}
            </>
          )}
        </>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <Panel className="grid gap-4">
            <p className="eyebrow">{current.asset}</p>
            <h2>Contexto</h2>
            <p>{current.brief}</p>
            <h3>Cronologia</h3>
            <ol className="grid gap-2 border-l-2 border-line pl-4">
              {current.timeline.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ol>
            <h3>Caixa de mensagens</h3>
            <p>{current.inbox}</p>
            <h3>Painel</h3>
            <p>{current.panel}</p>
          </Panel>
          <Panel className="grid gap-4">
            {current.report ? (
              <>
                <h2>Relatório · {current.report.score}/100</h2>
                <p>
                  {current.report.passed
                    ? "Caso aprovado"
                    : "Revise os critérios e pratique novamente"}
                </p>
                {current.report.details.map((d) => (
                  <section
                    key={d.label}
                    className="grid gap-1 border-t border-line pt-3"
                  >
                    <h3>
                      {d.label} · {d.points}/{d.weight}
                    </h3>
                    <p>{d.decision}</p>
                    <p className="text-muted">{d.reason}</p>
                  </section>
                ))}
                <a
                  className="underline"
                  download="relatorio-aurora.json"
                  href={
                    "data:application/json;charset=utf-8," +
                    encodeURIComponent(JSON.stringify(current.report, null, 2))
                  }
                >
                  Exportar relatório sintético
                </a>
              </>
            ) : step ? (
              <>
                <p role="status" className="eyebrow">
                  Decisão {i + 1} de 6 · {step.weight} pontos
                </p>
                <h2>{step.label}</h2>
                <p>{step.prompt}</p>
                {step.options.map((choice, index) => (
                  <button
                    className="choice rounded-xl border border-stroke p-4 text-left hover:bg-bg"
                    type="button"
                    disabled={busy}
                    aria-pressed={current.choices[i] === index}
                    key={choice}
                    onClick={() =>
                      send({
                        action: "choose",
                        id: current.id,
                        revision: current.revision,
                        step: i,
                        choice: index,
                      })
                    }
                  >
                    {choice}
                  </button>
                ))}
                {(i > 0 || current.choices.length === 6) && (
                  <Button
                    variant="secondary"
                    disabled={busy}
                    onClick={() =>
                      move(current.choices.length === 6 ? 6 : i - 1)
                    }
                  >
                    {current.choices.length === 6
                      ? "Voltar à revisão"
                      : "Anterior"}
                  </Button>
                )}
              </>
            ) : (
              <>
                <h2>Revisar decisões</h2>
                {current.steps.map((s, j) => (
                  <div
                    className="grid gap-2 border-t border-line pt-3"
                    key={s.label}
                  >
                    <h3>{s.label}</h3>
                    <p>{s.options[current.choices[j] ?? -1]}</p>
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={busy}
                      onClick={() => move(j)}
                    >
                      Alterar {s.label.toLowerCase()}
                    </Button>
                  </div>
                ))}
                <Button
                  disabled={busy}
                  onClick={() =>
                    send({
                      action: "finish",
                      id: current.id,
                      revision: current.revision,
                    })
                  }
                >
                  Concluir e avaliar
                </Button>
              </>
            )}
          </Panel>
        </div>
      )}
    </>
  );
}
export function Labs() {
  return (
    <Load load={async () => (await api.labs_home()).result as unknown as Home}>
      {(home) => <Board home={home} />}
    </Load>
  );
}
