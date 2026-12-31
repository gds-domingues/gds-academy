# GDS Academy · 0.2.0

## Estreia no GitHub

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
