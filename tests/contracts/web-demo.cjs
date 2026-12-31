// Cenários visuais de T04. Não validam a correção do motor Django.
const { createRequire } = require("node:module");
const path = require("node:path");
const assert = require("node:assert/strict");
const fromDesign = createRequire(path.resolve(__dirname, "../../design/base/package.json"));
const { chromium, expect } = fromDesign("@playwright/test");
const { AxeBuilder } = fromDesign("@axe-core/playwright");
const baseURL = "http://127.0.0.1:8080";

async function run(browser, width, height) {
  const ctx = await browser.newContext({baseURL, viewport: {width, height}, reducedMotion: "reduce"});
  const p = await ctx.newPage();
  p.setDefaultTimeout(6000);
  const errors = [];
  p.on("pageerror", error => errors.push(error.message));
  const role = (type, name) => p.getByRole(type, {name, exact: true});
  const button = name => role("button", name);
  const enter = async locator => {
    await locator.focus();
    await p.keyboard.press("Enter");
  };
  async function check(view) {
    await p.locator("main h1").waitFor();
    const outside = await p.evaluate(() => {
      const overflow = [...document.querySelectorAll("button, main a, main h1, main h2")].filter(el=>{
        const rect = el.getBoundingClientRect();
        return rect.width && (rect.x < -1 || rect.right > innerWidth + 1);
      });
      return [document.documentElement.scrollWidth - innerWidth, ...overflow.map(el=>el.textContent)];
    });
    assert.deepEqual(outside, [0], width+"px "+view+": "+outside.join(" / "));
    if (width === 390 || width === 1440) {
      await p.screenshot({path: "test-results/t04/"+width+"-"+view+".png", fullPage: true});
      const result = await new AxeBuilder({page:p}).withTags(["wcag2a","wcag2aa","wcag21aa","wcag22aa"]).analyze();
      for (const v of result.violations) errors.push([view, v.id, v.nodes.map(n=>n.target)]);
    }
  }
  try {
    await p.goto("/");
    await check("inicio");
    if (width === 1440) {
      await enter(button("Ativar tema claro"));
      await expect(p.locator("html")).toHaveAttribute("data-theme","light");
      await enter(button("English"));
      await expect(p.locator("html")).toHaveAttribute("lang","en");
      await p.reload();
      await expect(p.locator("html")).toHaveAttribute("lang","en");
      await enter(button("Português (Brasil)"));
    }
    await enter(role("link","Abrir missão"));
    await p.waitForURL("**/trilha");
    await check("trilha");
    await enter(role("link","Iniciar prova"));
    await p.waitForURL("**/arena");
    await check("arena");
    const answer = width === 390 || width === 720 ? "Leitor" : "Editor";
    await role("radio","Leitor").press("Space");
    if (answer === "Editor") await p.keyboard.press("ArrowDown");
    await expect(role("radio",answer)).toBeChecked();
    await enter(button("Simular falha"));
    await expect(button("Conferir")).toBeDisabled();
    await check("falha");
    await enter(button("Tentar novamente"));
    await expect(role("radio",answer)).toBeChecked();
    await p.goto("/");
    await expect(p.getByText(/20 respostas salvas nesta prova/)).toBeVisible();
    await enter(role("link","Continuar prova"));
    await expect(role("radio",answer)).toBeChecked();
    await enter(button("Conferir"));
    await p.waitForURL("**/conferencia");
    await check("conferencia");
    await enter(button("Enviar exame"));
    const confirm = p.getByRole("alertdialog").getByRole("button",{name:"Enviar exame"});
    if (width === 390) {
      await p.route("**/conferencia", route => route.abort(), {times: 1});
      await enter(confirm);
      await expect(p.getByText(/Não foi possível enviar/)).toBeVisible();
    }
    await enter(confirm);
    await p.waitForURL("**/resultado");
    await expect(p.locator("main h1")).toHaveText(answer === "Leitor" ? "Aprovado" : "Em revisão");
    await expect(p.locator("main")).toContainText(answer === "Leitor" ? "81%" : "80%");
    await check("resultado");
    await enter(role("link","Abrir revisão comentada"));
    await p.waitForURL("**/revisao");
    await check("revisao");
    await p.goto("/mapa");
    await check("mapa");
    assert.deepEqual(errors, []);
    console.log(width,"px OK");
  } finally { await ctx.close(); }
}

(async () => {
  const browser = await chromium.launch({channel: "chrome"});
  try {
    for (const [width, height] of [[320,700], [390,844], [720,450], [1440,900]]) {
      try { await run(browser, width, height); }
      catch(error) { console.error(width, error); process.exitCode = 1; }
    }
  } finally { await browser.close(); }
})();
