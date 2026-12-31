const { chromium, expect } = require("../base/node_modules/@playwright/test");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const baseURL = "http://127.0.0.1:8080";
async function check(width, zoom) {
  const context = await chromium.launchPersistentContext("", {
    channel: "chrome",
    baseURL,
    reducedMotion: "reduce",
    viewport: zoom ? null : { width, height: width === 390 ? 844 : 900 },
    args: ["--window-size=1440,1000"],
  });
  const page = context.pages()[0];
  const key = (k) => page.keyboard.press(k);
  const role = (kind, name) => page.getByRole(kind, { name, exact: true });
  const button = (name) => role("button", name);
  const main = page.locator("main");
  const snap = async (label) => {
    await page.evaluate(() => document.fonts.ready);
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      "refluxo " + label,
    );
    await page.screenshot({
      path: __dirname + "/" + (zoom ? "zoom" : width) + "-" + label + ".png",
      fullPage: true,
    });
  };
  async function tabTo(target) {
    await target.waitFor();
    for (let i = 0; i < 55; i++) {
      if (await target.evaluate((el) => document.activeElement === el)) return;
      await key("Tab");
    }
    throw Error("Foco inacessível " + target);
  }
  try {
    page.setDefaultTimeout(8000);
    if (zoom) {
      await page.goto("chrome://settings/appearance");
      await page.locator("#zoomLevel").selectOption("2");
      await page.goto(pathToFileURL(__dirname + "/../base/index.html").href);
      await expect.poll(() => page.evaluate(() => devicePixelRatio)).toBe(2);
      await snap("prototipo");
    }
    await page.goto("/");
    if (zoom)
      await expect.poll(() => page.evaluate(() => devicePixelRatio)).toBe(2);
    console.log(
      width,
      await page.evaluate(() => [innerWidth, innerHeight, devicePixelRatio]),
    );
    await tabTo(button("Explorar demonstração"));
    await key("Enter");
    await role("link", "Estudar agora").waitFor();
    await snap("inicio");
    await tabTo(role("link", "Estudar agora"));
    await key("Enter");
    await tabTo(role("link", "Voltar à trilha"));
    await key("Enter");
    await tabTo(button("Iniciar prova"));
    await key("Enter");
    const radios = main.getByRole("radio");
    await expect(radios).toHaveCount(5);
    const question = await main.locator("legend").innerText();
    assert((await main.ariaSnapshot()).includes("group"));
    await tabTo(radios.first());
    await key("Space");
    await page.getByText("Resposta salva", { exact: true }).waitFor();
    await expect(radios.first()).toBeFocused({ timeout: 1800 });
    await key("ArrowDown");
    await expect(radios.nth(1)).toBeChecked();
    await expect(radios.nth(1)).toBeFocused();
    await snap("foco");
    if (!zoom && width === 1440) {
      for (const lang of ["English", "Português (Brasil)"]) {
        await tabTo(button(lang));
        await key("Enter");
        await expect(button(lang)).toHaveAttribute("aria-pressed", "true");
        await expect(main.locator("legend")).toHaveText(question);
        await expect(radios.nth(1)).toBeChecked();
      }
    }
    await page.addStyleTag({ content: "html {font-size: 125% !important}" });
    await tabTo(button("Marcar para revisar"));
    await context.setOffline(true);
    await key("Enter");
    await expect(main.getByRole("alert")).toContainText("conexão");
    await expect(radios.nth(1)).toBeChecked();
    await snap("falha");
    await context.setOffline(false);
    await tabTo(button("Recarregar"));
    await key("Enter");
    await page.waitForEvent("domcontentloaded");
    await expect(radios.nth(1)).toBeChecked();
    await expect(main.locator("legend")).toHaveText(question);
    await tabTo(button("Próxima"));
    await key("Enter");
    await expect(main.locator("h1")).toHaveText("Questão 2 de 20");
    await expect(main.locator("h1")).toBeFocused();
    console.log("OK teclado, zoom, falha, retomada e foco");
  } finally {
    await context.setOffline(false);
    try {
      const session = await context.request.get("/api/v1/session");
      if (session.ok() && (await session.json()).guest) {
        const token = (
          await (await context.request.get("/api/v1/auth/csrf")).json()
        ).csrf_token;
        const reset = await context.request.post("/api/v1/demo/reset", {
          headers: { "X-CSRFToken": token, Origin: baseURL },
        });
        assert.equal(reset.status(), 204);
      }
    } finally {
      await context.close();
    }
  }
}
(async () => {
  for (const [width, zoom] of [
    [1440, false],
    [390, false],
    [1440, true],
  ])
    await check(width, zoom);
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
