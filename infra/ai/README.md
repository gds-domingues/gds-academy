# ARGUS local

A opção padrão usa somente busca textual em seções publicadas e orientação editorial. Ative o extrator local com `ARGUS_EXTRACTIVE=true` em .env e recrie a API com `docker compose up -d --wait api`. Desative com false. O extrator seleciona uma frase por fonte pela frequência dos termos, sem gerar respostas ou baixar modelos. Não requer conta, chave externa ou serviço de IA. Não conecte as contas usadas para desenvolver o projeto ao tutor.

`ARGUS_DAILY_LIMIT` define o máximo por usuário em um dia UTC, inicialmente 40. O limite vale para todas as organizações desse usuário e inclui consultas sem resultado. Consultas canceladas ou recusadas antes de concluir não consomem a cota. A verificação de cancelamento é cooperativa, com prazo de seis segundos entre verificações. O cache por 180 segundos guarda apenas IDs de seções, separado por organização, usuário, matrícula e resumo da consulta e das fontes. A exibição revalida as permissões da coleção, matrícula e lição.

O mecanismo não pesquisa questões, alternativas, resultados, notas pessoais nem anexos brutos. Prova de capítulo ou simulado ativo na organização impede a consulta. A resposta sem correspondência informa falta de evidência. Cada referência abre a lição e a seção indicadas. A contestação fica registrada em Consultation.contested.

Sem consentimento, ficam somente o evento operacional, a versão, os IDs de fontes, o modo e o perfil. Com consentimento, a pergunta e a explicação ficam disponíveis nas consultas salvas até a exclusão pelo aluno. A exclusão limpa os dois textos sem alterar a contagem de uso. A análise de Feynman e do modo Ensinar orienta a autoavaliação. Não atribui nota. Nenhum texto privado deve ser incluído nos registros de aplicação.
