# Prática, tutor e carreira

Use uma matrícula ativa e uma edição disponível. A demonstração cria uma conta temporária, descartada ao escolher **Apagar demonstração e sair**. As atividades são fictícias. Não insira dados de pessoas, credenciais, relatos reais de incidentes nem trechos de livros na demonstração.

## Laboratórios

Em **Laboratórios**, selecione a edição. No caso de acesso, escolha se a titular confirma ou nega. A caixa de mensagens e o painel trazem indícios diferentes. Os demais cenários tratam de mensagem suspeita, permissões, continuidade e fornecedor. O servidor salva cada decisão. Reabrir a mesma variante retoma o trabalho. Se outra aba gravou primeiro, recarregue e reabra o caso. Antes de concluir, confira as seis escolhas e altere o que quiser.

O relatório explica cada parcela da nota. A avaliação é determinística e usa pesos de 20, 25, 15, 20, 10 e 10. Uma nota acima de 80 aprova a prática. O primeiro sucesso rende 750 XP por caso, conta, organização e origem. A prontidão considera a última tentativa encerrada de cada caso na matrícula. A prática pode ser repetida e não altera uma nota de capítulo. A exportação JSON contém só o roteiro, as decisões fictícias e a rubrica. Ela mostra a correção e deve ser conservada em privado.

## ARGUS

Use uma pergunta curta sobre uma lição já liberada. Experimente «identidade» no guia sintético. Em **Ensinar**, corrija a afirmação de Lia. Em **Feynman**, explique o conceito com um exemplo. Confira o retorno abrindo uma fonte. A orientação ajuda na autoavaliação e não atesta domínio. O tutor fica indisponível enquanto há uma prova formal aberta, inclusive em outra aba.

O histórico é opcional a cada consulta. **Contestar** sinaliza uma resposta para análise. **Esquecer** apaga a pergunta e a explicação armazenadas. O registro técnico de uso continua contando para o limite. Uma solicitação já concluída no servidor pode aparecer no histórico se houve consentimento antes do cancelamento. Veja os limites e o funcionamento offline em [ARGUS](../../infra/ai/README.md).

## Carreira

Escolha uma vaga e uma edição. A trilha relaciona cada competência a um caso, exibe a última evidência aprovada e sugere como praticar o que falta. As oito trilhas usam um conjunto comum de cinco práticas introdutórias. Em **Entrevista simulada**, use exemplos sintéticos. A entrevista é formativa. A devolutiva procura termos previstos na rubrica por senioridade. Ela pode ignorar sinônimos ou contar palavras usadas em sentido contrário. Compare a explicação com a referência. A resposta permanece na memória da página e não é enviada ao servidor.

No portfólio, **Revisar evidência** mostra exatamente quais critérios serão divulgados. A prévia vale dez minutos. A emissão requer confirmação e cria um endereço para quem tiver o link. O servidor não envia mensagens nem publica na internet. A verificação de prática mostra atividade, competência, critérios atendidos, resultado resumido, data e marca de demonstração. O nome e a nota exata ficam privados.

Para emitir o certificado interno, conclua a edição e informe o nome escolhido. A cópia na conta traz também curso, tempo acumulado registrado nas provas, nota da prova de conclusão e práticas aprovadas na data de emissão. O QR é montado no navegador e aponta à verificação mínima, que informa conclusão interna, data e se é demonstração. O código é opaco e segue no fragmento do link. Em 127.0.0.1, a leitura em outro aparelho aponta para o próprio aparelho. Não exponha a instalação local para contornar essa limitação.

**Revogar link** invalida o código para consultas futuras. Uma reemissão exige outra prévia e produz um código diferente. Revogar não recolhe cópias já salvas. Encerrar ou desativar a matrícula suspende a verificação. A certificação é educacional interna.

## Reproduzir

Com as imagens atualizadas e o Chrome instalado, execute `node tests/contracts/application.cjs` na raiz no Windows. O ensaio cria um projeto Compose descartável, usa duas larguras e verifica a consulta anônima e a revogação. O PostgreSQL descartável de `python3 scripts/check_postgres.py` cobre os demais casos e a concorrência.
