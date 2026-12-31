import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Community } from "@/community/community";
import { api } from "@/lib/api";
afterEach(() => vi.restoreAllMocks());
it("exige adesões separadas e oculta o placar após sair", async () => {
  vi.spyOn(api, "community_home").mockResolvedValue({
    result: {
      season: "2026-11",
      editions: [{ id: "e", title: "Edição" }],
      rooms: [{ id: "t", name: "Turma" }],
    },
  });
  const data = {
    alias: "Ipê-1",
    active: false,
    ranked: false,
    members: [],
    progress: 0,
    goal: 3,
    stage: 0,
    options: ["A", "B"],
    ranking: [{ rank: 1, points: 0, alias: "Ipê-1" }],
  };
  const post = vi
    .spyOn(api, "community_command")
    .mockImplementation(async (d) => ({
      result: {
        ...data,
        active: ["join", "rank"].includes(d.action),
        ranked: d.action === "rank",
      },
    }));
  render(<Community />);
  fireEvent.click(await screen.findByText("Aceito participar da equipe"));
  fireEvent.click(await screen.findByText("Aceito aparecer no placar"));
  expect(await screen.findByText(/1º · Ipê-1/)).toBeVisible();
  fireEvent.click(screen.getByText("Sair da equipe e do placar"));
  expect(await screen.findByText("Aceito participar da equipe")).toBeVisible();
  expect(screen.queryByText(/1º · Ipê-1/)).toBeNull();
  expect(post.mock.calls.map(([d]) => [d.action, d.consent])).toEqual([
    ["view", undefined],
    ["join", true],
    ["rank", true],
    ["leave", undefined],
  ]);
});
