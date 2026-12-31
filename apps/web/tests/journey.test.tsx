import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { api, type Memory } from "@/lib/api";
import { Journey } from "@/journey/journey";
afterEach(() => vi.restoreAllMocks());
function setup(focus: boolean) {
  const memory: Memory = {
    today: "2026-12-28",
    target: "2027-03-28",
    rest: [],
    zone: "America/Sao_Paulo",
    minutes: 15,
    focus,
    cards: [],
    skills: [],
    suggestions: [],
    pauses: {},
    due: 0,
    done: 0,
    retention: null,
    coverage: null,
    calendar: { days: [], overflow_minutes: 0 },
  };
  vi.spyOn(api, "memory_overview").mockResolvedValue(memory);
  vi.spyOn(api, "practice_summary").mockResolvedValue({
    result: {
      editions: [{ id: "1", title: "Ipê" }],
      history: [],
      streak: 0,
      badges: [],
      week: 0,
      month: 0,
      daily: false,
    },
  });
  render(<Journey />);
}
it("preserva o modo foco durante a prática", async () => {
  setup(true);
  const send = vi
    .spyOn(api, "practice_play")
    .mockResolvedValue({
      result: {
        id: "a",
        mode: "daily",
        total: 3,
        answered: 0,
        stem: "Qual decisão?",
        options: [{ id: "b", text: "Rever acesso" }],
      },
    });
  fireEvent.click(await screen.findByText("Começar missão"));
  expect(await screen.findByText("Qual decisão?")).toBeVisible();
  expect(screen.queryByText(/XP/)).not.toBeInTheDocument();
  expect(screen.getByText("Confirmar decisão")).toBeDisabled();
  fireEvent.click(screen.getByLabelText("Rever acesso"));
  expect(screen.getByText("Confirmar decisão")).toBeEnabled();
  expect(send).toHaveBeenCalledTimes(1);
});
it("explica a fila vazia e não inventa retenção", async () => {
  setup(false);
  fireEvent.click(await screen.findByText("Cartões"));
  expect(await screen.findByText(/Nenhum cartão/)).toBeVisible();
  expect(screen.getByText(/Retenção —/)).toBeVisible();
});
