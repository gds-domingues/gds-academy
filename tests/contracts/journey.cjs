const {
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
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      "largura " + label,
    );
    await p.screenshot({
      path: "test-results/journey/" + width + "-" + label + ".png",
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
    py(`import django
django.setup()
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from modules.catalog.models import Enrollment, Chapter
from modules.assessment.attempts.services import start
from modules.assessment.grading.services import submit
from modules.rewards.models import Evidence
assert settings.DEMO_MODE and not settings.IS_PRODUCTION
entry=Enrollment.objects.get(is_active=True)
chapter=Chapter.objects.get(edition=entry.edition,position=1)
attempt,_=start(entry.user,chapter.pk)
submit(entry.user,attempt["id"],"treino",True)
Evidence.objects.filter(item__attempt_id=attempt["id"]).update(observed_at=timezone.now()-timedelta(days=2))
`);
    await link.click();
    await btn("Começar missão").waitFor();
    await check("hoje");
    await click("Agenda");
    await p.getByLabel("Minutos por dia").fill("45");
    await p.getByLabel("Dom", { exact: true }).check();
    await p.getByLabel(/Modo foco/).check();
    await click("Recalcular agenda");
    await p.getByText("Alterações salvas.").waitFor();
    await check("agenda");
    await click("Caderno de erros");
    await p.getByText("Resposta original e anotações").click();
    await p
      .getByLabel("O que causou o erro?")
      .fill("Preciso conferir a origem.");
    await click("Salvar hipótese");
    await p.getByText("Alterações salvas.").waitFor();
    await check("caderno");
    await p.getByRole("radio").first().check();
    await click("Conferir escolha");
    await click("Difícil");
    await p.getByText(/Revisão registrada/).waitFor();
    await click("Hoje");
    await click("Começar missão");
    for (let i = 1; i <= 3; i++) {
      await p.getByText("Decisão " + i + " de 3").waitFor();
      if (i === 2) {
        await click("Pausar treino");
        await btn("Retomar treino").waitFor();
        await p.reload();
        await click("Retomar treino");
        await p.getByText("Decisão 2 de 3").waitFor();
        await check("treino");
      }
      await p.getByRole("radio").first().check();
      await click("Confirmar decisão");
    }
    await p.getByText("Resultado do treino").waitFor();
    assert(!(await p.locator("main").innerText()).includes("XP"));
    await check("resultado");
    await click("Histórico");
    await p.getByRole("button", { name: /Missão diária ·/ }).waitFor();
    await click("Agenda");
    await expect(p.getByLabel("Minutos por dia")).toHaveValue("45");
    await p.goto("/evolucao");
    await btn("Ampliar").waitFor();
    await click("Ampliar");
    await p.getByText("110%", { exact: true }).waitFor();
    await check("galaxy");
    await click("Exibir lista");
    await p
      .getByLabel("Buscar livro, competência ou estado")
      .fill("sem-correspondencia");
    await p.getByText("Nenhuma habilidade encontrada.").waitFor();
    await p.getByLabel("Buscar livro, competência ou estado").fill("");
    await p.getByLabel("Agrupar por").selectOption("day");
    await p.getByText(/20 decisões\s*· 20 famílias distintas/).waitFor();
    await check("serie");
    await p
      .getByRole("combobox", { name: "Objetivo", exact: true })
      .selectOption({ index: 1 });
    await expect(p.locator("tbody tr")).toHaveCount(1);
    await p.goto("/simulados");
    await p.getByText("Estimativa preliminar").waitFor();
    await check("prontidao");
    const response = p.waitForResponse(
      (r) => r.url().endsWith("/me/exams") && r.request().method() === "POST",
    );
    await p.getByRole("button", { name: /Iniciar simulado/ }).click();
    const initial = (await (await response).json()).result;
    assert.equal(initial.questions.length, 15);
    assert(
      !/"(key|credit|explanation|score|family|version_id)"\s*:/.test(
        JSON.stringify(initial.questions),
      ),
    );
    await p.getByRole("radio").first().check();
    await click("Salvar resposta");
    await click("Marcar para revisão");
    await btn("Item 1 marcado respondido").waitFor();
    await p.reload();
    await click("Retomar simulado");
    await btn("Item 1 marcado respondido").waitFor();
    await check("simulado");
    for (let n = 11; n <= 15; n++) {
      await click("Item " + n);
      const fields = p.getByRole("combobox");
      await fields.first().waitFor();
      for (let i = 0; i < (await fields.count()); i++)
        await fields.nth(i).selectOption({ index: i + 1 });
      await click("Salvar resposta");
      await btn("Item " + n + " respondido").waitFor();
    }
    await check("pbq");
    await click("Conferir entrega");
    await p.getByText(/9 em branco · 1 marcados/).waitFor();
    await click("Entregar simulado");
    await p.getByText("Resultado do simulado").waitFor();
    await check("correcao");
    if (width === 390) {
      await click("Ver prontidão e histórico");
      await p.getByRole("button", { name: /Iniciar simulado/ }).click();
      await btn("Item 1").waitFor();
      const probe = `import django
django.setup()
from django.conf import settings
from modules.exams.models import Simulation
from django.utils import timezone
assert settings.DEMO_MODE and not settings.IS_PRODUCTION
`;
      py(
        probe +
          "assert Simulation.objects.filter(finished=None).update(deadline=timezone.now())==1",
      );
      await expect
        .poll(
          () =>
            py(
              probe + "print(Simulation.objects.filter(finished=None).count())",
            ).trim(),
          { timeout: 65000, intervals: [4000, 7000] },
        )
        .toBe("0");
      await p.reload();
      await p
        .getByRole("button", { name: /0 pontos$/ })
        .last()
        .waitFor();
      console.log("OK expiração independente no worker");
    }
    p.once("dialog", (d) => d.accept());
    await click("Apagar demonstração e sair");
    await btn("Explorar demonstração").waitFor();
    console.log(
      width,
      "OK agenda, nota, revisão, missão, retomada, histórico, axe",
    );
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
