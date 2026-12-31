<div align="center">

[![GDS Academy · Security+ SY0-701 · 5 capítulos, 20 aulas e 200 questões](docs/assets/aurora.svg)](https://github.com/gds-domingues/gds-academy/releases/tag/v0.4.0)

# GDS Academy

**Uma cooperativa fictícia, cinco desafios de segurança e uma decisão de cada vez.**

[**Baixar a v0.4.0**](https://github.com/gds-domingues/gds-academy/releases/download/v0.4.0/gds-academy-0.4.0-github.zip) &nbsp; · &nbsp; [**Instalar com Docker**](#instalar-com-docker) &nbsp; · &nbsp; [**Ver a trilha**](#a-trilha-security) &nbsp; · &nbsp; [**Como contribuir**](#como-contribuir)

`PT-BR` &nbsp; `Docker Compose` &nbsp; `Next.js` &nbsp; `Django REST` &nbsp; `PostgreSQL`

</div>

Um contrato terminou, mas a conta do fornecedor continua conectada. Você revoga as sessões, revisa permissões ou exige um segundo fator? **Na GDS Academy, a ordem das decisões importa.** Estude o caso, escolha uma ação e confira a justificativa de cada alternativa depois de entregar a prova.

Esta edição pública de testes traz o curso **Security+ SY0-701 · Cooperativa Aurora**. A plataforma roda na sua máquina, salva a leitura e permite refazer avaliações com novas questões. O treinamento é independente, com material fictício criado para a demonstração. Não há vínculo com a CompTIA nem questões oficiais de certificação.

## Instalar com Docker

Use Linux ou Ubuntu no WSL com Python 3.10+, Docker Engine, Buildx e Compose v2 com suporte a `--wait`. No WSL, use o diretório pessoal do Ubuntu, como `~/gds-academy`. A primeira execução precisa de internet para obter dependências.

```sh
git clone https://github.com/gds-domingues/gds-academy.git --branch v0.4.0 --depth 1
cd gds-academy
python3 scripts/demo.py
```

Se preferir o [ZIP da release](https://github.com/gds-domingues/gds-academy/releases/download/v0.4.0/gds-academy-0.4.0-github.zip), extraia os arquivos, abra o diretório de `compose.yaml` e execute só o último comando. O instalador prepara a base local, aplica as migrações, carrega as aulas e verifica os serviços.

### Acesso de teste

| Abrir após a instalação | Usuário | Senha | Perfil |
| --- | :---: | :---: | --- |
| [**Abrir a trilha no navegador**](http://127.0.0.1:8080/trilha) | `aluno` | `aluno` | Estudante já matriculado |

Escolha **Entrar** para salvar seu progresso em Aurora. O botão **Explorar demonstração** abre uma sessão temporária separada na cooperativa Ipê.

> [!WARNING]
> A senha é pública. Mantenha a demonstração em `127.0.0.1` e use apenas dados fictícios. Quem usar a mesma conta na mesma instalação verá as notas e tentativas dessa conta. Nunca exponha essa instalação à internet.

[![Painel da Aurora com a primeira aula, o progresso e os atalhos de estudo](docs/assets/aurora-inicio.png)](docs/assets/aurora-inicio.png)

<details>
<summary><strong>Porta ocupada, reinício e atualização de uma versão anterior</strong></summary>

| Tarefa | Comando |
| --- | --- |
| Escolher outra porta na primeira instalação | `python3 scripts/demo.py --port 8090` |
| Consultar os serviços | `docker compose ps -a` |
| Conferir a saúde na porta padrão | `python3 scripts/smoke.py` |
| Manter o Ubuntu ativo no WSL | `docker compose wait proxy` |
| Parar preservando o progresso | `docker compose stop` |
| Retomar sem reconstruir | `docker compose up -d --no-build --wait` |
| Ver os últimos eventos | `docker compose logs --tail 50 api web proxy` |

Para atualizar uma demonstração anterior, faça [backup](docs/runbook/README.md), mantenha o nome do projeto, `.env`, `secrets/` e os volumes. Atualize o código e rode `python3 scripts/demo.py` na mesma pasta. A conta preexistente de mesmo nome não será sobrescrita. Em caso de conflito, crie outra instalação em pasta nova com `python3 scripts/demo.py --project-name aurora2 --port 8090`. Veja o [histórico de versões](CHANGELOG.md).

</details>

## A trilha Security+

Cada capítulo reúne **4 aulas e 40 questões**. Comece por **Estudar agora**, use as notas para registrar dúvidas e faça a prova quando estiver pronto.

| Etapa | O que você decide na Aurora |
| --- | --- |
| **01 · Conceitos gerais** | Qual propriedade foi afetada quando um associado leu o extrato de outra pessoa? |
| **02 · Ameaças e mitigação** | Como agir quando um fornecedor solicita uma troca urgente de conta bancária? |
| **03 · Arquitetura** | Como oferecer Wi-Fi a visitantes sem dar acesso aos equipamentos internos? |
| **04 · Operações** | Como reconstruir a cronologia de alertas de filiais em fusos diferentes? |
| **05 · Gestão e supervisão** | Como demonstrar que um treinamento mudou o comportamento da equipe? |

| Leitura e anotações | Prova por capítulo |
| :---: | :---: |
| [![Aula sobre confidencialidade e integridade com painel de notas](docs/assets/aurora-aula.png)](docs/assets/aurora-aula.png) | [![Prova da Aurora com alternativas, índice e marcação para revisão](docs/assets/aurora-prova.png)](docs/assets/aurora-prova.png) |

### Como funciona a avaliação

1. **Sorteio.** Cada prova reúne 20 questões do capítulo atual. São 3 fáceis, 7 intermediárias, 6 difíceis, 3 avançadas e 1 desafio. Uma nova tentativa prioriza itens inéditos.
2. **Decisão.** Marque uma das cinco alternativas, indique sua confiança se quiser e sinalize as questões que pretende rever.
3. **Correção.** O servidor atribui 0, 20, 50, 75 ou 100 pontos a cada decisão. Depois da entrega, você pode comparar alternativas e voltar à aula de referência.
4. **Avanço.** A aprovação exige **mais de 80%**. Com 1.600 de 2.000 pontos, você revisa o capítulo. Com 1.605, avança. O XP registra atividade separadamente.

Essa é a regra pedagógica da plataforma. A pontuação não prevê o resultado de um exame oficial.

## Explore a plataforma

| Área | Experimente |
| --- | --- |
| [Missões e revisão](docs/runbook/jornada.md) | Transforme um erro em cartão e programe a próxima revisão. |
| [Evolução e Galaxy](docs/runbook/intelligence.md) | Compare o desempenho por objetivo e consulte o histórico das provas. |
| [Laboratórios e ARGUS](docs/runbook/aplicacao.md) | Investigue cenários fictícios e consulte referências das aulas. |
| [Simulados](docs/runbook/simulados.md) | Pratique com limite de tempo e critérios de correção próprios. |
| [Instituição e comunidade](docs/runbook/instituicao.md) | Conheça turmas, convites e atividades coletivas. |

<details>
<summary><strong>Para professores · Content Studio</strong></summary>

O [Studio](docs/runbook/studio.md) separa autoria, revisão independente e publicação. O aluno de teste não tem acesso editorial. Para criar os três perfis da oficina, execute uma vez na demonstração local.

```sh
docker compose exec api python manage.py seed_studio
```

Guarde as credenciais geradas em local privado e use perfis distintos do navegador. Acesse o [Studio local](http://127.0.0.1:8080/studio).

</details>

## Arquitetura

O Caddy encaminha as solicitações da interface Next.js para a API Django. O PostgreSQL armazena aulas, tentativas e progresso. Redis e Celery cuidam das tarefas em segundo plano.

[![Fluxo da leitura à revisão e arquitetura dos serviços Docker](docs/assets/funcionamento.png)](docs/assets/funcionamento.png)

## Como contribuir

Encontrou um problema? [Abra uma issue](https://github.com/gds-domingues/gds-academy/issues/new/choose) com a versão, o navegador e os passos para reproduzir usando dados fictícios. Não inclua credenciais, dados de alunos ou arquivos privados.

| Diretório | Conteúdo |
| --- | --- |
| [apps/web](apps/web) | Next.js, React, TypeScript e testes Vitest |
| [apps/api](apps/api) | Django, regras pedagógicas e testes pytest |
| [Curso Aurora](apps/api/modules/catalog/security_plus.json) | Cenários, objetivos e critérios das questões públicas |
| [OpenAPI](contracts/openapi/openapi.yaml) | Contrato da API |
| [infra](infra) e [scripts](scripts) | Docker, instalação, verificações e recuperação |

Com Python 3.13, uv, Node.js 24+ e pnpm 12.31.0, execute as verificações a partir da raiz.

```sh
python3 scripts/check.py web
python3 scripts/check.py api
python3 tests/contracts/audit_demo.py
```

[Manual de operação](docs/runbook/README.md) · [Atualização e retorno](docs/runbook/atualizacao.md) · [Distribuição Docker](infra/release/README.md) · [Notas da versão](CHANGELOG.md)

O repositório inclui somente os exemplos de demonstração e o código da plataforma. O livro completo, o banco privado de 10.024 questões, as contas reais e os backups permanecem fora da distribuição.
