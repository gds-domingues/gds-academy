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
  randomBytes,
  readFileSync,
} = require("./disposable.cjs");
const creds = Object.fromEntries(
  ["author", "reviewer", "admin", "student"].map((k) => [
    k,
    randomBytes(24).toString("hex"),
  ]),
);
const btn = (p, name) => p.getByRole("button", { name, exact: true });
const click = (p, name) => btn(p, name).click();
async function login(browser, user, width) {
  const ctx = await browser.newContext({
    baseURL,
    viewport: { width, height: 900 },
    reducedMotion: "reduce",
  });
  const p = await ctx.newPage();
  p.setDefaultTimeout(12000);
  await p.goto("/");
  await p.getByLabel("Usuário", { exact: true }).fill("teste_" + user);
  await p.getByLabel("Senha", { exact: true }).fill(creds[user]);
  await click(p, "Entrar");
  await btn(p, "Sair").waitFor();
  await p.getByRole("link", { name: "Instituição", exact: true }).click();
  await p.getByText("Organização atual").waitFor();
  return p;
}
async function shot(p, label) {
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    "refluxo " + label,
  );
  await p.screenshot({
    path: "test-results/institution/" + label + ".png",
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
}
async function scenario(browser) {
  const a = await login(browser, "admin", 1440);
  const p = await login(browser, "student", 390);
  await a.getByLabel(/Nome da nova turma/).fill("Norte");
  await click(a, "Criar turma");
  await a.getByLabel("Prazo").fill("2030-05-02");
  await click(a, "Atribuir edição ou atualizar prazo");
  await a.getByText(/Relatório oculto/).waitFor();
  await shot(a, "gestao");
  await click(a, "Gerar convite de aluno");
  const token = await a.getByLabel(/Convite de uso único/).inputValue();
  await p.getByLabel("Código de convite").fill(token);
  await click(p, "Aceitar convite e entrar");
  await click(p, "Ativar matrícula");
  await p.getByText(/Matrícula ativa/).waitFor();
  await shot(p, "aluno");
  await p.goto("/comunidade");
  await p
    .getByRole("combobox", { name: "Equipe" })
    .selectOption({ label: "Norte" });
  await click(p, "Aceito participar da equipe");
  await click(p, "Aceito aparecer no placar");
  await p.getByText(/1º · Ipê-/).waitFor();
  await p.getByRole("button", { name: /Preservar os dois/ }).click();
  await p.getByText("Decisão 2 de 3").waitFor();
  await p.reload();
  await p
    .getByRole("combobox", { name: "Equipe" })
    .selectOption({ label: "Norte" });
  await p.getByText("Decisão 2 de 3").waitFor();
  await shot(p, "equipe");
  await p.getByRole("button", { name: /Resumo sem identificadores/ }).click();
  await p.getByRole("button", { name: /Registrar responsável/ }).click();
  await p.getByText(/Distintivo Plantonista/).waitFor();
  await click(p, "Sair da equipe e do placar");
  await btn(p, "Aceito participar da equipe").waitFor();
  assert(!dc(["logs", "--no-color"]).includes(token));
  await a.reload();
  a.once("dialog", (d) => d.accept());
  await click(a, "Remover");
  await expect(btn(a, "Remover")).toHaveCount(0);
  await p.goto("/instituicao");
  await p.getByText("Nenhuma edição atribuída à turma.").waitFor();
  console.log(
    "OK convite, plano, matrícula, relatório oculto, equipe, reconexão, saída, remoção e axe",
  );
}
(async () => {
  assert(!linux(["docker", "volume", "ls", "-q"]).includes(name));
  assert(!dc(["ps", "-aq"]).trim());
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    dc(["up", "--no-build", "-d", "--wait", "--wait-timeout", "150"]);
    dc(["exec", "-T", "api", "python", "manage.py", "seed_demo"]);
    py(`import django
django.setup()
from modules.accounts.models import User
from django.conf import settings
assert settings.DEMO_MODE and not settings.IS_PRODUCTION
for role,key in ${JSON.stringify({ admin: creds.admin, student: creds.student })}.items():
    u=User.objects.create_user("teste_"+role,key)
    u.memberships.update(role=role)
`);
    await scenario(browser);
  } finally {
    await browser.close();
    dc(["down", "--volumes"]);
  }
})().catch((e) => {
  console.error(e.message.slice(-540));
  process.exitCode = 1;
});
