import type { DemoQuestion, ThemeKey } from "./types";

type Draft = {
  slot: number;
  themeKey: ThemeKey;
  stem: [string, string];
  options: [string, string][];
};

const DRAFTS: Draft[] = [
  {
    slot: 1,
    themeKey: "access-review",
    stem: [
      "Qual prática reduz permissões antigas que ninguém mais usa?",
      "Which practice reduces stale permissions nobody uses anymore?",
    ],
    options: [
      ["Revisar acessos periodicamente", "Review access periodically"],
      ["Compartilhar senhas entre a equipe", "Share passwords across the team"],
      ["Manter contas antigas ativas", "Keep old accounts active"],
      ["Usar uma conta administrativa para tudo", "Use one admin account for everything"],
      ["Ignorar ex-alunos e ex-colaboradores", "Ignore former students and staff"],
    ],
  },
  {
    slot: 2,
    themeKey: "least-privilege",
    stem: [
      "O que significa aplicar privilégio mínimo?",
      "What does applying least privilege mean?",
    ],
    options: [
      ["Conceder só o necessário para a tarefa", "Grant only what the task needs"],
      ["Dar acesso total para evitar pedidos", "Give full access to avoid requests"],
      ["Reutilizar contas de administrador", "Reuse administrator accounts"],
      ["Manter acesso permanente para todos", "Keep permanent access for everyone"],
      ["Desligar a autenticação multifator", "Turn off multi-factor authentication"],
    ],
  },
  {
    slot: 3,
    themeKey: "mfa",
    stem: [
      "Qual controle dificulta o uso de uma senha vazada por outra pessoa?",
      "Which control makes a leaked password harder for someone else to use?",
    ],
    options: [
      ["Autenticação multifator", "Multi-factor authentication"],
      ["Uma senha mais curta", "A shorter password"],
      ["Compartilhar o código por mensagem", "Sharing the code by text message"],
      ["Reutilizar a mesma senha", "Reusing the same password"],
      ["Anotar a senha no monitor", "Writing the password on the monitor"],
    ],
  },
  {
    slot: 4,
    themeKey: "session",
    stem: [
      "Uma sessão administrativa esquecida aberta deve ser...",
      "A forgotten open admin session should be...",
    ],
    options: [
      ["Encerrada após um período de inatividade", "Closed after a period of inactivity"],
      ["Mantida aberta para sempre", "Kept open forever"],
      ["Compartilhada com o turno seguinte", "Shared with the next shift"],
      ["Ignorada até o fim do mês", "Ignored until the end of the month"],
      ["Convertida em conta de serviço", "Converted into a service account"],
    ],
  },
  {
    slot: 5,
    themeKey: "least-privilege",
    stem: [
      "Uma pessoa estagiária precisa publicar um aviso no site. Qual é a menor permissão?",
      "An intern needs to publish one notice on the site. What is the least permission?",
    ],
    options: [
      ["Publicar apenas o conteúdo autorizado", "Publish only the authorized content"],
      ["Administrar todas as contas", "Administer every account"],
      ["Alterar permissões de outras pessoas", "Change other people's permissions"],
      ["Acessar todos os relatórios financeiros", "Access every financial report"],
      ["Excluir o site inteiro", "Delete the whole site"],
    ],
  },
  {
    slot: 6,
    themeKey: "access-review",
    stem: [
      "Qual é uma boa prática ao revisar contas privilegiadas?",
      "What is a good practice when reviewing privileged accounts?",
    ],
    options: [
      ["Confirmar se cada acesso ainda é necessário", "Confirm whether each access is still needed"],
      ["Aprovar tudo para ganhar tempo", "Approve everything to save time"],
      ["Manter contas de quem saiu", "Keep accounts of people who left"],
      ["Compartilhar contas entre pessoas", "Share accounts between people"],
      ["Remover apenas nomes sem olhar permissões", "Remove only names without checking permissions"],
    ],
  },
  {
    slot: 7,
    themeKey: "incident-response",
    stem: [
      "Qual é o primeiro passo ao suspeitar de um incidente?",
      "What is the first step when you suspect an incident?",
    ],
    options: [
      ["Registrar e avaliar o que aconteceu", "Record and assess what happened"],
      ["Apagar todas as evidências", "Delete all evidence"],
      ["Publicar detalhes nas redes sociais", "Post details on social media"],
      ["Desligar todos os servidores sem registro", "Shut down every server without logging it"],
      ["Ignorar até virar um problema maior", "Ignore it until it gets bigger"],
    ],
  },
  {
    slot: 8,
    themeKey: "incident-response",
    stem: [
      "Por que preservar evidências durante a contenção?",
      "Why preserve evidence during containment?",
    ],
    options: [
      ["Para entender a causa e melhorar a resposta", "To understand the cause and improve the response"],
      ["Para apagar depois sem registro", "To delete it later without records"],
      ["Para compartilhar dados pessoais", "To share personal data"],
      ["Para substituir a comunicação", "To replace communication"],
      ["Para evitar qualquer investigação", "To avoid any investigation"],
    ],
  },
  {
    slot: 9,
    themeKey: "backup",
    stem: [
      "Qual cópia protege melhor contra um ataque de ransomware?",
      "Which copy best protects against ransomware?",
    ],
    options: [
      ["Um backup offline e testado", "An offline, tested backup"],
      ["A única cópia no mesmo servidor", "The only copy on the same server"],
      ["Uma pasta compartilhada com todos", "A folder shared with everyone"],
      ["Uma captura de tela do arquivo", "A screenshot of the file"],
      ["Nenhuma cópia, só confiança", "No copy, just trust"],
    ],
  },
  {
    slot: 10,
    themeKey: "least-privilege",
    stem: [
      "Qual é o risco de usar uma conta de administrador para tarefas do dia a dia?",
      "What is the risk of using an admin account for daily tasks?",
    ],
    options: [
      ["Um erro comum pode afetar todo o ambiente", "A common mistake can affect the whole environment"],
      ["O computador fica mais rápido", "The computer gets faster"],
      ["Nenhum, pois administradores não erram", "None, because admins never make mistakes"],
      ["O backup fica automático", "Backups become automatic"],
      ["As senhas ficam mais fortes", "Passwords become stronger"],
    ],
  },
  {
    slot: 11,
    themeKey: "access-review",
    stem: [
      "Quem saiu da organização ainda mantém acesso. O que fazer?",
      "Someone who left the organization still has access. What should you do?",
    ],
    options: [
      ["Revogar o acesso e registrar a ação", "Revoke access and record the action"],
      ["Manter o acesso por um ano", "Keep access for a year"],
      ["Compartilhar a conta com outra pessoa", "Share the account with someone else"],
      ["Alterar apenas o nome do perfil", "Change only the profile name"],
      ["Aguardar a próxima auditoria anual", "Wait for next year's audit"],
    ],
  },
  {
    slot: 12,
    themeKey: "mfa",
    stem: [
      "Qual é uma boa prática para códigos de verificação?",
      "What is a good practice for verification codes?",
    ],
    options: [
      ["Nunca compartilhar o código com terceiros", "Never share the code with third parties"],
      ["Enviar o código para o suporte", "Send the code to support"],
      ["Usar o mesmo código para sempre", "Use the same code forever"],
      ["Guardar o código em um quadro público", "Keep the code on a public board"],
      ["Desativar a verificação quando for inconveniente", "Disable verification when it is inconvenient"],
    ],
  },
  {
    slot: 13,
    themeKey: "session",
    stem: [
      "Bloquear a tela ao se afastar reduz qual risco?",
      "Locking the screen when stepping away reduces which risk?",
    ],
    options: [
      ["Uso da sessão por outra pessoa", "Someone else using the session"],
      ["Queda de energia", "Power outages"],
      ["Perda de arquivos por vírus", "Virus file loss"],
      ["Falha no backup", "Backup failure"],
      ["Atraso na internet", "Slow internet"],
    ],
  },
  {
    slot: 14,
    themeKey: "incident-response",
    stem: [
      "Um arquivo suspeito foi aberto em uma estação. Qual ação inicial é adequada?",
      "A suspicious file was opened on a workstation. Which first action is appropriate?",
    ],
    options: [
      [
        "Isolar a estação e avisar a equipe responsável",
        "Isolate the workstation and notify the responsible team",
      ],
      ["Continuar usando normalmente", "Keep using it as usual"],
      ["Encaminhar o arquivo para todos", "Forward the file to everyone"],
      ["Apagar o disco sem avisar ninguém", "Wipe the disk without telling anyone"],
      ["Publicar o ocorrido em tempo real", "Post live updates about the incident"],
    ],
  },
  {
    slot: 15,
    themeKey: "least-privilege",
    stem: [
      "Um serviço só precisa ler um banco de dados. Qual conta usar?",
      "A service only needs to read one database. Which account should it use?",
    ],
    options: [
      [
        "Uma conta de serviço só com leitura nesse banco",
        "A service account with read-only access to that database",
      ],
      ["A conta pessoal de quem administra", "The personal account of the administrator"],
      ["Uma conta com acesso a todos os bancos", "An account with access to every database"],
      ["Uma conta compartilhada por toda a empresa", "A shared company-wide account"],
      ["Uma conta temporária sem registro", "An unrecorded temporary account"],
    ],
  },
  {
    slot: 16,
    themeKey: "backup",
    stem: ["Um backup só é útil quando...", "A backup is only useful when..."],
    options: [
      ["É possível restaurar e testar os dados", "It can be restored and tested"],
      ["Fica sempre ligado na mesma rede", "It stays online on the same network"],
      ["Ninguém sabe onde está", "Nobody knows where it is"],
      ["Nunca foi aberto depois da cópia", "It was never opened after copying"],
      ["É sobrescrito todo dia sem histórico", "It is overwritten daily with no history"],
    ],
  },
  {
    slot: 17,
    themeKey: "incident-response",
    stem: [
      "Depois de conter um incidente, o que a equipe deve fazer?",
      "After containing an incident, what should the team do?",
    ],
    options: [
      ["Documentar lições e ajustar controles", "Document lessons and adjust controls"],
      ["Esquecer o assunto rapidamente", "Quickly forget about it"],
      ["Culpar publicamente uma pessoa", "Publicly blame one person"],
      ["Apagar os registros do ocorrido", "Delete the incident records"],
      ["Reverter todas as melhorias", "Revert every improvement"],
    ],
  },
  {
    slot: 18,
    themeKey: "access-review",
    stem: [
      "Qual registro ajuda a auditar quem acessou um sistema?",
      "Which record helps audit who accessed a system?",
    ],
    options: [
      ["O log de acessos com data e usuário", "The access log with date and user"],
      ["Uma anotação pessoal sem data", "A personal note without a date"],
      ["A lista de desejos da equipe", "The team's wish list"],
      ["O rascunho de um e-mail", "A draft email"],
      ["Uma conversa informal sem registro", "An informal unrecorded chat"],
    ],
  },
  {
    slot: 19,
    themeKey: "mfa",
    stem: [
      "Qual combinação é um exemplo de autenticação multifator?",
      "Which combination is an example of multi-factor authentication?",
    ],
    options: [
      ["Senha e aplicativo autenticador", "Password and authenticator app"],
      ["Senha e mais uma senha parecida", "Password and a similar password"],
      ["Nome de usuário e senha", "Username and password"],
      ["Duas contas com a mesma senha", "Two accounts with the same password"],
      ["Um crachá e uma foto do crachá", "A badge and a photo of the badge"],
    ],
  },
  {
    slot: 20,
    themeKey: "least-privilege",
    stem: [
      "Uma analista da Aurora só precisa consultar relatórios. Qual perfil atende à tarefa?",
      "An Aurora analyst only needs to consult reports. Which role fits the task?",
    ],
    options: [
      ["Leitor", "Reader"],
      ["Editor", "Editor"],
      ["Administrador", "Administrator"],
      ["Proprietário", "Owner"],
      ["Publicador", "Publisher"],
    ],
  },
];

const OPTION_IDS = ["a", "b", "c", "d", "e"] as const;

export const TOTAL_QUESTIONS = DRAFTS.length;

/** Itens públicos da prova simulada. Sem créditos, gabarito ou justificativas. */
export const DEMO_QUESTIONS: readonly DemoQuestion[] = DRAFTS.map((draft) => ({
  slot: draft.slot,
  themeKey: draft.themeKey,
  stem: { "pt-BR": draft.stem[0], en: draft.stem[1] },
  options: draft.options.map(([pt, en], index) => ({
    id: OPTION_IDS[index] ?? String(index),
    text: { "pt-BR": pt, en },
  })),
}));

export function getQuestion(slot: number): DemoQuestion {
  const question = DEMO_QUESTIONS[slot - 1];
  if (!question) {
    throw new RangeError(`Questão fora do intervalo: ${slot}`);
  }
  return question;
}

export function findOptionText(question: DemoQuestion, optionId: string | null, locale: "pt-BR" | "en"): string | null {
  if (!optionId) return null;
  return question.options.find((option) => option.id === optionId)?.text[locale] ?? null;
}
