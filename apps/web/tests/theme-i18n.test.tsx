import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { renderApp } from "./helpers";

describe("tema", () => {
  it("alterna para o tema claro, persiste e mantém o foco no acionador", async () => {
    const user = userEvent.setup();
    const view = renderApp("/");

    expect(document.documentElement.dataset.theme).toBe("dark");
    const toggle = screen.getByRole("button", { name: "Ativar tema claro" });
    expect(toggle).toHaveTextContent("Tema: Escuro");

    await user.click(toggle);

    expect(document.documentElement.dataset.theme).toBe("light");
    expect(window.localStorage.getItem("gds-theme")).toBe("light");
    const afterToggle = screen.getByRole("button", { name: "Ativar tema escuro" });
    expect(afterToggle).toHaveTextContent("Tema: Claro");
    expect(afterToggle).toHaveFocus();

    view.unmount();
    document.documentElement.removeAttribute("data-theme");
    renderApp("/");

    expect(document.documentElement.dataset.theme).toBe("light");
    expect(screen.getByRole("button", { name: "Ativar tema escuro" })).toHaveTextContent(
      "Tema: Claro",
    );

    await user.click(screen.getByRole("button", { name: "Ativar tema escuro" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(window.localStorage.getItem("gds-theme")).toBe("dark");
  });
});

describe("idioma", () => {
  it("troca para inglês, atualiza lang, cookie e textos, e volta ao pt-BR", async () => {
    const user = userEvent.setup();
    renderApp("/");

    expect(document.documentElement.lang).toBe("pt-BR");
    await user.click(screen.getByRole("button", { name: "English" }));

    expect(document.documentElement.lang).toBe("en");
    expect(window.localStorage.getItem("gds-locale")).toBe("en");
    expect(document.cookie).toContain("gds_locale=en");
    expect(screen.getByRole("navigation", { name: "Primary navigation" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "Study hub" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "English" })).toHaveAttribute("aria-pressed", "true");

    await user.click(screen.getByRole("button", { name: "Português (Brasil)" }));

    expect(document.documentElement.lang).toBe("pt-BR");
    expect(document.cookie).toContain("gds_locale=pt-BR");
    expect(
      screen.getByRole("heading", { level: 1, name: "Central de estudo" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Navegação principal" })).toBeInTheDocument();
  });

  it("respeita o idioma inicial vindo do servidor", () => {
    renderApp("/", "en");

    expect(
      screen.getByRole("heading", { level: 1, name: "Study hub" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open mission" })).toBeInTheDocument();
    expect(screen.queryByText("Central de estudo")).not.toBeInTheDocument();
  });
});
