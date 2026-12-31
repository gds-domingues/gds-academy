import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { DEMO_QUESTIONS, TOTAL_QUESTIONS } from "@/lib/demo/questions";
import { renderApp } from "./helpers";

const Q20_STEM = "Uma analista da Aurora só precisa consultar relatórios. Qual perfil atende à tarefa?";
const Q19_STEM = "Qual combinação é um exemplo de autenticação multifator?";
const Q18_STEM = "Qual registro ajuda a auditar quem acessou um sistema?";

function stemElement() {
  return document.getElementById("arena-stem");
}

describe("Arena", () => {
  it("abre na questão 20 com 19 salvas, 5 alternativas e nenhum gabarito no cliente", () => {
    renderApp("/arena");

    expect(
      screen.getByRole("heading", { level: 1, name: "Questão 20 de 20" }),
    ).toBeInTheDocument();
    expect(screen.getByText(Q20_STEM)).toBeInTheDocument();
    expect(screen.getByText("19 respondidas · 1 em branco")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("19 respostas salvas");

    const radios = screen.getAllByRole("radio");
    expect(radios).toHaveLength(5);
    expect(radios.map((radio) => radio.textContent?.replace(/^[A-E]/, "").trim())).toEqual([
      "Leitor",
      "Editor",
      "Administrador",
      "Proprietário",
      "Publicador",
    ]);
    for (const radio of radios) expect(radio).not.toBeChecked();

    expect(screen.getByRole("button", { name: "Conferir" })).toBeEnabled();
    expect(screen.queryByText("Resposta ideal")).not.toBeInTheDocument();
    expect(
      screen.queryByText(/O perfil de leitor permite consultar relatórios/),
    ).not.toBeInTheDocument();

    expect(TOTAL_QUESTIONS).toBe(20);
    expect(DEMO_QUESTIONS).toHaveLength(20);
    for (const question of DEMO_QUESTIONS) {
      expect(Object.keys(question).sort()).toEqual(["options", "slot", "stem", "themeKey"]);
      expect(question.options).toHaveLength(5);
      for (const option of question.options) {
        expect(Object.keys(option).sort()).toEqual(["id", "text"]);
      }
    }
  });

  it("salva a seleção, mostra Salvando…/Salvo e limpa a confiança ao clicar de novo", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    const editor = screen.getByRole("radio", { name: "Editor" });
    await user.click(editor);

    expect(editor).toBeChecked();
    expect(screen.getByRole("status")).toHaveTextContent("Salvando…");
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Salvo"), {
      timeout: 1500,
    });

    const stored = JSON.parse(window.localStorage.getItem("gds-demo-v1") ?? "{}") as {
      answers?: Record<string, { selected: string | null }>;
    };
    expect(stored.answers?.["20"]?.selected).toBe("b");

    const confidence = screen.getByRole("group", { name: "Confiança (opcional)" });
    const sure = within(confidence).getByRole("button", { name: "Certeza" });
    await user.click(sure);
    expect(sure).toHaveAttribute("aria-pressed", "true");
    await user.click(sure);
    expect(sure).toHaveAttribute("aria-pressed", "false");

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Salvo"), {
      timeout: 1500,
    });
  });

  it("navega entre alternativas com as setas do RadioGroup", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    const radios = screen.getAllByRole("radio");
    radios[0]?.focus();
    expect(radios[0]).toHaveFocus();

    await user.keyboard("{ArrowDown}");

    expect(radios[1]).toHaveFocus();
    expect(radios[1]).toBeChecked();
    expect(radios[0]).not.toBeChecked();

    await user.keyboard("{ArrowUp}");

    expect(radios[0]).toHaveFocus();
    expect(radios[0]).toBeChecked();
    expect(radios[1]).not.toBeChecked();

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Salvo"), {
      timeout: 1500,
    });
  });

  it("simula falha preservando a seleção e permite tentar novamente", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    const editor = screen.getByRole("radio", { name: "Editor" });
    await user.click(editor);
    await user.click(screen.getByRole("button", { name: "Simular falha" }));

    expect(screen.getByRole("status")).toHaveTextContent(
      "Falha ao salvar. Sua seleção foi preservada.",
    );
    expect(editor).toBeChecked();
    expect(screen.getByRole("button", { name: "Conferir" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Tentar novamente" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(
      screen.getByText("A seleção continua na tela. Restaure a conexão para conferir."),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Tentar novamente" }));

    expect(editor).toBeChecked();
    expect(screen.getByRole("button", { name: "Simular falha" })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
    expect(screen.getByRole("button", { name: "Conferir" })).toBeEnabled();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Salvo"), {
      timeout: 1500,
    });
  });

  it("marca e desmarca a questão para revisão refletindo no índice", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    const flag = screen.getByRole("button", { name: "Marcar para rever" });
    expect(flag).toHaveAttribute("aria-pressed", "false");
    expect(
      screen.getByRole("button", { name: "Questão 20, atual, em branco" }),
    ).toBeInTheDocument();

    await user.click(flag);

    expect(screen.getByRole("button", { name: "Desmarcar revisão" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(
      screen.getByRole("button", {
        name: "Questão 20, atual, em branco, marcada para revisão",
      }),
    ).toBeInTheDocument();
  });

  it("volta e avança questões movendo o foco para o enunciado", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    await user.click(screen.getByRole("button", { name: "Voltar" }));

    expect(
      screen.getByRole("heading", { level: 1, name: "Questão 19 de 20" }),
    ).toBeInTheDocument();
    expect(screen.getByText(Q19_STEM)).toBeInTheDocument();
    await waitFor(() => expect(stemElement()).toHaveFocus());
    const radiosQ19 = screen.getAllByRole("radio");
    expect(radiosQ19[0]).toBeChecked();

    await user.click(screen.getByRole("button", { name: "Próxima" }));

    expect(
      screen.getByRole("heading", { level: 1, name: "Questão 20 de 20" }),
    ).toBeInTheDocument();
    await waitFor(() => expect(stemElement()).toHaveFocus());
    for (const radio of screen.getAllByRole("radio")) expect(radio).not.toBeChecked();
  });

  it("abre o índice em diálogo no mobile e salta para a questão escolhida", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    await user.click(screen.getByRole("button", { name: "Abrir índice, questão 20 de 20" }));

    const dialog = await screen.findByRole("dialog", { name: "Índice de questões" });
    await user.click(within(dialog).getByRole("button", { name: "Questão 18, respondida" }));

    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    expect(
      screen.getByRole("heading", { level: 1, name: "Questão 18 de 20" }),
    ).toBeInTheDocument();
    expect(screen.getByText(Q18_STEM)).toBeInTheDocument();
    const radiosQ18 = screen.getAllByRole("radio");
    expect(radiosQ18[1]).toBeChecked();
    await waitFor(() => expect(stemElement()).toHaveFocus());
  });
});
