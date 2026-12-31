# GDS Academy · revisão de interface e API

A revisão começou pela experiência do aluno e seguiu para os controles da API. A referência é o [OWASP API Security Top 10 de 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/). A matriz registra verificações defensivas no código e nos testes locais. Os cenários usam dados fictícios.

## Experiência do aluno

![Painel da demonstração](assets/painel-vice.png)

- A entrada concentra o formulário, a troca de tema e a demonstração. O botão de senha alterna entre mostrar e ocultar. Após entrar, a ação principal retoma a atividade em andamento.
- As cores de destaque identificam ações e XP. O texto da lição mantém fundo sólido e largura de leitura limitada. Em telas pequenas, a ilustração passa para cima do texto.
- A matrícula recarrega os dados mesmo quando o endereço da edição já estava aberto. O indicador de nível máximo aparece preenchido.
- A navegação do leitor usa as posições reais das seções. Se uma edição remove uma seção já salva, a leitura recomeça na primeira seção disponível. Um link de revisão com outra âncora recarrega a seção correspondente.
- Agora é possível buscar notas anteriores à primeira página. O leitor evita duplicatas, protege a edição durante a gravação e mostra ilustrações sem âncora na primeira seção.
- Respostas em gravação bloqueiam novas escolhas. Um bloqueio síncrono evita enviar a mesma ação duas vezes antes de a interface atualizar.

## Matriz de revisão

| Categoria | Controle verificado ou alterado | Evidência no projeto |
| --- | --- | --- |
| API1 · Autorização de objetos | Matrícula ativa, organização atual, desbloqueio e propriedade da tentativa. O carregamento de imagem valida o vínculo, a origem e os direitos do ativo. | `test_catalog.py`, `test_scope.py`, `test_learning.py`, `test_attempts.py` |
| API2 · Autenticação | Sessão Django, CSRF, rotação no login e validação do vínculo. O login ganhou um limite agregado por origem além da cota por nome e origem. | `test_accounts.py`, `accounts/throttles.py` |
| API3 · Propriedades dos objetos | A API separa a questão em andamento da correção. A pontuação é calculada no servidor. Verificação de certificado usa campos de exibição autorizados. | `test_grading.py`, `test_exams.py`, `test_career.py`, `tests/contracts/study.cjs` |
| API4 · Consumo de recursos | Cota por usuário, corpo de até 5 MiB no proxy da API e conferência do comprimento antes de decodificar o arquivo no Studio. Paginação e redução de dados no histórico. | `test_api_controls.py`, `test_rewards.py`, `infra/Caddyfile` |
| API5 · Autorização de funções | Os papéis de autor, revisor e administrador são verificados no servidor. A revisão editorial independente e os limites entre organizações permanecem exigidos. | `test_gate_studio.py`, `test_studio.py`, `test_organizations.py` |
| API6 · Fluxos sensíveis | Cotas independentes para visitante e verificação pública. Entrega de prova com chave de idempotência, revisão de respostas e prazo do simulado controlados no servidor. | `test_api_controls.py`, `test_grading.py`, `test_exams.py` |
| API7 · Requisições do servidor | Nos fluxos revisados, o tutor usa fontes locais, as ilustrações vêm de ativos registrados e o Markdown importado não ativa links nem carrega imagens remotas. | `tutor/adapter.py`, `imports/documents.py`, `study-markdown.test.tsx` |
| API8 · Configuração | Produção exige configuração explícita, cookies seguros e demonstração desativada. O Caddy restringe permissões do navegador, formulários e incorporação. As respostas privadas usam `no-store`. | `test_settings.py`, `test_health.py`, `infra/Caddyfile` |
| API9 · Inventário | A classificação de sessão cobre todas as 50 operações em 40 caminhos. São 43 privadas, duas com sessão opcional e cinco públicas. O contrato é comparado ao gerador e ao cliente TypeScript. | `test_openapi.py`, `contracts/openapi/openapi.yaml`, `packages/client/generate.py` |
| API10 · Consumo de dados externos | O tutor atual funciona localmente. A revisão incluiu a validação de dados de entrada, os adaptadores de arquivo, a quarentena, os limites de processo e a renderização de texto importado. | `test_imports.py`, `test_tutor.py`, `test_content.py` |

Os arquivos de teste da API ficam em `apps/api/tests`. Os módulos de domínio ficam em `apps/api/modules`.

## Desempenho

| Fluxo | Mudança |
| --- | --- |
| Revisão e mapa | Cada página carregava cinco conjuntos de dados. A revisão consulta dois e o mapa consulta três. A contagem exclui sessão e perfil. |
| Trilha | A tela dispensa a consulta ao painel. O cliente busca até quatro capítulos simultaneamente. A quantidade total ainda depende do número de capítulos desbloqueados. |
| Painel e histórico | O banco calcula os totais. O painel materializa dez tentativas recentes e o histórico serializa só a página solicitada. |
| Evidência e simulados | As consultas evitam transferir textos de questões e respostas nos resumos. O histórico de simulados traz a matrícula na mesma consulta. |
| Ilustrações | O servidor valida uma imagem diretamente sem montar todas as seções, textos e imagens da lição. |
| Interface | O cliente carrega os módulos de estudo e atividades sob demanda. |

As contagens de chamadas são observáveis no código. Não há estimativa de redução de latência para turmas reais.

## Operação e limites

Por padrão, cada conta tem 300 requisições por minuto nas rotas com a cota geral. O login admite 10 tentativas por nome e origem e 60 no total por origem a cada minuto. A entrada de visitante admite 10 por minuto e a verificação pública admite 60 por minuto por origem. A resposta 429 inclui `Retry-After`. O DRF usa o cache e pode admitir pequenas variações sob concorrência. Redes com IP compartilhado dividem as cotas por origem.

O Compose habilita `DJANGO_TRUST_GDS_PROXY` na API interna. O Caddy substitui o cabeçalho de origem com o endereço do par de rede. Fora dessa topologia a confiança vem desativada. Em uma implantação diferente, mantenha essa opção desligada até garantir que apenas o proxy controlado alcança a API. O modo local usa HTTP em loopback. Produção requer terminação TLS compatível com a configuração Django.

## Reprodução

Com as dependências instaladas, execute na raiz do projeto. O ensaio visual requer Chrome e as dependências de `design/base`. O teste de jornada espera uma instância de demonstração isolada na porta 8080. O teste PostgreSQL usa um projeto temporário com os segredos de teste do ambiente de demonstração.

```sh
(cd apps/api && uv run --frozen pytest -p no:cacheprovider)
python3 scripts/check_postgres.py
pnpm --dir apps/web lint
pnpm --dir apps/web typecheck
pnpm --dir apps/web test
pnpm --dir apps/web build
node design/base/desktop.cjs
node tests/contracts/study.cjs
```

O ensaio responsivo exercita entrada, painel, trilha, leitor e prova em seis larguras. Em 320, 390 e 1440 px também usa axe. A jornada integrada verifica leitura, nota, reconexão, respostas, entrega e as fronteiras de aprovação de 80% e 80,25%. As verificações automáticas cobrem os cenários exercitados. Acessibilidade com leitores de tela, capacidade de produção e serviços externos futuros exigem avaliação própria.
