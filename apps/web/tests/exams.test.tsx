import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "@/lib/api";
import { Exams } from "@/exams/exams";

afterEach(() => vi.restoreAllMocks());
it("mantém componente ausente sem estimativa integral e exige opções distintas na associação", async () => {
  vi.spyOn(api, "exams_home").mockResolvedValue({
    result: {
      editions: [
        {
          id: "e",
          title: "Demonstração",
          total: null,
          parts: [85, null, 90, 95, null, 100, 75],
          reviews: 10,
          observed: 40,
          coverage: 30,
          exams: 3,
        },
      ],
      history: [],
      blueprints: { v1: { minutes: 30, matrix: { easy: 2 } } },
    },
  });
  const play = vi.spyOn(api, "exams_execute").mockResolvedValue({
    result: {
      id: "s",
      revision: 0,
      questions: [
        {
          kind: "match",
          stem: "Relacione",
          fields: ["Papel A", "Papel B"],
          options: [
            { id: "a", text: "Conferir" },
            { id: "b", text: "Aprovar" },
          ],
        },
      ],
      now: "2026-12-28T12:00:00Z",
      deadline: "2026-12-28T12:30:00Z",
      answers: {},
      result: null,
    },
  });
  render(<Exams />);
  expect(await screen.findByText("Estimativa preliminar")).toBeVisible();
  fireEvent.click(screen.getByText(/Iniciar simulado/));
  const a = await screen.findByLabelText("Papel A");
  const b = screen.getByLabelText("Papel B");
  const save = screen.getByText("Salvar resposta");
  fireEvent.change(a, { target: { value: "a" } });
  fireEvent.change(b, { target: { value: "a" } });
  expect(save).toBeDisabled();
  fireEvent.change(b, { target: { value: "b" } });
  expect(save).toBeEnabled();
  fireEvent.click(save);
  expect(play).toHaveBeenLastCalledWith({
    action: "save",
    id: "s",
    position: 0,
    revision: 0,
    choices: ["a", "b"],
    flagged: false,
  });
});
