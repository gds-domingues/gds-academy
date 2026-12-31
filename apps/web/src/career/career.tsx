"use client";
import { useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { api, type CareerCommandRequest } from "@/lib/api";
import { Panel } from "@/components/ui/surface";
import { Button } from "@/components/ui/button";
import { field, Go, Heading, Load, useAction } from "@/features/study/shared";
import { PublicFields, type Summary } from "./public";
import { Interview } from "./interview";

type Private = {
  name: string;
  course: string;
  seconds: number | null;
  earned: number;
  possible: number;
  skills: string[];
  labs: string[];
};
type Details = { public: Summary; private: Private };
type Grant = Details & {
  id: string;
  code: string;
  issued: string;
  lab: string | null;
  edition: string;
};
type Preview = Details & { preview: string; request: CareerCommandRequest };
type Home = {
  editions: { id: string; title: string; complete: boolean }[];
  labs: {
    id: string;
    edition: string;
    scenario: string;
    title: string;
    score: number;
    date: string;
  }[];
  tracks: Record<string, string[]>;
  skills: Record<string, { name: string; activity: string }>;
  grants: Grant[];
};

function Certificate({ info }: { info: Private }) {
  return (
    <div className="grid gap-2 border-l-2 border-action pl-4">
      <p className="eyebrow">Cópia privada · certificado interno</p>
      <h3>{info.name}</h3>
      <p>{info.course}</p>
      <p>
        Resultado na prova de conclusão · {info.earned}/{info.possible}
      </p>
      <p>
        Tempo registrado em provas ·{" "}
        {info.seconds === null ? "sem medição" : info.seconds + " s"}
      </p>
      <p>
        Competências aplicadas ·{" "}
        {info.skills.join(", ") || "sem prática registrada"}
      </p>
      <p>Laboratórios · {info.labs.join(", ") || "nenhum aprovado"}</p>
    </div>
  );
}

function Portfolio({
  home,
  edition,
  update,
}: {
  home: Home;
  edition: string;
  update: React.Dispatch<React.SetStateAction<Grant[]>>;
}) {
  const [role, choose] = useState(Object.keys(home.tracks)[0] ?? "");
  const grants = home.grants.filter((g) => g.edition === edition);
  const [preview, show] = useState<Preview>();
  const [name, rename] = useState("");
  const [consent, allow] = useState(false);
  const [status, say] = useState("");
  const { run, busy, notice } = useAction();
  const labs = home.labs.filter((l) => l.edition === edition);
  const complete = home.editions.find((e) => e.id === edition)?.complete;
  function act(request: CareerCommandRequest) {
    void run(async () => {
      say("");
      const result = (await api.career_command(request)).result;
      allow(false);
      if (result.grant) {
        const g = result.grant as Grant;
        update((rows) => [g, ...rows.filter((row) => row.id !== g.id)]);
        say("Link de verificação ativo.");
        show(undefined);
      } else if (result.revoked) {
        update((rows) => rows.filter((row) => row.id !== request.id));
        say("Link revogado. O código anterior perdeu a validade.");
        show(undefined);
      } else show({ ...result, request } as Preview);
    });
  }
  return (
    <>
      <Panel className="grid gap-4">
        <h2>Trilha de carreira</h2>
        <label>
          Vaga de interesse
          <select
            className={field}
            value={role}
            onChange={(e) => choose(e.target.value)}
          >
            {Object.keys(home.tracks).map((key) => (
              <option key={key}>{key}</option>
            ))}
          </select>
        </label>
        {home.tracks[role]?.map((key) => {
          const skill = home.skills[key];
          const evidence = labs.find((l) => l.scenario === key);
          return (
            skill && (
              <div key={key} className="grid gap-1 border-t border-line pt-3">
                <strong>{skill.name}</strong>
                {evidence ? (
                  <p>
                    Evidência · {evidence.title} · {evidence.score}/100
                  </p>
                ) : (
                  <p>Prática pendente · conclua {skill.activity}</p>
                )}
              </div>
            )
          );
        })}
        <Go href="/laboratorios">Praticar nos laboratórios</Go>
      </Panel>
      <Panel className="grid gap-4">
        <h2>Portfólio privado</h2>
        <p>
          Somente você vê seus resultados aqui. Confira a prévia de cada prática
          aprovada antes de criar um link.
        </p>
        {!labs.length && <p>Nenhum caso aprovado nesta edição.</p>}
        {labs.map((l) => (
          <div
            key={l.id}
            className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3"
          >
            <span>
              {l.title} · {l.score}/100 ·{" "}
              {new Date(l.date).toLocaleDateString("pt-BR")}
            </span>
            {grants.some((g) => g.lab === l.id) ? (
              <span>Link ativo</span>
            ) : (
              <Button
                disabled={busy}
                onClick={() => act({ action: "preview", edition, lab: l.id })}
              >
                Revisar evidência
              </Button>
            )}
          </div>
        ))}
        <h2>Certificado interno</h2>
        {!complete ? (
          <p>Disponível após concluir a edição.</p>
        ) : grants.some((g) => !g.lab) ? (
          <p>Certificado emitido nesta edição.</p>
        ) : (
          <>
            <label>
              Nome no certificado
              <input
                className={field}
                maxLength={90}
                value={name}
                onChange={(e) => {
                  rename(e.target.value);
                  show(undefined);
                }}
              />
            </label>
            <Button
              disabled={busy || !name.trim()}
              onClick={() => act({ action: "preview", name, edition })}
            >
              Revisar certificado
            </Button>
          </>
        )}
      </Panel>
      {notice}
      {status && <p role="status">{status}</p>}
      {preview && (
        <Panel className="grid gap-4">
          <h2>Prévia do compartilhamento</h2>
          {!preview.request.lab && <Certificate info={preview.private} />}
          <h3>Visível a quem receber o link</h3>
          <PublicFields data={preview.public} />
          <p>
            O link também mostrará a data de emissão. A prévia vence em 10
            minutos.
          </p>
          <label className="choice">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => allow(e.target.checked)}
            />
            Revisei a prévia e autorizo compartilhar esses campos.
          </label>
          <Button
            variant="primary"
            disabled={busy || !consent}
            onClick={() =>
              act({
                ...preview.request,
                action: "issue",
                preview: preview.preview,
                consent,
              })
            }
          >
            {preview.request.lab ? "Criar link" : "Emitir certificado"}
          </Button>
          <Button disabled={busy} onClick={() => show(undefined)}>
            Cancelar
          </Button>
        </Panel>
      )}
      {grants.length > 0 && (
        <>
          <h2>Links ativos</h2>
          <p>
            Em uma instalação local, o QR só funciona onde este endereço estiver
            acessível. Revogar interrompe novas consultas. Cópias já feitas
            permanecem com quem as recebeu.
          </p>
        </>
      )}
      {grants.map((g) => {
        const href = window.location.origin + "/verificar#" + g.code;
        return (
          <Panel key={g.id} className="grid gap-4">
            {!g.lab && <Certificate info={g.private} />}
            <PublicFields data={{ ...g.public, date: g.issued.slice(0, 10) }} />
            <p>Código · {g.code}</p>
            <QRCodeSVG
              value={href}
              size={160}
              marginSize={4}
              title="QR de verificação interna"
              role="img"
            />
            <a className="underline" href={href}>
              Abrir verificação
            </a>
            <Button
              disabled={busy}
              onClick={() => {
                if (window.confirm("Revogar este código de forma permanente?"))
                  act({ action: "revoke", id: g.id });
              }}
            >
              Revogar link
            </Button>
          </Panel>
        );
      })}
    </>
  );
}
function Board({ home }: { home: Home }) {
  const [edition, select] = useState(home.editions[0]?.id ?? "");
  const [practice, toggle] = useState(false);
  const [grants, update] = useState(home.grants);
  return (
    <>
      <Heading label="Desenvolvimento profissional">Carreira</Heading>
      <div className="flex flex-wrap gap-3">
        <Go href="/">Início</Go>
        <Button aria-pressed={!practice} onClick={() => toggle(false)}>
          Trilhas e portfólio
        </Button>
        <Button aria-pressed={practice} onClick={() => toggle(true)}>
          Entrevista simulada
        </Button>
      </div>
      {practice ? (
        <Interview />
      ) : !edition ? (
        <p>Matricule-se para reunir evidências.</p>
      ) : (
        <>
          <label>
            Edição do portfólio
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
          <Portfolio
            key={edition}
            home={{ ...home, grants }}
            edition={edition}
            update={update}
          />
        </>
      )}
    </>
  );
}
export function Career() {
  return (
    <Load
      load={async () => (await api.career_home()).result as unknown as Home}
    >
      {(home) => <Board home={home} />}
    </Load>
  );
}
