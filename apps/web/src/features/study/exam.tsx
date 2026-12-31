"use client";
import { InlineMarkdown, StudyMarkdown } from "@/components/study-markdown";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Flag, CheckCircle2, ArrowRight } from "lucide-react";
import { api, type Attempt, type AnswerRequest, type Result } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Panel, Badge } from "@/components/ui/surface";
import { field, Go, Heading, Load, percent, useAction } from "./shared";

export function Exam({
  id,
  initial,
  conference,
}: {
  id: string;
  initial: number;
  conference: boolean;
}) {
  return (
    <Load load={() => api.attempts_retrieve(id)}>
      {(attempt) =>
        attempt.status === "graded" ? (
          <Go href={"/resultado?id=" + id}>Ver resultado</Go>
        ) : (
          <Questions
            initial={initial}
            conference={conference}
            start={attempt}
          />
        )
      }
    </Load>
  );
}

function Questions({
  start,
  initial,
  conference,
}: {
  start: Attempt;
  initial: number;
  conference: boolean;
}) {
  const router = useRouter();
  const [items, setItems] = useState(start.items);
  const [slot, setSlot] = useState(
    items.some((q) => q.slot === initial)
      ? initial
      : (items.find((q) => !q.selected)?.slot ?? 1),
  );
  const [confirm, setConfirm] = useState(false);
  const [saved, setSaved] = useState(false);
  const { run, busy, notice } = useAction();
  const q = items.find((row) => row.slot === slot)!;
  const blanks = items.filter((row) => !row.selected).length;
  const flagged = items.filter((row) => row.flagged).length;
  const id = start.id;
  const visibleSeconds = useRef(0);
  useEffect(() => {
    visibleSeconds.current = 0;
    if (conference) return;
    const timer = window.setInterval(() => {
      if (
        document.visibilityState === "visible" &&
        visibleSeconds.current < 120
      )
        visibleSeconds.current += 1;
    }, 1000);
    return () => window.clearInterval(timer);
  }, [slot, conference]);
  useEffect(() => {
    document.querySelector<HTMLElement>("#conteudo h1")?.focus();
  }, [slot, conference]);
  useEffect(() => {
    if (!conference && initial !== slot) {
      window.history.replaceState(
        null,
        "",
        "/arena?id=" + id + "&slot=" + slot,
      );
    }
  }, [id, slot, initial, conference]);
  function save(change: Partial<AnswerRequest>) {
    setSaved(false);
    void run(async () => {
      const elapsed = visibleSeconds.current;
      const next = await api.attempts_save_answer(id, q.slot, {
        ...(elapsed ? { active_seconds: elapsed } : {}),
        revision: q.revision,
        selected: q.selected,
        flagged: q.flagged,
        confidence: q.confidence,
        ...change,
      });
      visibleSeconds.current = Math.max(0, visibleSeconds.current - elapsed);
      setItems((prev) =>
        prev.map((item) => (item.slot === next.slot ? next : item)),
      );
      setSaved(true);
    });
  }
  function go(n: number) {
    if (conference) {
      router.push("/arena?id=" + id + "&slot=" + n);
      return;
    }
    setSlot(n);
    setSaved(false);
  }
  const index = (
    <Panel className="grid gap-4">
      <h2>Índice da prova</h2>
      <p className="text-sm text-muted">
        {20 - blanks} de 20 respondidas · {flagged} marcadas
      </p>
      <div className="question-grid">
        {items.map((item) => (
          <button
            key={item.slot}
            type="button"
            className="question-number"
            disabled={busy}
            data-selected={!!item.selected}
            data-flagged={!!item.flagged}
            aria-current={
              !conference && item.slot === slot ? "step" : undefined
            }
            aria-label={
              "Questão " +
              item.slot +
              (item.selected ? ", respondida" : ", em branco") +
              (item.flagged ? ", marcada" : "")
            }
            onClick={() => go(item.slot)}
          >
            {item.slot}
            {item.flagged ? (
              <Flag aria-hidden size={12} />
            ) : item.selected ? (
              <CheckCircle2 aria-hidden size={12} />
            ) : null}
          </button>
        ))}
      </div>
      <p className="text-sm text-muted">✓ Respondida · Bandeira para revisar</p>
      {!conference && !busy && (
        <Go href={"/conferencia?id=" + id}>Conferir respostas</Go>
      )}
    </Panel>
  );
  if (conference)
    return (
      <>
        <Heading label="Antes da entrega">Conferir respostas</Heading>
        <div className="grid items-start gap-5 lg:grid-cols-2">
          {index}
          <Panel className="grid gap-5">
            <h2>Entrega definitiva</h2>
            <p>
              Depois do envio, as respostas ficam bloqueadas. A nota inclui
              crédito parcial. A aprovação exige mais de 80%.
            </p>
            <p>
              {blanks} em branco · {flagged} para revisar
            </p>
            <label className="flex min-h-11 items-center gap-3">
              <input
                type="checkbox"
                className="size-5 shrink-0 accent-action"
                checked={confirm}
                onChange={(e) => setConfirm(e.target.checked)}
              />
              {blanks
                ? "Confirmo a entrega com " +
                  blanks +
                  " em branco, valendo zero."
                : "Revisei as respostas e quero entregar."}
            </label>
            {notice}
            <Button
              disabled={busy || !confirm}
              variant="primary"
              onClick={() =>
                run(async () => {
                  await api.attempts_submit(
                    id,
                    { confirm_blank: blanks > 0 },
                    "chapter-" + id,
                  );
                  router.replace("/resultado?id=" + id);
                })
              }
            >
              {busy ? "Enviando…" : "Entregar prova"}
            </Button>
            <Go href={"/arena?id=" + id}>Voltar à prova</Go>
          </Panel>
        </div>
      </>
    );
  return (
    <>
      <Heading label="Prova do capítulo">Questão {slot} de 20</Heading>
      {start.limited_pool && (
        <p className="text-warning">
          Banco reduzido. Esta prova repete {start.repeated} famílias da
          anterior.
        </p>
      )}
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(295px,1fr)]">
        <Panel className="grid gap-4">
          <fieldset aria-busy={busy} className="grid min-w-0 gap-2.5">
            <legend className="mb-5 text-lg leading-7 font-semibold" data-stem>
              <InlineMarkdown text={q.stem} />
            </legend>
            {q.options.map((option, i) => (
              <label key={option.id} className="choice">
                <input
                  name="option"
                  type="radio"
                  disabled={busy}
                  checked={option.id === q.selected}
                  onChange={() => {
                    if (!busy) save({ selected: option.id });
                  }}
                />
                <span aria-hidden className="font-mono text-sm text-muted">
                  {String.fromCharCode(65 + i)}
                </span>
                <span data-choice>
                  <InlineMarkdown text={option.text} />
                </span>
              </label>
            ))}
          </fieldset>
          <div className="flex flex-wrap gap-3">
            <Button
              disabled={busy}
              aria-pressed={!!q.flagged}
              onClick={() => save({ flagged: !q.flagged })}
            >
              <Flag size={16} aria-hidden />
              {q.flagged ? "Desmarcar" : "Marcar para revisar"}
            </Button>
            <Button
              variant="ghost"
              disabled={busy || !q.selected}
              onClick={() => save({ selected: null, confidence: null })}
            >
              Limpar escolha
            </Button>
          </div>
          <label className="text-sm text-muted">
            Confiança na resposta (opcional)
            <select
              className={field}
              disabled={busy || !q.selected}
              value={q.confidence ?? ""}
              onChange={(e) =>
                save({
                  confidence: e.target.value ? Number(e.target.value) : null,
                })
              }
            >
              <option value="">Não informada</option>
              <option value="100">Certeza</option>
              <option value="75">Entre duas</option>
              <option value="50">Pouca confiança</option>
              <option value="20">Chute</option>
            </select>
          </label>
          {notice}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span role="status" className="text-sm text-action">
              {busy
                ? "Salvando…"
                : saved
                  ? "Resposta salva"
                  : 20 - blanks + " de 20 respondidas"}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button
                disabled={busy || slot === 1}
                onClick={() => go(slot - 1)}
              >
                Anterior
              </Button>
              <Button
                disabled={busy}
                variant="primary"
                onClick={() =>
                  slot === 20
                    ? router.push("/conferencia?id=" + id)
                    : go(slot + 1)
                }
              >
                {slot === 20 ? "Conferir" : "Próxima"}
                <ArrowRight size={16} />
              </Button>
            </div>
          </div>
        </Panel>
        {index}
      </div>
      <Go href="/trilha">Pausar e voltar à trilha</Go>
    </>
  );
}

export function Review({ id }: { id: string }) {
  return (
    <Load load={() => api.attempts_result(id)}>
      {(result) => <Debrief result={result} />}
    </Load>
  );
}
function Debrief({ result: r }: { result: Result }) {
  const router = useRouter();
  const { run, busy, notice } = useAction();
  const [filter, setFilter] = useState(false);
  return (
    <>
      <Heading label="Resultado da prova">
        {r.completed
          ? "Trilha concluída"
          : r.passed
            ? "Capítulo aprovado"
            : "Hora de revisar"}
      </Heading>
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel className="grid gap-3">
          <strong className="text-5xl text-action" data-percent>
            {percent(r.percent)}
          </strong>
          <p>
            {r.earned} de {r.possible} pontos · {r.perfect_count} de 20 decisões
            ideais
          </p>
          <p className="text-muted">
            Precisão integral de {percent(r.perfect_count * 5)}. O crédito
            parcial entra na média da prova.
          </p>
        </Panel>
        <Panel className="grid content-center gap-4">
          <p>
            {r.passed
              ? r.completed
                ? "Todos os capítulos desta edição foram concluídos."
                : "O próximo capítulo está disponível na trilha."
              : "Para avançar, é preciso superar 80%. Revise os comentários ou faça uma nova prova."}
          </p>
          {notice}
          {r.passed ? (
            <Go primary href="/trilha">
              Continuar na trilha
            </Go>
          ) : (
            <Button
              variant="primary"
              disabled={busy}
              onClick={() =>
                run(async () => {
                  const next = await api.attempts_retry(r.id);
                  router.push("/arena?id=" + next.id);
                })
              }
            >
              Nova tentativa
            </Button>
          )}
          <Go href="/mapa">Ver desempenho por objetivo</Go>
        </Panel>
      </div>
      <h2>Decisões comentadas</h2>
      <label className="flex min-h-11 items-center gap-3">
        <input
          className="size-5 accent-action"
          type="checkbox"
          checked={filter}
          onChange={(e) => setFilter(e.target.checked)}
        />
        Mostrar apenas as decisões a revisar
      </label>
      {r.items
        .filter((item) => !filter || item.credit < 100)
        .map((item) => (
          <details key={item.slot} className="comment">
            <summary>
              <Badge>{item.credit} pts</Badge> {item.slot}.{" "}
              <InlineMarkdown text={item.stem} />
            </summary>
            <div className="my-5 text-lg">
              <StudyMarkdown text={item.explanation} />
            </div>
            {!item.selected && (
              <p className="text-warning">
                Você deixou esta questão em branco.
              </p>
            )}
            {item.options.map((o) => (
              <div key={o.id} className="grid gap-2 border-t border-line py-4">
                <strong
                  className={o.credit === 100 ? "text-action" : "text-ink"}
                >
                  {o.credit} pontos
                  {o.id === item.selected ? " · Sua escolha" : ""}
                  {o.credit === 100 ? " · Ideal" : ""}
                </strong>
                <p>
                  <InlineMarkdown text={o.text} />
                </p>
                <p className="text-muted">
                  <InlineMarkdown text={o.rationale} />
                </p>
              </div>
            ))}
            {item.source.lesson ? (
              <Go
                href={
                  "/licao?id=" +
                  item.source.lesson +
                  "&section=" +
                  encodeURIComponent(item.source.anchor ?? "")
                }
              >
                Rever {item.source.section}{item.source.page && " · pág. " + item.source.page}
              </Go>
            ) : (
              <p>
                {item.source.section}{item.source.page && " · pág. " + item.source.page}
              </p>
            )}
          </details>
        ))}
      <Go href="/revisao">Histórico de provas</Go>
    </>
  );
}
