import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Career } from "@/career/career";
import { api } from "@/lib/api";

afterEach(() => vi.restoreAllMocks());

it("separa o portfólio por edição, exige prévia e reflete a revogação ao retornar", async () => {
  const home = {
    editions: [
      { id: "a", title: "Aurora", complete: false },
      { id: "b", title: "Sol", complete: false },
    ],
    labs: [
      {
        edition: "a",
        id: "l",
        title: "Registro",
        scenario: "login",
        date: "2026-12-29",
        score: 90,
      },
    ],
    tracks: { SOC: ["login"] },
    skills: { login: { name: "Analisar", activity: "Registro" } },
    grants: [],
  };
  vi.spyOn(api, "career_home").mockResolvedValue({ result: home });
  const summary = {
    kind: "portfolio",
    demo: true,
    outcome: "Registro emitido",
    skill: "Analisar",
    activity: "Registro",
  };
  const action = vi
    .spyOn(api, "career_command")
    .mockResolvedValueOnce({
      result: { preview: "p", public: summary, private: {} },
    })
    .mockResolvedValueOnce({
      result: {
        grant: {
          id: "g",
          code: "abc",
          edition: "a",
          lab: "l",
          issued: "2026-12-29",
          public: summary,
          private: {},
        },
      },
    })
    .mockResolvedValueOnce({ result: { revoked: true } });
  render(<Career />);
  fireEvent.click(await screen.findByText("Revisar evidência"));
  const issue = await screen.findByText("Criar link");
  expect(issue).toBeDisabled();
  fireEvent.click(screen.getByLabelText(/Revisei a prévia/));
  fireEvent.click(issue);
  const link = await screen.findByText("Abrir verificação");
  expect(link.getAttribute("href")).toMatch(/\/verificar#abc$/);
  expect(action).toHaveBeenLastCalledWith({
    action: "issue",
    preview: "p",
    lab: "l",
    edition: "a",
    consent: true,
  });
  const edition = screen.getByLabelText(/Edição do portfólio/);
  fireEvent.change(edition, { target: { value: "b" } });
  expect(screen.queryByText("Abrir verificação")).toBeNull();
  fireEvent.change(edition, { target: { value: "a" } });
  vi.spyOn(window, "confirm").mockReturnValue(true);
  fireEvent.click(screen.getByText("Revogar link"));
  expect(await screen.findByText(/Link revogado/)).toBeVisible();
  fireEvent.click(screen.getByText("Entrevista simulada"));
  fireEvent.click(screen.getByText("Trilhas e portfólio"));
  expect(screen.queryByText("Abrir verificação")).toBeNull();
  expect(action).toHaveBeenLastCalledWith({ action: "revoke", id: "g" });
});
