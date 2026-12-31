# GDS Academy · Histórico de versões

## v0.4.0 · Security+ na Cooperativa Aurora

- Curso público e independente de preparação para Security+ SY0-701 com cinco capítulos, 20 aulas e 200 decisões em cenários fictícios. Cada alternativa tem justificativa e cada questão remete a uma aula.
- Conta de teste `aluno` / `aluno` matriculada na trilha, com progresso persistente e acesso exclusivo de estudante. O perfil público exige modo de demonstração e uma única organização ativa de demonstração.
- O comando `python3 scripts/demo.py` cria a instalação local, verifica os serviços e prepara o catálogo. Os exemplos anteriores e o modo visitante continuam disponíveis.
- Indicador de progresso por capítulo e referências sem número de página para aulas digitais.

### Atualização da demonstração

Faça backup e atualize o código na pasta da demonstração. Preserve `.env`, `secrets/` e os volumes. Execute `python3 scripts/demo.py` na raiz, com o mesmo projeto Compose. A atualização aplica a migração de contas e exige novo login para sessões antigas. A carga preserva as tentativas e não troca a senha de uma conta preexistente. Se houver outra conta chamada `aluno`, use um projeto de teste separado.

A conta com senha pública é exclusiva do ambiente de testes. Para instalações privadas, siga o [guia de atualização](docs/runbook/atualizacao.md) sem executar a carga de demonstração.

## v0.3.0 · Nova experiência de estudo

- Nova identidade visual em pixel art, temas claro e escuro, navegação responsiva e atalhos para retomar a atividade.
- Correções na atualização da matrícula, leitura de títulos em Markdown, navegação entre seções e paginação das notas. O leitor também mostra imagens sem âncora na primeira seção.
- Bloqueio de ações repetidas durante a gravação de respostas e correção do indicador de XP no nível máximo.
- Carregamento sob demanda das atividades, menos consultas no mapa e na revisão, histórico paginado e totais calculados no banco.
- Limites separados para login, visitante, verificação pública e contas autenticadas. O proxy limita o corpo das requisições da API a 5 MiB. O Studio verifica o tamanho antes de decodificar os arquivos.
- [Matriz da revisão](docs/revisao-vice.md) com as dez categorias do OWASP API Security Top 10 e instruções para reproduzir as verificações.

### Atualizar da v0.2.0

Faça uma [cópia de segurança](docs/runbook/README.md#cópia-privada). Atualize o código mantendo o nome do projeto Compose, o ambiente, os segredos e os volumes da instalação. Execute `docker compose up -d --build --wait --wait-timeout 240` e depois `python3 scripts/smoke.py`. Não é necessário recarregar os exemplos para aplicar as mudanças visuais.

## v0.2.0 · Estreia no GitHub

A primeira distribuição do código inclui a demonstração da cooperativa Ipê. O fluxo começa com uma ligação sobre perda de celular e leva o aluno a verificar a identidade, registrar uma decisão e entender o que deixou de conferir.

### Na plataforma

- Leitura com progresso salvo e anotações privadas, prova de 20 decisões, crédito parcial e revisão após a entrega.
- Cartões, agenda de estudos, mapa de competências, laboratórios e simulados.
- Content Studio com fontes, autoria, revisão independente, publicação local e controle por organização.

### Leitor e prévia

- A prévia do Studio e as lições usam o mesmo renderizador de Markdown. Tabelas e blocos de código têm rolagem própria. Temas claro e escuro usam as cores da plataforma.
- Referências do Obsidian aparecem como texto. Destaques e caixas de aviso permanecem visíveis. HTML ativo e mídia externa ficam desabilitados.
- Para entradas antigas, o Studio recupera os marcadores de título somente quando as linhas coincidem com o texto editorial. A publicação usa a mesma formatação da prévia. O fluxo de aprovação é preservado.
- A primeira lição da demonstração inclui uma sequência de ações, uma tabela de sinais e um exercício comentado.

### Instalações existentes

Preserve seus volumes e faça um [backup](docs/runbook/README.md#cópia-privada). Confira o projeto Compose e os segredos antes de executar `docker compose up -d --build --wait` a partir do código atualizado. Em uma instalação de demonstração, repita `docker compose exec -T api python manage.py seed_demo` para atualizar a lição fictícia. Use a carga de exemplos somente na demonstração.

Os pacotes Docker anteriores permanecem na versão em que foram gerados. Esta distribuição contém código-fonte e dados fictícios. A primeira construção das imagens requer acesso às dependências.
