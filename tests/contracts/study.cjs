// Apenas o processo de teste tem acesso às rubricas fictícias.
const { createRequire } = require("node:module");
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fromDesign = createRequire(
  path.resolve(__dirname, "../../design/base/package.json"),
);
const { chromium, expect } = fromDesign("@playwright/test");
const { AxeBuilder } = fromDesign("@axe-core/playwright");
const baseURL = "http://127.0.0.1:8080";
const source = fs
  .readFileSync("fixtures/demo/questions/demo_seguranca_mais_a.jsonl", "utf8")
  .trim()
  .split(/\r?\n/)
  .map((line) => JSON.parse(line));
const cases = new Map(source.map((q) => [q.stem, q]));
async function exercise(browser, width, height, full) {
  const context = await browser.newContext({
    baseURL,
    viewport: { width, height },
    reducedMotion: "reduce",
  });
  const p = await context.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("response", async (response) => {
    const url = new URL(response.url());
    if (
      (url.pathname.startsWith("/api/v1/attempts/") &&
        !url.pathname.endsWith("/result") &&
        !url.pathname.endsWith("/submit")) ||
      url.pathname.endsWith("/attempts")
    ) {
      const body = await response.text().catch(() => "");
      if (
        /"(credit|score|explanation|rationale|family_id|source|weight)"\s*:/.test(
          body,
        )
      )
        errors.push("Campo privado antes do envio");
    }
  });
  p.setDefaultTimeout(10000);
  const button = (name) => p.getByRole("button", { name, exact: true });
  const link = (name) => p.getByRole("link", { name, exact: true });
  const check = async (name) => {
    await p.locator("main h1").waitFor();
    await expect(p).toHaveTitle(/^(Início|.+ · GDS Academy)$/);
    if (name === "conferencia")
      await expect(p).toHaveTitle("Conferir respostas · GDS Academy");
    const extra = await p.evaluate(
      () => document.documentElement.scrollWidth - innerWidth,
    );
    assert.equal(extra, 0, name + " com rolagem horizontal");
    await p.screenshot({
      path: "test-results/t09/" + width + "-" + name + ".png",
      fullPage: true,
    });
    if (full) {
      const result = await new AxeBuilder({ page: p })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
        .analyze();
      for (const v of result.violations)
        errors.push([name, v.id, v.nodes.slice(0, 3).map((n) => n.target)]);
    }
  };
  function restart() {
    if (!process.argv.includes("--restart") || width !== 1440) return;
    execFileSync(
      "wsl.exe",
      [
        "-d",
        "Ubuntu",
        "-u",
        "root",
        "--",
        "docker",
        "compose",
        "restart",
        "api",
      ],
      { windowsHide: true },
    );
    execFileSync(
      "wsl.exe",
      [
        "-d",
        "Ubuntu",
        "-u",
        "root",
        "--",
        "docker",
        "compose",
        "up",
        "--no-deps",
        "--no-build",
        "-d",
        "--wait",
        "api",
      ],
      { windowsHide: true },
    );
  }
  try {
    await p.goto("/");
    await check("login");
    await button("Explorar demonstração").focus();
    await p.keyboard.press("Enter");
    await link("Estudar agora").waitFor();
    await check("inicio");
    await link("Estudar agora").click();
    await p.locator("figure img").waitFor();
    await expect
      .poll(() => p.locator("figure img").evaluate((img) => img.naturalWidth))
      .toBeGreaterThan(0);
    await check("licao");
    await button("Próxima seção").click();
    await p.getByText("Posição salva.").waitFor();
    const title = await p.locator("#leitura").innerText();
    await p.locator("textarea").fill("<i>Minha nota de teste</i>");
    await button("Salvar nota").click();
    await p.getByText("Nota salva.").waitFor();
    await p.reload();
    await expect(p.locator("#leitura")).toHaveText(title);
    await expect(p.locator("main")).toContainText("<i>Minha nota de teste</i>");
    await link("Voltar à trilha").click();
    await button("Iniciar prova").waitFor();
    await expect(p.getByText("Bloqueado", { exact: true })).toBeVisible();
    await check("trilha");
    await button("Iniciar prova").click();
    await p.locator("[data-stem]").waitFor();
    await check("prova");
    const persisted = await p.evaluate(async () => ({
      html: document.documentElement.outerHTML,
      local: { ...localStorage },
      session: { ...sessionStorage },
      caches: await caches.keys(),
      databases: await indexedDB.databases(),
    }));
    assert.deepEqual(persisted.caches, []);
    assert.deepEqual(persisted.databases, []);
    const browserData = JSON.stringify(persisted);
    for (const row of cases.values()) {
      assert(
        !browserData.includes(row.explanation),
        "Explicação antes da entrega",
      );
      for (const option of row.options)
        assert(
          !browserData.includes(option.rationale),
          "Justificativa antes da entrega",
        );
    }
    assert.deepEqual(errors, []);
    if (!full) return;
    const used = new Set();
    for (const [round, points] of [
      [1, [...Array(16).fill(100), 0, 0, 0, 0]],
      [2, [...Array(14).fill(100), 75, 50, 20, 20, 20, 20]],
    ]) {
      for (const [i, score] of points.entries()) {
        await expect(p.locator("main h1")).toHaveText(
          "Questão " + (i + 1) + " de 20",
        );
        const stem = await p.locator("[data-stem]").innerText();
        assert(!used.has(stem), "Repetiu família");
        used.add(stem);
        const correct = cases
          .get(stem)
          .options.find((o) => o.score === score).text;

        const row = p.getByText(correct, { exact: true });
        await row.click();
        await p.getByText("Resposta salva", { exact: true }).waitFor();
        if (i === 0 && round === 1) {
          await button("Marcar para revisar").click();
          await button("Desmarcar").waitFor();
          await p.locator("main select").selectOption("100");
          await expect(p.locator("main select")).toBeEnabled();
          restart();
          await p.reload();
          await expect(p.locator(".choice:has(:checked)")).toContainText(
            correct,
          );
          await button("Desmarcar").waitFor();
          await expect(p.locator("main select")).toHaveValue("100");
          await context.setOffline(true);
          await button("Limpar escolha").click();
          await p.locator("main [role=alert]").waitFor();
          await context.setOffline(false);
          await p.reload();
          await expect(p.locator(".choice:has(:checked)")).toContainText(
            correct,
          );
        }
        await button(i === 19 ? "Conferir" : "Próxima").click();
      }
      await button("Entregar prova").waitFor();
      if (round === 1) await check("conferencia");
      await p.getByRole("checkbox").check();
      await button("Entregar prova").click();
      await expect(p.locator("[data-percent]")).toHaveText(
        round === 1 ? "80%" : "80,25%",
      );
      await p.locator(".comment summary").first().click();
      await expect(
        p.locator(".comment").first().getByRole("link"),
      ).toBeVisible();
      await check("resultado-" + round);
      if (round === 1) await button("Nova tentativa").click();
    }
    await link("Continuar na trilha").click();
    await expect(p.getByText("Bloqueado", { exact: true })).toHaveCount(0);
    await button("Iniciar prova").waitFor();
    await p.goto("/revisao");
    await p.getByText("Histórico de provas").waitFor();
    await check("revisao");
    await p.goto("/mapa");
    await p.getByText("Mapa de competências").waitFor();
    await expect(p.locator("main")).toContainText(
      "Média 80,12% · Precisão 75% · 30 de 40 ideais",
    );
    await check("mapa");
    assert.equal(used.size, 40);
    assert.deepEqual(errors, []);
  } catch (e) {
    console.error(
      "Falha",
      width,
      p.url(),
      (await p.locator("main [role=alert]").allTextContents())
        .join(" ")
        .slice(0, 180),
    );
    await p
      .screenshot({
        path: "test-results/t09/error-" + width + ".png",
        fullPage: true,
      })
      .catch(() => {});
    throw e;
  } finally {
    await context.setOffline(false);
    const session = await context.request.get("/api/v1/session");
    if (session.ok() && (await session.json()).guest) {
      const csrf = (
        await (await context.request.get("/api/v1/auth/csrf")).json()
      ).csrf_token;
      const reset = await context.request.post("/api/v1/demo/reset", {
        headers: { "X-CSRFToken": csrf, Origin: baseURL },
      });
      assert.equal(reset.status(), 204);
    }
    await context.close();
  }
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    for (const [width, height] of [
      [1440, 900],
      [390, 844],
      [320, 700],
      [720, 450],
    ]) {
      if (process.env.GDS_WIDTH && Number(process.env.GDS_WIDTH) !== width)
        continue;
      await exercise(browser, width, height, width === 1440 || width === 390);
      console.log(width, "OK");
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
