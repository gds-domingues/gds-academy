import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { Galaxy, type Node } from "@/galaxy/map";

const node: Node = {
  book: "Obra A",
  chapter: "a",
  position: 1,
  chapter_title: "Introdução",
  edition: "e",
  objective: "o",
  title: "Acessos",
  code: "A1",
  description: "Conceito",
  lessons: [],
  level: 1,
  highest: 1,
  state: "insufficient",
  sample: 0,
  due: 0,
  mean: null,
  precision: null,
  seconds: null,
  trend: null,
  sources: [],
};
it("liga objetivos comuns e preserva a amostra de cada obra", () => {
  render(
    <Galaxy
      nodes={[
        node,
        {
          ...node,
          chapter: "b",
          book: "Obra B",
          edition: "e2",
          sample: 6,
          mean: 90,
          state: "strength",
          precision: 80,
        },
      ]}
    />,
  );
  fireEvent.click(screen.getByRole("button", { name: /Complementa · Obra B/ }));
  expect(screen.getByText(/Média 90%/)).toBeVisible();
  fireEvent.click(screen.getByText("Exibir lista"));
  expect(screen.queryByText("Ampliar")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /Complementa · Obra A/ }));
  expect(screen.getByText("Ainda sem dados")).toBeVisible();
});
