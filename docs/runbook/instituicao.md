# Organizações, turmas e temporadas

## Gestão da instituição

Em uma instalação nova, acesse **Instituição** pelo cabeçalho. O perfil inicial é de aluno. Para testar a gestão com dados fictícios, siga a [oficina do Studio](studio.md) e entre com o perfil administrativo em outra janela de navegador. A troca de organização é uma preferência da conta. Atualize as outras abas depois de trocar. Conclua as avaliações em curso antes de mudar.

1. Como administrador, use **Criar organização e entrar** para abrir um espaço independente ou **Criar turma** para manter a organização atual. A organização pessoal continua disponível no seletor.
2. Selecione uma turma e uma edição liberada. Informe a data e use **Atribuir edição ou atualizar prazo**. Essa data orienta o plano de estudo. Ela não encerra uma prova. Retirar uma atribuição conserva o histórico e as matrículas.
3. Gere um convite por aluno. Copie o código de uso único enquanto estiver visível. Ele expira em 48 horas. Entregue-o diretamente ao destinatário por meio privado. Cancele os convites perdidos. O servidor guarda apenas o resumo do código. O sistema não envia e-mails.
4. Em outro perfil, o aluno entra com sua própria conta, informa o código em **Instituição**, aceita a troca e ativa a matrícula do plano. Para o ensaio descartável, use contas separadas. Apagar uma conta de demonstração também elimina o vínculo dessa conta.
5. O relatório do administrador considera o total de membros ativos distintos da turma e as conclusões com matrícula ativa na edição atribuída. Com menos de cinco integrantes, todos os números ficam ocultos. O aluno vê o prazo e a edição. A remoção da última turma desativa o vínculo de aluno na instituição. A reativação de um vínculo desativado requer administração do cadastro. Um novo convite por si só não restaura o acesso.

As funções editoriais de autor e revisor seguem o cadastro administrativo. Um convite de aluno não concede privilégios editoriais. A troca de organização de um autor durante uma importação pode suspender o processamento. Volte ao vínculo autorizado, confirme as permissões da coleção e use a retomada do Studio.

## Comunidade

Em **Comunidade**, escolha edição e equipe. O espaço geral reúne os participantes da organização naquela edição. Os espaços de turma incluem apenas quem tem vínculo com ela. A adesão ao desafio e a exibição de pontos no placar exigem decisões separadas. A equipe visualiza pseudônimos e progresso coletivo. Cada integrante vê as próprias alternativas e resolve três decisões. Cada acerto vale dez pontos da temporada, sem XP ou alteração da nota. O placar mostra zero durante o desafio e o total ao final.

A temporada vai do início ao fim do mês em UTC. Uma temporada nova requer nova adesão. Reabrir a mesma turma retoma o turno. **Atualizar equipe** recupera o estado do servidor. **Ocultar minha classificação** preserva a participação na equipe. **Sair da equipe e do placar** oculta sua presença nos dois espaços e mantém a etapa para uma possível volta.

O bloqueio oculta o colega no placar e na soma exibida de decisões e permite desfazer a ação. A denúncia usa um motivo predefinido. Na mesma edição e equipe, o administrador pode arquivar a denúncia, suspender a participação ou remover a suspensão. A suspensão encerra as adesões da temporada naquele espaço. Se removida, o aluno decide se quer voltar. O trabalho ocorre em turnos assíncronos, sem chat livre.

## Prova de instalação

No PowerShell, `node tests/contracts/institution.cjs` cria um projeto descartável com duas contas sintéticas e percorre o fluxo completo. O teste também verifica o retorno ao recarregar, o encerramento do acesso à turma e a ausência do convite nos logs. Os testes PostgreSQL cobrem duas organizações e a revalidação da autorização de mídia, tarefas, busca, placar e cache.
