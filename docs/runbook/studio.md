# Operação do Content Studio

Acesse [a plataforma](http://127.0.0.1:8080), autentique-se e siga o atalho **Content Studio**. A URL direta é [/studio](http://127.0.0.1:8080/studio). O visitante e o aluno não têm acesso à área editorial.

## Oficina independente

Em instalação de demonstração com as imagens atualizadas, execute no PowerShell a partir da raiz

```powershell
wsl.exe -d Ubuntu -u root -- docker compose exec api python manage.py seed_studio
```

Guarde as quatro credenciais aleatórias exibidas uma única vez em um local privado. Use perfis de navegador separados. A oficina tem organização, livro e matrícula próprios. O comando não se repete e não funciona em produção. A oficina não faz parte da demonstração aberta ao visitante. Não use acervo privado na oficina.

## Fluxo editorial

1. Como autor, abra **Fontes**, selecione um arquivo fictício e confira a prévia. Confirme a importação para enfileirar o lote. **Atualizar** recarrega os totais. O relatório identifica os registros recusados. Retome cargas interrompidas. Corrija um registro inválido em arquivo novo, preservando a origem.
2. Como editor, confira o ativo, o registro de autorização e os vínculos. Só então use **Liberar fonte**. O inventário preserva o original em armazenamento privado. A liberação da fonte não publica uma questão.
3. Como autor, em **Novo item**, selecione a página ou trecho e o objetivo. Para aula, preencha título, texto e, se necessário, ilustração com descrição. Para questão, selecione dificuldade, informe cinco alternativas com justificativas e uma ocorrência de cada crédito. Também é possível carregar os campos de uma questão importada a partir do inventário. Confira a fonte e envie.
4. Como revisor, abra **Fila**. Resolva e classifique antes de comparar. Registre um parecer. Divergências permitem devolução ou arbitragem fundamentada por outro editor. O autor cria nova versão depois de receber uma devolução. O histórico identifica cada revisão.
5. Como editor independente, confira o parecer e a autorização e confirme a publicação no catálogo local. A retirada exige motivo. Para reverter conteúdo, reenvie a versão pretendida para nova revisão. A seleção passa a usar a substituta depois de publicada. Tentativas abertas continuam na versão original.
6. Em **Cobertura**, confira os totais de famílias e estados por objetivo. A demonstração é segregada. A meta de edição comercial requer confirmação do sumário, dos capítulos avaliáveis, das fontes e dos pareceres humanos.

## Fontes autorizadas

Para uma instalação separada sem demonstração, use a administração Django local para cadastrar obra, edição, capítulos e objetivos. Mantenha a edição fora de publicação durante a preparação. Um superusuário cadastra a coleção de importação, escolhe a organização e registra a referência e cada permissão. Use contas distintas com vínculos ativos na organização correta. Nunca atribua à coleção uma edição de outra organização, nem uma edição já usada no piloto.

A interface aceita arquivos até 1,5 MB. Para maiores, no Ubuntu, use a entrada padrão do comando abaixo com parâmetros locais. Por padrão a operação conta itens sem gravar. Acrescente `--enqueue` somente após conferir a prévia. Preserve o caminho relativo ao importar notas e anexos.

```sh
docker compose exec -T api python manage.py import_local --actor "$AUTOR" --collection "$COLECAO" --name "$CAMINHO_RELATIVO" < "$ARQUIVO"
```

O limite do adaptador é 64 MiB e 2.000 páginas por PDF. Use blocos menores em caso de tempo excedido. O OCR é local. Confira rótulos físicos, texto incerto, tabelas, imagens e associações. O adaptador de banco opera sobre uma cópia SQLite com tabela questions. Para CSV e banco, serialize alternativas, etiquetas e fonte em JSON. Não envie materiais ou dados dos alunos a modelos.

O ensaio automatizado `node tests/contracts/studio.cjs --interrupt-worker` usa uma instalação descartável com dados sintéticos e interrompe apenas seu worker.
