<div align="center">

<img src="docs/assets/gds-academy.png" width="100%" alt="GDS Academy — Estude o caso. Tome a decisão. Entenda o resultado.">

# GDS Academy

**Uma plataforma de estudo de segurança da informação para rodar no seu computador.**

[Começar com Docker](#começar-com-docker) · [Como funciona](#como-funciona) · [Content Studio](#content-studio) · [Arquitetura](#arquitetura) · [Revisão da API e interface](docs/revisao-vice.md) · [Desenvolvimento](#desenvolvimento)

`v0.2.0` &nbsp; `Português do Brasil` &nbsp; `Next.js` &nbsp; `Django REST` &nbsp; `Docker Compose`

</div>

> [!TIP]
> **Você atenderia a este pedido?**
>
> Uma pessoa liga para a cooperativa Ipê. Perdeu o celular e precisa entrar no sistema antes do fechamento da folha. Ela sabe o nome do gestor, informa o número do crachá e pede o código de acesso em outro telefone.

<details>
<summary><strong>Escolha uma ação antes de abrir o comentário</strong></summary>

**Consulte o diretório da cooperativa e retorne a ligação pelo canal cadastrado.** Quem fez o pedido também forneceu o novo telefone. Enviar o código para esse número permitiria que a mesma pessoa solicitasse e confirmasse a mudança.

Se ninguém atender no contato cadastrado, mantenha o pedido pendente e siga o procedimento alternativo aprovado. Registre o canal usado, quem confirmou a identidade e o horário.

É assim que uma lição se conecta à prática. A prova avalia a decisão, o resultado explica o crédito recebido e o caderno de erros ajuda a escolher o que revisar.

</details>

## Começar com Docker

A estreia inclui uma demonstração com **2 livros de exemplo, 4 capítulos, 6 lições e 80 questões fictícias**. O acervo privado de autor e os dados de alunos ficam fora desta distribuição.

Use Linux ou Ubuntu no WSL, Python 3.10+, Docker Engine com Buildx e Compose v2 com suporte a `--wait`. A primeira construção baixa imagens e dependências. No Windows, prefira clonar ou extrair o projeto no diretório pessoal do Ubuntu.

Na raiz de uma cópia nova, execute no terminal Linux

```sh
python3 scripts/bootstrap.py --demo --project-name gds-academy
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 240
docker compose exec -T api python manage.py seed_demo
python3 scripts/smoke.py
```

Abra **[GDS Academy em localhost](http://127.0.0.1:8080/)** e clique em **Explorar demonstração**. O sistema cria uma conta temporária sem pedir senha. Para excluir essa conta e as respostas associadas, escolha **Apagar demonstração e sair**.

| Para fazer isto | Execute na raiz do projeto |
| --- | --- |
| Conferir o estado dos serviços | `docker compose ps -a` |
| Parar sem apagar o progresso | `docker compose stop` |
| Retomar a instalação | `docker compose up -d --no-build --wait` |
| Ver os últimos eventos | `docker compose logs --tail 50 api web proxy` |
| Manter o Ubuntu ativo no WSL | `docker compose wait proxy` |

> [!IMPORTANT]
> A primeira execução usa a porta local 8080. Se ela estiver ocupada, acrescente `--port 8090` ao comando de bootstrap e use `python3 scripts/smoke.py --url http://127.0.0.1:8090`. Mantenha o mesmo nome de projeto, os segredos e os volumes ao reabrir a instalação.

## Como funciona

### 01 · Leia no seu ritmo

Abra a trilha, escolha uma lição e faça uma anotação privada. Ao trocar de seção, a plataforma salva sua posição. O leitor formata títulos, listas, tabelas, trechos de código, citações e destaques. Na primeira aula da cooperativa Ipê, compare os sinais de alerta com as ações recomendadas.

<details>
<summary><strong>Ver a lição no computador e no celular</strong></summary>

<p align="center">
  <img src="docs/assets/leitor.png" width="69%" alt="Leitor em tema escuro com o exemplo, três passos de verificação e notas privadas">
  <img src="docs/assets/leitor-celular.png" width="24%" alt="Tema claro no celular com a tabela de sinais e ações">
</p>

</details>

### 02 · Tome 20 decisões

Cada questão apresenta cinco alternativas. Uma decisão pode resolver parte do problema e deixar uma condição importante em aberto. Por isso, a prova de capítulo admite **0, 20, 50, 75 ou 100 pontos** por resposta. Você pode marcar uma questão, voltar a ela e conferir se há respostas em branco antes de entregar.

| Resultado | O que acontece |
| --- | --- |
| 1.600 de 2.000 pontos · 80% | O próximo capítulo continua bloqueado. O aluno pode revisar e tentar novamente. |
| 1.605 de 2.000 pontos · 80,25% | O próximo capítulo é liberado. |

A aprovação exige **mais de 80%**. A API calcula a nota e só apresenta as justificativas depois da entrega. O XP acompanha a atividade separadamente. Essa regra pedagógica é própria da plataforma e não representa a nota de uma certificação oficial.

### 03 · Descubra o que revisar

| Área | O que experimentar |
| --- | --- |
| [Missões e revisão](docs/runbook/jornada.md) | Transforme um erro em cartão, agende a próxima revisão e ajuste o tempo de estudo. |
| [Evolução e Galaxy](docs/runbook/intelligence.md) | Acompanhe competências por objetivo, compare períodos e volte às provas de origem. |
| [Laboratórios e ARGUS](docs/runbook/aplicacao.md) | Investigue situações fictícias, confira consequências e consulte fontes das aulas. |
| [Simulados](docs/runbook/simulados.md) | Resolva decisões e tarefas práticas com tempo limitado e rubrica própria. |
| [Instituição e comunidade](docs/runbook/instituicao.md) | Organize turmas, convide participantes e acompanhe atividades coletivas. |

## Content Studio

Quem ensina pode preparar uma edição, conferir a origem de cada trecho e acompanhar as versões de uma questão. O autor cria o material. Um revisor independente resolve o item antes de conhecer a classificação proposta. O editor confere o parecer e as permissões para publicar no catálogo local.

Para experimentar esses papéis, execute **uma única vez** na instalação de demonstração

```sh
docker compose exec api python manage.py seed_studio
```

Guarde as credenciais geradas em local privado. Use perfis separados do navegador para cada papel e acesse o [Studio](http://127.0.0.1:8080/studio). O [guia editorial](docs/runbook/studio.md) explica a importação, a revisão e a publicação.

> [!NOTE]
> **Prévia do aluno** e leitor usam a mesma formatação. O texto importado é tratado como conteúdo. Links aparecem como texto e imagens externas não são carregadas. Ilustrações autorizadas seguem o fluxo de mídia da aplicação.

## Arquitetura

[![Do estudo à revisão e do navegador ao banco de dados](docs/assets/funcionamento.png)](docs/assets/funcionamento.png)

O Caddy expõe uma porta em `127.0.0.1`. As páginas são servidas pelo Next.js. A API Django gerencia acesso, correção, progresso e histórico. O PostgreSQL mantém os registros, enquanto Redis e Celery cuidam da fila e do processamento de tarefas. A mídia fica em um volume separado.

Na inicialização, `migrate` termina com código zero e os sete serviços permanentes ficam ativos. Para investigar uma falha, comece por `docker compose ps -a` e pelas [verificações de operação](docs/runbook/README.md).

## Desenvolvimento

| Diretório | Conteúdo |
| --- | --- |
| [apps/web](apps/web) | Interface em Next.js, React e TypeScript, com testes Vitest |
| [apps/api](apps/api) | API Django, regras pedagógicas, tarefas Celery e testes pytest |
| [contracts](contracts) | [OpenAPI](contracts/openapi/openapi.yaml), exemplos e critérios de avaliação |
| [fixtures/demo](fixtures/demo) | Conteúdo sintético reproduzível |
| [infra](infra) | Imagens Docker, proxy e empacotamento |
| [scripts](scripts) | Inicialização, testes, backup e recuperação |

Com Python 3.13, uv, Node.js 24+ e pnpm 12.31.0, execute as verificações locais separadamente

```sh
python3 scripts/check.py web
python3 scripts/check.py api
python3 tests/contracts/audit_demo.py
```

Para testar com PostgreSQL ou executar um ensaio de recuperação, siga o [manual de operação](docs/runbook/README.md#reproduzir-verificações). Para gerar uma distribuição com as imagens incluídas, use `python3 scripts/release.py` em Linux amd64. O [guia da distribuição Docker](infra/release/README.md) descreve a instalação desse pacote.

## Operação e privacidade

- [Instalação e cópia criptografada](docs/runbook/README.md#cópia-privada) · Preserve as chaves separadamente e teste a recuperação em volumes novos.
- [Atualização e retorno](docs/runbook/atualizacao.md) · Confira a compatibilidade das migrações antes da troca de imagens.
- [Notas da estreia](CHANGELOG.md) · Veja o que mudou na versão 0.2.0.

Use somente dados fictícios na demonstração. A configuração padrão atende em HTTP local. Mantenha livros, bancos reais, credenciais, arquivos de ambiente e backups fora do Git.
