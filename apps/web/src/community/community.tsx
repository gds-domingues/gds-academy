"use client";
import { useState } from "react";
import {
  api,
  type CommunityCommandRequest as Command,
  type ReasonEnum,
} from "@/lib/api";
import { Panel } from "@/components/ui/surface";
import { Button } from "@/components/ui/button";
import { field, Go, Heading, Load, useAction } from "@/features/study/shared";
type Home = {
  editions: { id: string; title: string }[];
  rooms: { id: string; name: string }[];
  season: string;
};
type Peer = { id: string; alias: string; muted: boolean };
type State = {
  alias: string;
  active: boolean;
  suspended: boolean;
  ranked: boolean;
  brief: string;
  stage: number;
  points: number;
  goal: number;
  progress: number;
  prompt?: string;
  options?: string[];
  ranking: { alias: string; rank: number; points: number }[];
  members: Peer[];
  flags?: { id: string; alias: string; reason: ReasonEnum }[];
  suspensions?: Peer[];
};
const reasons = { abuse: "Abuso", spam: "Spam", conduct: "Conduta inadequada" };
type Scope = Pick<Command, "edition" | "season" | "room">;
type Action = Omit<Command, keyof Scope>;
function Team({ scope, initial }: { scope: Scope; initial: State }) {
  const [s, set] = useState(initial);
  const [msg, say] = useState("");
  const [reason, select] = useState<ReasonEnum>("abuse");
  const { run, busy, notice } = useAction();
  function send(d: Action) {
    void run(async () => {
      say("");
      set(
        (await api.community_command({ ...scope, ...d }))
          .result as unknown as State,
      );
      say(
        d.action === "report"
          ? "Denúncia registrada para análise."
          : "Estado atualizado.",
      );
    });
  }
  return (
    <>
      {notice}
      <p role="status">{msg}</p>
      <Panel className="grid gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2>Plantão Vento</h2>
          <Button disabled={busy} onClick={() => send({ action: "view" })}>
            Atualizar equipe
          </Button>
        </div>
        <p>{s.brief}</p>
        <p>
          Resolva três decisões em cerca de cinco minutos. Cada acerto vale dez
          pontos nesta temporada mensal em UTC. O objetivo é todos concluírem as
          três etapas. Não afeta notas ou XP.
        </p>
        {s.suspended ? (
          <p>Participação suspensa pela moderação.</p>
        ) : !s.active ? (
          <>
            <p>
              Ao participar, você compartilha o pseudônimo {s.alias} e contribui
              para o progresso coletivo. O placar é opcional. A saída oculta sua
              participação e preserva sua etapa para retomada.
            </p>
            <Button
              disabled={busy}
              variant="primary"
              onClick={() => send({ action: "join", consent: true })}
            >
              Aceito participar da equipe
            </Button>
          </>
        ) : (
          <>
            <p>
              {s.alias} · {s.points} pontos pessoais
            </p>
            <p>
              Progresso da equipe · {s.progress} de {s.goal} decisões
            </p>
            <progress
              className="w-full"
              aria-label="Progresso da equipe"
              value={s.progress}
              max={s.goal}
            />
            {s.progress === s.goal && <strong>Missão coletiva cumprida</strong>}
            {s.options ? (
              <>
                <h3>Decisão {s.stage + 1} de 3</h3>
                <p>{s.prompt}</p>
                {s.options.map((text, i) => (
                  <Button
                    key={text}
                    disabled={busy}
                    onClick={() =>
                      send({ action: "play", stage: s.stage, choice: i })
                    }
                  >
                    {text}
                  </Button>
                ))}
              </>
            ) : (
              <strong>Desafio concluído · Distintivo Plantonista</strong>
            )}
            <Button disabled={busy} onClick={() => send({ action: "leave" })}>
              Sair da equipe e do placar
            </Button>
          </>
        )}
      </Panel>
      {s.active && (
        <>
          <Panel className="grid gap-4">
            <h2>Placar da temporada</h2>
            {s.ranked ? (
              <>
                {s.ranking.map((row) => (
                  <p key={row.alias}>
                    {row.rank}º · {row.alias} · {row.points} pontos
                  </p>
                ))}
                <Button
                  disabled={busy}
                  onClick={() => send({ action: "unrank" })}
                >
                  Ocultar minha classificação
                </Button>
              </>
            ) : (
              <>
                <p>
                  Ao entrar no placar, você permite que outros participantes
                  inscritos vejam seu pseudônimo, sua posição e o total de
                  pontos ao concluir.
                </p>
                <Button
                  disabled={busy}
                  onClick={() => send({ action: "rank", consent: true })}
                >
                  Aceito aparecer no placar
                </Button>
              </>
            )}
          </Panel>
          <Panel className="grid gap-4">
            <h2>Participantes</h2>
            {!s.members.length ? (
              <p>Nenhum colega visível nesta equipe.</p>
            ) : (
              <label>
                Motivo da denúncia
                <select
                  className={field}
                  value={reason}
                  onChange={(e) => select(e.target.value as ReasonEnum)}
                >
                  {Object.entries(reasons).map(([v, label]) => (
                    <option key={v} value={v}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {s.members.map((m) => (
              <div key={m.id} className="flex flex-wrap items-center gap-3">
                <strong>{m.alias}</strong>
                <Button
                  disabled={busy}
                  onClick={() =>
                    send({ action: m.muted ? "unmute" : "mute", target: m.id })
                  }
                >
                  {m.muted ? "Desbloquear" : "Bloquear"}
                </Button>
                <Button
                  disabled={busy}
                  onClick={() =>
                    send({ action: "report", target: m.id, reason })
                  }
                >
                  Denunciar
                </Button>
              </div>
            ))}
          </Panel>
        </>
      )}
      {s.flags && (
        <Panel className="grid gap-4">
          <h2>Moderação</h2>
          {!s.flags.length && <p>Sem denúncias pendentes.</p>}
          {s.flags.map((f) => (
            <div key={f.id} className="flex flex-wrap items-center gap-3">
              {f.alias} · {reasons[f.reason]}
              <Button
                disabled={busy}
                onClick={() => send({ action: "suspend", target: f.id })}
              >
                Suspender
              </Button>
              <Button
                disabled={busy}
                onClick={() => send({ action: "dismiss", target: f.id })}
              >
                Arquivar
              </Button>
            </div>
          ))}
          {s.suspensions?.map((p) => (
            <Button
              key={p.id}
              disabled={busy}
              onClick={() => send({ action: "reinstate", target: p.id })}
            >
              Remover suspensão de {p.alias}
            </Button>
          ))}
        </Panel>
      )}
    </>
  );
}
function Board({ home }: { home: Home }) {
  const [edition, set] = useState(home.editions[0]?.id ?? "");
  const [room, choose] = useState(home.rooms[0]?.id ?? "");
  const scope = { edition, room, season: home.season };
  return (
    <>
      <Heading label={"Temporada · " + home.season}>Comunidade</Heading>
      <Go href="/">Início</Go>
      {!edition ? (
        <p>Matricule-se em uma edição para participar.</p>
      ) : (
        <>
          <div className="grid gap-3 md:grid-cols-2">
            <label>
              Edição
              <select
                className={field}
                value={edition}
                onChange={(e) => set(e.target.value)}
              >
                {home.editions.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.title}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Equipe
              <select
                className={field}
                value={room}
                onChange={(e) => choose(e.target.value)}
              >
                {home.rooms.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <Load
            key={room + edition}
            load={async () =>
              (await api.community_command({ ...scope, action: "view" }))
                .result as unknown as State
            }
          >
            {(initial) => <Team scope={scope} initial={initial} />}
          </Load>
        </>
      )}
    </>
  );
}
export function Community() {
  return (
    <Load
      load={async () => (await api.community_home()).result as unknown as Home}
    >
      {(home) => <Board home={home} />}
    </Load>
  );
}
