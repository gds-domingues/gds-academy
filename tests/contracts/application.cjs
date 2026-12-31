const {
  readFileSync,
  chromium,
  expect,
  AxeBuilder,
  assert,
  linux,
  name,
  baseURL,
  dc,
  py,
} = require("./disposable.cjs");
async function scenario(browser, width) {
  const context = await browser.newContext({
    baseURL,
    viewport: { width, height: 900 },
    reducedMotion: "reduce",
  });
  const p = await context.newPage();
  p.setDefaultTimeout(15000);
  const btn = (name) => p.getByRole("button", { name, exact: true });
  const click = async (name) => {
    await expect(btn(name)).toBeEnabled();
    await btn(name).press("Enter");
  };
  const check = async (label) => {
    console.log(width, label);
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      "largura " + label,
    );
    await p.screenshot({
      path: "test-results/application/" + width + "-" + label + ".png",
      fullPage: true,
    });
    const result = await new AxeBuilder({ page: p })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
      .analyze();
    assert.deepEqual(
      result.violations.map((v) => [v.id, v.nodes[0].target]),
      [],
      label,
    );
  };
  try {
    await p.goto("/");
    await click("Explorar demonstração");
    const link = p.getByRole("link", {
      name: "Missões e revisão",
      exact: true,
    });
    await link.waitFor();
    await p.goto("/argus");
    await p
      .getByRole("combobox", { name: "Modo", exact: true })
      .selectOption("teach");
    await p.getByLabel("Pergunta", { exact: true }).fill("identidade");
    await p
      .getByLabel("Sua explicação")
      .fill(
        "Verifico por canal cadastrado. Por exemplo, consulto o diretório.",
      );
    const consent = p.getByLabel("Salvar esta consulta no histórico");
    await expect(consent).not.toBeChecked();
    await consent.check();
    await click("Perguntar");
    await p.getByText("Critérios de análise").waitFor();
    await expect(consent).not.toBeChecked();
    await check("argus");
    const source = p.getByRole("link", { name: /Abrir fonte/ }).first();
    const title = (await source.innerText()).split(" · ").at(-1);
    await source.click();
    await expect(p.locator("#leitura")).toHaveText(title);
    await p.goto("/argus");
    await click("Esquecer");
    await p.getByText(/Nenhuma consulta salva/).waitFor();
    await p.goto("/laboratorios");
    await click(width === 390 ? "Titular confirma" : "Titular nega");
    const answers = [
      /Investigar uma sequência/,
      /Conferir relato/,
      width === 390 ? /Reduzir a urgência/ : /Priorizar a suspeita/,
      width === 390 ? /Registrar a confirmação/ : /Escalar a sessão/,
      /Informar sinais/,
      /Vincular horários/,
    ];
    for (const [i, answer] of answers.entries()) {
      if (i === 2) {
        await p.getByRole("button", { name: answer }).waitFor();
        await p.reload();
        await click(width === 390 ? "Titular confirma" : "Titular nega");
      }
      await p.getByRole("button", { name: answer }).click();
    }
    await click("Alterar decisão");
    await p.getByRole("button", { name: answers[3] }).click();
    await click("Concluir e avaliar");
    await p.getByText("Relatório · 100/100").waitFor();
    const download = p.waitForEvent("download");
    await p.getByText("Exportar relatório sintético").click();
    const report = JSON.parse(
      readFileSync(await (await download).path(), "utf8"),
    );
    assert.equal(report.details.length, 6);
    assert.equal(report.score, 100);
    await check("relatorio");
    py(`import django
django.setup()
from django.conf import settings
from modules.catalog.models import Enrollment, Chapter
from modules.assessment.attempts.models import AttemptItem
from modules.assessment.attempts.services import start,save
from modules.assessment.grading.services import submit
assert settings.DEMO_MODE and not settings.IS_PRODUCTION
entry=Enrollment.objects.get(is_active=True)
for chapter in Chapter.objects.filter(edition=entry.edition).order_by("position"):
    attempt,_=start(entry.user,chapter.pk)
    for item in AttemptItem.objects.filter(attempt_id=attempt["id"]):
        choices=item.choices()
        token=next(t for t,k in item.options if choices[k].score==100)
        save(entry.user,attempt["id"],item.slot,{"selected":token,"revision":0,"active_seconds":4})
    submit(entry.user,attempt["id"],"carreira-"+str(chapter.position),True)
`);
    await p.goto("/carreira");
    await click("Entrevista simulada");
    await check("entrevista");
    await click("Trilhas e portfólio");
    await click("Revisar evidência");
    await expect(btn("Criar link")).toBeDisabled();
    await p.getByLabel(/Revisei a prévia/).check();
    await click("Criar link");
    await p.getByText("Link de verificação ativo.").waitFor();
    await check("portfolio");
    const visitor = await browser.newPage({ viewport: { width, height: 900 } });
    const verify = async (expected) => {
      const url = await p.getByText("Abrir verificação").getAttribute("href");
      await visitor.goto(url);
      await visitor.getByText(expected, { exact: true }).waitFor();
      const body = await visitor.locator("body").innerText();
      assert(!/Aluna Aurora|2000|cadastrado|cooperativa/i.test(body));
      p.once("dialog", (d) => d.accept());
      await click("Revogar link");
      await p.getByText(/Link revogado/).waitFor();
      await visitor.reload();
      await visitor.getByText(/Registro indisponível/).waitFor();
      assert(!dc(["logs", "--no-color"]).includes(url.split("#")[1]));
    };
    await verify("Prática concluída acima de 80 pontos");
    await p.getByLabel("Nome no certificado").fill("Aluna Aurora");
    await click("Revisar certificado");
    await p.getByLabel(/Revisei a prévia/).check();
    await click("Emitir certificado");
    await p.getByText("Link de verificação ativo.").waitFor();
    await p.reload();
    await p.getByText("Aluna Aurora", { exact: true }).waitFor();
    await check("certificado");
    await verify("Conclusão interna verificada");
    await visitor.close();
    p.once("dialog", (d) => d.accept());
    await click("Apagar demonstração e sair");
    await btn("Explorar demonstração").waitFor();
    console.log(
      width,
      "OK tutor, laboratório, portfólio, verificação, revogação, certificado e axe",
    );
  } catch (e) {
    console.log(
      "Etapa",
      new URL(p.url()).pathname,
      (await p.getByRole("alert").allTextContents()).map((t) => t.slice(0, 80)),
    );
    throw e;
  } finally {
    await context.close();
  }
}
(async () => {
  assert(!linux(["docker", "volume", "ls", "-q"]).includes(name));
  assert(!dc(["ps", "-aq"]).trim());
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    dc(["up", "--no-build", "-d", "--wait", "--wait-timeout", "150"]);
    dc(["exec", "-T", "api", "python", "manage.py", "seed_demo"]);
    for (const width of [390, 1440]) await scenario(browser, width);
  } finally {
    await browser.close();
    dc(["down", "--volumes"]);
  }
})().catch((e) => {
  console.error(e.message.slice(-750));
  process.exitCode = 1;
});
