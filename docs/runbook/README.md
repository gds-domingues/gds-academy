# GDS Academy · Operação local

Consulte os guias de [jornada](jornada.md), [evolução e Galaxy](intelligence.md), [simulados](simulados.md), [laboratórios, ARGUS e carreira](aplicacao.md), [organizações e comunidade](instituicao.md) e [atualização e carga](atualizacao.md).

Para criar uma oficina com acessos separados de autor, revisor, editor e aluno, consulte [Operação do Content Studio](studio.md).

Execute os comandos a partir da raiz do projeto. Somente o Caddy publica uma porta. Acesse [o piloto local](http://127.0.0.1:8080) e escolha **Explorar demonstração**. A sessão recebe uma conta fictícia sem senha. Para removê-la com as notas e respostas, use **Apagar demonstração e sair** e confirme.

## Reabrir a instalação deste Windows

No PowerShell, com a distribuição Ubuntu já configurada, execute

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-demo.ps1
```

O comando reconstrói as imagens locais se a versão mudou, aguarda a saúde, testa a origem e mantém o WSL ativo. A primeira abertura de uma versão pode precisar de internet. Mantenha o terminal aberto. Para parar preservando os volumes, use em outro PowerShell `wsl.exe -d Ubuntu -u root -- docker compose stop`. O modo de execução do PowerShell só vale para o processo do script.

## Instalar em pasta nova

Use Ubuntu com Python 3.10+, Docker Engine, Buildx, Compose v2 e GnuPG. No Windows entre no Ubuntu pela raiz do projeto com `wsl.exe -d Ubuntu -u root`. Com Docker nativo use o terminal que tem acesso ao daemon. Os demais comandos desta seção são de shell Linux.

```sh
python3 scripts/bootstrap.py --demo --project-name gds-piloto
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 150
docker compose exec -T api python manage.py seed_demo
python3 scripts/smoke.py
docker compose ps
```

O migrador deve terminar com código zero. Os sete serviços persistentes devem ficar saudáveis. O bootstrap preserva os segredos e a carga pode ser repetida. Em pastas no Windows prefira segredos no sistema de arquivos Linux com `--secrets-dir "$HOME/.config/gds/piloto"` na instalação inicial. Mantenha o mesmo diretório nas execuções futuras. Não altere o nome ou a pasta de segredos da instalação existente. Para manter a distribuição WSL ativa em primeiro plano use `docker compose wait proxy`.

O piloto local usa HTTP em loopback e dados fictícios. Para ambiente separado sem demonstração use uma pasta independente com bootstrap sem `--demo`, nome próprio, porta livre, segredos e volumes novos. Nunca carregue a amostra em produção.

## Cópia privada

Reserve espaço para o dump, os anexos, o arquivo intermediário e a cópia final. Use um volume local protegido para os arquivos temporários. Não execute migrações, cargas ou gravações externas durante a janela. Somente a aplicação e os jobs do Compose devem escrever nos volumes. A API, o worker e o agendador são interrompidos durante a captura e reiniciados mesmo em falha tratável. Confira a saúde em caso de interrupção abrupta.

Na primeira utilização crie uma chave separada da cópia e guarde outra via em cofre privado. O modo exclusivo recusa substituir uma chave existente.

```sh
umask 077
mkdir -p "$HOME/.config/gds" "$HOME/backups-gds"
python3 -c 'import secrets, pathlib; (pathlib.Path.home()/".config/gds/backup.key").open("x").write(secrets.token_hex(32))'
```

A variável `GDS_BACKUP_KEY` aceita o caminho de outro arquivo de chave. Nenhum valor de segredo precisa entrar no terminal. Para uma nova cópia, execute

```sh
arquivo="$HOME/backups-gds/academia-$(date -u +%Y%m%dT%H%M%SZ).gpg"
python3 scripts/backup.py --out "$arquivo"
python3 scripts/restore.py --from "$arquivo" --verify-only
python3 scripts/smoke.py
```

GnuPG protege a cópia com AES256. A validação confere o manifesto, os hashes SHA-256 do dump e do arquivo de mídia e os hashes de cada anexo. Não restaura dados. O backup cobre PostgreSQL e mídia privada. Guarde separadamente as imagens compatíveis, a configuração e os segredos da instalação. Redis é transitório. Política sugerida de retenção manual de sete cópias diárias e quatro semanais, mantendo a última recuperação comprovada até testar a seguinte. Restrinja a leitura à equipe responsável.

## Recuperar em outro conjunto de volumes

Use somente cópias próprias, verificadas e confiáveis. Mantenha o mesmo modo de demonstração e versão principal do PostgreSQL. Escolha nome novo com prefixo `gds-restore-` e porta local livre. Use uma cópia validada na variável `arquivo` do exemplo anterior.

```sh
destino="gds-restore-$(date -u +%Y%m%d%H%M%S)"
python3 scripts/restore.py --from "$arquivo" --project "$destino" --port 18080
python3 scripts/smoke.py --url http://127.0.0.1:18080
APP_PORT=18080 docker compose -p "$destino" ps
```

A recuperação recusa volumes já existentes. Em cópias novas, verifica também as tabelas presentes de organizações, comunidade, laboratórios, tutor, carreira, importações e simulados. Confere matrículas, resultados, desbloqueios, notas, XP, famílias e migrações antes de iniciar a aplicação. Confira o histórico e um anexo na instalação recuperada. Em falha, preserve os volumes e investigue. Nunca execute `down -v` na instalação com dados. Para uma atualização, registre as imagens anteriores, valide o espaço, o backup e a compatibilidade das migrações antes de reconstruir. Interrompa a atualização em falha. Volte à imagem anterior somente se compatível com o banco atual. Caso contrário, valide uma restauração em volumes novos antes de mudar de instalação.

## Reproduzir verificações

No Ubuntu execute `python3 scripts/check_recovery.py` com as imagens já construídas. O ensaio cria dois projetos aleatórios, segredos temporários e dados fictícios, verifica cópia truncada e destino ocupado e remove exclusivamente os recursos do ensaio. A suíte PostgreSQL usa `python3 scripts/check_postgres.py`.

No Windows, com Chrome, Node, pnpm e uv disponíveis, use `npm.cmd ci --prefix design/base` para instalar as ferramentas do navegador. Execute `python scripts/check.py all` com o piloto ativo. Para reproduzir especificamente a retomada após interrupção, em uma janela reservada à demonstração, use `node tests/contracts/study.cjs --restart`. Esse comando reinicia a API do piloto. A revisão de foco e zoom usa `node design/review-pilot/review.cjs` em perfis descartáveis do Chrome.
