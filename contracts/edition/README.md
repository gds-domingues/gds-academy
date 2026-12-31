# Contrato editorial da edição

O formulário editorial em editorial.json inicia pendente. Sem obra ou parecer, a contagem real é zero e N e K são desconhecidos. O exemplo em demo.json referencia exclusivamente o caderno sintético Ipê. Seus domínios locais não correspondem a objetivos oficiais. Reproduza a referência a partir dos JSONL e das lições com `python -m unittest discover -s contracts/edition -v`.

## Cadastro e confirmação humana

1. Registre edição, título, idioma, versão do exame, ISBN quando houver e referência opaca à autorização. As permissões de processar, adaptar e exibir exigem registros independentes. Atribua responsável e data verificados pelo servidor. Guarde o arquivo privado fora do controle de versão. O formulário aqui é um modelo vazio.
2. Em source_inventory registre ID, hash, tipo, versão, origem, lote e validação de cada ativo. Em domains registre ID, título, fonte e objetivos IDs próprios da edição. Cada objetivo contém ação observável, condição, critério e referências. Um novo exame exige nova edição e um crosswalk revisto entre IDs antigos e novos.
3. Cada registro em chapters tem id, position, title, assessable, domain_ids, objectives e references. Prefácio, apêndice e índice precisam de decisão explícita. Cada referência tem asset_id, section e anchor quando aplicável. Em PDF use page_index físico a partir de 1 e page_label literal ou nulo. Em Markdown não atribua paginação. Conserve associação entre figura, seção, página física e ativo. Registre incertezas e divergências na revisão de trecho.
4. O editor confirma o sumário e os vínculos antes de definir state como confirmed. Uma declaração dentro do material importado nunca concede autorização. O cálculo em matrix.py recebe fatos já verificados, não decide permissões nem publica.

## Critérios de domínio e recuperação

No exemplo, o aluno identifica o canal independente, separa aprovação de execução e registra evidências. Em novo cenário precisa conter o incidente, escolher os interlocutores e validar a retomada do serviço. Cada objetivo aponta para a lição e suas âncoras. Na transferência mude a organização e o evento, mantenha a decisão observável e avalie a justificativa em vez de repetir o enunciado. Menos de cinco famílias distintas no período implica evidência insuficiente. Uma decisão inadequada com alta confiança merece revisão prioritária. Indique a seção e permita nova prova. Em 20 decisões a condição de avanço é soma > 1600. XP não altera esse corte.

## Cobertura

Para N capítulos avaliáveis, K = max(40, teto(10001/N)). O catálogo publicado contém exatamente K famílias por capítulo. Aprovadas excedentes ficam em reserva. Desconte demonstrações, revisões próprias, versões antigas, itens sem autorização e referências pendentes. Vínculos incompatíveis da mesma família ficam em quarentena. Igualdade matemática é um requisito de G06. O parecer humano, o inventário completo, a comprovação dos direitos e as provas de cada capítulo são verificações adicionais. Não promova o exemplo sintético a conteúdo real.
