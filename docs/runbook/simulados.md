# Simulados e prontidão

Em **Início → Simulados**, consulte o tempo e a rubrica antes de iniciar. A versão v1 oferece 30 minutos para dez decisões rigorosas e cinco tarefas práticas originais da plataforma. É um exercício interno de segurança da informação. O resultado não é uma estimativa de nota oficial e não aprova capítulos.

- Cada decisão ideal vale 100. Outra escolha vale zero. Os componentes das tarefas têm pesos iguais. O servidor divide o número de componentes corretos pelo total, multiplica por 100 e descarta a fração. Na seleção múltipla, escolha exatamente dois itens distintos, em qualquer ordem. Nas demais tarefas cada posição tem significado próprio.
- Use **Salvar resposta** antes de mudar de item. A marcação para revisão fica no servidor. Para retomar, volte a Simulados na mesma conta. Abas concorrentes precisam recarregar quando uma revisão fica antiga.
- O prazo continua durante recarga, suspensão e perda de conexão. Uma resposta recebida a partir do prazo não entra na avaliação. A API encerra a tentativa no acesso e o agendador aciona o worker a cada 30 segundos para encerrar tentativas em segundo plano. Se o relógio local divergir, prevalece o servidor.
- Enquanto há simulado ativo, os cartões, o treino e a revisão de provas daquela matrícula ficam bloqueados. O gabarito só aparece depois da entrega. A versão utilizada é preservada no registro da tentativa.
- O painel separa média dos três simulados, objetivos, retenção, consistência, prática, prazo e calibração. Sem três simulados, cinco famílias por objetivo, dez revisões, vinte declarações de confiança e uma rubrica prática avaliada, a estimativa permanece preliminar. Treino livre e PBQ não substituem a rubrica de laboratório.

## Administração

Em apps/api/config/settings.py, EXAM_BLUEPRINTS associa cada versão à duração em minutos e às cotas por dificuldade. Adicione uma nova chave para alterar a matriz. O serviço recusa falta de itens elegíveis. A versão inicial usa duas fáceis, três intermediárias, três difíceis, uma avançada e um desafio. As atividades adicionais estão em apps/api/modules/exams/formats.py e usam situações fictícias. O histórico inclui até 30 sessões recentes.
