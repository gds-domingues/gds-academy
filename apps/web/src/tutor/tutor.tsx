"use client";
import { StudyMarkdown } from "@/components/study-markdown";
import { useRef, useState, type FormEvent } from "react";
import {
  api,
  type ProfileEnum,
  type TutorCommandModeEnum as Mode,
  type TutorCommandRequest,
} from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { field, Go, Heading, Load, useAction } from "@/features/study/shared";

const profiles: Record<ProfileEnum, [string, string]> = {
  teacher: [
    "Professor",
    "Identifique o conceito e explique o motivo da decisão.",
  ],
  mentor: ["Mentor", "Escolha uma ação que possa verificar em seguida."],
  examiner: [
    "Examinador de treino",
    "Que evidência mudaria sua escolha? Treine sem nota.",
  ],
  interviewer: [
    "Entrevistador",
    "Relate o contexto, a ação e o resultado esperado.",
  ],
  socratic: [
    "Socrático",
    "O que você precisaria observar para mudar de opinião?",
  ],
  specialist: [
    "Especialista",
    "Delimite as condições de validade e identifique uma exceção.",
  ],
};

const modes: Record<Mode, [string, string]> = {
  search: [
    "Busca",
    "Confira as seções relacionadas e compare com sua hipótese.",
  ],
  compare: [
    "Comparação",
    "Compare os objetivos, a evidência necessária e o responsável em cada trecho.",
  ],
  analogy: [
    "Analogia",
    "Use uma portaria como analogia. Quem pede entrada, quem autoriza e quem registra?",
  ],
  simple: [
    "Explicação simplificada",
    "Leia o primeiro trecho e resuma a ideia em uma frase curta.",
  ],
  review: [
    "Revisão de 15 minutos",
    "Separe cinco minutos para a leitura, cinco para recordar e cinco para comparar.",
  ],
  map: [
    "Mapa mental",
    "Conecte o tema a três ramos — ação, evidência e consequência.",
  ],
  faq: [
    "Dúvidas recorrentes",
    "Perguntas para revisão — quem decide, o que registrar e como conferir?",
  ],
  week: [
    "Plano semanal",
    "Dias 1 e 2 para ler, 3 e 4 para aplicar e 5 para revisar. Preserve o descanso.",
  ],
  feynman: [
    "Feynman",
    "Explique o conceito a uma pessoa iniciante e inclua um exemplo.",
  ],
  teach: [
    "Ensinar",
    "Lia diz que uma decisão correta dispensa evidências. Corrija a ideia com uma fonte.",
  ],
};

const profileKeys = Object.keys(profiles) as ProfileEnum[];
const modeKeys = Object.keys(modes) as Mode[];

type EditionOption = { id: string; title: string };
type SavedItem = {
  id: string;
  query: string;
  mode: string;
  profile: string;
  explanation: string;
  enrollment__edition_id: string;
};
type Source = {
  id: string;
  lesson: string;
  anchor: string;
  title: string;
  body: string;
};
type Reply = {
  id: string;
  saved: boolean;
  guidance: string;
  criteria: string[];
  sources: Source[];
};
type Home = {
  editions: EditionOption[];
  remaining: number;
  extractive: boolean;
  saved: SavedItem[];
};

function modeName(value: string) {
  return (
    (modes as Record<string, [string, string] | undefined>)[value]?.[0] ?? value
  );
}
function profileName(value: string) {
  return (
    (profiles as Record<string, [string, string] | undefined>)[value]?.[0] ??
    value
  );
}

function Board({ home }: { home: Home }) {
  const editions = home.editions ?? [];
  const [saved, setSaved] = useState<SavedItem[]>(home.saved ?? []);
  const [remaining, setRemaining] = useState(
    typeof home.remaining === "number" ? home.remaining : 0,
  );
  const [edition, selectEdition] = useState(editions[0]?.id ?? "");
  const [profile, selectProfile] = useState<ProfileEnum>("teacher");
  const [mode, selectMode] = useState<Mode>("search");
  const [query, setQuery] = useState("");
  const [explanation, setExplanation] = useState("");
  const [consent, setConsent] = useState(false);
  const [reply, setReply] = useState<Reply>();
  const [status, setStatus] = useState("");
  const [asking, setAsking] = useState(false);
  const [contested, setContested] = useState<string[]>([]);
  const activeRequest = useRef("");
  const cancelled = useRef(false);
  const { run, busy, notice } = useAction();
  const needsExplanation = mode === "teach" || mode === "feynman";

  function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (
      busy ||
      !edition ||
      !query.trim() ||
      (needsExplanation && !explanation.trim()) ||
      remaining <= 0
    )
      return;
    const request_id = crypto.randomUUID();
    activeRequest.current = request_id;
    cancelled.current = false;
    setAsking(true);
    setReply(undefined);
    setStatus("");
    const payload: TutorCommandRequest = {
      action: "ask",
      edition,
      request_id,
      mode,
      profile,
      query: query.trim(),
      consent,
    };
    if (needsExplanation) payload.explanation = explanation.trim();
    void run(async () => {
      try {
        const raw = (await api.tutor_command(payload)).result;
        if (cancelled.current || activeRequest.current !== request_id) return;
        const next: Reply = {
          id:
            typeof raw.id === "string"
              ? raw.id
              : raw.id != null
                ? String(raw.id)
                : "",
          saved: Boolean(raw.saved),
          guidance: typeof raw.guidance === "string" ? raw.guidance : "",
          criteria: Array.isArray(raw.criteria) ? raw.criteria.map(String) : [],
          sources: Array.isArray(raw.sources) ? (raw.sources as Source[]) : [],
        };
        setReply(next);
        setConsent(false);
        setRemaining((n) => Math.max(0, n - 1));
        setStatus(
          next.saved
            ? "Consulta respondida e salva no histórico."
            : "Consulta respondida sem salvar no histórico.",
        );
        if (next.saved && next.id) {
          setSaved((rows) =>
            [
              {
                id: next.id,
                query: payload.query ?? "",
                mode,
                profile,
                explanation: payload.explanation ?? "",
                enrollment__edition_id: edition,
              },
              ...rows.filter((row) => row.id !== next.id),
            ].slice(0, 30),
          );
        }
      } finally {
        if (activeRequest.current === request_id) {
          activeRequest.current = "";
          setAsking(false);
        }
      }
    });
  }

  async function cancel() {
    const request_id = activeRequest.current;
    if (!request_id) return;
    cancelled.current = true;
    try {
      await api.tutor_command({ action: "cancel", request_id });
      setAsking(false);
      setStatus("Consulta cancelada.");
    } catch {
      setStatus("Não foi possível cancelar a consulta.");
    }
  }

  function contest(id: string) {
    if (busy) return;
    setStatus("");
    void run(async () => {
      await api.tutor_command({ action: "contest", id });
      setContested((rows) => (rows.includes(id) ? rows : [...rows, id]));
      setStatus("Contestação registrada para revisão editorial.");
    });
  }

  function forget(id: string) {
    if (busy) return;
    setStatus("");
    void run(async () => {
      await api.tutor_command({ action: "forget", id });
      setSaved((rows) => rows.filter((row) => row.id !== id));
      setContested((rows) => rows.filter((row) => row !== id));
      setReply((current) => (current?.id === id ? undefined : current));
      setStatus("Consulta esquecida e removida do histórico.");
    });
  }

  return (
    <>
      <Heading label="Tutor opcional">ARGUS</Heading>
      <div className="flex flex-wrap gap-2">
        <Go href="/jornada">Missões e revisão</Go>
        <Go href="/">Início</Go>
      </div>
      {notice}
      {status && <p role="status">{status}</p>}
      <Panel className="grid gap-4">
        <div className="grid gap-2">
          <p className="eyebrow">Consulta formativa · sem XP ou nota</p>
          <p className="text-sm text-muted">
            Evite incluir dados pessoais. O tutor responde apenas com seções
            liberadas da sua edição e não consulta gabaritos. A orientação é
            formativa e não altera avaliações.
          </p>
          <p className="text-sm text-muted">
            {remaining} consulta(s) restante(s) hoje ·{" "}
            {home.extractive
              ? "Extração local ativa"
              : "Explicações editoriais sem IA externa"}
          </p>
        </div>
        {!editions.length ? (
          <div className="grid gap-3">
            <p>
              Nenhuma edição disponível para consulta. Matricule-se em uma obra
              para usar o ARGUS.
            </p>
            <Go href="/trilha">Abrir trilha</Go>
          </div>
        ) : (
          <form className="grid gap-4" onSubmit={ask}>
            <div className="grid gap-4 md:grid-cols-2">
              <label>
                Edição
                <select
                  className={field}
                  value={edition}
                  disabled={busy}
                  onChange={(e) => {
                    selectEdition(e.target.value);
                    setReply(undefined);
                    setConsent(false);
                  }}
                >
                  {editions.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Perfil
                <select
                  className={field}
                  value={profile}
                  onChange={(e) => selectProfile(e.target.value as ProfileEnum)}
                >
                  {profileKeys.map((key) => (
                    <option key={key} value={key}>
                      {profiles[key][0]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Modo
                <select
                  className={field}
                  value={mode}
                  onChange={(e) => selectMode(e.target.value as Mode)}
                >
                  {modeKeys.map((key) => (
                    <option key={key} value={key}>
                      {modes[key][0]}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p className="text-sm text-muted" aria-live="polite">
              {profiles[profile][1]} {modes[mode][1]}
            </p>
            <label>
              Pergunta
              <textarea
                className={field}
                name="query"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                maxLength={500}
                required
                placeholder="Ex.: Como verificar um acesso suspeito?"
              />
            </label>
            {needsExplanation && (
              <label>
                Sua explicação
                <textarea
                  className={field}
                  name="explanation"
                  value={explanation}
                  onChange={(e) => setExplanation(e.target.value)}
                  maxLength={2000}
                  required
                  placeholder={
                    mode === "feynman"
                      ? "Explique para uma pessoa iniciante e inclua um exemplo."
                      : "Corrija a ideia de Lia com uma fonte."
                  }
                />
              </label>
            )}
            <label className="choice">
              <input
                type="checkbox"
                name="consent"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
              />
              Salvar esta consulta no histórico
            </label>
            <p className="text-sm text-muted">
              Sem consentimento, a pergunta e a explicação não são guardadas no
              histórico. Consultas salvas podem ser contestadas ou esquecidas.
            </p>
            <div className="flex flex-wrap gap-3">
              <Button
                type="submit"
                variant="primary"
                disabled={
                  busy ||
                  !edition ||
                  !query.trim() ||
                  (needsExplanation && !explanation.trim()) ||
                  remaining <= 0
                }
              >
                {busy && !asking ? "Processando…" : "Perguntar"}
              </Button>
              {asking && (
                <Button onClick={() => void cancel()}>Cancelar consulta</Button>
              )}
            </div>
            {remaining <= 0 && (
              <p role="status" className="text-warning">
                Limite diário de consultas atingido. Volte amanhã.
              </p>
            )}
          </form>
        )}
      </Panel>
      {reply && (
        <Panel className="grid gap-4" aria-live="polite">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2>Resposta do ARGUS</h2>
            <span className="eyebrow">
              {reply.sources.length ? "Fontes locais" : "Sem evidência"}
            </span>
          </div>
          <p>{reply.guidance}</p>
          {!reply.saved && reply.id && (
            <Button
              disabled={busy || contested.includes(reply.id)}
              onClick={() => contest(reply.id)}
            >
              {contested.includes(reply.id)
                ? "Resposta contestada"
                : "Contestar sem salvar a pergunta"}
            </Button>
          )}
          {!!reply.criteria.length && (
            <div className="grid gap-2">
              <h3 className="text-lg font-semibold">Critérios de análise</h3>
              <ul className="grid list-disc gap-2 pl-5">
                {reply.criteria.map((criterion, index) => (
                  <li key={index}>{criterion}</li>
                ))}
              </ul>
            </div>
          )}
          {!!reply.sources.length && (
            <div className="grid gap-3">
              <h3 className="text-lg font-semibold">Fontes disponíveis</h3>
              {reply.sources.map((source) => (
                <div
                  key={source.id}
                  className="grid gap-2 border-t border-line pt-3"
                >
                  <Go
                    href={
                      "/licao?id=" +
                      encodeURIComponent(source.lesson) +
                      "&section=" +
                      encodeURIComponent(source.anchor)
                    }
                  >
                    Abrir fonte · {source.title}
                  </Go>
                  <div className="text-sm text-muted">
                    <StudyMarkdown text={source.body} />
                  </div>
                </div>
              ))}
            </div>
          )}
          {!reply.sources.length && (
            <p className="text-sm text-muted">
              Nenhuma seção liberada foi citada. Reformule a pergunta ou
              consulte a trilha.
            </p>
          )}
        </Panel>
      )}
      <Panel className="grid gap-3">
        <h2>Histórico de busca</h2>
        {!saved.length ? (
          <p>
            Nenhuma consulta salva. Marque o consentimento antes de perguntar
            para guardar uma consulta neste histórico.
          </p>
        ) : (
          saved.map((item) => (
            <article
              key={item.id}
              className="grid gap-2 border-t border-line pt-3"
            >
              <div className="flex flex-wrap items-center gap-2">
                <strong>{modeName(item.mode)}</strong>
                <span className="text-sm text-muted">
                  · {profileName(item.profile)}
                </span>
                {contested.includes(item.id) && (
                  <span className="text-sm text-warning">· Contestado</span>
                )}
              </div>
              <p>{item.query || "Consulta sem texto salvo"}</p>
              {item.explanation && (
                <p className="text-sm text-muted">
                  Sua explicação · {item.explanation}
                </p>
              )}
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  disabled={busy}
                  onClick={() => contest(item.id)}
                >
                  Contestar
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy}
                  onClick={() => forget(item.id)}
                >
                  Esquecer
                </Button>
              </div>
            </article>
          ))
        )}
      </Panel>
    </>
  );
}

export function Tutor() {
  return (
    <Load load={async () => (await api.tutor_home()).result as unknown as Home}>
      {(home) => <Board home={home} />}
    </Load>
  );
}
