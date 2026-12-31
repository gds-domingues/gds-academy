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
  if (user !== "student") {
    await p.getByRole("link", { name: "Content Studio", exact: true }).click();
    await p.getByText("Fila editorial", { exact: true }).waitFor();
  }
  return p;
}
async function shot(p, label) {
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    "refluxo " + label,
  );
  await p.screenshot({
    path: "test-results/studio/" + label + ".png",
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
  const author = await login(browser, "author", 1440);
  const reviewer = await login(browser, "reviewer", 390);
  const admin = await login(browser, "admin", 1440);
  const student = await login(browser, "student", 390);
  assert.equal((await student.request.get("/api/v1/studio")).status(), 403);
  await click(author, "Fontes");
  await author.getByLabel("Arquivo autorizado").setInputFiles({
    name: "manual.md",
    mimeType: "text/markdown",
    buffer: Buffer.from(
      "# Evidências\nToda autorização exige responsável e data.",
    ),
  });
  await click(author, "Confirmar importação");
  await author.getByText("manual.md", { exact: true }).first().waitFor();
  await click(admin, "Fontes");
  await expect
    .poll(
      async () => {
        if (await btn(admin, "Liberar fonte").count()) return true;
        await click(admin, "Atualizar");
        return false;
      },
      { timeout: 20000 },
    )
    .toBe(true);
  admin.once("dialog", (d) => d.accept());
  await click(admin, "Liberar fonte");
  await admin.getByText("Fonte conferida").waitFor();
  await click(author, "Novo item");
  await click(author, "Questão");
  await author.locator("select[name=source]").selectOption({ index: 1 });
  await author.locator("select[name=map]").selectOption({ index: 1 });
  const row = JSON.parse(
    readFileSync(
      "fixtures/demo/questions/demo_seguranca_mais_a.jsonl",
      "utf8",
    ).split("\n")[0],
  );
  const fill = (name, text) => author.locator("[name=" + name + "]").fill(text);
  await fill("stem", row.stem);
  await fill("explanation", row.explanation);
  for (const [i, o] of row.options.entries()) {
    await fill("text" + i, o.text);
    await fill("why" + i, o.rationale);
    await author
      .locator("select[name=score" + i + "]")
      .selectOption(String(o.score));
  }
  await author.locator("input[name=checked]").check();
  await shot(author, "autor");
  await click(author, "Enviar para revisão");
  await btn(author, "Voltar à fila").waitFor();
  const open = async (p) => {
    await click(p, "Atualizar");
    await p.getByRole("button").filter({ hasText: row.stem }).first().click();
    await btn(p, "Prévia do aluno").waitFor();
  };
  await open(reviewer);
  await shot(reviewer, "cega");
  assert(
    !/Proposta|Justificativa/.test(await reviewer.locator("main").innerText()),
  );
  const fields = reviewer.locator("form select");
  await expect(fields).toHaveCount(5);
  for (let i = 0; i < 5; i++) {
    const line = await fields.nth(i).locator("..").innerText();
    const option = row.options.find((o) => line.includes(o.text));
    await fields.nth(i).selectOption(String(option.score));
  }
  await click(reviewer, "Registrar e comparar");
  await reviewer
    .getByLabel("Parecer")
    .fill("Exemplo conferido no caderno de teste.");
  await click(reviewer, "Aprovar");
  await reviewer.getByText(/Aprovado · v1/).waitFor();
  await click(admin, "Fila");
  await open(admin);
  await admin.getByRole("checkbox").check();
  await click(admin, "Confirmar publicação");
  await btn(admin, "Retirar da seleção").waitFor();
  await click(admin, "Prévia do aluno");
  assert(!(await admin.locator("main").innerText()).includes(row.explanation));
  await click(admin, "Voltar ao item");
  await admin.getByLabel("Parecer").fill("Fim do ensaio.");
  await click(admin, "Retirar da seleção");
  await admin.getByText(/Retirado · v1/).waitFor();
  console.log(
    "OK login de quatro perfis, Celery, revisão, autorização, publicação, prévia e retirada",
  );
}
(async () => {
  const start = Date.now();
  assert(!linux(["docker", "volume", "ls", "-q"]).includes(name));
  assert(!dc(["ps", "-aq"]).trim());
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    dc(["up", "--no-build", "-d", "--wait", "--wait-timeout", "150"]);
    py(
      readFileSync("tests/contracts/studio_fixture.py", "utf8") +
        "\nprepare(" +
        JSON.stringify(creds) +
        ")\n",
    );
    await scenario(browser);
    if (process.argv.includes("--interrupt-worker")) {
      const probe = readFileSync("tests/contracts/recovery_worker.py", "utf8");
      console.log(py(probe + "\nrun('start')\n").trim());
      dc(["stop", "-t", "0", "worker"]);
      dc(["up", "--no-deps", "-d", "--no-build", "--wait", "worker"]);
      console.log(py(probe + "\nrun('recover')\n").trim());
    }
    console.log("Duração", Math.round((Date.now() - start) / 1000), "s");
  } catch (err) {
    for (const [i, c] of browser.contexts().entries()) {
      const p = c.pages()[0];
      if (!p) continue;
      console.error(
        i,
        new URL(p.url()).pathname,
        (await p.locator("main [role=alert]").allTextContents())
          .join(" ")
          .slice(0, 150),
      );
    }
    throw err;
  } finally {
    await browser.close();
    dc(["down", "--volumes"]);
  }
})().catch((e) => {
  console.error(e.message.slice(-650));
  process.exitCode = 1;
});
