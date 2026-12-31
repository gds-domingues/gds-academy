# Atualização, retorno e carga sintética

Use a raiz do projeto em Ubuntu. Em Windows, entre no ambiente com `wsl.exe -d Ubuntu -u root` a partir dessa pasta. O projeto de demonstração já configurado usa a mesma pasta, o mesmo arquivo de ambiente, as mesmas chaves e os mesmos volumes em toda atualização.

## Antes da janela

Confira a instalação atual, o espaço, o nome do projeto e as versões. Preserve a distribuição de código compatível, inclusive o arquivo Compose, em local privado. Guarde as chaves separadamente. Antes de construir novas imagens, atribua uma etiqueta única às duas imagens em uso. Verifique se os IDs de `docker compose images` correspondem às etiquetas locais. Se divergirem, use as imagens identificadas da versão anterior no lugar das etiquetas locais.

```sh
df -h /
docker compose config --quiet
docker compose ps
docker compose images
anterior="antes-$(date -u +%Y%m%d%H%M%S)"
docker image tag gds-academy-api:local "gds-academy-api:$anterior"
docker image tag gds-academy-web:local "gds-academy-web:$anterior"
```

Registre a etiqueta. O ensaio desta entrega usou `g04-candidate`. Aplique o código novo e reconstrua as imagens com o projeto atual ainda em execução. As etiquetas anteriores ficam disponíveis para o retorno.

```sh
docker compose build migrate web
python3 scripts/check_postgres.py
python3 scripts/check_recovery.py --previous-tag "$anterior"
```

O terceiro comando pressupõe uma versão anterior compatível com a configuração do Compose desta entrega e uma atualização para a versão com instituições. O ensaio cria dois projetos aleatórios com credenciais temporárias. Instala a imagem anterior e grava matrículas, tentativas, XP e mídia fictícia. Verifica o backup, atualiza o primeiro projeto, confere as migrações e recupera a versão anterior do backup em volumes novos. Uma cópia truncada e um destino ocupado devem ser recusados. Sem `--previous-tag`, o ensaio de recuperação usa apenas as imagens atuais.

## Janela de atualização

Use a chave protegida já cadastrada no [manual de operação](README.md). Pause novos acessos e aguarde importações em curso. A cópia interrompe temporariamente os serviços de escrita. Depois de criá-la, eles voltam a aceitar gravações. Mantenha os acessos suspensos até conferir a atualização. Interrompa no primeiro comando com erro.

```sh
arquivo="$HOME/backups-gds/academia-$(date -u +%Y%m%dT%H%M%SZ).gpg"
python3 scripts/backup.py --out "$arquivo"
python3 scripts/restore.py --from "$arquivo" --verify-only
docker compose up --no-build -d --wait --wait-timeout 150 migrate api worker scheduler web
docker compose exec -T api python manage.py migrate --check
python3 scripts/smoke.py
docker compose ps
```

Confira as portas, a edição, uma matrícula, o histórico e uma referência de mídia. Para preservar uma saída de emergência após a atualização, retenha as imagens, o backup e o arquivo de composição anteriores.

## Retorno se a atualização falhar

Preserve os volumes do projeto afetado e suspenda gravações. Em uma pasta separada, use a configuração e as chaves compatíveis com o backup. Na cópia de compose.yaml, substitua as etiquetas `local` das imagens da API e da web pelas etiquetas preservadas. API, migrador, worker e agendador devem usar a mesma imagem. Use `docker compose config --quiet` e siga **Recuperar em outro conjunto de volumes** no [manual](README.md). A restauração sobe com `--no-build`. Confirme os testes de saúde, histórico, arquivos, totais e a versão das migrações. Só então altere o endereço usado pelos alunos. Alterações posteriores à cópia precisam de reconciliação própria. Não apague volumes da instalação nem recupere por cima de um banco ocupado.

## Repetir a carga

```sh
python3 -m unittest discover -s tests/load
python3 tests/load/run.py --seconds 300 --users 20
```

O ensaio roda dentro da imagem de testes com banco PostgreSQL temporário em memória, sem porta externa. A amostra é derivada apenas das famílias fictícias da demonstração. São 401 famílias por capítulo, 25 capítulos e cinco opções por família. As variações mecânicas servem exclusivamente para medir cardinalidade e jamais contam como acervo editorial. A busca faz uma contagem textual na edição. As tentativas concentram-se no primeiro capítulo. O servidor gera a prova, salva as 20 decisões individualmente, fecha e calcula o painel. Quando os 300 segundos terminam, os usuários ainda ativos enviam as decisões restantes sem pausa. Isso produz um pico simultâneo de fechamento. O grupo `ms` inclui o pico e o grupo `window_ms` registra apenas chamadas concluídas até o fim da janela. As requisições são chamadas Python diretas aos serviços Django, sem latência HTTP. O p95 usa o posto de teto em ordem crescente.

Compare oito ciclos individuais de cada estratégia e a fase concorrente em `test-results/load-300.json`. A versão otimizada carrega para seleção apenas os campos necessários e busca alternativas para as famílias já escolhidas. O fechamento grava os vinte registros de evidência em lote e faz outra inserção para os prêmios elegíveis, com unicidade no banco. Para comparar com a gravação individual, consulte os resultados preservados em `ops/evidence/T27`. As regras de autorização, dificuldade e não repetição são as mesmas. A medição inclui comandos SQL por operação, tempos em milissegundos, CPU do processo de carga, memória máxima desse processo, totais de resultados e evidências. Repita em infraestrutura de destino antes de assumir capacidade de atendimento.
