"use client";
import { InlineMarkdown, StudyMarkdown } from "@/components/study-markdown";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Panel, Badge } from "@/components/ui/surface";
import { Go, Heading, Load, useAction } from "@/features/study/shared";
import "@/features/study/study.css";
import "./studio.css";

type Data = Record<string, unknown>;
type Named = { id: string; title: string };
type Directory = {
  role: string;
  collections: (Named & { writable: boolean })[];
};
type Source = {
  id: string;
  kind: string;
  position: number;
  path: string;
  label: string;
  released: boolean;
};
type Task = Named & { kind: string; state: string; revision: number };
type Overview = {
  tasks: Task[];
  mappings: Named[];
  sources: Source[];
  batches: {
    id: string;
    path: string;
    count: number;
    state: string;
    released: boolean;
    errors: number;
  }[];
  coverage: {
    title: string;
    published: number;
    objectives?: Record<string, Record<string, number>>;
  }[];
  demo: boolean;
  quota: number;
  page: number;
  total: number;
};
type Option = { text: string; score: number; rationale: string };
type Draft = {
  title?: string;
  body?: string;
  alt?: string;
  stem?: string;
  options?: Option[];
  difficulty?: string;
  explanation?: string;
};
type Item = Task & {
  source: string;
  map: string;
  image?: string;
  source_text: string;
  page: string;
  index: number;
  anchor: string;
  mine: boolean;
  assigned: boolean;
  blind: { stem?: string; options?: string[]; title?: string; body?: string };
  content?: Draft;
  ranking?: number[];
  history?: { action: string; note: string; created_at: string }[];
};
type DocumentRow = {
  id: string;
  kind: string;
  body?: string;
  title?: string;
  data?: Draft;
  confidence?: number;
  figures?: unknown[];
  anchor?: string;
  page_label?: string;
};
type Command = <T>(action: string, payload?: Data) => Promise<T>;
const labels: Record<string, string> = {
  review: "Revisão cega",
  compared: "Em comparação",
  disputed: "Divergência",
  approved: "Aprovado",
  rejected: "Devolvido",
  published: "Publicado",
  withdrawn: "Retirado",
  queued: "Na fila",
  processing: "Processando",
  ready: "Pronto",
  partial: "Com ressalvas",
  quarantined: "Quarentena",
  submit: "Envio",
  approve: "Aprovação",
  rank: "Classificação",
  arbitrate: "Arbitragem",
  reject: "Devolução",
  publish: "Publicação",
  withdraw: "Retirada",
  replace: "Substituição",
};
const credits = [0, 20, 50, 75, 100];
const field = (f: FormData, k: string) => String(f.get(k) ?? "");
function Scores({ i, value }: { i: number; value?: number }) {
  return (
    <select
      aria-label={"Crédito " + (i + 1)}
      required
      name={"score" + i}
      defaultValue={value ?? ""}
    >
      <option value="">Crédito</option>
      {credits.map((n) => (
        <option key={n} value={n}>
          {n}
        </option>
      ))}
    </select>
  );
}
export function Studio() {
  return (
    <div className="study studio">
      <Heading label="Área editorial">Content Studio</Heading>
      <Load load={async () => (await api.studio_list()).result as Directory}>
        {(directory) => <Workspace directory={directory} />}
      </Load>
    </div>
  );
}
function Workspace({ directory }: { directory: Directory }) {
  const [collection, setCollection] = useState(
    directory.collections[0]?.id ?? "",
  );
  const [version, refresh] = useState(0);
  const [page, setPage] = useState(1);
  const [tab, setTab] = useState("Fila");
  const command: Command = async <T,>(action: string, payload?: Data) =>
    (await api.studio_command({ collection, action, payload })).result as T;
  if (!collection)
    return (
      <Panel>
        <h2>Sem obras disponíveis</h2>
        <p>
          O responsável pela edição precisa registrar a autorização de
          processamento e a sua organização.
        </p>
      </Panel>
    );
  const role = directory.role;
  const tabs =
    role === "reviewer"
      ? ["Fila", "Cobertura"]
      : ["Fila", "Fontes", "Novo item", "Cobertura"];
  return (
    <>
      <div className="flex flex-wrap gap-3 items-center">
        <select
          aria-label="Obra"
          className="flex-1"
          value={collection}
          onChange={(e) => {
            setCollection(e.target.value);
            setPage(1);
            setTab("Fila");
          }}
        >
          {directory.collections.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
        </select>
        <Badge>
          {
            (
              {
                author: "Autor",
                admin: "Editor",
                reviewer: "Revisor",
              } as Record<string, string>
            )[role]
          }
        </Badge>
        <Button onClick={() => refresh((v) => v + 1)}>Atualizar</Button>
      </div>
      <nav aria-label="Seções do Studio" className="flex flex-wrap gap-2">
        {tabs.map((t) => (
          <Button
            key={t}
            aria-pressed={t === tab}
            variant={t === tab ? "primary" : "secondary"}
            onClick={() => {
              setPage(1);
              setTab(t);
            }}
          >
            {t}
          </Button>
        ))}
      </nav>
      <Load
        key={[version, collection, page, tab].join("/")}
        load={() => command<Overview>("panel", { page })}
      >
        {(view) => (
          <>
            <Desk
              role={role}
              tab={tab}
              view={view}
              command={command}
              refresh={() => refresh((v) => v + 1)}
            />
            {view.total > 40 && tab !== "Cobertura" && (
              <div className="flex items-center gap-4">
                <Button disabled={page === 1} onClick={() => setPage(page - 1)}>
                  Anterior
                </Button>
                Página {page}
                <Button
                  disabled={page * 40 >= view.total}
                  onClick={() => setPage(page + 1)}
                >
                  Próxima
                </Button>
              </div>
            )}
          </>
        )}
      </Load>
      <Go href="/">Voltar ao estudo</Go>
    </>
  );
}
function Desk({
  view,
  role,
  command,
  refresh,
  tab,
}: {
  view: Overview;
  role: string;
  command: Command;
  refresh: () => void;
  tab: string;
}) {
  const [item, setItem] = useState<Item>();
  const [doc, setDoc] = useState<DocumentRow>();
  const [edit, setEdit] = useState(tab === "Novo item");
  const [question, setQuestion] = useState(false);
  const [preview, setPreview] = useState(false);
  const [report, setReport] = useState("");
  const { busy, notice, run } = useAction();
  const admin = role === "admin";
  function read(id: string) {
    void run(async () => {
      setDoc(await command<DocumentRow>("record", { id }));
    });
  }
  function perform(action: string, data: Data = {}) {
    void run(async () => {
      const result = await command<Item>(action, data);
      setItem(result);
      setEdit(false);
      setPreview(false);
      window.scrollTo(0, 0);
    });
  }
  if (tab === "Cobertura")
    return (
      <Panel className="grid gap-5">
        <h2>
          {view.demo
            ? "Demonstração · fora da meta real"
            : "Famílias publicadas pelo Studio"}
        </h2>
        <p>Meta por capítulo · {view.quota ?? "A confirmar"}</p>
        {view.coverage.map((c, i) => (
          <div key={i}>
            <b>{c.title}</b>
            <p>
              {c.published} publicadas · faltam{" "}
              {Math.max(0, view.quota - c.published)} · excedentes{" "}
              {Math.max(0, c.published - view.quota)}
            </p>
            {Object.entries(c.objectives ?? {}).map(([code, counts]) => (
              <p key={code}>
                {code} ·{" "}
                {Object.entries(counts)
                  .map(([state, n]) => (labels[state] ?? state) + " " + n)
                  .join(" · ")}
              </p>
            ))}
            <progress
              aria-label={c.title}
              value={c.published}
              max={view.quota}
              className="w-full"
            />
          </div>
        ))}
      </Panel>
    );
  if (edit) {
    const previous = item?.content;
    const draft = previous ?? (question ? doc?.data : undefined);
    function submit(e: FormEvent<HTMLFormElement>) {
      e.preventDefault();
      const f = new FormData(e.currentTarget);
      const val = (k: string) => field(f, k);
      const data = question
        ? {
            stem: val("stem"),
            explanation: val("explanation"),
            difficulty: val("difficulty"),
            options: credits.map((_, i) => ({
              text: val("text" + i),
              score: Number(val("score" + i)),
              rationale: val("why" + i),
            })),
          }
        : {
            title: val("title"),
            body: val("body"),
            image: val("image"),
            alt: val("alt"),
          };
      perform("submit", {
        ...data,
        kind: question ? "question" : "lesson",
        previous: item?.id,
        source: val("source"),
        map: val("map"),
        checked: f.has("checked"),
      });
    }
    return (
      <div className="studio-cols">
        <Panel className="grid content-start gap-3">
          <h2>Referência</h2>
          <p>
            Escolha uma seção ou página conferida do inventário. A publicação
            exige autorização editorial.
          </p>
          <p className="whitespace-pre-wrap">
            {doc?.body ?? item?.source_text}
          </p>
          {doc?.confidence != null && (
            <p>Confiança do OCR · {doc.confidence}%</p>
          )}
        </Panel>
        <Panel className="grid gap-4">
          <h2>{item ? "Nova versão" : "Preparar item"}</h2>
          {!item && (
            <div className="flex gap-2">
              {["Aula", "Questão"].map((v, i) => (
                <Button
                  key={v}
                  aria-pressed={question === !!i}
                  variant={question === !!i ? "primary" : "secondary"}
                  onClick={() => setQuestion(!!i)}
                >
                  {v}
                </Button>
              ))}
            </div>
          )}
          <form onSubmit={submit} className="grid gap-4">
            <label>
              Fonte
              <select
                name="source"
                required
                defaultValue={item?.source ?? (doc?.body ? doc.id : "")}
                onChange={(e) => {
                  if (e.target.value) read(e.target.value);
                }}
              >
                <option value="">Selecione uma referência</option>
                {view.sources
                  .filter((r) => ["section", "page"].includes(r.kind))
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.path} · {s.label}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Capítulo e objetivo
              <select name="map" required defaultValue={item?.map ?? ""}>
                <option value="">Vincular objetivo</option>
                {view.mappings.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.title}
                  </option>
                ))}
              </select>
            </label>
            {question ? (
              <>
                <label>
                  Enunciado
                  <textarea name="stem" required defaultValue={draft?.stem} />
                </label>
                <label>
                  Dificuldade
                  <select
                    name="difficulty"
                    defaultValue={draft?.difficulty ?? "medium"}
                  >
                    {["easy", "medium", "hard", "advanced", "challenge"].map(
                      (d, i) => (
                        <option key={d} value={d}>
                          {
                            [
                              "Fácil",
                              "Intermediária",
                              "Difícil",
                              "Avançada",
                              "Desafio",
                            ][i]
                          }
                        </option>
                      ),
                    )}
                  </select>
                </label>
                {credits.map((_, i) => (
                  <fieldset
                    key={i}
                    className="rounded-xl border border-line p-4 grid gap-2"
                  >
                    <legend>Alternativa {i + 1}</legend>
                    <label>
                      Texto
                      <input
                        name={"text" + i}
                        required
                        defaultValue={draft?.options?.[i]?.text}
                      />
                    </label>
                    <Scores i={i} value={draft?.options?.[i]?.score} />
                    <label>
                      Justificativa
                      <textarea
                        minLength={8}
                        required
                        name={"why" + i}
                        defaultValue={draft?.options?.[i]?.rationale}
                      />
                    </label>
                  </fieldset>
                ))}
                <label>
                  Explicação
                  <textarea
                    required
                    name="explanation"
                    defaultValue={draft?.explanation}
                  />
                </label>
              </>
            ) : (
              <>
                <label>
                  Título
                  <input
                    name="title"
                    required
                    defaultValue={draft?.title ?? doc?.title}
                  />
                </label>
                <label>
                  Texto da aula
                  <textarea
                    name="body"
                    rows={8}
                    required
                    defaultValue={draft?.body ?? doc?.body}
                  />
                </label>
                <label>
                  Ilustração
                  <select name="image" defaultValue={item?.image ?? ""}>
                    <option value="">Sem imagem</option>
                    {view.sources
                      .filter((r) => r.kind === "image")
                      .map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.path}
                        </option>
                      ))}
                  </select>
                </label>
                <label>
                  Descrição da imagem
                  <input name="alt" defaultValue={draft?.alt} />
                </label>
              </>
            )}
            <label>
              <input type="checkbox" required name="checked" /> Conferi o
              material e o vínculo com o objetivo.
            </label>
            {notice}
            <Button disabled={busy} type="submit" variant="primary">
              Enviar para revisão
            </Button>
          </form>
        </Panel>
      </div>
    );
  }
  if (item) {
    const blind = item.blind;
    const review =
      !preview && item.state === "review" && role === "reviewer" && !item.mine;
    const decide = (action: string, f: FormData) =>
      perform(action, {
        id: item.id,
        note: field(f, "note"),
        confirmed: f.has("confirmed"),
        ranking:
          blind.options?.map((_, i) => Number(field(f, "score" + i))) ?? [],
      });
    const judging =
      !item.mine &&
      !preview &&
      ["compared", "disputed"].includes(item.state) &&
      (item.assigned || admin);
    return (
      <>
        <div className="flex flex-wrap gap-3 items-center">
          <Button onClick={refresh}>Voltar à fila</Button>
          <Badge>
            {labels[item.state]} · v{item.revision}
          </Badge>
          <Button onClick={() => setPreview(!preview)}>
            {preview ? "Voltar ao item" : "Prévia do aluno"}
          </Button>
          {item.mine &&
            ["rejected", "withdrawn", "published"].includes(item.state) && (
              <Button
                onClick={() => {
                  setEdit(true);
                  setQuestion(item.kind === "question");
                }}
              >
                Criar nova versão
              </Button>
            )}
        </div>
        <div className={preview ? "" : "studio-cols"}>
          {!preview && (
            <Panel className="grid gap-4">
              <h2>Referência</h2>
              <p className="eyebrow">
                {item.anchor ?? "Página " + (item.page ?? item.index)}
              </p>
              <p className="whitespace-pre-wrap">{item.source_text}</p>
              {item.history?.map((h, i) => (
                <p key={i}>
                  {labels[h.action]} ·{" "}
                  {new Date(h.created_at).toLocaleDateString("pt-BR")} {h.note}
                </p>
              ))}
            </Panel>
          )}
          <Panel className="grid min-w-0 grid-cols-1 gap-4">
            <h2>
              <InlineMarkdown text={blind.stem ?? blind.title} />
            </h2>
            {blind.body && (
              <div className="min-w-0 text-base md:text-lg">
                <StudyMarkdown text={blind.body} title={blind.title} />
              </div>
            )}
            <form
              className="grid gap-4"
              onSubmit={(e) => {
                e.preventDefault();
                decide(
                  (
                    (e.nativeEvent as SubmitEvent)
                      .submitter as HTMLButtonElement
                  ).value,
                  new FormData(e.currentTarget),
                );
              }}
            >
              {blind.options?.map((t, i) => (
                <div key={i} className="grid gap-2 border-t border-line pt-4">
                  <p>
                    {String.fromCharCode(65 + i)} · <InlineMarkdown text={t} />
                  </p>
                  {review && <Scores i={i} />}
                  {!preview && item.content?.options && (
                    <>
                      <b>
                        Proposta {item.content.options[i]?.score}{" "}
                        {item.ranking?.length
                          ? "· Revisão " + item.ranking[i]
                          : ""}
                      </b>
                      <p>
                        <InlineMarkdown
                          text={item.content.options[i]?.rationale}
                        />
                      </p>
                    </>
                  )}
                </div>
              ))}
              {!preview && item.content?.explanation && (
                <StudyMarkdown text={item.content.explanation} />
              )}
              {review && (
                <Button variant="primary" value="rank" type="submit">
                  Registrar e comparar
                </Button>
              )}
              {(judging ||
                (!preview && admin && item.state === "published")) && (
                <label>
                  Parecer
                  <textarea name="note" required />
                </label>
              )}
              {judging && (
                <>
                  {item.state === "compared" && item.assigned && (
                    <Button variant="primary" type="submit" value="approve">
                      Aprovar
                    </Button>
                  )}
                  {item.state === "disputed" && admin && !item.assigned && (
                    <Button variant="primary" type="submit" value="arbitrate">
                      Arbitrar a favor da proposta
                    </Button>
                  )}
                  <Button type="submit" value="reject">
                    Devolver para correção
                  </Button>
                </>
              )}
              {!preview && admin && !item.mine && item.state === "approved" && (
                <>
                  <label>
                    <input type="checkbox" required name="confirmed" /> Conferi
                    a autorização e o parecer.
                  </label>
                  <Button variant="primary" type="submit" value="publish">
                    Confirmar publicação
                  </Button>
                </>
              )}
              {!preview && admin && item.state === "published" && (
                <Button type="submit" value="withdraw">
                  Retirar da seleção
                </Button>
              )}
              {notice}
            </form>
          </Panel>
        </div>
      </>
    );
  }
  if (tab === "Fontes")
    return (
      <>
        <Upload command={command} refresh={refresh} />
        <div className="studio-cols">
          <Panel className="grid gap-4">
            <h2>Lotes de importação</h2>
            {!view.batches.length && <p>Nenhum lote nesta página.</p>}
            {view.batches.map((b) => (
              <div key={b.id} className="grid gap-2 border-t border-line pt-4">
                <strong>{b.path}</strong>
                <p>
                  {labels[b.state]} · {b.count} registros · {b.errors} problemas
                </p>
                {b.released ? (
                  <Badge>Fonte conferida</Badge>
                ) : (
                  admin &&
                  ["ready", "partial"].includes(b.state) && (
                    <Button
                      disabled={busy}
                      onClick={() => {
                        if (
                          confirm(
                            "Conferiu os direitos de uso, o conteúdo e as referências?",
                          )
                        )
                          void run(async () => {
                            await command("release", {
                              id: b.id,
                              confirmed: true,
                            });
                            refresh();
                          });
                      }}
                    >
                      Liberar fonte
                    </Button>
                  )
                )}
                <Button
                  onClick={() =>
                    run(async () => {
                      const r = await command<{
                        error: string;
                        errors: { position: number; error: string }[];
                      }>("report", { id: b.id });
                      setReport(
                        r.error ||
                          r.errors
                            .map(
                              (v) => "Registro " + v.position + " · " + v.error,
                            )
                            .join(", ") ||
                          "Sem problemas registrados.",
                      );
                    })
                  }
                >
                  Ver relatório
                </Button>
                {!["ready", "partial"].includes(b.state) && (
                  <Button
                    onClick={() =>
                      run(async () => {
                        await command("retry", { id: b.id });
                        refresh();
                      })
                    }
                  >
                    Retomar lote
                  </Button>
                )}
              </div>
            ))}
            {report && <p role="status">{report}</p>}
            {notice}
          </Panel>
          <Panel className="grid gap-3">
            <h2>Inventário</h2>
            {view.sources.map((s) => (
              <Button
                key={s.id}
                className="justify-start text-left"
                onClick={() => read(s.id)}
              >
                {s.path} · {s.label}
              </Button>
            ))}
            {doc && (
              <>
                <StudyMarkdown text={doc.body ?? doc.data?.stem ?? ""} />
                <p>
                  {doc.anchor ?? doc.page_label}{" "}
                  {doc.confidence != null && " · OCR " + doc.confidence + "%"}{" "}
                  {doc.figures?.length ? doc.figures.length + " figuras" : ""}
                </p>
                {doc.kind !== "image" && (
                  <Button
                    variant="primary"
                    onClick={() => {
                      setQuestion(doc.kind === "question");
                      setEdit(true);
                    }}
                  >
                    Usar no editor
                  </Button>
                )}
              </>
            )}
          </Panel>
        </div>
      </>
    );
  return (
    <Panel className="grid gap-4">
      <h2>Fila editorial</h2>
      {notice}
      {!view.tasks.length && (
        <p>
          Nenhum item nesta página. Atualize após o envio de uma nova versão.
        </p>
      )}
      {view.tasks.map((t) => (
        <button
          key={t.id}
          className="grid gap-2 rounded-xl border border-line p-4 text-left hover:bg-raised"
          onClick={() => perform("item", { id: t.id })}
        >
          <span className="eyebrow">
            {t.kind === "lesson" ? "Aula" : "Questão"} · v{t.revision} ·{" "}
            {labels[t.state]}
          </span>
          <InlineMarkdown text={t.title} />
        </button>
      ))}
    </Panel>
  );
}
function Upload({
  command,
  refresh,
}: {
  command: Command;
  refresh: () => void;
}) {
  const [sample, setSample] = useState<{
    path: string;
    file: string;
    counts: Record<string, number>;
    sample: string[];
  }>();
  const { run, busy, notice } = useAction();
  return (
    <Panel className="grid gap-3">
      <h2>Importar fonte local</h2>
      <p>
        Até 1,5 MB na interface. Para lotes maiores use o comando local. A
        importação cria rascunhos privados.
      </p>
      <input
        type="file"
        aria-label="Arquivo autorizado"
        disabled={busy}
        onChange={(e) => {
          setSample(undefined);
          const file = e.target.files?.[0];
          if (!file) return;
          void run(async () => {
            if (file.size > 1500000) {
              setSample({
                path: file.name,
                file: "",
                counts: {},
                sample: ["Arquivo acima de 1,5 MB. Use o comando local."],
              });
              return;
            }
            const bytes = new Uint8Array(await file.arrayBuffer());
            let binary = "";
            for (let i = 0; i < bytes.length; i += 8192)
              binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
            const doc = { path: file.name, file: btoa(binary) };
            setSample({
              ...doc,
              ...(await command<{
                counts: Record<string, number>;
                sample: string[];
              }>("simulate", doc)),
            });
          });
        }}
      />
      {busy && <p role="status">Processando fonte…</p>}
      {notice}
      {sample && (
        <>
          <h3>Prévia · {sample.path}</h3>
          <p>
            {Object.entries(sample.counts)
              .map(([k, n]) => k + " · " + n)
              .join(" / ")}
          </p>
          {sample.sample.map((v, i) => (
            <p key={i}>{v}</p>
          ))}
          {sample.file && (
            <Button
              variant="primary"
              disabled={busy}
              onClick={() =>
                run(async () => {
                  await command("import", {
                    path: sample.path,
                    file: sample.file,
                    confirmed: true,
                  });
                  refresh();
                })
              }
            >
              Confirmar importação
            </Button>
          )}
        </>
      )}
    </Panel>
  );
}
