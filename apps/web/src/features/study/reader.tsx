"use client";
import { InlineMarkdown, StudyMarkdown } from "@/components/study-markdown";
import { useState } from "react";
import Image from "next/image";
import { api, type Lesson, type Note } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { Go, Heading, Load, field, useAction } from "./shared";

export function Reader({ id, anchor }: { id: string; anchor: string | null }) {
  return (
    <Load
      load={() =>
        Promise.all([
          api.lessons_retrieve(id),
          api.notes_list({ lesson: id, page_size: 100 }),
        ])
      }
    >
      {([lesson, notes]) => (
        <LessonBody lesson={lesson} initial={notes.results} hasMore={!!notes.next} anchor={anchor} />
      )}
    </Load>
  );
}
function LessonBody({
  lesson,
  initial,
  hasMore,
  anchor,
}: {
  lesson: Lesson;
  initial: Note[];
  hasMore: boolean;
  anchor: string | null;
}) {
  const [reading, setReading] = useState(lesson.reading);
  const [visible, setVisible] = useState(
    lesson.sections.find((s) => s.anchor === anchor)?.position ??
      (lesson.sections.some((s) => s.position === reading.position)
        ? reading.position : lesson.sections[0]?.position ?? 1),
  );
  const [notes, setNotes] = useState(initial);
  const [nextPage, setNextPage] = useState(hasMore ? 2 : null);
  const [note, setNote] = useState("");
  const [status, setStatus] = useState("");
  const { run, busy, notice } = useAction();
  const section = lesson.sections.find((s) => s.position === visible);
  if (!section) return <Go href="/trilha">Voltar à trilha</Go>;
  function move(position: number, completed = false) {
    void run(async () => {
      const result = await api.reading_save(lesson.id, {
        position,
        completed,
        revision: reading.revision,
      });
      setReading(result);
      setVisible(position);
      setStatus(completed ? "Lição concluída." : "Posição salva.");
      document.getElementById("leitura")?.focus();
    });
  }
  const index = lesson.sections.indexOf(section);
  const previous = lesson.sections[index - 1];
  const next = lesson.sections[index + 1];
  const end = !next;
  return (
    <>
      <Heading
        label={
          "Lição " + lesson.position + " · " + lesson.estimated_minutes + " min"
        }
      >
        <InlineMarkdown text={lesson.title} />
      </Heading>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.85fr)_minmax(250px,1fr)]">
        <Panel className="reading-window grid min-w-0 grid-cols-1 gap-5">
          {lesson.sections.length > 1 && (
            <div className="flex flex-wrap gap-2" aria-label="Seções">
              {lesson.sections.map((s) => (
                <Button
                  key={s.id}
                  variant={s.position === visible ? "primary" : "secondary"}
                  aria-label={s.title}
                  aria-pressed={s.position === visible}
                  disabled={busy || !!note.trim()}
                  onClick={() => move(s.position)}
                >
                  {s.position}
                </Button>
              ))}
            </div>
          )}
          <h2
            id="leitura"
            tabIndex={-1}
            className={section.title === lesson.title ? "sr-only" : undefined}
          >
            <InlineMarkdown text={section.title} />
          </h2>
          <div className="min-w-0 text-base md:text-lg">
            <StudyMarkdown text={section.body} title={section.title} />
          </div>
          {lesson.images
            .filter((img) =>
              img.section_anchor === section.anchor ||
              (img.section_anchor === null && section.id === lesson.sections[0]?.id)
            )
            .map((img) => (
              <figure key={img.id}>
                <Image
                  src={api.lesson_illustration(img.id)}
                  unoptimized
                  alt={img.alt_text}
                  width={640}
                  height={324}
                  className="w-full rounded-xl"
                />
                <figcaption className="mt-2 text-sm text-muted">
                  {img.caption}
                  {img.page_index != null && (img.caption ? " · " : "") + "pág. " + img.page_index}
                </figcaption>
              </figure>
            ))}
          <div role="status" className="text-sm text-action">
            {busy ? "Salvando…" : status}
          </div>
          {notice}
          <div className="flex flex-wrap justify-between gap-2">
            <Button
              disabled={busy || !previous || !!note.trim()}
              onClick={() => previous && move(previous.position)}
            >
              Anterior
            </Button>
            {end && reading.completed ? (
              <Go href="/trilha" primary>
                Continuar na trilha
              </Go>
            ) : (
              <Button
                variant="primary"
                disabled={busy || !!note.trim()}
                onClick={() => move(next?.position ?? visible, end)}
              >
                {end ? "Concluir lição" : "Próxima seção"}
              </Button>
            )}
          </div>
        </Panel>
        <Panel className="notes-window grid gap-4">
          <h2>Notas privadas</h2>
          <label>
            Nota da seção {visible}
            <textarea
              readOnly={busy}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              maxLength={4000}
              rows={4}
              className={field}
              placeholder="O que vale lembrar?"
            />
          </label>
          {note.trim() && (
            <p className="text-sm text-muted">
              Salve ou limpe a nota antes de mudar de seção.
            </p>
          )}
          <Button
            disabled={!note.trim() || busy}
            onClick={() =>
              run(async () => {
                const saved = await api.notes_create({
                  lesson: lesson.id,
                  position: visible,
                  text: note,
                });
                setNotes([saved, ...notes]);
                setNote("");
                setStatus("Nota salva.");
              })
            }
          >
            Salvar nota
          </Button>
          {notes.map((n) => (
            <div className="border-t border-line pt-3" key={n.id}>
              <p className="eyebrow">Seção {n.position}</p>
              <p className="mt-2 whitespace-pre-wrap">{n.text}</p>
            </div>
          ))}
          {nextPage && (
            <Button disabled={busy} onClick={() => run(async () => {
              const page = await api.notes_list({ lesson: lesson.id, page_size: 100, page: nextPage });
              setNotes((prev) => {
                const ids = new Set(prev.map((item) => item.id));
                return [...prev, ...page.results.filter((item) => !ids.has(item.id))];
              });
              setNextPage(page.next ? nextPage + 1 : null);
            })}>Carregar notas anteriores</Button>
          )}
        </Panel>
      </div>
      <Go href="/trilha">Voltar à trilha</Go>
    </>
  );
}
