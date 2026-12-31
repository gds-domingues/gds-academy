"use client";
import { InlineMarkdown } from "@/components/study-markdown";

import { usePathname, useSearchParams, useRouter } from "next/navigation";
import { useState } from "react";
import dynamic from "next/dynamic";
import { ArrowRight, BookOpen, LockKeyhole, Monitor, Eye, EyeOff, Flag, Users, Briefcase, Headphones, FlaskConical, ClipboardList } from "lucide-react";
import {
  api,
  type SessionInfo,
  type ChapterSummary,
  type Edition,
  type Dashboard,
  type Study,
} from "@/lib/api";
import { useI18n } from "@/i18n/provider";
import { Button } from "@/components/ui/button";
import { Panel, Badge } from "@/components/ui/surface";
import { field, Go, Heading, Load, useAction, states, percent } from "./shared";
import "./study.css";

const loading = () => <p role="status">Carregando…</p>;
const Reader = dynamic(() => import("./reader").then((m) => m.Reader), { loading });
const Journey = dynamic(() => import("@/journey/journey").then((m) => m.Journey), { loading });
const Intelligence = dynamic(() => import("@/intelligence/report").then((m) => m.Intelligence), { loading });
const Labs = dynamic(() => import("@/labs/labs").then((m) => m.Labs), { loading });
const Tutor = dynamic(() => import("@/tutor/tutor").then((m) => m.Tutor), { loading });
const Career = dynamic(() => import("@/career/career").then((m) => m.Career), { loading });
const Community = dynamic(() => import("@/community/community").then((m) => m.Community), { loading });
const Organizations = dynamic(() => import("@/organizations/organizations").then((m) => m.Organizations), { loading });
const Exams = dynamic(() => import("@/exams/exams").then((m) => m.Exams), { loading });
const Exam = dynamic(() => import("./exam").then((m) => m.Exam), { loading });
const Review = dynamic(() => import("./exam").then((m) => m.Review), { loading });

function SignIn({ demo }: { demo: boolean }) {
  const { run, busy, notice } = useAction();
  const [showPassword, setShowPassword] = useState(false);
  return (
    <div className="entry">
      <div className="intro">
        <div className="skyline" aria-hidden="true" />
        <div className="intro-copy">
          <h1 tabIndex={-1}>Segurança da <em>informação</em></h1>
          <p>Estude por capítulos, pratique com situações do dia a dia e descubra o que revisar.</p>
        </div>
      </div>
      <Panel className="login grid gap-5 self-center">
        <div className="title-bar" aria-hidden="true"><Monitor size={16}/> GDS Academy <i /></div>
        <h2>Entrar na plataforma</h2>
        <form
          className="grid gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            void run(async () => {
              await api.auth_login({
                username: String(form.get("username")),
                password: String(form.get("password")),
              });
              location.replace("/");
            });
          }}
        >
          <label>
            Usuário
            <input
              className={field}
              name="username"
              autoComplete="username"
              required
            />
          </label>
          <div>
            <label htmlFor="password">Senha</label>
            <div className="password">
              <input
                type={showPassword ? "text" : "password"}
                className={field}
                name="password"
                id="password"
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                aria-label={showPassword ? "Ocultar senha" : "Mostrar senha"}
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>
          <Button variant="primary" type="submit" disabled={busy}>
            {busy ? "Aguarde…" : "Entrar"} <ArrowRight size={18} />
          </Button>
        </form>
        {notice}
        {demo && (
          <div className="grid gap-3 border-t border-line pt-5">
            <span className="eyebrow">Demonstração · Cooperativa Ipê</span>
            <p className="text-sm text-muted">
              Para uma sessão temporária, explore duas missões da cooperativa Ipê. O curso Security+ usa o login da edição de testes.
            </p>
            <Button
              disabled={busy}
              onClick={() =>
                run(async () => {
                  await api.demo_enter();
                  location.replace("/");
                })
              }
            >
              Explorar demonstração
            </Button>
          </div>
        )}
      </Panel>
    </div>
  );
}

function Account({ session }: { session: SessionInfo }) {
  const { run, busy, notice } = useAction();
  return (
    <>
      <div className="account flex flex-wrap items-center gap-2">
        <Badge>
          {session.demo ? "Demonstração · Dados fictícios" : "Área do aluno"}
        </Badge>
        <Go href="/instituicao">Instituição</Go>
        {!session.guest && (
          <Load load={api.me_retrieve}>
            {(me) =>
              me.roles.some((role) =>
                ["author", "reviewer", "admin"].includes(role),
              ) ? (
                <Go href="/studio">Content Studio</Go>
              ) : null
            }
          </Load>
        )}
        <Button
          size="sm"
          variant="ghost"
          disabled={busy}
          onClick={() =>
            run(async () => {
              if (session.guest) {
                if (
                  !confirm(
                    "Apagar sua sessão de visitante, incluindo notas e resultados?",
                  )
                )
                  return;
                await api.demo_reset();
              } else await api.auth_logout();
              location.replace("/");
            })
          }
        >
          {session.guest ? "Apagar demonstração e sair" : "Sair"}
        </Button>
      </div>
      {notice}
    </>
  );
}

async function catalog(edition: string, home: boolean) {
  const [courses, dash] = await Promise.all([
    api.courses_list({ page_size: 100 }),
    home ? api.me_dashboard() : null,
  ]);
  const editions = courses.results.flatMap((c) => c.editions);
  const current =
    editions.find((e) => e.id === edition) ??
    editions.find((e) => e.enrolled && e.book.slug === "security-plus-lab") ??
    editions.find(
      (e) => e.enrolled && e.book.slug === "seguranca-mais-guia-demo",
    ) ??
    editions.find((e) => e.enrolled) ??
    editions.find((e) => e.book.slug === "seguranca-mais-guia-demo") ??
    editions[0];
  const chapters = current?.enrolled
    ? (await api.edition_chapters_list(current.id, { page_size: 100 })).results
    : [];
  const unlocked = chapters.filter((c) => !c.locked);
  const studies: Record<string, Study> = {};
  // Uma edição longa não deve disparar todas as leituras ao mesmo tempo.
  let next = 0;
  async function loadNext() {
    while (next < unlocked.length) {
      const chapter = unlocked[next++];
      if (!chapter) break;
      studies[chapter.id] = await api.chapter_study(chapter.id);
    }
  }
  await Promise.all(Array.from({ length: Math.min(4, unlocked.length) }, loadNext));
  return {
    dash,
    editions,
    current,
    chapters,
    studies,
  };
}
function StudyCard({
  chapter: c,
  study: s,
}: {
  chapter: ChapterSummary;
  study?: Study;
}) {
  const router = useRouter();
  const { busy, run, notice } = useAction();
  return (
    <Panel className="grid content-start gap-4">
      <div className="flex items-center justify-between gap-2">
        <span className="eyebrow">Capítulo {c.position}</span>
        <Badge>
          {c.locked
            ? "Bloqueado"
            : s?.passed
              ? "Concluído"
              : s?.active
                ? "Prova em curso"
                : "Disponível"}
        </Badge>
      </div>
      <h2><InlineMarkdown text={c.title} /></h2>
      <p className="text-muted">
        <InlineMarkdown text={c.summary} />
      </p>
      {c.locked ? (
        <p className="flex gap-3 text-muted">
          <LockKeyhole aria-hidden size={20} />
          Passe de 80% no capítulo anterior para abrir este conteúdo.
        </p>
      ) : (
        s && (
          <>
            <details>
              <summary>Objetivos do capítulo</summary>
              <ul className="my-3 grid list-disc gap-2 pl-5">
                {c.objectives.map((o) => (
                  <li key={o.id}>{o.title}</li>
                ))}
              </ul>
            </details>
            {s.lessons.map((l) => (
              <Go key={l.id} href={"/licao?id=" + l.id}>
                <BookOpen aria-hidden size={18} />
                <span className="flex-1 text-left">
                  <InlineMarkdown text={l.title} />
                </span>
                <span>
                  {l.reading.completed ? "✓" : l.estimated_minutes + " min"}
                </span>
              </Go>
            ))}
            {!s.lessons.length ? (
              <p>As lições desta edição ainda não estão disponíveis.</p>
            ) : (
              <>
                <p className="text-sm text-muted">
                  20 decisões · até 100 pontos por resposta. A média inclui
                  crédito parcial. Só avance com mais de 80%.
                </p>
                {s.active ? (
                  <Go primary href={"/arena?id=" + s.active}>
                    Retomar prova
                  </Go>
                ) : s.latest ? (
                  <Go primary href={"/resultado?id=" + s.latest}>
                    {s.passed ? "Ver resultado" : "Revisar e tentar novamente"}
                  </Go>
                ) : (
                  <Button
                    variant="primary"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        const attempt = await api.attempts_start(c.id);
                        router.push("/arena?id=" + attempt.id);
                      })
                    }
                  >
                    Iniciar prova
                  </Button>
                )}
                {notice}
              </>
            )}
          </>
        )
      )}
    </Panel>
  );
}

function Profile({ dash }: { dash: Dashboard }) {
  return (
    <Panel className="grid gap-3">
      <h2>Perfil de estudo</h2>
      <p>
        Nível {dash.level} · {dash.rank} · {dash.attempts} provas ·{" "}
        {dash.passed} aprovações
      </p>
      <p className="text-sm text-muted">
        Últimos 90 dias. A média inclui o crédito parcial da última resposta de
        cada família. A precisão conta apenas as escolhas ideais.
      </p>
      {dash.chapters
        .filter((c) => c.sample > 0)
        .map((c) => (
          <div key={c.chapter} className="grid gap-2 border-t border-line pt-3">
            <strong>
              {c.title} · {states[c.state]}
            </strong>
            <p>
              Média {percent(c.mean)} · Precisão {percent(c.precision)} ·{" "}
              {c.perfect} de {c.sample} ideais
            </p>
          </div>
        ))}
      {!dash.chapters.some((c) => c.sample > 0) && (
        <p>Ainda não há decisões avaliadas.</p>
      )}
    </Panel>
  );
}

function Home({
  dash,
  current,
  chapters,
  studies,
}: {
  dash: Dashboard;
  current: Edition;
  chapters: ChapterSummary[];
  studies: Record<string, Study>;
}) {
  const active =
    chapters.find((c) => studies[c.id]?.active) ??
    chapters.find((c) => !c.locked && !studies[c.id]?.passed);
  const study = active ? studies[active.id] : null;
  const lesson =
    study?.resume ?? study?.lessons.find((l) => !l.reading.completed)?.id;
  const target = study?.active
    ? "/arena?id=" + study.active
    : study?.latest
      ? "/resultado?id=" + study.latest
      : lesson
        ? "/licao?id=" + lesson
        : "/trilha?edition=" + current.id;
  return (
    <>
      <Heading label="Sua jornada">Início</Heading>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(240px,1fr)]">
        <section className="hero-panel relative isolate grid content-center gap-4 overflow-hidden rounded-2xl border border-line p-6 md:p-9">
          <div aria-hidden="true" className="skyline"/>
          <div className="hero-copy grid justify-items-start gap-4">
            <span className="eyebrow">{current.book.title}</span>
            <h2 className="text-3xl!"><InlineMarkdown text={active?.title ?? "Trilha concluída"} /></h2>
            <p className="text-muted">
              <InlineMarkdown text={active?.summary ??
                "Revise suas decisões e acompanhe as competências desenvolvidas."} />
            </p>
            <Go href={target} primary>
              {study?.active
                ? "Retomar prova"
                : study?.latest
                  ? "Revisar resultado"
                  : lesson
                    ? study?.resume
                      ? "Retomar leitura"
                      : "Estudar agora"
                    : "Ver trilha"}
              <ArrowRight size={18} />
            </Go>
          </div>
        </section>
        <Panel className="grid content-center gap-3">
          <span className="eyebrow">Nível {dash.level}</span>
          <h2>{dash.rank}</h2>
          <strong className="text-3xl text-xp">
            {dash.xp.toLocaleString("pt-BR")} XP
          </strong>
          <progress
            className="w-full accent-xp"
            value={dash.remaining ? dash.xp - 50 * dash.level * (dash.level - 1) : 100 * dash.level}
            max={100 * dash.level}
            aria-label="Progresso no nível"
          />
          <p className="text-sm text-muted">
            {dash.remaining
              ? dash.remaining + " XP para o próximo nível"
              : "Nível máximo"}
          </p>
        </Panel>
      </div>
      <nav
        aria-label="Atividades de estudo"
        className="activities"
      >
        <Go href="/jornada"><Flag size={18} aria-hidden/>Missões e revisão</Go>
        <Go href="/simulados"><ClipboardList size={18} aria-hidden/>Simulados</Go>

        <Go href="/comunidade"><Users size={18} aria-hidden/>Comunidade</Go>
        <Go href="/carreira"><Briefcase size={18} aria-hidden/>Carreira</Go>
        <Go href="/argus"><Headphones size={18} aria-hidden/>ARGUS</Go>
        <Go href="/laboratorios"><FlaskConical size={18} aria-hidden/>Laboratórios</Go>
      </nav>
      <div className="grid gap-5 md:grid-cols-2">
        <Panel className="grid content-start gap-3">
          <h2>Trilha de estudo</h2>
          {chapters.map((c) => (
            <p
              key={c.id}
              className="flex justify-between gap-3 border-t border-line pt-3"
            >
              <span><InlineMarkdown text={c.title} /></span>
              <span className="text-sm text-muted">
                {c.locked
                  ? "Bloqueado"
                  : studies[c.id]?.passed
                    ? "Concluído"
                    : studies[c.id]?.lessons.filter((l) => l.reading.completed)
                        .length +
                      " / " +
                      studies[c.id]?.lessons.length}
              </span>
            </p>
          ))}
          <Go href={"/trilha?edition=" + current.id}>Abrir trilha</Go>
        </Panel>
        <Panel className="grid content-start gap-3">
          <h2>Últimas provas</h2>
          {!dash.recent.length && (
            <p className="text-muted">
              Ao entregar sua primeira prova, você verá aqui a nota e as
              decisões comentadas.
            </p>
          )}
          {dash.recent.slice(0, 3).map((r) => (
            <Go key={r.id} href={"/resultado?id=" + r.id}>
              {r.title} · {percent(r.possible ? (100 * r.earned) / r.possible : null)}
            </Go>
          ))}
          <Go href="/mapa">Ver competências</Go>
          <Go href="/evolucao">Evolução e Galaxy</Go>
        </Panel>
      </div>
      <Profile dash={dash} />
    </>
  );
}

function Library({
  data,
  trail,
}: {
  data: Awaited<ReturnType<typeof catalog>>;
  trail: boolean;
}) {
  const router = useRouter();
  const { run, busy, notice } = useAction();
  const { current, chapters, studies, editions } = data;
  if (!current)
    return <Heading label="Biblioteca">Nenhuma edição disponível</Heading>;
  if (!trail && data.dash && current.enrolled) return <Home {...data} dash={data.dash} current={current} />;
  return (
    <>
      <Heading label="Trilha de estudo">{current.book.title}</Heading>
      {current.book.slug === "security-plus-lab" && (
        <Panel className="grid gap-3">
          <span className="eyebrow">Security+ · SY0-701 · Curso de demonstração</span>
          <h2>Da primeira decisão à gestão de riscos</h2>
          <p>5 capítulos · 20 aulas · 200 questões autorais. Estude os casos e supere 80% dos pontos em cada prova para avançar.</p>
          {current.enrolled && (
            <label className="grid gap-1">
              {chapters.filter((c) => studies[c.id]?.passed).length} de {chapters.length} capítulos concluídos
              <progress className="w-full accent-xp" max={chapters.length || 1}
                value={chapters.filter((c) => studies[c.id]?.passed).length} />
            </label>
          )}
          <p className="text-sm text-muted">Treinamento independente com situações fictícias. Use apenas dados de teste nesta instalação.</p>
        </Panel>
      )}
      <label>
        Escolha o livro
        <select
          className={field}
          value={current.id}
          onChange={(e) => router.push("/trilha?edition=" + e.target.value)}
        >
          {editions.map((e) => (
            <option key={e.id} value={e.id}>
              {e.book.title} · v{e.version}
            </option>
          ))}
        </select>
      </label>
      {!current.enrolled ? (
        <Button
          variant="primary"
          disabled={busy}
          onClick={() =>
            run(async () => {
              await api.enrollments_create({ edition: current.id });
              window.location.replace("/trilha?edition=" + current.id);
            })
          }
        >
          Matricular-se
        </Button>
      ) : (
        <div className="grid gap-5 lg:grid-cols-2">
          {chapters.map((c) => (
            <StudyCard key={c.id} chapter={c} study={studies[c.id]} />
          ))}
        </div>
      )}
      {notice}
    </>
  );
}

function Insights({ map }: { map: boolean }) {
  return (
    <Load
      load={async () =>
        map
          ? { kind: "map" as const, data: await Promise.all([
              api.me_skills({ page_size: 100 }), api.me_xp(), api.me_dashboard(),
            ]) }
          : { kind: "review" as const, data: await Promise.all([
              api.me_recommendations(), api.me_reviews({ page_size: 100 }),
            ]) }
      }
    >
      {(result) => (
        <>
          <Heading label="Desempenho">
            {map ? "Mapa de competências" : "Revisão"}
          </Heading>
          <Go href="/evolucao">Evolução e Galaxy</Go>
          {result.kind === "map" ? (
            <>
              <Profile dash={result.data[2]} />
              <p className="text-muted">
                Últimos 90 dias · uma resposta por família. É preciso observar
                pelo menos cinco famílias para classificar um objetivo.
              </p>
              <div className="grid gap-4 md:grid-cols-2">
                {result.data[0].results.map((s) => (
                  <Panel key={s.objective + s.chapter} className="grid gap-3">
                    <span className="eyebrow">
                      {s.code} · {states[s.state]}
                    </span>
                    <h2>{s.title}</h2>
                    <p>
                      {percent(s.mean)} de crédito · {s.sample} famílias ·{" "}
                      {s.perfect} ideais
                    </p>
                    <p className="text-muted">
                      Decisões com certeza e crédito parcial ou zero ·{" "}
                      {s.blind_spots}
                    </p>
                  </Panel>
                ))}
              </div>
              <details>
                <summary>Extrato de XP · {result.data[1].count} créditos</summary>
                {result.data[1].results.map((e, i) => (
                  <p className="py-2" key={e.created_at + "-" + i}>
                    {new Date(e.created_at).toLocaleDateString("pt-BR")} ·{" "}
                    {
                      (
                        {
                          lesson: "Lição",
                          daily: "Missão diária",
                          recovery: "Superação de lacuna",
                          recall: "Lote de cartões",
                          chapter: "Capítulo",
                          ideal: "Decisão ideal",
                          perfect: "Prova perfeita",
                          course: "Curso",
                        } as Record<string, string>
                      )[e.rule]
                    }{" "}
                    · +{e.delta} XP
                  </p>
                ))}
              </details>
            </>
          ) : (
            <>
              <Panel className="grid gap-3">
                <h2>Recomendações</h2>
                {result.data[0].results.length ? (
                  result.data[0].results.map((r) => (
                    <p key={r.objective + r.chapter}>
                      <strong>{r.title}</strong> · {r.reason}
                    </p>
                  ))
                ) : (
                  <p>Ainda não há respostas para analisar.</p>
                )}
              </Panel>
              <Panel className="grid gap-3">
                <h2>Histórico de provas</h2>
                {result.data[1].results.map((r) => (
                  <Go href={"/resultado?id=" + r.id} key={r.id}>
                    {new Date(r.finished_at).toLocaleDateString("pt-BR")} ·{" "}
                    {r.title} · {percent(r.possible ? (100 * r.earned) / r.possible : null)}
                  </Go>
                ))}
                {!result.data[1].count && <p>Nenhuma prova entregue.</p>}
              </Panel>
            </>
          )}
          <Go href="/trilha">Abrir trilha</Go>
        </>
      )}
    </Load>
  );
}

export function Academy() {
  const path = usePathname(),
    params = useSearchParams(),
    id = params.get("id") ?? "";
  const { locale } = useI18n();
  return (
    <div className="study" lang="pt-BR">
      {locale === "en" && (
        <p lang="en" className="text-sm text-muted">
          This pilot is available in Brazilian Portuguese. Your answers are
          preserved.
        </p>
      )}
      <Load key={JSON.stringify([path, id, params.get("edition"), params.get("section")])} load={api.session_info}>
        {(session) =>
          session.signed_in ? (
            <>
              <Account session={session} />
              {path === "/laboratorios" ? (
                <Labs />
              ) : path === "/argus" ? (
                <Tutor />
              ) : path === "/carreira" ? (
                <Career />
              ) : path === "/comunidade" ? (
                <Community />
              ) : path === "/instituicao" ? (
                <Organizations />
              ) : path === "/simulados" ? (
                <Exams />
              ) : path === "/evolucao" ? (
                <Intelligence />
              ) : path === "/jornada" ? (
                <Journey />
              ) : path === "/licao" && id ? (
                <Reader id={id} anchor={params.get("section")} />
              ) : path === "/resultado" && id ? (
                <Review id={id} />
              ) : ["/arena", "/conferencia"].includes(path) && id ? (
                <Exam
                  id={id}
                  conference={path === "/conferencia"}
                  initial={Number(params.get("slot"))}
                />
              ) : path === "/mapa" || path === "/revisao" ? (
                <Insights map={path === "/mapa"} />
              ) : (
                <Load load={() => catalog(params.get("edition") ?? "", path === "/")}>
                  {(data) => <Library data={data} trail={path !== "/"} />}
                </Load>
              )}
            </>
          ) : (
            <SignIn demo={session.demo} />
          )
        }
      </Load>
    </div>
  );
}
