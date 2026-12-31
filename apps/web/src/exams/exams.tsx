"use client";
import { InlineMarkdown } from "@/components/study-markdown";
import { useEffect, useState } from "react";
import { api, type SimulationCommandRequest } from "@/lib/api";
import { Panel } from "@/components/ui/surface";
import { Button } from "@/components/ui/button";
import {
  Heading,
  Go,
  Load,
  field,
  useAction,
  percent,
} from "@/features/study/shared";

type Policy = { minutes: number; matrix: Record<string, number> };
type Home = {
  editions: {
    id: string;
    title: string;
    parts: (number | null)[];
    coverage: number;
    observed: number;
    reviews: number;
    exams: number;
    total: number | null;
  }[];
  history: {
    id: string;
    started: string;
    finished: string | null;
    edition: string;
    earned: number | null;
  }[];
  blueprints: Record<string, Policy>;
};
type Question = {
  kind: string;
  stem: string;
  options: { id: string; text: string }[];
  fields: string[];
  key?: string[];
  explanation?: string;
};
type Exam = {
  id: string;
  now: string;
  deadline: string;
  revision: number;
  questions: Question[];
  answers: Record<string, { choices: string[]; flagged: boolean }>;
  result: {
    ideal: number;
    earned: number;
    possible: number;
    scores: number[];
    timely: boolean;
  } | null;
};
type Send = (cmd: SimulationCommandRequest) => void;
const names: Record<string, string> = {
  decision: "Melhor decisão",
  match: "Associação",
  multiple: "Seleção múltipla",
  order: "Ordenação",
  diagram: "Diagrama",
  log: "Análise de registro",
};
const factors = [
  "Simulados · 35%",
  "Objetivos · 20%",
  "Retenção · 15%",
  "Consistência · 10%",
  "Prática · 10%",
  "Prazo · 5%",
  "Calibração · 5%",
];
const fmt = (ids: string[], q: Question) =>
  ids.map((id) => q.options.find((o) => o.id === id)?.text).join(" / ") ||
  "Em branco";

function Timer({
  exam,
  send,
  busy,
}: {
  exam: Exam;
  send: Send;
  busy: boolean;
}) {
  const [left, time] = useState(
    Math.ceil((Date.parse(exam.deadline) - Date.parse(exam.now)) / 1000),
  );
  useEffect(() => {
    const start = performance.now(),
      duration = Date.parse(exam.deadline) - Date.parse(exam.now);
    const tick = () =>
      time(
        Math.max(0, Math.ceil((duration - (performance.now() - start)) / 1000)),
      );
    const id = window.setInterval(tick, 500);
    return () => clearInterval(id);
  }, [exam.now, exam.deadline]);
  useEffect(() => {
    if (left <= 0 && !busy) {
      const timer = window.setTimeout(() => {
        send({ action: "open", id: exam.id });
      }, 1000);
      return () => clearTimeout(timer);
    }
  }, [left, busy, send, exam]);
  return (
    <strong role="timer" className="font-mono">
      {Math.floor(left / 60)} min {String(left % 60).padStart(2, "0")} s
    </strong>
  );
}

function Sitting({
  exam: e,
  send,
  busy,
}: {
  exam: Exam;
  send: Send;
  busy: boolean;
}) {
  const [pos, jump] = useState(() =>
    Math.max(
      0,
      e.questions.findIndex((_, i) => !e.answers[i]?.choices.length),
    ),
  );
  const [draft, choose] = useState<string[] | null>(null);
  const [confirm, ask] = useState(false);
  const q = e.questions[pos]!,
    a = e.answers[pos];
  const choices = draft ?? a?.choices ?? [];
  const valid =
    q.fields.every((_, i) => choices[i]) &&
    new Set(choices).size === q.fields.length;
  const count = e.questions.filter(
    (_, i) => e.answers[i]?.choices.length,
  ).length;
  const save = (values: string[], flagged: boolean) =>
    send({
      action: "save",
      id: e.id,
      position: pos,
      choices: values,
      flagged,
      revision: e.revision,
    });
  const changed =
    draft !== null &&
    JSON.stringify(draft) !== JSON.stringify(a?.choices ?? []);
  useEffect(() => {
    document.getElementById("stem")?.focus();
  }, [pos]);
  if (e.result)
    return (
      <Panel className="grid gap-4">
        <h2>Resultado do simulado</h2>
        <p>
          {e.result.timely ? "Entregue no prazo" : "Encerrado por tempo"} ·{" "}
          {e.result.earned} de {e.result.possible} pontos · {e.result.ideal} de{" "}
          {e.questions.length} itens integrais
        </p>
        <p>
          Resultado interno. Não corresponde à escala oficial de certificação.
        </p>
        {e.questions.map((item, i) => (
          <details key={i} className="comment">
            <summary>
              {i + 1} · {names[item.kind]} · {e.result!.scores[i]}/100
            </summary>
            <div className="grid gap-3">
              <p>
                <InlineMarkdown text={item.stem} />
              </p>
              <p>Sua resposta · {fmt(e.answers[i]?.choices ?? [], item)}</p>
              <p>Esperado · {fmt(item.key ?? [], item)}</p>
              <p>
                <InlineMarkdown text={item.explanation} />
              </p>
            </div>
          </details>
        ))}
        <Button onClick={() => location.reload()}>
          Ver prontidão e histórico
        </Button>
      </Panel>
    );
  return (
    <>
      <Panel className="grid gap-3">
        <div className="flex flex-wrap justify-between gap-2">
          <Timer key={e.revision} exam={e} busy={busy} send={send} />
          <p>
            {count} de {e.questions.length} respostas salvas
          </p>
        </div>
        <p className="text-sm text-muted">
          O relógio do servidor continua mesmo se você sair. Apenas respostas
          salvas até o prazo contam.
        </p>
        <div className="flex flex-wrap gap-2">
          {e.questions.map((_, i) => (
            <Button
              key={i}
              size="sm"
              disabled={busy || changed}
              aria-current={pos === i ? "step" : undefined}
              variant={pos === i ? "primary" : "secondary"}
              onClick={() => {
                choose(null);
                jump(i);
                ask(false);
              }}
              aria-label={
                "Item " +
                (i + 1) +
                (e.answers[i]?.flagged ? " marcado" : "") +
                (e.answers[i]?.choices.length ? " respondido" : "")
              }
            >
              {i + 1}
              {e.answers[i]?.flagged
                ? " ⚑"
                : e.answers[i]?.choices.length
                  ? " ✓"
                  : ""}
            </Button>
          ))}
        </div>
      </Panel>
      <Panel className="grid gap-4">
        <p className="eyebrow">
          {pos + 1} · {names[q.kind]} · 100 pontos
        </p>
        <h2 id="stem" tabIndex={-1}>
          <InlineMarkdown text={q.stem} />
        </h2>
        {q.kind === "decision" ? (
          <fieldset className="grid gap-2" disabled={busy}>
            <legend className="pb-2">Escolha a melhor decisão</legend>
            {q.options.map((o) => (
              <label key={o.id} className="choice">
                <input
                  type="radio"
                  name="answer"
                  checked={choices[0] === o.id}
                  onChange={() => choose([o.id])}
                />
                <InlineMarkdown text={o.text} />
              </label>
            ))}
          </fieldset>
        ) : (
          <>
            <p>
              Selecione {q.fields.length} opções distintas, uma por campo. Cada
              componente vale a mesma fração dos 100 pontos.
            </p>
            {q.fields.map((label, i) => (
              <label key={i}>
                {label}
                <select
                  className={field}
                  disabled={busy}
                  value={choices[i] ?? ""}
                  onChange={(event) => {
                    const next = [...choices];
                    next[i] = event.target.value;
                    choose(next);
                  }}
                >
                  <option value="">Selecione</option>
                  {q.options.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.text}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </>
        )}
        <p role="status">
          {busy
            ? "Salvando…"
            : changed
              ? "Escolha pendente. Salve ou descarte antes de avançar."
              : a?.choices.length
                ? "Resposta salva."
                : "Em branco."}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="primary"
            disabled={busy || !valid || !changed}
            onClick={() => save(choices, !!a?.flagged)}
          >
            Salvar resposta
          </Button>
          {changed && (
            <Button disabled={busy} onClick={() => choose(null)}>
              Descartar mudança
            </Button>
          )}
          <Button
            disabled={busy || changed}
            onClick={() => save(a?.choices ?? [], !a?.flagged)}
          >
            {a?.flagged ? "Remover marcação" : "Marcar para revisão"}
          </Button>
          {a && a.choices.length > 0 && (
            <Button
              disabled={busy || changed}
              onClick={() => {
                choose(null);
                save([], !!a.flagged);
              }}
            >
              Limpar resposta
            </Button>
          )}
        </div>
        {!confirm ? (
          <Button disabled={busy || changed} onClick={() => ask(true)}>
            Conferir entrega
          </Button>
        ) : (
          <div className="grid gap-2">
            <p>
              {e.questions.length - count} em branco ·{" "}
              {Object.values(e.answers).filter((x) => x.flagged).length}{" "}
              marcados. A entrega é definitiva.
            </p>
            <Button
              disabled={busy || changed}
              onClick={() =>
                send({ action: "finish", id: e.id, revision: e.revision })
              }
            >
              Entregar simulado
            </Button>
            <Button onClick={() => ask(false)}>Continuar respondendo</Button>
          </div>
        )}
      </Panel>
    </>
  );
}

export function Exams() {
  const [exam, open] = useState<Exam>();
  const { busy, notice, run } = useAction();
  const send: Send = (cmd) =>
    void run(async () => {
      const result = await api.exams_execute(cmd);
      open(result.result as Exam);
    });
  return (
    <>
      <Heading label="Avaliação interna">Simulados</Heading>
      <Go href="/">Início</Go>
      {notice}
      {exam ? (
        <Sitting exam={exam} busy={busy} send={send} />
      ) : (
        <Load load={async () => (await api.exams_home()).result as Home}>
          {(home) => (
            <>
              <Panel className="grid gap-3">
                <h2>Antes de iniciar</h2>
                <p>
                  Cada decisão ideal vale 100 pontos. As demais valem zero. Há
                  cinco tarefas práticas de 100 pontos cada, com crédito
                  proporcional aos componentes corretos, arredondado para baixo.
                  A ordem importa apenas nos campos identificados por papel ou
                  posição. Na seleção múltipla, escolha dois itens em qualquer
                  ordem.
                </p>
                <p>
                  O tempo começa ao iniciar. É possível marcar e revisar antes
                  da entrega. Não há pausa, tutor nem efeito sobre a aprovação
                  do capítulo.
                </p>
              </Panel>
              {!home.editions.length && (
                <Go href="/trilha">Escolher uma obra</Go>
              )}
              {home.editions.map((entry) => (
                <Panel key={entry.id} className="grid gap-4">
                  <h2>{entry.title}</h2>
                  {home.history
                    .filter((h) => h.edition === entry.id && !h.finished)
                    .map((h) => (
                      <Button
                        key={h.id}
                        variant="primary"
                        disabled={busy}
                        onClick={() => send({ action: "open", id: h.id })}
                      >
                        Retomar simulado
                      </Button>
                    ))}
                  {!home.history.some(
                    (h) => h.edition === entry.id && !h.finished,
                  ) &&
                    Object.entries(home.blueprints).map(([key, p]) => (
                      <Button
                        key={key}
                        disabled={busy}
                        variant="primary"
                        onClick={() =>
                          send({
                            action: "start",
                            edition: entry.id,
                            blueprint: key,
                          })
                        }
                      >
                        Iniciar simulado {key} ·{" "}
                        {Object.values(p.matrix).reduce((a, b) => a + b, 0) + 5}{" "}
                        itens · {p.minutes} min
                      </Button>
                    ))}
                  <h3 className="text-lg font-semibold">
                    {entry.total === null
                      ? "Estimativa preliminar"
                      : "Prontidão interna · " + percent(entry.total)}
                  </h3>
                  <p>
                    {entry.exams}/3 simulados · {entry.reviews} revisões ·{" "}
                    {entry.coverage} declarações em {entry.observed} decisões
                  </p>
                  <p>
                    Para a estimativa completa, faça três simulados, cinco
                    famílias por objetivo, dez revisões, uma prática avaliada e
                    vinte declarações de confiança. Não é previsão de aprovação
                    oficial.
                  </p>
                  <dl>
                    {entry.parts.map((value, i) => (
                      <div
                        key={i}
                        className="flex flex-wrap justify-between gap-2 border-t border-line py-2"
                      >
                        <dt>{factors[i]}</dt>
                        <dd>
                          {value === null
                            ? "Ainda sem dados"
                            : percent(Math.round(value * 100) / 100)}
                        </dd>
                      </div>
                    ))}
                  </dl>
                  <h3 className="text-lg font-semibold">Histórico</h3>
                  {home.history
                    .filter((h) => h.edition === entry.id && h.finished)
                    .map((h) => (
                      <Button
                        key={h.id}
                        disabled={busy}
                        onClick={() => send({ action: "open", id: h.id })}
                      >
                        {new Date(h.started).toLocaleString("pt-BR")} ·{" "}
                        {h.earned} pontos
                      </Button>
                    ))}
                </Panel>
              ))}
            </>
          )}
        </Load>
      )}
    </>
  );
}
