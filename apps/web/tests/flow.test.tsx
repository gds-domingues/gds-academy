import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { navMock } from "../vitest.setup";
import { renderApp } from "./helpers";

type User = ReturnType<typeof userEvent.setup>;

async function openConferenceFromArena(user: User) {
  await user.click(screen.getByRole("button", { name: "Conferir" }));
  await screen.findByRole("heading", { level: 1, name: "Conferir respostas" });
  expect(navMock.getPath()).toBe("/conferencia");
}

async function confirmSubmit(user: User) {
  await user.click(screen.getByRole("button", { name: "Enviar exame" }));
  const dialog = await screen.findByRole("alertdialog", { name: "Enviar exame?" });
  await user.click(within(dialog).getByRole("button", { name: "Enviar exame" }));
  return dialog;
}

describe("fluxo de prova", () => {
  it("conferência exige confirmação com branco, bloqueia envio duplicado e mostra 80% em revisão", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    await user.click(screen.getByRole("button", { name: "Marcar para rever" }));
    await openConferenceFromArena(user);

    expect(screen.getByText("19 de 20 respondidas")).toBeInTheDocument();
    expect(screen.getByText("Em branco, vale zero")).toBeInTheDocument();

    const blanksRegion = screen.getByRole("region", { name: /Questões em branco/ });
    expect(within(blanksRegion).getByRole("button", { name: "Voltar à questão 20" })).toBeInTheDocument();
    const flaggedRegion = screen.getByRole("region", { name: /Marcadas para revisão/ });
    expect(within(flaggedRegion).getByRole("button", { name: "Voltar à questão 20" })).toBeInTheDocument();
    expect(screen.getAllByText("Marcada para revisão").length).toBeGreaterThan(0);

    await user.click(within(blanksRegion).getByRole("button", { name: "Voltar à questão 20" }));
    await waitFor(() => expect(navMock.getPath()).toBe("/arena"));
    expect(screen.getByRole("heading", { level: 1, name: "Questão 20 de 20" })).toBeInTheDocument();
    await waitFor(() => expect(document.getElementById("arena-stem")).toHaveFocus());

    await openConferenceFromArena(user);
    const submitTrigger = screen.getByRole("button", { name: "Enviar exame" });
    await user.click(submitTrigger);

    let dialog: HTMLElement = await screen.findByRole("alertdialog", { name: "Enviar exame?" });
    expect(within(dialog).getByText("19 de 20 respondidas")).toBeInTheDocument();
    expect(within(dialog).getByText("1 em branco")).toBeInTheDocument();
    const checkbox = within(dialog).getByRole("checkbox");
    expect(checkbox).not.toBeChecked();
    expect(within(dialog).getByRole("button", { name: "Enviar exame" })).toBeDisabled();

    await user.click(within(dialog).getByRole("button", { name: "Revisar respostas" }));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    await waitFor(() => expect(submitTrigger).toHaveFocus());

    await user.click(submitTrigger);
    dialog = await screen.findByRole("alertdialog", { name: "Enviar exame?" });
    await user.click(within(dialog).getByRole("checkbox"));
    expect(within(dialog).getByRole("button", { name: "Enviar exame" })).toBeEnabled();
    await user.click(within(dialog).getByRole("button", { name: "Enviar exame" }));

    const sending = await within(dialog).findByRole("button", { name: "Enviando…" });
    expect(sending).toBeDisabled();
    expect(within(dialog).getByRole("button", { name: "Revisar respostas" })).toBeDisabled();
    await user.click(sending);

    await screen.findByRole("heading", { level: 1, name: "Em revisão" });
    expect(navMock.getPath()).toBe("/resultado");

    expect(screen.getByText("1.400 de 2.000 pontos · 70% · Em revisão")).toBeInTheDocument();
    expect(
      screen.getByText("13 respostas ideais. Para avançar, supere 80%."),
    ).toBeInTheDocument();
    expect(screen.getByText("13 de 20 respostas ideais")).toBeInTheDocument();

    const objectives = screen.getByRole("region", { name: "Domínio por objetivo" });
    expect(within(objectives).getByText("Controle de acesso")).toBeInTheDocument();
    expect(within(objectives).getByText("70% · 13 de 20 questões")).toBeInTheDocument();
    expect(within(objectives).getByText("Resposta a incidentes")).toBeInTheDocument();
    expect(within(objectives).getByText("Ainda sem dados")).toBeInTheDocument();

    const xp = screen.getByRole("region", { name: "XP de atividade" });
    expect(within(xp).getByText("90 XP")).toBeInTheDocument();
    expect(within(xp).getByText("Separado da nota e do domínio por objetivo.")).toBeInTheDocument();

    const themes = screen.getByRole("region", { name: "Temas com mais erros" });
    expect(within(themes).getByText("Privilégio mínimo")).toBeInTheDocument();
    expect(within(themes).getByText("1 erro em 5 questões")).toBeInTheDocument();
    expect(within(themes).getByText("Revisão de permissões")).toBeInTheDocument();
    expect(within(themes).getByText("1 erro em 4 questões")).toBeInTheDocument();

    const sidebar = screen.getByRole("complementary");
    await user.click(within(sidebar).getByRole("link", { name: "Trilha" }));
    await waitFor(() => expect(navMock.getPath()).toBe("/trilha"));
    expect(within(sidebar).getByRole("link", { name: "Trilha" })).toHaveAttribute(
      "aria-current",
      "page",
    );

    const mission1 = screen.getByRole("region", { name: "01 · Identidade e acesso" });
    expect(within(mission1).getByText("Missão atual")).toBeInTheDocument();
    expect(
      within(mission1).getByText("Para avançar, supere 80%. Reveja o conteúdo e tente de novo."),
    ).toBeInTheDocument();
    expect(within(mission1).getByRole("button", { name: "Nova tentativa" })).toBeInTheDocument();
    const mission2 = screen.getByRole("region", { name: "02 · Resposta a incidentes" });
    expect(within(mission2).getByText("Bloqueada")).toBeInTheDocument();
    expect(
      within(mission2).getByText("Bloqueado até superar 80% na primeira prova"),
    ).toBeInTheDocument();

    await user.click(within(mission1).getByRole("button", { name: "Nova tentativa" }));
    await waitFor(() => expect(navMock.getPath()).toBe("/arena"));
    expect(screen.getByRole("heading", { level: 1, name: "Questão 20 de 20" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("19 respostas salvas");
    for (const radio of screen.getAllByRole("radio")) expect(radio).not.toBeChecked();
  });

  it("aprova com 81%, libera a missão 2 e reflete o resultado no mapa e no estado enviado", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    await user.click(screen.getByRole("radio", { name: "Leitor" }));
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Salvo"), {
      timeout: 1500,
    });
    await openConferenceFromArena(user);

    expect(screen.getByText("20 de 20 respondidas")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Questões em branco (0)" }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Enviar exame" }));
    const dialog = await screen.findByRole("alertdialog", { name: "Enviar exame?" });
    expect(within(dialog).queryByRole("checkbox")).not.toBeInTheDocument();
    const confirm = within(dialog).getByRole("button", { name: "Enviar exame" });
    expect(confirm).toBeEnabled();
    await user.click(confirm);

    await screen.findByRole("heading", { level: 1, name: "Aprovado" });
    expect(screen.getByText("1.620 de 2.000 pontos · 81% · Aprovado")).toBeInTheDocument();
    expect(
      screen.getByText("16 respostas ideais. O próximo capítulo está disponível."),
    ).toBeInTheDocument();

    const objectives = screen.getByRole("region", { name: "Domínio por objetivo" });
    expect(within(objectives).getByText("81% · 16 de 20 questões")).toBeInTheDocument();
    expect(within(objectives).getByText("Ainda sem dados")).toBeInTheDocument();

    const xp = screen.getByRole("region", { name: "XP de atividade" });
    expect(within(xp).getByText("180 XP")).toBeInTheDocument();

    const themes = screen.getByRole("region", { name: "Temas com mais erros" });
    expect(within(themes).getByText("Revisão de permissões")).toBeInTheDocument();
    expect(within(themes).queryByText("Privilégio mínimo")).not.toBeInTheDocument();

    const sidebar = screen.getByRole("complementary");
    await user.click(within(sidebar).getByRole("link", { name: "Trilha" }));
    await waitFor(() => expect(navMock.getPath()).toBe("/trilha"));

    const mission1 = screen.getByRole("region", { name: "01 · Identidade e acesso" });
    expect(within(mission1).getByText("Concluída")).toBeInTheDocument();
    expect(
      within(mission1).getByText("O próximo capítulo está disponível."),
    ).toBeInTheDocument();
    expect(within(mission1).getByRole("link", { name: "Ver resultado" })).toBeInTheDocument();
    expect(within(mission1).queryByRole("button", { name: "Nova tentativa" })).not.toBeInTheDocument();
    const mission2 = screen.getByRole("region", { name: "02 · Resposta a incidentes" });
    expect(within(mission2).getByText("Disponível")).toBeInTheDocument();
    expect(within(mission2).getByText("Próximo objetivo: Resposta a incidentes")).toBeInTheDocument();

    await user.click(within(sidebar).getByRole("link", { name: "Mapa" }));
    await screen.findByRole("heading", { level: 1, name: "Mapa de habilidades" });
    const performance = screen.getByRole("region", { name: "Desempenho" });
    expect(
      within(performance).getByText("81% · 16 de 20 questões · últimos 7 dias"),
    ).toBeInTheDocument();
    expect(within(performance).getByText("Ainda sem dados")).toBeInTheDocument();
    expect(within(performance).getByRole("link", { name: "Rever pontos fracos" })).toBeInTheDocument();

    act(() => {
      navMock.push("/arena");
    });
    await screen.findByRole("heading", { level: 1, name: "Prova enviada" });
    expect(
      screen.getByText(
        "As respostas desta tentativa estão fechadas. Consulte o resultado e a revisão comentada.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Nova tentativa" })).not.toBeInTheDocument();

    act(() => {
      navMock.push("/conferencia");
    });
    await screen.findByText("Esta prova já foi enviada.");
    expect(screen.getByRole("link", { name: "Ver resultado" })).toBeInTheDocument();
  });

  it("revisão revela a explicação sob demanda, registra mantendo o foco e chega a Revisão em dia", async () => {
    const user = userEvent.setup();
    renderApp("/arena");

    await user.click(screen.getByRole("radio", { name: "Editor" }));
    await openConferenceFromArena(user);
    await confirmSubmit(user);

    await screen.findByRole("heading", { level: 1, name: "Em revisão" });
    expect(screen.getByText("1.600 de 2.000 pontos · 80% · Em revisão")).toBeInTheDocument();
    expect(
      screen.getByText("16 respostas ideais. Para avançar, supere 80%."),
    ).toBeInTheDocument();
    expect(screen.getByText("16 de 20 respostas ideais")).toBeInTheDocument();
    const objectives = screen.getByRole("region", { name: "Domínio por objetivo" });
    expect(within(objectives).getByText("80% · 16 de 20 questões")).toBeInTheDocument();
    const xp = screen.getByRole("region", { name: "XP de atividade" });
    expect(within(xp).getByText("140 XP")).toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: "Rever controle de acesso" }));
    await screen.findByRole("heading", { level: 1, name: "Revisão comentada" });
    expect(navMock.getPath()).toBe("/revisao");
    expect(screen.getByText("2 revisões pendentes")).toBeInTheDocument();

    const leastCard = screen.getByRole("region", { name: "Privilégio mínimo" });
    const permissionsCard = screen.getByRole("region", { name: "Revisão de permissões" });

    expect(within(leastCard).getByText("Sua resposta: Editor")).toBeInTheDocument();
    expect(within(leastCard).getByText("Vale rever este ponto")).toBeInTheDocument();
    expect(
      within(leastCard).queryByText(/O perfil de leitor permite consultar relatórios/),
    ).not.toBeInTheDocument();

    await user.click(within(leastCard).getByRole("button", { name: "Revelar explicação" }));

    expect(
      within(leastCard).getByText(/O perfil de leitor permite consultar relatórios/),
    ).toBeInTheDocument();
    expect(within(leastCard).getByText("Resposta ideal: Leitor")).toBeInTheDocument();
    expect(within(leastCard).getByText("Fonte · Missão 01, seção 1")).toBeInTheDocument();
    expect(
      within(leastCard).getByRole("button", { name: "Ocultar explicação" }),
    ).toBeInTheDocument();

    await user.click(within(leastCard).getByRole("button", { name: "Registrar revisão" }));

    const registeredFirst = within(leastCard).getByRole("button", { name: "Revisão registrada" });
    expect(registeredFirst).toHaveFocus();
    expect(registeredFirst).toHaveAttribute("aria-disabled", "true");
    expect(
      screen.getByText("Revisão registrada. Ela sai da fila de pendências."),
    ).toBeInTheDocument();
    expect(screen.getByText("1 revisão pendente")).toBeInTheDocument();

    await user.click(within(permissionsCard).getByRole("button", { name: "Revelar explicação" }));

    expect(
      within(permissionsCard).getByText(/O log de acessos registra data, usuário e ação/),
    ).toBeInTheDocument();
    expect(
      within(permissionsCard).getByText("Resposta ideal: O log de acessos com data e usuário"),
    ).toBeInTheDocument();
    expect(within(permissionsCard).getByText("Fonte · Missão 01, seção 2")).toBeInTheDocument();

    await user.click(within(permissionsCard).getByRole("button", { name: "Registrar revisão" }));

    const registeredButtons = screen.getAllByRole("button", { name: "Revisão registrada" });
    expect(registeredButtons).toHaveLength(2);
    expect(registeredButtons[1]).toHaveFocus();
    expect(screen.getByRole("heading", { level: 2, name: "Revisão em dia" })).toBeInTheDocument();
    expect(screen.queryByText("1 revisão pendente")).not.toBeInTheDocument();
    expect(screen.queryByText("2 revisões pendentes")).not.toBeInTheDocument();
  });

  it("mostra estados vazios de resultado, revisão e trilha antes da primeira prova", () => {
    const resultView = renderApp("/resultado");
    expect(
      screen.getByRole("heading", { level: 1, name: "Ainda sem resultado" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Conclua uma prova para ver a nota, o domínio por objetivo e a revisão comentada.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ir para a trilha" })).toBeInTheDocument();
    resultView.unmount();

    const reviewView = renderApp("/revisao");
    expect(screen.getByRole("heading", { level: 1, name: "Revisão" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 2, name: "Nada para revisar ainda" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Conclua sua primeira prova para receber uma recomendação."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Abrir missão" })).toBeInTheDocument();
    reviewView.unmount();

    renderApp("/trilha");
    const mission1 = screen.getByRole("region", { name: "01 · Identidade e acesso" });
    expect(within(mission1).getByText("Missão atual")).toBeInTheDocument();
    expect(within(mission1).getByRole("link", { name: "Iniciar prova" })).toHaveAttribute(
      "href",
      "/arena",
    );
    const mission2 = screen.getByRole("region", { name: "02 · Resposta a incidentes" });
    expect(within(mission2).getByText("Bloqueada")).toBeInTheDocument();
  });

  it("mapa sem resultado mostra Ainda sem dados e navega com setas, Home e End", async () => {
    const user = userEvent.setup();
    renderApp("/mapa");

    expect(
      screen.getByRole("heading", { level: 1, name: "Mapa de habilidades" }),
    ).toBeInTheDocument();
    const performance = screen.getByRole("region", { name: "Desempenho" });
    expect(within(performance).getByText("Ainda sem dados")).toBeInTheDocument();
    expect(
      within(performance).getByText("Depois da primeira prova, o domínio por objetivo aparece aqui."),
    ).toBeInTheDocument();

    const map = screen.getByRole("list", { name: "Mapa de objetivos" });
    const least = within(map).getByRole("button", { name: /^Privilégio mínimo/ });
    const permissions = within(map).getByRole("button", { name: /^Revisão de permissões/ });

    expect(least).toHaveAttribute("aria-pressed", "true");
    expect(permissions).toHaveAttribute("aria-pressed", "false");
    expect(least).toHaveAttribute("aria-label", expect.stringContaining("Ponto atual"));

    least.focus();
    await user.keyboard("{ArrowRight}");

    expect(permissions).toHaveFocus();
    expect(permissions).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("heading", { level: 3, name: "Revisão de permissões" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Estudar Revisão de permissões e praticar na Missão 01."),
    ).toBeInTheDocument();

    await user.keyboard("{ArrowLeft}");
    expect(least).toHaveFocus();
    expect(least).toHaveAttribute("aria-pressed", "true");

    await user.keyboard("{End}");
    expect(permissions).toHaveFocus();
    expect(permissions).toHaveAttribute("aria-pressed", "true");

    await user.keyboard("{Home}");
    expect(least).toHaveFocus();
    expect(least).toHaveAttribute("aria-pressed", "true");
  });
});
