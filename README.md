<div align="center">

# GDS Academy

**Estude segurança da informação. Tome decisões. Entenda cada resultado.**

[**Baixar v0.3.0**](https://github.com/gds-domingues/gds-academy/releases/download/v0.3.0/gds-academy-0.3.0-github.zip) · [Instalar com Docker](#começar-com-docker) · [Como funciona](#como-funciona) · [Content Studio](#content-studio) · [Arquitetura](#arquitetura)

[![Painel da GDS Academy com a trilha de identidade e acesso, progresso e atalhos de estudo](docs/assets/painel-vice.png)](docs/assets/painel-vice.png)

`Português do Brasil` &nbsp; `Next.js` &nbsp; `Django REST` &nbsp; `Docker Compose`

</div>

A GDS Academy roda no seu computador. Leia uma lição, resolva uma prova de 20 decisões e use os comentários de cada alternativa para montar sua próxima revisão. A demonstração traz **2 livros de exemplo, 4 capítulos, 6 lições e 80 questões fictícias**.

## Novidades da v0.3.0

O pôr do sol em pixel art, os tons de Miami Vice e as janelas inspiradas no Windows 95 dão uma nova cara à plataforma. O ciano destaca ações e o rosa marca o XP. No leitor, o fundo liso mantém o foco no conteúdo.

| Onde | O que mudou |
| --- | --- |
| **Início** | Retome uma leitura ou uma prova antes de explorar os atalhos. A entrada ganhou um controle para exibir a senha e acesso direto à demonstração. |
| **Trilha e leitor** | A matrícula atualiza a trilha. O leitor recupera a posição se uma seção mudar, permite consultar notas antigas e exibe ilustrações sem seção definida. |
| **Provas** | Durante a gravação de uma resposta, a interface bloqueia novas escolhas. A entrega continua exigindo confirmação. |
| **Desempenho** | A revisão passou de cinco consultas de dados para duas e o mapa, de cinco para três. A API busca apenas as dez provas mais recentes para o painel. |
| **API** | Novos limites por conta e origem, controle de tamanho dos arquivos no Studio e conferência das regras de sessão das 50 operações documentadas. |

[Ver a revisão da API e da interface](docs/revisao-vice.md) · [Consultar o histórico de versões](CHANGELOG.md) · [Abrir a release](https://github.com/gds-domingues/gds-academy/releases/tag/v0.3.0)

<details>
<summary><strong>Ver a nova tela de entrada</strong></summary>

![Entrada com temas claro e escuro, formulário de acesso e demonstração da cooperativa Ipê](docs/assets/entrada-vice.png)

</details>

## Uma decisão para começar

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

[Baixe o ZIP da v0.3.0](https://github.com/gds-domingues/gds-academy/releases/download/v0.3.0/gds-academy-0.3.0-github.zip) e extraia o conteúdo. A distribuição inclui o código-fonte, a documentação e os exemplos fictícios. O acervo privado e os dados de alunos ficam fora do pacote.

Use Linux ou Ubuntu no WSL, Python 3.10+, Docker Engine com Buildx e Compose v2 com suporte a `--wait`. A primeira construção baixa imagens e dependências. No Windows, prefira clonar ou extrair o projeto no diretório pessoal do Ubuntu.

Para instalar a demonstração, abra o terminal Linux na pasta que contém `compose.yaml` e execute os comandos abaixo.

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

Para experimentar esses papéis, execute o comando abaixo **uma única vez** na instalação de demonstração.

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

Com Python 3.13, uv, Node.js 24+ e pnpm 12.31.0, execute as verificações locais separadamente.

```sh
python3 scripts/check.py web
python3 scripts/check.py api
python3 tests/contracts/audit_demo.py
```

Para testar com PostgreSQL ou executar um ensaio de recuperação, siga o [manual de operação](docs/runbook/README.md#reproduzir-verificações). Para gerar uma distribuição com as imagens incluídas, use `python3 scripts/release.py` em Linux amd64. O [guia da distribuição Docker](infra/release/README.md) descreve a instalação desse pacote.

## Operação e privacidade

- [Instalação e cópia criptografada](docs/runbook/README.md#cópia-privada) · Preserve as chaves separadamente e teste a recuperação em volumes novos.
- [Atualização e retorno](docs/runbook/atualizacao.md) · Confira a compatibilidade das migrações antes da troca de imagens.
- [Notas da versão](CHANGELOG.md) · Consulte as mudanças e as instruções de atualização da v0.3.0.

Use somente dados fictícios na demonstração. A configuração padrão atende em HTTP local. Mantenha livros, bancos reais, credenciais, arquivos de ambiente e backups fora do Git.
