import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "@/lib/api";
import { Labs } from "@/labs/labs";
import { Tutor } from "@/tutor/tutor";

afterEach(() => vi.restoreAllMocks());
const editions = [{ id: "e", title: "Caderno Aurora" }];
it("mantém as duas variantes e só envia a decisão selecionada com a revisão atual", async () => {
  vi.spyOn(api, "labs_home").mockResolvedValue({
    result: {
      editions,
      cases: [{ key: "login", title: "Acesso", brief: "Plantão" }],
      reports: [],
    },
  });
  const send = vi
    .spyOn(api, "labs_command")
    .mockResolvedValue({
      result: {
        id: "r",
        revision: 4,
        title: "Acesso",
        timeline: [],
        steps: [
          {
            label: "Problema",
            prompt: "Qual?",
            options: ["Analisar", "Ignorar"],
            weight: 20,
          },
        ],
        choices: [],
      },
    });
  render(<Labs />);
  expect(await screen.findByText("Titular confirma")).toBeVisible();
  fireEvent.click(screen.getByText("Titular nega"));
  fireEvent.click(await screen.findByText("Analisar"));
  expect(send).toHaveBeenNthCalledWith(1, {
    action: "start",
    scenario: "login",
    edition: "e",
    variant: "deny",
  });
  expect(send).toHaveBeenLastCalledWith({
    action: "choose",
    id: "r",
    step: 0,
    choice: 0,
    revision: 4,
  });
});
it.each(["teach", "feynman"])(
  "ARGUS %s solicita uma explicação, permite contestar e esquecer e exige consentimento novo",
  async (mode) => {
    vi.spyOn(api, "tutor_home").mockResolvedValue({
      result: { editions, remaining: 5, saved: [] },
    });
    const send = vi
      .spyOn(api, "tutor_command")
      .mockResolvedValue({
        result: {
          id: "s",
          saved: true,
          guidance: "Confira",
          sources: [
            {
              id: "z",
              lesson: "l",
              anchor: "a",
              title: "Guia",
              body: "Exemplo",
            },
          ],
          criteria: ["Clareza"],
        },
      });
    render(<Tutor />);
    const consent = await screen.findByLabelText(/Salvar esta consulta/);
    expect(consent).not.toBeChecked();
    fireEvent.change(screen.getByLabelText(/Modo/), {
      target: { value: mode },
    });
    fireEvent.change(screen.getByLabelText("Pergunta"), {
      target: { value: "identidade" },
    });
    expect(screen.getByText("Perguntar")).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Sua explicação"), {
      target: { value: "Eu verifico a fonte" },
    });
    fireEvent.click(consent);
    fireEvent.click(screen.getByText("Perguntar"));
    expect(await screen.findByText(/Abrir fonte/)).toHaveAttribute(
      "href",
      "/licao?id=l&section=a",
    );
    expect(consent).not.toBeChecked();
    expect(send).toHaveBeenCalledWith(
      expect.objectContaining({ consent: true, mode }),
    );
    fireEvent.click(screen.getByText("Contestar"));
    await screen.findByText(/Contestação registrada/);
    fireEvent.click(screen.getByText("Esquecer"));
    await waitFor(() => expect(screen.queryByText("Esquecer")).toBeNull());
    expect(send).toHaveBeenLastCalledWith({ action: "forget", id: "s" });
  },
);
