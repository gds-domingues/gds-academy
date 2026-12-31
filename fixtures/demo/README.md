# Fixtures de demonstração · T05

Material sintético do piloto GDS Academy para o livro fictício
`seguranca-mais-guia-demo` (cooperativa Ipê). Nenhum item reproduz prova real.

## Conteúdo

- `content/demo_seguranca_mais.json`: inventário de ativos, páginas, lições,
  seções e vínculos de imagens dos capítulos A e B.
- `questions/demo_seguranca_mais_a.jsonl`: 40 famílias do capítulo A
  (`demo-c01`, objetivos `DEMO-A1..A3`).
- `questions/demo_seguranca_mais_b.jsonl`: 40 famílias do capítulo B
  (`demo-c02`, objetivos `DEMO-B1..B3`).

Cada capítulo segue a matriz `6/14/12/6/2` (fácil, intermediária, difícil,
avançada, desafio), totalizando 40 famílias e duas provas disjuntas de 20 itens
com cota `3/7/6/3/1`. As questões estão em rascunho no JSONL; a carga demo cria,
revisa e publica somente com `DEMO_MODE=true`, sempre com origem `demo`.

## Fonte canônica

O runtime Docker copia apenas `manage.py`, `config`, `base` e `modules`; por
isso a carga lê os dados canônicos de:

- `apps/api/modules/content/data/demo_seguranca_mais.json`
- `apps/api/modules/questions/data/demo_seguranca_mais_a.jsonl`
- `apps/api/modules/questions/data/demo_seguranca_mais_b.jsonl`

As cópias em `fixtures/demo` existem para inspeção e importação local e devem
permanecer idênticas aos arquivos canônicos. O teste
`test_demo_fixtures_match_canonical_data` em `apps/api/tests/test_content.py` falha
se houver divergência.

O campo `source_text` contém o caderno sintético de 24 fichas e a figura SVG
compartilhada pelas duas lições. As chaves `demo/private/` identificam essas
entradas no pacote da API. O leitor `demo_asset_bytes` confere permissão,
origem, tamanho e SHA-256 antes da leitura. Os números das fichas simulam
a paginação do caderno fictício apenas neste lote de teste.

## Uso

```powershell
cd apps/api
$env:DEMO_MODE = "true"
uv run python manage.py seed_demo
```

A carga é idempotente: repetir o comando não duplica lições, famílias, versões,
alternativas ou pareceres. Com `DEMO_MODE` desligado, o catálogo de produção
ignora todo o lote demo.
