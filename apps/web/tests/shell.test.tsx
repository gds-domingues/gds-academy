import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { navMock } from "../vitest.setup";
import { renderApp } from "./helpers";

describe("casca de navegação", () => {
  it("expõe navegação lateral, barra inferior e link de pular para o conteúdo", () => {
    renderApp("/");

    const skip = screen.getByRole("link", { name: "Pular para o conteúdo" });
    expect(skip).toHaveAttribute("href", "#conteudo");

    const sidebar = screen.getByRole("complementary");
    const sideNav = within(sidebar).getByRole("navigation", { name: "Navegação principal" });
    const sideLinks = within(sideNav).getAllByRole("link");
    expect(sideLinks.map((link) => link.textContent)).toEqual([
      "Início",
      "Trilha",
      "Revisão",
      "Mapa",
    ]);
    expect(sideLinks.map((link) => link.getAttribute("href"))).toEqual([
      "/",
      "/trilha",
      "/revisao",
      "/mapa",
    ]);
    expect(within(sideNav).getByRole("link", { name: "Início" })).toHaveAttribute(
      "aria-current",
      "page",
    );

    const bottomNav = screen.getByRole("navigation", { name: "Navegação inferior" });
    expect(within(bottomNav).getAllByRole("link").map((link) => link.textContent)).toEqual([
      "Início",
      "Trilha",
      "Revisão",
    ]);
    expect(within(bottomNav).getByRole("button", { name: "Mais" })).toBeInTheDocument();
    expect(within(bottomNav).queryByRole("link", { name: "Mapa" })).not.toBeInTheDocument();
  });

  it("oculta a barra inferior na Arena e na Conferência", () => {
    const first = renderApp("/arena");
    expect(
      screen.queryByRole("navigation", { name: "Navegação inferior" }),
    ).not.toBeInTheDocument();
    first.unmount();

    renderApp("/conferencia");
    expect(
      screen.queryByRole("navigation", { name: "Navegação inferior" }),
    ).not.toBeInTheDocument();
  });

  it("move o foco para o título da nova página ao navegar", async () => {
    const user = userEvent.setup();
    renderApp("/");

    const sidebar = screen.getByRole("complementary");
    await user.click(within(sidebar).getByRole("link", { name: "Trilha" }));

    expect(navMock.getPath()).toBe("/trilha");
    const heading = screen.getByRole("heading", { level: 1, name: "Trilha Security+" });
    await waitFor(() => expect(heading).toHaveFocus());
    expect(within(sidebar).getByRole("link", { name: "Trilha" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("abre Mais em diálogo, alterna tema e idioma, explica a demo e devolve o foco com Escape", async () => {
    const user = userEvent.setup();
    renderApp("/");

    const sidebar = screen.getByRole("complementary");
    const trigger = within(sidebar).getByRole("button", { name: "Mais" });
    await user.click(trigger);

    const dialog = await screen.findByRole("dialog", { name: "Mais opções" });
    expect(dialog).toBeInTheDocument();

    const themeSwitch = within(dialog).getByRole("switch", { name: "Ativar tema claro" });
    expect(themeSwitch).toHaveAttribute("aria-checked", "false");
    await user.click(themeSwitch);
    expect(themeSwitch).toHaveAttribute("aria-checked", "true");
    expect(document.documentElement.dataset.theme).toBe("light");

    expect(within(dialog).getByText(/progresso fica salvo no servidor/)).toBeInTheDocument();

    await user.click(within(dialog).getByRole("button", { name: "English" }));
    expect(screen.getByRole("dialog", { name: "More options" })).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("en");

    await user.keyboard("{Escape}");
    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    await waitFor(() => expect(trigger).toHaveFocus());
  });

  it("navega pelo link do diálogo Mais fechando o diálogo", async () => {
    const user = userEvent.setup();
    renderApp("/");

    const sidebar = screen.getByRole("complementary");
    await user.click(within(sidebar).getByRole("button", { name: "Mais" }));

    const dialog = await screen.findByRole("dialog", { name: "Mais opções" });
    await user.click(within(dialog).getByRole("link", { name: "Mapa" }));

    await waitFor(() => expect(navMock.getPath()).toBe("/mapa"));
    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    expect(
      screen.getByRole("heading", { level: 1, name: "Mapa de habilidades" }),
    ).toBeInTheDocument();
  });

  it("fecha o diálogo Mais pelo botão Fechar", async () => {
    const user = userEvent.setup();
    renderApp("/");

    const sidebar = screen.getByRole("complementary");
    const trigger = within(sidebar).getByRole("button", { name: "Mais" });
    await user.click(trigger);
    const dialog = await screen.findByRole("dialog", { name: "Mais opções" });
    await user.click(within(dialog).getByRole("button", { name: "Fechar" }));

    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    await waitFor(() => expect(trigger).toHaveFocus());
  });
});
