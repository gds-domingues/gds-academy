# GDS Academy · Docker 0.4.0

**Linux amd64** · **Execução local** · **Cinco imagens incluídas**

Leia uma seção, tome decisões em uma prova e retome os pontos que precisam de revisão. A GDS Academy reúne a jornada do aluno e o Content Studio, onde autores, revisores e editores preparam e validam material de estudo.

![Da leitura à revisão, com a arquitetura de serviços da plataforma](../../docs/assets/funcionamento.png)

## Primeira execução

Use Linux x86-64 ou Ubuntu no WSL, com Python 3.10+, Docker Engine, Compose v2 com suporte a `--wait` e `sha256sum`. Execute como usuário com acesso ao Docker. Instale no sistema de arquivos Linux, por exemplo em `~/gds`. Os segredos de cada instalação ficam em um diretório com permissão 0700. No WSL evite `/mnt/c` para essa pasta.

**Demonstração** · No diretório extraído, execute

```sh
python3 instalar.py demo
```

Abra [127.0.0.1 na porta 8082](http://127.0.0.1:8082/) e use **aluno** como usuário e senha. O curso Security+ reúne 5 capítulos, 20 aulas e 200 questões fictícias. O botão **Explorar demonstração** inicia a experiência temporária da cooperativa Ipê. Mantenha o ambiente restrito à máquina local. Abra uma seção, faça uma anotação e retorne à trilha. Na prova de capítulo, são 20 decisões. A aprovação exige mais de 1.600 dos 2.000 pontos. Após a entrega, confira as justificativas e abra o caderno de erros.

**Instalação privada vazia** · Em outra extração, com porta livre, execute

```sh
python3 instalar.py privado --porta 8083
docker compose exec api python manage.py createsuperuser
```

Acesse [a administração local](http://127.0.0.1:8083/admin/). Cadastre organização, usuários e vínculos, obra, edição, capítulos e objetivos antes de usar o [Content Studio](http://127.0.0.1:8083/studio). Reserve perfis separados de navegador para cada instalação. Portas diferentes podem compartilhar cookies. A publicação local requer fontes autorizadas e revisão humana independente.

O instalador valida os arquivos, carrega as imagens, gera segredos, cria um projeto Compose exclusivo, aplica migrações e testa as três rotas de saúde. A opção `--porta` funciona nos dois modos. O pacote não inclui dados de usuários, livros privados, questões editoriais ou senhas da instalação de origem. O acesso usa HTTP local em 127.0.0.1.

## Operação diária

Execute na mesma pasta da instalação. Preserve `.env`, `secrets/` e os volumes. O migrador encerra com código 0 e os outros sete serviços ficam ativos.

| Objetivo | Comando |
| --- | --- |
| Verificar serviços | `docker compose ps -a` |
| Ver os últimos eventos | `docker compose logs --tail 50 api web proxy` |
| Parar preservando dados | `docker compose stop` |
| Reabrir | `docker compose up -d --no-build --pull never --wait --wait-timeout 240` |
| Testar na porta padrão | `python3 scripts/smoke.py --url http://127.0.0.1:8082` |
| Manter o WSL ativo | `docker compose wait proxy` |

Uma falha de integridade pede nova extração de uma cópia confiável. Se a porta estiver ocupada, escolha uma porta livre em uma nova instalação. Confira o estado do Docker com `docker info`. Os arquivos `imagens.json` e `SHA256SUMS` identificam as imagens e os arquivos do pacote.

## Backup e recuperação

Instale o GnuPG. Crie uma chave **uma única vez** e conserve uma segunda via em cofre separado. A cópia contém PostgreSQL e mídia. A captura pausa temporariamente os serviços de gravação. Guarde também a configuração, os segredos e o pacote compatível em local protegido.

```sh
umask 077
mkdir -p "$HOME/.config/gds" "$HOME/backups-gds"
python3 -c 'import secrets, pathlib; (pathlib.Path.home()/".config/gds/backup.key").open("x").write(secrets.token_hex(32))'
```

Para cada captura, execute

```sh
arquivo="$HOME/backups-gds/academia-$(date -u +%Y%m%dT%H%M%SZ).gpg"
python3 scripts/backup.py --out "$arquivo"
python3 scripts/restore.py --from "$arquivo" --verify-only
```

Teste a restauração em outro projeto, com porta livre e volumes novos. Mantenha o modo original e use o mesmo terminal do exemplo anterior.

```sh
destino="gds-restore-$(date -u +%Y%m%d%H%M%S)"
python3 scripts/restore.py --from "$arquivo" --project "$destino" --port 18080
python3 scripts/smoke.py --url http://127.0.0.1:18080
```

## Atualização

Antes da troca, valide o backup e confira as notas e a compatibilidade das migrações da próxima versão. Extraia a nova distribuição em outra pasta e valide seu checksum. Pare o projeto anterior, preserve seu diretório e copie com `cp -a` o arquivo `.env` e a pasta `secrets` para a nova extração. Execute o instalador no modo original. O nome do projeto no `.env` identifica os volumes que serão reutilizados. Verifique a saúde e o histórico. Se a migração for incompatível com o retorno, restaure o backup com a versão anterior em volumes novos. Evite `down -v` em instalações com dados.
