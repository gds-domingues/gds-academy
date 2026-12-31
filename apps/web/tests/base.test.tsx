import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { GET as healthGET } from "@/app/healthz/route";
import { navMock } from "../vitest.setup";
import { renderApp } from "./helpers";

describe("base web", () => {
  it("renderiza a home com hero, escudo local e nenhuma URL remota", () => {
    renderApp("/");

    expect(
      screen.getByRole("heading", { level: 1, name: "Central de estudo" }),
    ).toBeInTheDocument();
    const hero = screen.getByRole("region", { name: "Identidade e acesso" });
    const shield = within(hero).getByRole("img", {
      name: "Escudo com um visto sobre uma trilha de circuito",
    });
    expect(shield).toHaveAttribute("src", "/shield.svg");

    for (const img of document.querySelectorAll("img")) {
      expect(img.getAttribute("src")).toMatch(/^\/(?!\/)/);
    }
    expect(document.querySelector('link[href^="http"], script[src^="http"]')).toBeNull();
    expect(screen.getByRole("main")).toHaveAttribute("id", "conteudo");
  });

  it("exibe estados vazios de evidências e revisão antes da primeira prova", () => {
    renderApp("/");

    expect(screen.getAllByText("Ainda sem dados").length).toBeGreaterThan(0);
    expect(
      screen.getByText("Conclua sua primeira prova para receber uma recomendação."),
    ).toBeInTheDocument();
    expect(screen.getAllByText("Dados simulados").length).toBeGreaterThan(0);
  });

  it("navega da home para a trilha pelo CTA do hero", async () => {
    const user = userEvent.setup();
    renderApp("/");

    await user.click(screen.getByRole("link", { name: "Abrir missão" }));

    expect(navMock.getPath()).toBe("/trilha");
    expect(
      screen.getByRole("heading", { level: 1, name: "Trilha Security+" }),
    ).toBeInTheDocument();
  });

  it("expõe saúde sem cache", async () => {
    const response = healthGET();

    expect(response.status).toBe(200);
    expect(response.headers.get("Cache-Control")).toBe("no-store");
    await expect(response.json()).resolves.toEqual({ status: "ok", service: "web" });
  });
});
