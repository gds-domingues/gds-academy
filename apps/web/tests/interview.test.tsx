import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Interview } from "@/career/interview";

const SOC_Q1_PT =
  "Durante o plantão, um alerta mostra várias falhas de login seguidas de um sucesso em uma conta privilegiada de uma cooperativa fictícia. Qual é a sua triagem inicial?";
const SOC_Q2_PT =
  "Um colaborador encaminha um e-mail com um link para uma página de login parecida com o portal interno e pergunta se pode clicar. Como você orienta e investiga o caso?";
const SOC_Q2_EN =
  "An employee forwards an email with a link to a login page that resembles the internal portal and asks whether it is safe to click. How do you advise and investigate?";

const ROLE_VALUES = [
  "soc",
  "engineering",
  "cloud",
  "forensics",
  "appsec",
  "architecture",
  "governance",
  "risk",
];

function submitAnswer(text: string, lang: "pt" | "en" = "pt") {
  const labels =
    lang === "pt"
      ? { answer: "Sua resposta", submit: "Enviar resposta" }
      : { answer: "Your answer", submit: "Submit answer" };
  fireEvent.change(screen.getByLabelText(labels.answer), {
    target: { value: text },
  });
  fireEvent.click(screen.getByRole("button", { name: labels.submit }));
}

function optionsOf(select: HTMLElement) {
  return Array.from(select.querySelectorAll("option")).map(
    (option) => option.textContent,
  );
}

describe("Interview", () => {
  it("oferece as oito funções, três senioridades e os dois idiomas completos", () => {
    render(<Interview />);

    expect(
      screen.getByRole("heading", { level: 2, name: "Entrevista simulada" }),
    ).toBeInTheDocument();
    expect(optionsOf(screen.getByLabelText("Função") as HTMLElement)).toEqual([
      "SOC",
      "Engenharia de segurança",
      "Nuvem",
      "Forense digital",
      "AppSec",
      "Arquitetura de segurança",
      "Governança",
      "Riscos",
    ]);
    expect(
      optionsOf(screen.getByLabelText("Senioridade") as HTMLElement),
    ).toEqual(["Júnior", "Pleno", "Sênior"]);
    expect(screen.getByLabelText("Idioma da entrevista")).toHaveValue("pt");
    expect(
      screen.getByText(/ficam apenas na memória desta página/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Não há modelo externo nem gabarito oculto/),
    ).toBeInTheDocument();
    expect(screen.queryByText(SOC_Q1_PT)).not.toBeInTheDocument();
    expect(
      screen.getByText(/Cada pergunta tem critérios observáveis/),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Idioma da entrevista"), {
      target: { value: "en" },
    });

    expect(
      screen.getByRole("heading", { level: 2, name: "Interview simulator" }),
    ).toBeInTheDocument();
    expect(optionsOf(screen.getByLabelText("Role") as HTMLElement)).toEqual([
      "SOC",
      "Security engineering",
      "Cloud security",
      "Digital forensics",
      "AppSec",
      "Security architecture",
      "Governance",
      "Risk",
    ]);
    expect(
      optionsOf(screen.getByLabelText("Seniority") as HTMLElement),
    ).toEqual(["Junior", "Mid-level", "Senior"]);
    expect(
      screen.getByText(/stay only in this page's memory/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/there is no external model or hidden answer key/i),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 2, name: "Interview simulator" })
        .closest("div[lang]"),
    ).toHaveAttribute("lang", "en");
  });

  it("conduz a entrevista em português com devolutiva explicável, lacunas e plano", async () => {
    const user = userEvent.setup();
    render(<Interview />);

    await user.selectOptions(screen.getByLabelText("Senioridade"), "senior");
    expect(
      screen.getByText(/Considere impacto no negócio, prioridades/),
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Iniciar entrevista" }));

    expect(
      screen.getByRole("heading", { level: 3, name: SOC_Q1_PT }),
    ).toBeInTheDocument();
    expect(screen.getByText("Pergunta 1 de 3 · Sênior")).toBeInTheDocument();
    expect(screen.getByText("SOC")).toBeInTheDocument();
    await waitFor(() =>
      expect(
        screen.getByRole("heading", { level: 3, name: SOC_Q1_PT }),
      ).toHaveFocus(),
    );

    const answerBox = screen.getByLabelText("Sua resposta");
    expect(answerBox).toHaveAttribute(
      "aria-describedby",
      "interview-answer-hint interview-answer-count",
    );
    expect(screen.getByRole("button", { name: "Enviar resposta" })).toBeDisabled();

    await user.type(answerBox, "rascunho");
    expect(screen.getByText("8/3000 caracteres")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Enviar resposta" })).toBeEnabled();
    await user.click(screen.getByRole("button", { name: "Limpar resposta" }));
    expect(screen.getByLabelText("Sua resposta")).toHaveValue("");
    expect(screen.getByRole("button", { name: "Enviar resposta" })).toBeDisabled();

    submitAnswer(
      "Confirmo o contexto do alerta, o dispositivo e o histórico da conta, classifico a criticidade por ser conta privilegiada e contenho a sessão preservando evidências. Depois escalono o incidente, comunico as partes interessadas e registro tudo.",
    );

    const feedbackHeading = screen.getByRole("heading", {
      level: 3,
      name: "Devolutiva formativa",
    });
    expect(feedbackHeading).toBeInTheDocument();
    await waitFor(() => expect(feedbackHeading).toHaveFocus());
    expect(feedbackHeading.closest("section")).toHaveAttribute(
      "aria-live",
      "polite",
    );
    expect(
      screen.getByText("100% · 4 de 4 critérios esperados demonstrados"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Critério atendido/)).toHaveLength(4);
    expect(
      screen.getByText(/Evidência encontrada no texto: “contexto”/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Resposta de referência/)).toBeInTheDocument();
    expect(
      screen.getByText(/Confirmo o contexto do alerta \(horário/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/^Lacuna ·/)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Próxima pergunta" }));

    const q2 = screen.getByRole("heading", { level: 3, name: SOC_Q2_PT });
    expect(q2).toBeInTheDocument();
    await waitFor(() => expect(q2).toHaveFocus());
    expect(screen.getByText("Pergunta 2 de 3 · Sênior")).toBeInTheDocument();
    expect(screen.getByLabelText("Sua resposta")).toHaveValue("");

    submitAnswer("Não sei.");

    expect(
      screen.getByText("0% · 0 de 4 critérios esperados demonstrados"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/^Lacuna ·/)).toHaveLength(4);
    expect(
      screen.getAllByText("O critério não foi identificado no texto."),
    ).toHaveLength(4);

    await user.click(screen.getByRole("button", { name: "Próxima pergunta" }));
    expect(
      screen.getByRole("heading", {
        level: 3,
        name: /Após um alerta de endpoint/,
      }),
    ).toBeInTheDocument();

    submitAnswer(
      "Isolo o host e preservo as evidências com memória, logs e hash. Também verifico o escopo e a movimentação lateral.",
    );
    expect(
      screen.getByText("75% · 3 de 4 critérios esperados demonstrados"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Lacuna · Erradicar, restaurar e revisar lições de detecção/,
      ),
    ).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", { name: "Ver relatório final" }),
    );

    const reportHeading = screen.getByRole("heading", {
      level: 3,
      name: "Relatório da entrevista",
    });
    expect(reportHeading).toBeInTheDocument();
    await waitFor(() => expect(reportHeading).toHaveFocus());
    expect(
      screen.getByText("Resultado formativo · sem XP ou certificação"),
    ).toBeInTheDocument();
    expect(screen.getByText("SOC · Sênior · 3 perguntas")).toBeInTheDocument();
    expect(
      screen.getByText("58% de evidências demonstradas"),
    ).toBeInTheDocument();
    expect(screen.getByText("Evidência parcial")).toBeInTheDocument();
    expect(
      screen.getByText("7 de 12 critérios esperados em 3 pergunta(s)."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Reforce as lacunas do plano de desenvolvimento antes de avançar/,
      ),
    ).toBeInTheDocument();

    const gaps = screen.getByRole("heading", {
      level: 4,
      name: "Lacunas prioritárias",
    }).nextElementSibling;
    expect(gaps?.querySelectorAll("li")).toHaveLength(5);
    expect(
      screen.getByText("Orientar a não clicar e a reportar pelo canal oficial", {
        selector: "strong",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(/Pergunta 2 · nível esperado: Júnior/),
    ).toHaveLength(4);
    expect(
      screen.getAllByText(/Pergunta 3 · nível esperado: Sênior/),
    ).toHaveLength(2);

    expect(
      screen.getByRole("heading", { level: 4, name: "Plano de desenvolvimento" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Revise o fundamento “Orientar a não clicar e a reportar pelo canal oficial” em uma ficha de uma página e reescreva a resposta da pergunta 2/,
      ),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(
        /Aplique “Erradicar, restaurar e revisar lições de detecção” em um simulado cronometrado/,
      ).length,
    ).toBe(1);

    expect(
      screen.getByRole("heading", { level: 4, name: "Resumo por pergunta" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Pergunta 1 · Evidência consistente")).toBeInTheDocument();
    expect(screen.getByText("Pergunta 2 · Evidência insuficiente")).toBeInTheDocument();
    expect(screen.getByText("Pergunta 3 · Evidência parcial")).toBeInTheDocument();
    expect(screen.getAllByText("Sua resposta")).toHaveLength(3);
    expect(screen.getAllByText("Resposta de referência")).toHaveLength(3);
    expect(
      screen.getByRole("button", { name: "Refazer entrevista" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Nova configuração" }),
    ).toBeInTheDocument();
  });

  it.each([
    ["junior", "Júnior", "2 de 2", "100%", "Evidência consistente"],
    ["mid", "Pleno", "2 de 3", "67%", "Evidência parcial"],
    ["senior", "Sênior", "2 de 4", "50%", "Evidência parcial"],
  ] as const)(
    "ajusta os critérios esperados à senioridade %s",
    (value, label, score, pct, band) => {
      render(<Interview />);
      fireEvent.change(screen.getByLabelText("Senioridade"), {
        target: { value },
      });
      fireEvent.click(screen.getByRole("button", { name: "Iniciar entrevista" }));
      expect(screen.getByText(`Pergunta 1 de 3 · ${label}`)).toBeInTheDocument();

      submitAnswer(
        "Confirmo o contexto do alerta e classifico a criticidade por ser uma conta privilegiada.",
      );

      expect(
        screen.getByText(
          `${pct} · ${score} critérios esperados demonstrados`,
        ),
      ).toBeInTheDocument();
      expect(screen.getAllByText(band).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/^(Critério atendido|Lacuna) ·/)).toHaveLength(
        Number(score.split(" ")[2]),
      );
      if (value === "junior") {
        expect(screen.queryByText(/Conter a conta/)).not.toBeInTheDocument();
        expect(
          screen.queryByText(/Escalonar, comunicar partes interessadas/),
        ).not.toBeInTheDocument();
      } else {
        expect(
          screen.getByText(
            /Lacuna · Conter a conta ou sessão preservando evidências/,
          ),
        ).toBeInTheDocument();
      }
      if (value === "senior") {
        expect(
          screen.getByText(
            /Lacuna · Escalonar, comunicar partes interessadas e registrar o incidente/,
          ),
        ).toBeInTheDocument();
      } else {
        expect(
          screen.queryByText(/Escalonar, comunicar partes interessadas/),
        ).not.toBeInTheDocument();
      }
    },
  );

  it("executa a versão completa em inglês com lacunas e plano traduzidos", async () => {
    const user = userEvent.setup();
    render(<Interview />);

    await user.selectOptions(
      screen.getByLabelText("Idioma da entrevista"),
      "en",
    );
    await user.selectOptions(screen.getByLabelText("Role"), "cloud");
    await user.selectOptions(screen.getByLabelText("Seniority"), "mid");
    expect(
      screen.getByText(/Explain your reasoning, the trade-offs/),
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Start interview" }));

    expect(screen.getByText("Question 1 of 3 · Mid-level")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        level: 3,
        name: /A colleague asks to make a storage bucket public/,
      }),
    ).toBeInTheDocument();

    submitAnswer(
      "I refuse public exposure and offer temporary signed URLs instead. I classify the data with the owner to confirm sensitivity and apply authentication with least privilege.",
      "en",
    );

    expect(
      screen.getByRole("heading", { level: 3, name: "Formative feedback" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("100% · 3 of 3 expected criteria demonstrated"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Criterion met ·/)).toHaveLength(3);
    expect(
      screen.getByText(/Evidence found in your text: “refuse”/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/I refuse public exposure and explain/),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Next question" }));
    expect(
      screen.getByRole("heading", {
        level: 3,
        name: /An automation needs to access cloud resources/,
      }),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Clear answer" }));
    submitAnswer("I do not know.", "en");
    expect(
      screen.getByText("0% · 0 of 3 expected criteria demonstrated"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/^Gap ·/)).toHaveLength(3);
    expect(
      screen.getAllByText("Criterion not identified in the text."),
    ).toHaveLength(3);

    fireEvent.click(screen.getByRole("button", { name: "Next question" }));
    expect(
      screen.getByRole("heading", {
        level: 3,
        name: /You notice that cloud account audit logs/,
      }),
    ).toBeInTheDocument();

    submitAnswer(
      "I recommend centralizing logs in a separate account with immutable storage and retention, replicating to another destination. I apply segregation of duties and least privilege with real-time alerts.",
      "en",
    );
    expect(
      screen.getByText("100% · 3 of 3 expected criteria demonstrated"),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "View final report" }));

    expect(
      screen.getByRole("heading", { level: 3, name: "Interview report" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/Cloud security · Mid-level · 3 questions/)).toBeInTheDocument();
    expect(screen.getByText("67% of evidence demonstrated")).toBeInTheDocument();
    expect(screen.getByText("Partial evidence")).toBeInTheDocument();
    expect(
      screen.getByText("6 of 9 expected criteria across 3 question(s)."),
    ).toBeInTheDocument();
    expect(screen.getByText("Priority gaps")).toBeInTheDocument();
    expect(
      screen.getByText("Use workload identity and short-lived credentials", {
        selector: "strong",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(/Question 2 · expected level: Junior/),
    ).toHaveLength(4);
    expect(
      screen.getAllByText(/Question 2 · expected level: Mid-level/),
    ).toHaveLength(2);
    expect(
      screen.getByText("Foundation · Use workload identity and short-lived credentials"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Review the foundation “Use workload identity and short-lived credentials” on a one-page sheet and rewrite the answer to question 2/,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Question 1 · Consistent evidence")).toBeInTheDocument();
    expect(screen.getByText("Question 2 · Insufficient evidence")).toBeInTheDocument();
    expect(screen.getByText("Question 3 · Consistent evidence")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Retake interview" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "New configuration" }),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "New configuration" }));
    expect(
      screen.getByRole("heading", { level: 3, name: "Configure the interview" }),
    ).toBeInTheDocument();
  });

  it("troca o idioma no meio da entrevista e traduz pergunta, critérios e referência", async () => {
    const user = userEvent.setup();
    render(<Interview />);

    await user.click(screen.getByRole("button", { name: "Iniciar entrevista" }));
    expect(
      screen.getByRole("heading", { level: 3, name: SOC_Q1_PT }),
    ).toBeInTheDocument();

    submitAnswer("Não sei.");
    expect(
      screen.getByRole("heading", { level: 3, name: "Devolutiva formativa" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Lacuna · Validar o contexto e a linha de base do alerta/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Confirmo o contexto do alerta \(horário/),
    ).toBeInTheDocument();

    await user.selectOptions(
      screen.getByLabelText("Idioma da entrevista"),
      "en",
    );

    expect(
      screen.getByRole("heading", { level: 3, name: "Formative feedback" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("0% · 0 of 2 expected criteria demonstrated"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Gap · Validate the alert context and baseline/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/I confirm the alert context \(time, source, device/),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Next question" }));
    expect(
      screen.getByRole("heading", { level: 3, name: SOC_Q2_EN }),
    ).toBeInTheDocument();
    expect(screen.getByText("Question 2 of 3 · Junior")).toBeInTheDocument();

    await user.selectOptions(
      screen.getByLabelText("Interview language"),
      "pt",
    );
    expect(
      screen.getByRole("heading", { level: 3, name: SOC_Q2_PT }),
    ).toBeInTheDocument();
    expect(screen.getByText("Pergunta 2 de 3 · Júnior")).toBeInTheDocument();
    expect(screen.getByLabelText("Sua resposta")).toHaveValue("");
  });

  it("descarta respostas ao encerrar ou refazer e não usa rede nem armazenamento", async () => {
    const user = userEvent.setup();
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockRejectedValue(new Error("rede desativada no teste"));
    const setItemSpy = vi.spyOn(Storage.prototype, "setItem");

    render(<Interview />);
    await user.click(screen.getByRole("button", { name: "Iniciar entrevista" }));
    expect(screen.getByLabelText("Sua resposta")).toHaveValue("");

    submitAnswer("Não sei.");
    expect(
      screen.getByRole("heading", { level: 3, name: "Devolutiva formativa" }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Encerrar entrevista" }));
    expect(
      screen.getByRole("heading", { level: 3, name: "Configure a entrevista" }),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText("Sua resposta")).not.toBeInTheDocument();
    expect(screen.queryByText(/Devolutiva formativa/)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Iniciar entrevista" }));
    expect(screen.getByLabelText("Sua resposta")).toHaveValue("");
    expect(screen.queryByText(/Devolutiva formativa/)).not.toBeInTheDocument();

    for (let n = 1; n <= 3; n++) {
      submitAnswer("Não sei.");
      expect(
        screen.getByText(new RegExp(`0% · 0 de 2 critérios esperados`)),
      ).toBeInTheDocument();
      fireEvent.click(
        screen.getByRole("button", {
          name: n === 3 ? "Ver relatório final" : "Próxima pergunta",
        }),
      );
    }

    expect(
      screen.getByRole("heading", { level: 3, name: "Relatório da entrevista" }),
    ).toBeInTheDocument();
    expect(screen.getByText("0% de evidências demonstradas")).toBeInTheDocument();
    expect(screen.getByText("Evidência insuficiente")).toBeInTheDocument();
    expect(
      screen.getByText("0 de 6 critérios esperados em 3 pergunta(s)."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Priorize os fundamentos e repita a entrevista depois de praticar o plano/,
      ),
    ).toBeInTheDocument();
    const gapHeading = screen.getByRole("heading", {
      level: 4,
      name: "Lacunas prioritárias",
    });
    expect(gapHeading.nextElementSibling?.querySelectorAll("li")).toHaveLength(6);

    await user.click(screen.getByRole("button", { name: "Refazer entrevista" }));
    expect(
      screen.getByRole("heading", {
        level: 3,
        name: /Durante o plantão, um alerta mostra várias falhas/,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("Pergunta 1 de 3 · Júnior")).toBeInTheDocument();
    expect(screen.getByLabelText("Sua resposta")).toHaveValue("");
    expect(screen.queryByText(/Relatório da entrevista/)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Encerrar entrevista" }));
    expect(
      screen.getByRole("heading", { level: 3, name: "Configure a entrevista" }),
    ).toBeInTheDocument();

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(setItemSpy).not.toHaveBeenCalled();
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });

  it("percorre três perguntas originais em cada uma das oito funções até o relatório", () => {
    render(<Interview />);
    const firstPrompts = new Set<string>();

    for (const role of ROLE_VALUES) {
      fireEvent.change(screen.getByLabelText("Função"), {
        target: { value: role },
      });
      fireEvent.click(screen.getByRole("button", { name: "Iniciar entrevista" }));

      for (let n = 1; n <= 3; n++) {
        expect(
          screen.getByText(`Pergunta ${n} de 3 · Júnior`),
        ).toBeInTheDocument();
        expect(
          screen.getByRole("heading", { level: 3 }).textContent?.trim().length,
        ).toBeGreaterThan(30);
        if (n === 1) {
          firstPrompts.add(
            screen.getByRole("heading", { level: 3 }).textContent ?? "",
          );
        }
        submitAnswer("Não sei.");
        expect(
          screen.getByText("0% · 0 de 2 critérios esperados demonstrados"),
        ).toBeInTheDocument();
        fireEvent.click(
          screen.getByRole("button", {
            name: n === 3 ? "Ver relatório final" : "Próxima pergunta",
          }),
        );
      }

      expect(
        screen.getByRole("heading", { level: 3, name: "Relatório da entrevista" }),
      ).toBeInTheDocument();
      expect(
        screen.getByText("0 de 6 critérios esperados em 3 pergunta(s)."),
      ).toBeInTheDocument();
      expect(
        screen.getByText("Evidência insuficiente"),
      ).toBeInTheDocument();

      fireEvent.click(
        screen.getByRole("button", { name: "Nova configuração" }),
      );
      expect(
        screen.getByRole("heading", { level: 3, name: "Configure a entrevista" }),
      ).toBeInTheDocument();
    }

    expect(firstPrompts.size).toBe(8);
  });

  it("mantém o foco visível e o anúncio educado nas transições de etapa", async () => {
    const user = userEvent.setup();
    render(<Interview />);

    await user.click(screen.getByRole("button", { name: "Iniciar entrevista" }));
    await waitFor(() =>
      expect(screen.getByRole("heading", { level: 3 })).toHaveFocus(),
    );
    expect(screen.getByLabelText("Sua resposta")).toBeRequired();
    expect(screen.getByLabelText("Sua resposta")).toHaveAccessibleDescription(
      /Responda com suas palavras/,
    );

    submitAnswer("Não sei.");
    const feedback = screen.getByRole("heading", {
      level: 3,
      name: "Devolutiva formativa",
    });
    await waitFor(() => expect(feedback).toHaveFocus());
    expect(feedback.closest("section")).toHaveAttribute("aria-live", "polite");
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
  });
});
