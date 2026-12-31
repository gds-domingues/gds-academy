import { screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Academy } from "@/features/study/academy";
import { api } from "@/lib/api";
import { renderWithProviders } from "./helpers";

afterEach(() => {
  vi.restoreAllMocks();
});

it.each([true, false])(
  "respeita a configuração de demonstração do servidor (%s)",
  async (demo) => {
    vi.spyOn(api, "session_info").mockResolvedValue({
      demo,
      signed_in: false,
      guest: false,
    });
    renderWithProviders(<Academy />);
    expect(await screen.findByLabelText("Senha")).toHaveAttribute(
      "type",
      "password",
    );
    expect(
      Boolean(screen.queryByRole("button", { name: "Explorar demonstração" })),
    ).toBe(demo);
  },
);

it("oferece recuperação sem expor detalhes da falha de sessão", async () => {
  vi.spyOn(api, "session_info").mockRejectedValue(
    new Error("detalhes internos"),
  );
  renderWithProviders(<Academy />);
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("Falha de conexão");
  expect(alert).not.toHaveTextContent("detalhes internos");
  expect(
    screen.getByRole("button", { name: "Tentar novamente" }),
  ).toBeEnabled();
});
