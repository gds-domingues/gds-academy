import { InlineMarkdown } from "@/components/study-markdown";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { field, Go, percent, states } from "@/features/study/shared";
import type {
  Memory,
  MemoryCard,
  MemoryCommandRequest,
  RatingEnum,
} from "@/lib/api";
export type Tools = {
  data: Memory;
  send: (command: MemoryCommandRequest) => void;
  busy: boolean;
};
export const day = (iso: string) => iso.split("-").reverse().join("/");
const ratings: Record<RatingEnum, string> = {
  again: "Errei",
  hard: "Difícil",
  unsure: "Acertei com dúvida",
  sure: "Acertei com segurança",
};

function Card({
  card: c,
  send,
  busy,
  today,
}: { card: MemoryCard; today: string } & Pick<Tools, "send" | "busy">) {
  const [answer, choose] = useState("");
  const [show, reveal] = useState(false);
  return (
    <Panel className="grid gap-4">
      <p className="eyebrow">
        {c.objective_title} · {day(c.due)}
      </p>
      <p>
        {c.blind
          ? "Possível ponto cego · "
          : c.uncertain
            ? "Acerto inseguro · "
            : ""}
        {c.credit === 100
          ? "Ideal"
          : c.credit
            ? "Crédito parcial"
            : "Sem crédito"}{" "}
        · {c.credit}/100 · {c.misses} respostas abaixo de 100
      </p>
      <fieldset className="grid gap-3">
        <legend className="mb-4 text-lg font-semibold">
          <InlineMarkdown text={c.stem} />
        </legend>
        {c.options.map((o) => (
          <label className="choice" key={o.id}>
            <input
              type="radio"
              name={c.id}
              checked={answer === o.id}
              onChange={() => choose(o.id)}
              disabled={show}
            />
            <InlineMarkdown text={o.text} />
          </label>
        ))}
      </fieldset>
      {!show ? (
        <Button
          onClick={() => reveal(true)}
          variant="primary"
          disabled={!answer}
        >
          Conferir escolha
        </Button>
      ) : (
        <>
          <p role="status">
            {c.options.find((o) => o.id === answer)?.text === c.ideal
              ? "Decisão ideal"
              : "Compare com a decisão ideal"}
          </p>
          <p>
            <strong>
              <InlineMarkdown text={c.ideal} />
            </strong>{" "}
            · <InlineMarkdown text={c.why} />
          </p>
          <p>
            <InlineMarkdown text={c.explanation} />
          </p>
          {c.due <= today ? (
            <div className="flex flex-wrap gap-2">
              {(Object.keys(ratings) as RatingEnum[]).map((r) => (
                <Button
                  key={r}
                  disabled={busy}
                  onClick={() =>
                    send({
                      action: "review",
                      revision: c.revision,
                      card: c.id,
                      selected: answer,
                      rating: r,
                    })
                  }
                >
                  {ratings[r]}
                </Button>
              ))}
            </div>
          ) : (
            <p>Treino livre. A revisão conta a partir de {day(c.due)}.</p>
          )}
        </>
      )}
      <details>
        <summary>Resposta original e anotações</summary>
        <div className="grid gap-3">
          <p>
            {c.selected ?? "Sem resposta"} ·{" "}
            <InlineMarkdown text={c.rationale} />
          </p>
          <p>
            Confiança {c.confidence ?? "não informada"} · {c.source} {c.page} ·
            versão {c.version}
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send({
                action: "note",
                card: c.id,
                cause: String(new FormData(e.currentTarget).get("cause")),
              });
            }}
          >
            <label>
              O que causou o erro?
              <textarea
                className={field}
                name="cause"
                defaultValue={c.cause}
                maxLength={500}
              />
            </label>
            <Button type="submit" disabled={busy}>
              Salvar hipótese
            </Button>
          </form>
          {c.history.map((h) => (
            <p key={h.day}>
              {day(h.day)} · {h.credit}/100 · {ratings[h.rating as RatingEnum]}
            </p>
          ))}
        </div>
      </details>
    </Panel>
  );
}
export function Notebook({
  data,
  send,
  busy,
  errors,
}: { errors: boolean } & Tools) {
  const [filter, set] = useState("all");
  const cards = data.cards.filter(
    (c) =>
      (!errors || c.credit < 100) &&
      (filter === "all" ||
        (filter === "blind" && c.blind) ||
        (filter === "uncertain" && c.uncertain) ||
        (filter === "due" && c.due <= data.today)),
  );
  const [id, pick] = useState("");
  const card = cards.find((c) => c.id === id) ?? cards[0];
  return (
    <>
      <Panel className="grid gap-4">
        <h2>{errors ? "Caderno de erros" : "Memory · Cartões"}</h2>
        <p>
          {data.due} para hoje · {data.done} revisados · Retenção{" "}
          {percent(data.retention)} · Cobertura do dia {percent(data.coverage)}
        </p>
        <label>
          Filtrar cartões
          <select
            className={field}
            value={filter}
            onChange={(e) => {
              set(e.target.value);
              pick("");
            }}
          >
            <option value="all">Todos</option>
            <option value="due">Para revisar</option>
            <option value="blind">Pontos cegos</option>
            {!errors && <option value="uncertain">Acertos inseguros</option>}
          </select>
        </label>
        {card ? (
          <label>
            Cartão
            <select
              className={field}
              value={card.id}
              onChange={(e) => pick(e.target.value)}
            >
              {cards.map((c, i) => (
                <option key={c.id} value={c.id}>
                  {i + 1} · {c.objective_title} · {day(c.due)}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <p>
            Nenhum cartão nesta seleção. Termine uma prova para consultar suas
            decisões. Durante a prova, os cartões do capítulo ficam ocultos.
          </p>
        )}
      </Panel>
      {card && (
        <Card
          key={card.id + ":" + card.revision}
          card={card}
          today={data.today}
          send={(cmd) => {
            if (cmd.action === "review") pick("");
            send(cmd);
          }}
          busy={busy}
        />
      )}
    </>
  );
}

export function Schedule({ data, send, busy }: Tools) {
  return (
    <>
      <Panel className="grid gap-4">
        <h2>Ritmo de estudo</h2>
        <form
          className="grid gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            send({
              action: "configure",
              target: String(f.get("target")),
              minutes: Number(f.get("minutes")),
              zone: String(f.get("zone")),
              focus: f.has("focus"),
              rest: f.getAll("rest").map(Number),
            });
          }}
        >
          <div className="grid gap-4 md:grid-cols-3">
            <label>
              Minutos por dia
              <input
                className={field}
                name="minutes"
                type="number"
                min={5}
                max={60}
                defaultValue={data.minutes}
                required
              />
            </label>
            <label>
              Data-alvo
              <input
                className={field}
                name="target"
                type="date"
                defaultValue={data.target}
                required
              />
            </label>
            <label>
              Fuso horário
              <input
                className={field}
                name="zone"
                defaultValue={data.zone}
                required
              />
            </label>
          </div>
          <fieldset className="flex flex-wrap gap-3">
            <legend>Dias de descanso</legend>
            {["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"].map((d, i) => (
              <label key={d} className="choice">
                <input
                  name="rest"
                  type="checkbox"
                  value={i}
                  defaultChecked={data.rest.includes(i)}
                />
                {d}
              </label>
            ))}
          </fieldset>
          <label className="choice">
            <input name="focus" type="checkbox" defaultChecked={data.focus} />
            Modo foco · Ocultar XP e celebrações nesta jornada
          </label>
          <Button type="submit" variant="primary" disabled={busy}>
            Recalcular agenda
          </Button>
        </form>
      </Panel>
      <Panel className="grid gap-3">
        <h2>Agenda até {day(data.target)}</h2>
        <p>
          Estude até a véspera. Reserve 20% do tempo para simulados e
          imprevistos.
        </p>
        {data.calendar.overflow_minutes > 0 && (
          <p role="status">
            Faltam {data.calendar.overflow_minutes} minutos para cobrir o plano.
          </p>
        )}
        {data.calendar.days
          .filter((d) => d.activities.length)
          .map((d) => (
            <details key={d.date}>
              <summary>
                {day(d.date)} · Reserva de {d.reserve_minutes} min
              </summary>
              {d.activities.map((a, i) => (
                <p key={i}>
                  {a.title} · {a.minutes} min · {a.reason}
                </p>
              ))}
            </details>
          ))}
        {!!Object.keys(data.pauses).length && (
          <Button onClick={() => send({ action: "resume" })} disabled={busy}>
            Restaurar sugestões adiadas e ignoradas
          </Button>
        )}
      </Panel>
      <Panel className="grid gap-4">
        <h2>Conhecimento por objetivo</h2>
        {data.skills.map((s) => (
          <div key={s.chapter + s.objective}>
            <strong>
              {s.code} · {s.title}
            </strong>
            <p>
              {s.studied ? "Leitura registrada" : "Leitura pendente"} ·{" "}
              {s.sample ? states[s.state] : "Ainda sem dados"} · {s.sample}{" "}
              famílias · {s.overdue} revisões atrasadas
            </p>
          </div>
        ))}
        <Go href="/mapa">Ver competências</Go>
      </Panel>
    </>
  );
}
