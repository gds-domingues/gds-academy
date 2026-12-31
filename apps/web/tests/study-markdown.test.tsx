import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { StudyMarkdown, InlineMarkdown } from "@/components/study-markdown";
import { Reader } from "@/features/study/reader";
import { Studio } from "@/studio/studio";
import { api } from "@/lib/api";

afterEach(() => vi.restoreAllMocks());

it("mantém as quebras de linha do material importado", () => {
  const { container } = render(
    <StudyMarkdown text={"> **Lembrete**\n> Guarde o registro."} />,
  );
  expect(container.querySelector("blockquote strong + br")).toBeInTheDocument();
});

it("preserva a estrutura de leitura, inclusive tabelas e código", () => {
  const { container } = render(
    <StudyMarkdown
      text={[
        "# Controle",
        "",
        "**Avalie** a *origem* e ~~descarte~~.",
        "",
        "- Primeiro",
        "  - Interno",
        "- Segundo",
        "",
        "1. Verifique",
        "2. Registre",
        "",
        "| Campo | Valor |",
        "| --- | --- |",
        "| Área | TI |",
        "",
        "```text",
        "[[arquivo]] ==literal== <br>",
        "```",
      ].join("\r\n")}
    />,
  );
  expect(screen.getByRole("heading", { level: 3 })).toHaveTextContent(
    "Controle",
  );
  expect(container.querySelector("strong")).toHaveTextContent("Avalie");
  expect(container.querySelector("em")).toHaveTextContent("origem");
  expect(container.querySelector("del")).toHaveTextContent("descarte");
  expect(container.querySelector("ul ul li")).toHaveTextContent("Interno");
  expect(container.querySelectorAll("ol li")).toHaveLength(2);
  expect(screen.getByRole("columnheader", { name: "Campo" })).toBeVisible();
  expect(screen.getByRole("cell", { name: "TI" })).toBeVisible();
  expect(container.querySelector("pre code")).toHaveTextContent(
    "[[arquivo]] ==literal== <br>",
  );
});

it("exibe notas do Obsidian sem metadados nem caminhos locais", () => {
  const { container } = render(
    <StudyMarkdown
      text={
        "---\nauthor: teste\n---\n\n> [!tip]\n> Leia [[a/b|as notas]] e ==revise==.\n\nA<br>B\n\n![[imagens/exemplo.png]]"
      }
    />,
  );
  expect(container.querySelector("blockquote strong")).toHaveTextContent(
    "Dica",
  );
  expect(container.querySelector("blockquote mark")).toHaveTextContent(
    "revise",
  );
  expect(container).toHaveTextContent("as notas");
  expect(container.querySelector("p > br")).toBeInTheDocument();
  expect(container).toHaveTextContent("exemplo.png");
  expect(container.textContent).not.toMatch(/author|\[\[|imagens\//);
});

it("mantém fontes e URLs inertes, inclusive na linha de uma alternativa", () => {
  const text =
    '[guia](https://example.org) ![Figura](https://example.org/a.png) [ruim](javascript:alert(1))\n\n<img src="https://example.org/b" onerror="alert(1)">\n\n<script>alert(2)</script>';
  const { container } = render(
    <>
      <StudyMarkdown text={text} />
      <label>
        <InlineMarkdown text={text} />
      </label>
    </>,
  );
  expect(container).toHaveTextContent("Figura");
  expect(container).toHaveTextContent("guia");
  expect(
    container.querySelector("a,img,script,iframe,object,style,[src],[href]"),
  ).toBeNull();
  expect(container.querySelector("label p")).toBeNull();
});

it("o leitor evita o título duplicado e salva a posição ao trocar de seção", async () => {
  vi.spyOn(api, "lessons_retrieve").mockResolvedValue({
    title: "Aula",
    id: "abc",
    summary: "",
    position: 1,
    estimated_minutes: 5,
    chapter_id: "c",
    reading: { position: 1, completed: false, revision: 0 },
    images: [],
    sections: [
      {
        id: "a",
        position: 1,
        anchor: "inicio",
        title: "Início",
        body: "# **Início**\n\nLeia **agora**.",
      },
      {
        id: "b",
        position: 2,
        anchor: "fim",
        title: "Fim",
        body: "- Confira o registro",
      },
    ],
  });
  vi.spyOn(api, "notes_list").mockResolvedValue({
    count: 0,
    results: [],
    next: null,
    previous: null,
  });
  const save = vi
    .spyOn(api, "reading_save")
    .mockResolvedValue({ position: 2, completed: false, revision: 1 });
  render(<Reader id="abc" anchor={null} />);
  expect((await screen.findByText("agora")).tagName).toBe("STRONG");
  expect(screen.getAllByRole("heading", { name: "Início" })).toHaveLength(1);
  fireEvent.click(screen.getByRole("button", { name: "Próxima seção" }));
  expect(await screen.findByRole("listitem")).toHaveTextContent(
    "Confira o registro",
  );
  expect(save).toHaveBeenCalledWith("abc", {
    position: 2,
    completed: false,
    revision: 0,
  });
  expect(screen.getByRole("heading", { name: "Fim" })).toHaveFocus();
});

it("recupera seção removida, navega por posições reais e pagina notas sem duplicar", async () => {
  vi.spyOn(api, "lessons_retrieve").mockResolvedValue({
    title: "Aula", id: "abc", summary: "", position: 1, estimated_minutes: 5,
    chapter_id: "c", reading: { position: 3, completed: false, revision: 1 },
    images: [],
    sections: [
      { id: "a", position: 2, anchor: "a", title: "Parte A", body: "Texto inicial" },
      { id: "b", position: 5, anchor: "b", title: "Parte B", body: "Texto final" },
    ],
  });
  const item = { id: "n", text: "Minha nota", lesson: "abc", position: 2, created_at: "" };
  vi.spyOn(api, "notes_list")
    .mockResolvedValueOnce({ count: 2, next: "?page=2", previous: null, results: [item] })
    .mockResolvedValueOnce({ count: 2, next: null, previous: null,
      results: [item, { ...item, id: "old", text: "Nota antiga" }] });
  const save = vi.spyOn(api, "reading_save")
    .mockResolvedValue({ position: 5, completed: false, revision: 2 });
  render(<Reader id="abc" anchor={null} />);
  expect(await screen.findByText("Texto inicial")).toBeVisible();
  fireEvent.click(screen.getByText("Carregar notas anteriores"));
  expect(await screen.findByText("Nota antiga")).toBeVisible();
  expect(screen.getAllByText("Minha nota")).toHaveLength(1);
  fireEvent.click(screen.getByText("Próxima seção"));
  expect(await screen.findByText("Texto final")).toBeVisible();
  expect(save).toHaveBeenCalledWith("abc", { position: 5, completed: false, revision: 1 });
});

it("a prévia do aluno no Studio usa a mesma formatação e oculta a fonte", async () => {
  vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  vi.spyOn(api, "studio_list").mockResolvedValue({
    result: {
      role: "reviewer",
      collections: [{ id: "colecao", title: "Exemplo", writable: true }],
    },
  });
  const item = {
    id: "id",
    revision: 1,
    title: "Aula teste",
    state: "review",
    kind: "lesson",
  };
  vi.spyOn(api, "studio_command")
    .mockResolvedValueOnce({ result: { tasks: [item], total: 1 } })
    .mockResolvedValueOnce({
      result: {
        ...item,
        blind: { title: item.title, body: "## Aula teste\n\n- **Evidência**" },
        source_text: "Referência reservada",
        mine: false,
      },
    });
  render(<Studio />);
  fireEvent.click(await screen.findByText("Aula teste"));
  fireEvent.click(await screen.findByText("Prévia do aluno"));
  expect(screen.queryByText("Referência reservada")).toBeNull();
  expect(
    screen.getByRole("listitem").querySelector("strong"),
  ).toHaveTextContent("Evidência");
  expect(screen.getAllByRole("heading", { name: "Aula teste" })).toHaveLength(
    1,
  );
});
