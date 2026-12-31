"use client";
import { InlineMarkdown } from "@/components/study-markdown";
import { useEffect, useState } from "react";
import {
  api,
  type PracticeCommandRequest,
  type Memory,
  type PracticeCommandModeEnum as ModeEnum,
} from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { field, Go, Heading, Load, useAction } from "@/features/study/shared";
import { Notebook, Schedule, day, type Tools } from "./memory";

export const modes: Record<ModeEnum, [string, string, number]> = {
  daily: [
    "Missão diária",
    "Três decisões com prioridade para lacunas. Ganhe 100 XP uma vez por dia.",
    5,
  ],
  diagnostic: [
    "Diagnóstico",
    "Descubra lacunas em três decisões de objetivos variados.",
    5,
  ],
  blitz: ["Blitz", "Responda dez decisões no seu ritmo.", 15],
  precision: [
    "Precisão",
    "Busque a maior sequência ideal em dez decisões.",
    15,
  ],
  survival: [
    "Sobrevivência",
    "Termine ao chegar a três erros ou dez decisões.",
    15,
  ],
  random: ["Aleatório", "Combine temas estudados na quantidade escolhida.", 15],
  puzzle: [
    "Associação",
    "Relacione três cenários aos objetivos de aprendizagem.",
    5,
  ],
  redemption: [
    "Recuperação",
    "Tente novamente até cinco decisões abaixo de 100.",
    10,
  ],
  investigation: [
    "Investigação",
    "Examine os registros da cooperativa. Entregue três decisões para conferir o parecer.",
    30,
  ],
  career: [
    "Simulador de carreira",
    "Atue como analista responsável por três decisões da equipe. Confira as consequências no relatório.",
    30,
  ],
};
type Summary = {
  editions: { id: string; title: string }[];
  history: {
    id: string;
    mode: ModeEnum;
    day: string | null;
    answered: number;
    total: number;
    perfect: number | null;
  }[];
  daily: boolean;
  badges: string[];
  week: number;
  month: number;
  streak: number;
};
type Option = { id: string; text: string; credit: number; reason: string };
type Game = {
  id: string;
  mode: ModeEnum;
  answered: number;
  total: number;
  started: string;
  stem: string;
  options: Option[];
  review?: {
    stem: string;
    objective: string;
    selected: Option;
    ideal: Option;
    explanation: string;
    source: string;
  }[];
  best: number;
  perfect: number;
  xp: number;
  abandoned?: boolean;
};
const sections = [
  "Hoje",
  "Treinos",
  "Cartões",
  "Caderno de erros",
  "Agenda",
  "Histórico",
];
const getSummary = async () => (await api.practice_summary()).result as Summary;

function Play({
  game: g,
  play,
  busy,
  leave,
  focus,
}: {
  game: Game;
  play: (c: PracticeCommandRequest) => void;
  busy: boolean;
  leave: () => void;
  focus: boolean;
}) {
  const [selected, pick] = useState("");
  useEffect(() => {
    document.getElementById("prompt")?.focus();
  }, []);
  return (
    <Panel className="grid gap-4">
      <p className="eyebrow">{modes[g.mode][0]} · Prática sem nota</p>
      {g.review ? (
        <>
          <h2 id="prompt" tabIndex={-1}>
            Resultado do treino
          </h2>
          <p>
            {g.perfect} de {g.review.length} decisões ideais · Melhor sequência
            de {g.best}
          </p>
          {!focus && g.xp > 0 && (
            <p className="text-xp">Missão concluída · +{g.xp} XP</p>
          )}
          {g.review.map((r, i) => (
            <details key={i} className="comment">
              <summary>
                {i + 1}. {r.objective} · {r.selected.credit}/100
              </summary>
              <div className="grid gap-3">
                <strong>
                  <InlineMarkdown text={r.stem} />
                </strong>
                <p>
                  Sua decisão · <InlineMarkdown text={r.selected.text} />
                </p>
                <p>
                  <InlineMarkdown text={r.selected.reason} />
                </p>
                <p>
                  Ideal · <InlineMarkdown text={r.ideal.text} />
                </p>
                <p>
                  <InlineMarkdown text={r.explanation} />
                </p>
                <small>{r.source}</small>
              </div>
            </details>
          ))}
          <Button onClick={leave} variant="primary">
            Voltar aos treinos
          </Button>
        </>
      ) : (
        <>
          <h2 id="prompt" tabIndex={-1}>
            Decisão {g.answered + 1} de {g.total}
          </h2>
          <p>
            {focus ? modes[g.mode][1].split(" Ganhe")[0] : modes[g.mode][1]}
          </p>
          <fieldset className="grid gap-3">
            <legend className="mb-4 text-lg">
              <InlineMarkdown text={g.stem} />
            </legend>
            {g.options.map((o) => (
              <label className="choice" key={o.id}>
                <input
                  type="radio"
                  name="option"
                  checked={o.id === selected}
                  onChange={() => pick(o.id)}
                />
                <InlineMarkdown text={o.text} />
              </label>
            ))}
          </fieldset>
          <div className="flex flex-wrap gap-3">
            <Button
              variant="primary"
              disabled={!selected || busy}
              onClick={() =>
                play({
                  action: "answer",
                  session: g.id,
                  position: g.answered,
                  selected,
                })
              }
            >
              Confirmar decisão
            </Button>
            <Button disabled={busy} onClick={leave}>
              Pausar treino
            </Button>
          </div>
          <p className="text-sm text-muted">
            Cada confirmação salva uma decisão. O comentário aparece ao final do
            treino.
          </p>
        </>
      )}
    </Panel>
  );
}

function Board({ memory, initial }: { memory: Memory; initial: Summary }) {
  const [data, set] = useState(memory),
    [stats, refresh] = useState(initial),
    [section, go] = useState(0);
  const [game, open] = useState<Game>(),
    [edition, select] = useState(stats.editions[0]?.id ?? "");
  const [size, change] = useState(5),
    [notice, announce] = useState("");
  const { busy, run, notice: error } = useAction();
  const send: Tools["send"] = (cmd) => {
    announce("");
    void run(async () => {
      const next = await api.memory_update(cmd);
      set(next);
      announce(
        cmd.action === "review"
          ? "Revisão registrada. Próxima data " +
              day(next.cards.find((c) => c.id === cmd.card)?.due ?? next.today)
          : "Alterações salvas.",
      );
    });
  };
  const play = (cmd: PracticeCommandRequest) => {
    announce("");
    void run(async () => {
      const result = (await api.practice_play(cmd)).result as Game;
      if (cmd.action === "start" || result.abandoned || result.review)
        refresh(await getSummary());
      open(result.abandoned ? undefined : result);
    });
  };
  const props = { data, send, busy },
    next = data.suggestions[0],
    pending = stats.history.filter((h) => !h.day);
  const start = (mode: ModeEnum) =>
    play({ action: "start", edition, mode, size });
  const modesList = Object.keys(modes) as ModeEnum[];
  const show = (n: number) => {
    go(n);
    open(undefined);
    announce("");
  };
  return (
    <>
      <Heading label="Trilha pessoal">Missões e revisão</Heading>
      <nav aria-label="Jornada" className="flex flex-wrap gap-2">
        {sections.map((s, i) => (
          <Button
            key={s}
            disabled={busy}
            aria-current={section === i ? "page" : undefined}
            variant={section === i ? "primary" : "secondary"}
            onClick={() => show(i)}
          >
            {s}
          </Button>
        ))}
        <Go href="/">Início</Go>
      </nav>
      {error}
      {notice && <p role="status">{notice}</p>}
      {game ? (
        <Play
          key={game.id + ":" + game.answered + ":" + !!game.review}
          game={game}
          play={play}
          leave={() => show(1)}
          focus={data.focus}
          busy={busy}
        />
      ) : (
        <>
          {(section === 0 || section === 1) &&
            pending.map((p) => (
              <Panel key={p.id} className="flex flex-wrap items-center gap-3">
                <strong>
                  {modes[p.mode][0]} · {p.answered} de {p.total} respostas
                  salvas
                </strong>
                <Button
                  disabled={busy}
                  onClick={() => play({ action: "open", session: p.id })}
                >
                  Retomar treino
                </Button>
                <Button
                  disabled={busy}
                  onClick={() => {
                    if (confirm("Encerrar este treino sem resultado?"))
                      play({ action: "abandon", session: p.id });
                  }}
                >
                  Encerrar sem resultado
                </Button>
              </Panel>
            ))}
          {section === 0 && (
            <>
              <Panel className="grid gap-4">
                <p className="eyebrow">
                  {day(data.today)} · {data.minutes} min disponíveis
                </p>
                <h2>{next?.title ?? "Continue sua campanha"}</h2>
                <p>{next?.reason ?? "Abra a trilha e escolha uma lição."}</p>
                <div className="flex flex-wrap gap-3">
                  {next?.priority !== undefined && next.priority <= 1 ? (
                    <Button variant="primary" onClick={() => show(2)}>
                      Revisar cartões
                    </Button>
                  ) : (
                    <Go primary href="/trilha">
                      Abrir trilha
                    </Go>
                  )}
                  <Button onClick={() => show(1)}>Escolher treino</Button>
                </div>
                {next && (
                  <form
                    className="flex flex-wrap items-end gap-3"
                    onSubmit={(e) => {
                      e.preventDefault();
                      send({
                        action: "postpone",
                        source: next.source,
                        resume: String(
                          new FormData(e.currentTarget).get("date"),
                        ),
                      });
                    }}
                  >
                    <label>
                      Rever em
                      <input
                        type="date"
                        className={field}
                        name="date"
                        required
                      />
                    </label>
                    <Button type="submit" disabled={busy}>
                      Reagendar
                    </Button>
                    <Button
                      variant="ghost"
                      disabled={busy}
                      onClick={() =>
                        send({ action: "ignore", source: next.source })
                      }
                    >
                      Ignorar sugestão
                    </Button>
                  </form>
                )}
              </Panel>
              <div className="grid gap-4 md:grid-cols-2">
                <Panel className="grid gap-3">
                  <h2>{data.due} cartões para hoje</h2>
                  <p>
                    {data.cards.filter((c) => c.blind).length} possíveis pontos
                    cegos · {data.done} revisões feitas
                  </p>
                  <Button onClick={() => show(3)}>Consultar erros</Button>
                </Panel>
                <Panel className="grid gap-3">
                  <h2>
                    {stats.daily ? "Missão diária concluída" : "Missão diária"}
                  </h2>
                  <p>
                    {modes.daily[1].split(".")[0]}. Sem efeito na nota. 5 min.
                  </p>
                  <Button
                    disabled={busy || !edition || !!pending.length}
                    onClick={() => start("daily")}
                  >
                    Começar missão
                  </Button>
                </Panel>
              </div>
              {!data.focus && (
                <Panel className="grid gap-3">
                  <h2>Conquistas</h2>
                  <p>
                    Sequência de {stats.streak} dias · {stats.week} dias nesta
                    semana · {stats.month} neste mês
                  </p>
                  <p className="text-xp">
                    {stats.badges.join(" · ") ||
                      "Conclua uma missão para obter sua primeira conquista."}
                  </p>
                </Panel>
              )}
            </>
          )}
          {section === 1 && (
            <>
              <Panel className="grid gap-3">
                <h2>Escolha uma sessão</h2>
                <p>
                  Os treinos não alteram a nota. Volte à campanha para ler e
                  fazer a prova de capítulo. O conteúdo está disponível no
                  idioma original revisado.
                </p>
                <Go href="/trilha">Campanha e prova</Go>
                <label>
                  Edição
                  <select
                    value={edition}
                    onChange={(e) => select(e.target.value)}
                    className={field}
                  >
                    {stats.editions.map((e) => (
                      <option value={e.id} key={e.id}>
                        {e.title}
                      </option>
                    ))}
                  </select>
                </label>
              </Panel>
              <div className="grid gap-4 md:grid-cols-2">
                {modesList.map((m) => (
                  <Panel key={m} className="grid content-between gap-3">
                    <h2>{modes[m][0]}</h2>
                    <p>
                      {modes[m][2]} min ·{" "}
                      {data.focus
                        ? modes[m][1].split(" Ganhe")[0]
                        : modes[m][1]}
                    </p>
                    {m === "random" && (
                      <label>
                        Decisões
                        <select
                          className={field}
                          value={size}
                          onChange={(e) => change(Number(e.target.value))}
                        >
                          {[3, 5, 10, 15, 20].map((n) => (
                            <option key={n}>{n}</option>
                          ))}
                        </select>
                      </label>
                    )}
                    <Button
                      disabled={busy || !edition || !!pending.length}
                      onClick={() => start(m)}
                    >
                      Iniciar {modes[m][0]}
                    </Button>
                  </Panel>
                ))}
              </div>
            </>
          )}
          {(section === 2 || section === 3) && (
            <Notebook key={section} errors={section === 3} {...props} />
          )}
          {section === 4 && <Schedule {...props} />}
          {section === 5 && (
            <Panel className="grid gap-3">
              <h2>Histórico de treinos</h2>
              {!stats.history.length && <p>Ainda sem treinos.</p>}
              {stats.history.map((r) => (
                <Button
                  key={r.id}
                  disabled={busy}
                  onClick={() => play({ action: "open", session: r.id })}
                >
                  {modes[r.mode][0]} ·{" "}
                  {r.day
                    ? day(r.day) +
                      " · " +
                      r.perfect +
                      "/" +
                      r.answered +
                      " ideais"
                    : "Em andamento"}
                </Button>
              ))}
            </Panel>
          )}
        </>
      )}
    </>
  );
}
export function Journey() {
  return (
    <Load load={() => Promise.all([api.memory_overview(), getSummary()])}>
      {([data, stats]) => <Board memory={data} initial={stats} />}
    </Load>
  );
}
