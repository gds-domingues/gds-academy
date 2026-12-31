import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "@/lib/api";
import { Studio } from "@/studio/studio";

afterEach(() => {
  vi.restoreAllMocks();
});
it("orienta o editor sem obra autorizada", async () => {
  vi.spyOn(api, "studio_list").mockResolvedValue({
    result: { role: "author", collections: [] },
  });
  render(<Studio />);
  expect(await screen.findByText("Sem obras disponíveis")).toBeVisible();
  expect(screen.queryByText("Novo item")).not.toBeInTheDocument();
});
it("separa a classificação cega do parecer e não mostra a importação ao revisor", async () => {
  vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  vi.spyOn(api, "studio_list").mockResolvedValue({
    result: {
      role: "reviewer",
      collections: [{ id: "obra", title: "Manual fictício", writable: true }],
    },
  });
  const item = {
    id: "id",
    revision: 1,
    title: "Qual decisão?",
    state: "review",
    kind: "question",
  };
  const call = vi
    .spyOn(api, "studio_command")
    .mockResolvedValueOnce({ result: { tasks: [item], total: 1 } })
    .mockResolvedValueOnce({
      result: {
        ...item,
        blind: {
          stem: item.title,
          options: ["Um", "Dois", "Três", "Quatro", "Cinco"],
        },
        source_text: "Nota editorial",
        anchor: "exemplo",
        mine: false,
      },
    })
    .mockResolvedValueOnce({
      result: {
        ...item,
        state: "compared",
        assigned: true,
        blind: {
          stem: item.title,
          options: ["Um", "Dois", "Três", "Quatro", "Cinco"],
        },
        content: { explanation: "Justificativa privada" },
      },
    });
  render(<Studio />);
  fireEvent.click(await screen.findByText("Qual decisão?"));
  await screen.findByText("Registrar e comparar");
  expect(screen.queryByText("Fontes")).not.toBeInTheDocument();
  expect(screen.queryByText("Aprovar")).not.toBeInTheDocument();
  expect(screen.queryByText("Justificativa privada")).not.toBeInTheDocument();
  const scores = [20, 50, 0, 100, 75];
  scores.forEach((v, i) =>
    fireEvent.change(screen.getByLabelText("Crédito " + (i + 1)), {
      target: { value: String(v) },
    }),
  );
  fireEvent.click(screen.getByText("Registrar e comparar"));
  expect(await screen.findByText("Justificativa privada")).toBeVisible();
  expect(call).toHaveBeenLastCalledWith(
    expect.objectContaining({
      collection: "obra",
      action: "rank",
      payload: expect.objectContaining({ id: "id", ranking: scores }),
    }),
  );
  expect(screen.getByText("Aprovar")).toBeVisible();
});
