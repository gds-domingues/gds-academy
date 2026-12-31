"use client";
import { useState } from "react";
import { api, type OrganizationsCommandRequest as Command } from "@/lib/api";
import { Panel } from "@/components/ui/surface";
import { Button } from "@/components/ui/button";
import { field, Go, Heading, Load, useAction } from "@/features/study/shared";

type Item = { id: string; name: string };
type Home = {
  current: string;
  role: string;
  admin: boolean;
  memberships: Item[];
  groups: Item[];
  members?: (Item & { role: string; group: string })[];
  editions?: { id: string; title: string }[];
  invites?: { id: string; group: string; expires: string }[];
  plans: {
    id: string;
    title: string;
    group: string;
    due: string;
    mine: boolean;
    summary: null | {
      hidden: boolean;
      total?: number;
      completed?: number;
      percent?: number;
    };
  }[];
};
const load = async () =>
  (await api.organizations_home()).result as unknown as Home;
function Board({ initial }: { initial: Home }) {
  const [home, set] = useState(initial);
  const [group, choose] = useState(initial.groups[0]?.id ?? "");
  const [edition, pick] = useState(initial.editions?.[0]?.id ?? "");
  const [name, rename] = useState("");
  const [due, date] = useState("");
  const [token, input] = useState("");
  const [created, show] = useState("");
  const [status, say] = useState("");
  const { run, busy, notice } = useAction();
  function send(d: Omit<Command, "current">) {
    void run(async () => {
      say("");
      show("");
      const result = (
        await api.organizations_command({ ...d, current: home.current })
      ).result;
      if (["switch", "accept", "create"].includes(d.action)) {
        location.reload();
        return;
      }
      if (typeof result.token === "string") show(result.token);
      const next = await load();
      set(next);
      if (d.action === "group") {
        choose(next.groups.find((g) => g.name === name.trim())?.id ?? "");
        rename("");
      }
      say(
        d.action === "enroll"
          ? "Matrícula ativa. Abra a trilha para estudar."
          : "Alteração registrada.",
      );
    });
  }
  return (
    <>
      <Heading label={"Perfil · " + home.role}>Instituição</Heading>
      <div className="flex flex-wrap gap-3">
        <Go href="/">Início</Go>
        <Go href="/trilha">Abrir trilha</Go>
        <Go href="/comunidade">Comunidade</Go>
      </div>
      {notice}
      {status && <p role="status">{status}</p>}
      <Panel className="grid gap-4">
        <h2>Organização atual</h2>
        <p>
          A troca vale para toda a conta. Atualize as outras abas antes de
          continuar.
        </p>
        <label>
          Organização
          <select
            disabled={busy}
            className={field}
            value={home.current}
            onChange={(e) => send({ action: "switch", target: e.target.value })}
          >
            {home.memberships.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Código de convite
          <input
            type="password"
            autoComplete="off"
            className={field}
            value={token}
            maxLength={90}
            onChange={(e) => input(e.target.value)}
          />
        </label>
        <Button
          disabled={busy || !token.trim()}
          onClick={() => send({ action: "accept", token })}
        >
          Aceitar convite e entrar
        </Button>
      </Panel>
      <Panel className="grid gap-4">
        <h2>Plano de conteúdo</h2>
        {!home.plans.length && <p>Nenhuma edição atribuída à turma.</p>}
        {home.plans.map((p) => (
          <div key={p.id} className="grid gap-2 border-t border-line pt-3">
            <strong>{p.title}</strong>
            <p>
              Turma {p.group} · Prazo {p.due.split("-").reverse().join("/")}
            </p>
            {p.summary && (
              <p>
                {p.summary.hidden
                  ? "Relatório oculto para turmas com menos de cinco integrantes."
                  : p.summary.completed +
                    " de " +
                    p.summary.total +
                    " concluíram · " +
                    p.summary.percent +
                    "%"}
              </p>
            )}
            {p.mine && (
              <Button
                disabled={busy}
                onClick={() => send({ action: "enroll", target: p.id })}
              >
                Ativar matrícula
              </Button>
            )}
            {home.admin && (
              <Button
                disabled={busy}
                onClick={() => {
                  if (
                    confirm(
                      "Retirar esta atribuição? As matrículas ficam preservadas.",
                    )
                  )
                    send({ action: "withdraw", target: p.id });
                }}
              >
                Retirar atribuição
              </Button>
            )}
          </div>
        ))}
      </Panel>
      {home.admin && (
        <>
          <Panel className="grid gap-4">
            <h2>Gestão de turmas</h2>
            <label>
              Nome da nova turma ou organização
              <input
                className={field}
                value={name}
                onChange={(e) => rename(e.target.value)}
                maxLength={80}
              />
            </label>
            <div className="flex flex-wrap gap-3">
              <Button
                disabled={busy || !name.trim()}
                onClick={() => send({ action: "group", name })}
              >
                Criar turma
              </Button>
              <Button
                disabled={busy || !name.trim()}
                onClick={() => send({ action: "create", name })}
              >
                Criar organização e entrar
              </Button>
            </div>
            {group && (
              <>
                <label>
                  Turma
                  <select
                    className={field}
                    value={group}
                    onChange={(e) => {
                      choose(e.target.value);
                      show("");
                    }}
                  >
                    {home.groups.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.name}
                      </option>
                    ))}
                  </select>
                </label>
                <Button
                  disabled={busy}
                  onClick={() => send({ action: "invite", group })}
                >
                  Gerar convite de aluno
                </Button>
                {created && (
                  <label>
                    Convite de uso único · válido por 48 horas. Copie agora e
                    entregue por canal privado.
                    <input
                      className={field}
                      readOnly
                      value={created}
                      onFocus={(e) => e.target.select()}
                    />
                  </label>
                )}
                {home.members
                  ?.filter((m) => m.group === group)
                  .map((m) => (
                    <div
                      className="flex flex-wrap items-center gap-3"
                      key={m.id}
                    >
                      {m.name} · {m.role}
                      {m.role === "Aluno" && (
                        <Button
                          disabled={busy}
                          onClick={() => {
                            if (
                              confirm(
                                "Remover da turma? Ao sair da última turma, o aluno perde acesso à organização.",
                              )
                            )
                              send({ action: "remove", group, target: m.id });
                          }}
                        >
                          Remover
                        </Button>
                      )}
                    </div>
                  ))}
                {edition ? (
                  <>
                    <label>
                      Edição autorizada
                      <select
                        className={field}
                        value={edition}
                        onChange={(e) => pick(e.target.value)}
                      >
                        {home.editions?.map((e) => (
                          <option key={e.id} value={e.id}>
                            {e.title}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Prazo
                      <input
                        type="date"
                        className={field}
                        value={due}
                        onChange={(e) => date(e.target.value)}
                      />
                    </label>
                    <Button
                      disabled={busy || !due}
                      onClick={() =>
                        send({ action: "assign", edition, group, due })
                      }
                    >
                      Atribuir edição ou atualizar prazo
                    </Button>
                  </>
                ) : (
                  <p>Nenhuma edição liberada.</p>
                )}
              </>
            )}
          </Panel>
          <Panel className="grid gap-4">
            <h2>Convites pendentes</h2>
            {!home.invites?.length && <p>Sem convites ativos.</p>}
            {home.invites?.map((i) => (
              <div className="flex flex-wrap items-center gap-3" key={i.id}>
                {i.group} · expira em{" "}
                {new Date(i.expires).toLocaleString("pt-BR")}
                <Button
                  disabled={busy}
                  onClick={() => send({ action: "cancel", target: i.id })}
                >
                  Cancelar convite
                </Button>
              </div>
            ))}
          </Panel>
        </>
      )}
    </>
  );
}
export function Organizations() {
  return <Load load={load}>{(home) => <Board initial={home} />}</Load>;
}
