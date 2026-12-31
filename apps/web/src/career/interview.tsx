"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/surface";
import { field } from "@/features/study/shared";

type Lang = "pt" | "en";
type RoleKey =
  | "soc"
  | "engineering"
  | "cloud"
  | "forensics"
  | "appsec"
  | "architecture"
  | "governance"
  | "risk";
type LevelKey = "junior" | "mid" | "senior";
type Stage = "setup" | "question" | "feedback" | "report";
type CriterionLevel = 1 | 2 | 3;

type Criterion = {
  level: CriterionLevel;
  pt: string;
  en: string;
  terms: string[];
};
type Question = {
  id: string;
  pt: string;
  en: string;
  refPt: string;
  refEn: string;
  criteria: Criterion[];
};
type Role = { key: RoleKey; pt: string; en: string; questions: Question[] };
type CriterionOutcome = { index: number; met: boolean; evidence: string };
type Evaluation = {
  questionId: string;
  met: number;
  total: number;
  outcomes: CriterionOutcome[];
};
type Gap = { questionIndex: number; questionId: string; criterionIndex: number };
type PlanItem = { title: string; meta: string; text: string };

const MAX_ANSWER = 3000;
const LEVEL_RANK: Record<LevelKey, CriterionLevel> = {
  junior: 1,
  mid: 2,
  senior: 3,
};
const LEVELS: { key: LevelKey; pt: string; en: string }[] = [
  { key: "junior", pt: "Júnior", en: "Junior" },
  { key: "mid", pt: "Pleno", en: "Mid-level" },
  { key: "senior", pt: "Sênior", en: "Senior" },
];

function c(
  level: CriterionLevel,
  pt: string,
  en: string,
  terms: string[],
): Criterion {
  return { level, pt, en, terms };
}

const ROLES: Role[] = [
  {
    key: "soc",
    pt: "SOC",
    en: "SOC",
    questions: [
      {
        id: "soc-login",
        pt: "Durante o plantão, um alerta mostra várias falhas de login seguidas de um sucesso em uma conta privilegiada de uma cooperativa fictícia. Qual é a sua triagem inicial?",
        en: "During your shift, an alert shows several failed logins followed by a success on a privileged account at a fictional cooperative. What is your initial triage?",
        refPt:
          "Confirmo o contexto do alerta (horário, origem, dispositivo e histórico da conta), classifico a criticidade por se tratar de conta privilegiada e contenho a sessão sem apagar evidências. Em seguida escalono conforme o plano de incidentes, comunico as partes interessadas e registro a linha do tempo.",
        refEn:
          "I confirm the alert context (time, source, device and account history), classify severity because it is a privileged account and contain the session without deleting evidence. Then I escalate according to the incident plan, communicate with stakeholders and record the timeline.",
        criteria: [
          c(
            1,
            "Validar o contexto e a linha de base do alerta",
            "Validate the alert context and baseline",
            [
              "contexto",
              "context*",
              "linha de base",
              "baseline*",
              "historico",
              "history*",
              "origem",
              "source*",
              "dispositivo",
              "device*",
              "horario",
              "ip",
              "log",
              "logs",
            ],
          ),
          c(
            1,
            "Classificar a criticidade pelo impacto da conta privilegiada",
            "Classify severity by the impact of the privileged account",
            [
              "criticidade",
              "criticality*",
              "severidade",
              "severity*",
              "gravidade",
              "privilegiad*",
              "privileged",
              "impacto",
              "impact*",
              "prioriz*",
              "prioritiz*",
              "risco",
              "riscos",
              "risk*",
            ],
          ),
          c(
            2,
            "Conter a conta ou sessão preservando evidências",
            "Contain the account or session while preserving evidence",
            [
              "conten*",
              "conter",
              "contain*",
              "isol*",
              "isolat*",
              "bloque*",
              "block*",
              "desabilit*",
              "disabl*",
              "revog*",
              "revok*",
              "preserv*",
              "preserve*",
              "evidencia*",
              "evidence*",
            ],
          ),
          c(
            3,
            "Escalonar, comunicar partes interessadas e registrar o incidente",
            "Escalate, communicate with stakeholders and record the incident",
            [
              "escal*",
              "escalat*",
              "comunic*",
              "communicat*",
              "notific*",
              "notif*",
              "partes interessadas",
              "stakeholder*",
              "incidente",
              "incident*",
              "registr*",
              "record*",
              "document*",
            ],
          ),
        ],
      },
      {
        id: "soc-phishing",
        pt: "Um colaborador encaminha um e-mail com um link para uma página de login parecida com o portal interno e pergunta se pode clicar. Como você orienta e investiga o caso?",
        en: "An employee forwards an email with a link to a login page that resembles the internal portal and asks whether it is safe to click. How do you advise and investigate?",
        refPt:
          "Oriento o colaborador a não clicar no link e a reportar a mensagem pelo canal oficial. Analiso remetente, domínio, URL e cabeçalhos para confirmar os indicadores e verifico se outros destinatários receberam o e-mail, solicitando bloqueio e quarentena. Se alguém tiver informado credenciais, redefino a senha, revogo sessões e reforço a conscientização.",
        refEn:
          "I advise the employee not to click the link and to report the message through the official channel. I review the sender, domain, URL and headers to confirm the indicators, then check whether other recipients received the email and request blocking and quarantine. If anyone entered credentials, I reset the password, revoke sessions and reinforce awareness.",
        criteria: [
          c(
            1,
            "Orientar a não clicar e a reportar pelo canal oficial",
            "Advise not to click and to report through the official channel",
            [
              "nao clicar",
              "not to click",
              "do not click",
              "don t click",
              "avoid click*",
              "report*",
              "denunci*",
              "canal oficial",
              "official channel",
              "encaminh*",
              "forward*",
            ],
          ),
          c(
            1,
            "Examinar indicadores como remetente, domínio, URL e cabeçalhos",
            "Examine indicators such as sender, domain, URL and headers",
            [
              "remetente",
              "sender*",
              "dominio",
              "domain*",
              "url",
              "link",
              "cabecalh*",
              "header*",
              "indicador*",
              "indicator*",
              "anexo",
              "attachment*",
              "ioc",
            ],
          ),
          c(
            2,
            "Verificar o alcance para outros destinatários e pedir bloqueio",
            "Check the reach to other recipients and request blocking",
            [
              "destinatari*",
              "recipient*",
              "outros usuarios",
              "other users",
              "alcance",
              "scope*",
              "bloque*",
              "block*",
              "quarentena",
              "quarantin*",
              "varredura",
              "sweep*",
              "busca",
              "search*",
              "hunt*",
            ],
          ),
          c(
            3,
            "Tratar credenciais expostas e reforçar a prevenção",
            "Handle exposed credentials and strengthen prevention",
            [
              "credencia*",
              "credential*",
              "senha*",
              "password*",
              "redefin*",
              "reset*",
              "mfa",
              "sess*",
              "session*",
              "conscientiz*",
              "awareness",
              "treinament*",
              "training*",
              "licao",
              "licoes",
              "lesson*",
              "preven*",
              "prevent*",
            ],
          ),
        ],
      },
      {
        id: "soc-endpoint",
        pt: "Após um alerta de endpoint, você identifica um processo desconhecido se comunicando com um domínio externo em uma estação de trabalho. Qual é o seu procedimento?",
        en: "After an endpoint alert, you identify an unknown process communicating with an external domain on a workstation. What is your procedure?",
        refPt:
          "Isolo o host da rede sem desligá-lo e preservo evidências como memória e logs com hash e cadeia de custódia. Verifico o escopo, procurando movimentação lateral, persistência e outros indicadores em hosts vizinhos. Depois erradico a causa, restauro a partir de backup confiável e reviso as lições para melhorar a detecção.",
        refEn:
          "I isolate the host from the network without powering it off and preserve evidence such as memory and logs with hashes and chain of custody. I check the scope, looking for lateral movement, persistence and other indicators on neighboring hosts. Then I eradicate the cause, restore from a trusted backup and review lessons to improve detection.",
        criteria: [
          c(
            1,
            "Isolar o host sem interromper a coleta necessária",
            "Isolate the host without interrupting necessary collection",
            [
              "isol*",
              "isolat*",
              "desconect*",
              "disconnect*",
              "quarentena de rede",
              "network quarantine",
              "bloquear a comunicacao",
              "block communication",
              "conten*",
              "contain*",
            ],
          ),
          c(
            1,
            "Coletar e preservar evidências com integridade",
            "Collect and preserve evidence with integrity",
            [
              "colet*",
              "collect*",
              "preserv*",
              "preserve*",
              "evidencia*",
              "evidence*",
              "memoria",
              "memory",
              "log",
              "logs",
              "hash*",
              "cadeia de custodia",
              "chain of custody",
              "imagem",
              "image*",
            ],
          ),
          c(
            2,
            "Delimitar escopo, persistência e movimentação lateral",
            "Scope persistence and lateral movement",
            [
              "escopo",
              "scope*",
              "lateral",
              "propagac*",
              "spread*",
              "outros hosts",
              "other hosts",
              "persist*",
              "ioc",
              "iocs",
              "indicador*",
              "indicator*",
              "varredura",
              "sweep*",
              "vizinhos",
              "neighbor*",
            ],
          ),
          c(
            3,
            "Erradicar, restaurar e revisar lições de detecção",
            "Eradicate, restore and review detection lessons",
            [
              "erradic*",
              "eradicat*",
              "remedi*",
              "remediat*",
              "restaur*",
              "restor*",
              "backup*",
              "reconstru*",
              "rebuild*",
              "licoes",
              "licao",
              "lesson*",
              "causa raiz",
              "root cause*",
              "detec*",
              "detect*",
              "melhori*",
              "improv*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "engineering",
    pt: "Engenharia de segurança",
    en: "Security engineering",
    questions: [
      {
        id: "eng-upload",
        pt: "Uma equipe vai publicar um serviço que recebe uploads de arquivos. Quais controles de segurança você recomenda antes da publicação?",
        en: "A team is about to release a service that accepts file uploads. Which security controls do you recommend before release?",
        refPt:
          "Recomendo validar tipo e tamanho com allowlist, armazenar os arquivos fora do webroot com nome aleatório e passar o conteúdo por antimalware em ambiente isolado com limites de taxa. Aplico menor privilégio no serviço de armazenamento, valido tudo no servidor e combino isolamento com monitoramento como defesa em profundidade.",
        refEn:
          "I recommend validating type and size with an allowlist, storing files outside the webroot with a random name and scanning content with antimalware in an isolated environment with rate limits. I apply least privilege to the storage service, validate everything on the server side and combine isolation with monitoring as defense in depth.",
        criteria: [
          c(
            1,
            "Validar tipo e tamanho com allowlist",
            "Validate type and size with an allowlist",
            [
              "valid*",
              "validat*",
              "tipo",
              "type*",
              "extens*",
              "extension*",
              "tamanho",
              "size*",
              "mime*",
              "allowlist",
              "lista permitida",
              "lista de permitidos",
            ],
          ),
          c(
            1,
            "Armazenar fora do webroot com nome não previsível",
            "Store outside the webroot with an unpredictable name",
            [
              "fora do webroot",
              "outside the webroot",
              "fora da raiz web",
              "separad*",
              "separat*",
              "nome aleatorio",
              "random name*",
              "renome*",
              "renam*",
              "nao previsivel",
              "unpredictable",
              "bucket",
              "diretorio dedicado",
              "dedicated director*",
              "object storage",
            ],
          ),
          c(
            2,
            "Analisar malwares e aplicar limites de uso",
            "Scan for malware and apply usage limits",
            [
              "antivirus",
              "antimalware",
              "malware*",
              "escan*",
              "scan*",
              "sandbox*",
              "limite*",
              "limit*",
              "quota*",
              "taxa",
              "taxas",
              "rate limit*",
              "process*",
            ],
          ),
          c(
            3,
            "Aplicar menor privilégio, validação no servidor e defesa em profundidade",
            "Apply least privilege, server-side validation and defense in depth",
            [
              "menor privilegio",
              "least privilege",
              "defesa em profundidade",
              "defense in depth",
              "segreg*",
              "segregat*",
              "isol*",
              "isolat*",
              "no servidor",
              "on the server",
              "server side",
              "server-side",
              "conteiner",
              "container*",
              "csp",
              "monitor*",
            ],
          ),
        ],
      },
      {
        id: "eng-secret",
        pt: "Um desenvolvedor encontra uma chave de acesso em um commit antigo do repositório. O que deve ser feito?",
        en: "A developer finds an access key in an old repository commit. What should be done?",
        refPt:
          "A chave deve ser revogada e rotacionada imediatamente, pois remover o commit não basta. Limpo o histórico do repositório, movo o segredo para um gerenciador de segredos e passo a usar variáveis de ambiente. Audito os logs em busca de uso indevido e adiciono varredura de segredos no pipeline com hook de pré-commit.",
        refEn:
          "The key must be revoked and rotated immediately, because removing the commit is not enough. I purge the repository history, move the secret to a secret manager and switch to environment variables. I audit logs for misuse and add secret scanning to the pipeline with a pre-commit hook.",
        criteria: [
          c(
            1,
            "Revogar e rotacionar a credencial exposta",
            "Revoke and rotate the exposed credential",
            [
              "revog*",
              "revok*",
              "rotacion*",
              "rotat*",
              "invalid*",
              "trocar a chave*",
              "replace the key*",
              "substituir a chave*",
              "nova chave*",
              "new key*",
              "expost*",
              "exposed",
            ],
          ),
          c(
            1,
            "Remover do histórico e guardar segredos em cofre",
            "Remove from history and keep secrets in a vault",
            [
              "historic*",
              "history*",
              "remov*",
              "limp*",
              "purg*",
              "reescrev*",
              "rewrit*",
              "filter repo*",
              "bfg",
              "cofre",
              "vault*",
              "secret* manager",
              "gerenciador de segredos",
              "variave* de ambiente",
              "environment variable*",
              "env var*",
            ],
          ),
          c(
            2,
            "Auditar logs em busca de uso indevido",
            "Audit logs for misuse",
            [
              "audit*",
              "log",
              "logs",
              "acess*",
              "access*",
              "uso indevido",
              "misuse*",
              "monitor*",
              "verific*",
              "cloudtrail*",
              "anomal*",
            ],
          ),
          c(
            3,
            "Prevenir recorrência com varredura e processos",
            "Prevent recurrence with scanning and processes",
            [
              "pre-commit",
              "pre commit",
              "hook*",
              "scanner*",
              "varredura",
              "secret scanning",
              "secret scan*",
              "pipeline*",
              "ci",
              "revis*",
              "review*",
              "treinament*",
              "training*",
              "politic*",
              "polic*",
              "detect*",
            ],
          ),
        ],
      },
      {
        id: "eng-dependency",
        pt: "Uma biblioteca usada em produção tem uma vulnerabilidade crítica divulgada. Como você conduz a resposta?",
        en: "A library used in production has a critical vulnerability disclosed. How do you lead the response?",
        refPt:
          "Confirmo onde a versão vulnerável é usada pelo inventário e pelo SBOM e priorizo pelo risco real, considerando explorabilidade e impacto no negócio. Aplico patch ou mitigação com contorno temporário, testo em canário e mantenho rollback. Se a correção demorar, registro uma exceção com prazo e responsável e fortaleço o monitoramento contínuo de dependências.",
        refEn:
          "I confirm where the vulnerable version is used through the inventory and SBOM and prioritize by real risk, considering exploitability and business impact. I apply a patch or mitigation with a temporary workaround, test in a canary and keep rollback ready. If the fix takes long, I register an exception with a deadline and owner and strengthen continuous monitoring.",
        criteria: [
          c(
            1,
            "Confirmar versão, uso e exposição reais",
            "Confirm actual version, usage and exposure",
            [
              "inventario",
              "inventory*",
              "sbom",
              "versao",
              "version*",
              "dependencia*",
              "dependenc*",
              "onde e usad*",
              "onde usado",
              "where it is used",
              "expost*",
              "exposed",
              "afetad*",
              "affected",
              "alcance",
            ],
          ),
          c(
            1,
            "Priorizar por explorabilidade e impacto no negócio",
            "Prioritize by exploitability and business impact",
            [
              "prioriz*",
              "prioritiz*",
              "explor*",
              "exploit*",
              "impacto",
              "impact*",
              "cvss",
              "contexto",
              "context*",
              "criticidade",
              "criticality*",
              "risco",
              "risk*",
            ],
          ),
          c(
            2,
            "Aplicar correção ou mitigação com testes e reversão",
            "Apply a fix or mitigation with testing and rollback",
            [
              "atualiz*",
              "updat*",
              "patch*",
              "corrig*",
              "correc*",
              "fix*",
              "mitig*",
              "workaround*",
              "contorno",
              "test*",
              "regress*",
              "rollback",
              "canari*",
              "canary",
            ],
          ),
          c(
            3,
            "Governar exceções, prazos e monitoramento contínuo",
            "Govern exceptions, deadlines and continuous monitoring",
            [
              "excecao",
              "excecoes",
              "exception*",
              "prazo",
              "prazos",
              "deadline*",
              "sla",
              "responsavel",
              "responsaveis",
              "owner*",
              "politica",
              "polic*",
              "monitor*",
              "continu*",
              "automac*",
              "automat*",
              "catalogo",
              "catalog*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "cloud",
    pt: "Nuvem",
    en: "Cloud security",
    questions: [
      {
        id: "cloud-bucket",
        pt: "Um colega pede para tornar público um bucket de armazenamento para facilitar o acesso a arquivos internos. Como você responde?",
        en: "A colleague asks to make a storage bucket public to simplify access to internal files. How do you respond?",
        refPt:
          "Nego a exposição pública e explico que posso atender a necessidade com URLs assinadas temporárias. Antes, classifico os dados com o dono para confirmar a sensibilidade e aplico autenticação com menor privilégio. Também mantenho criptografia, registro de acessos e alertas para detectar qualquer exposição indevida.",
        refEn:
          "I refuse public exposure and explain that I can meet the need with temporary signed URLs. First, I classify the data with the owner to confirm sensitivity and apply authentication with least privilege. I also keep encryption, access logging and alerts to detect any improper exposure.",
        criteria: [
          c(
            1,
            "Negar exposição pública e oferecer alternativa segura",
            "Refuse public exposure and offer a secure alternative",
            [
              "negar",
              "nego",
              "negado",
              "nega",
              "deny",
              "denies",
              "denied",
              "refus*",
              "recus*",
              "alternativa",
              "alternative*",
              "link assinado",
              "link* assinad*",
              "url* assinad*",
              "signed url*",
              "presigned",
              "acesso temporario",
              "temporary access",
            ],
          ),
          c(
            1,
            "Classificar os dados com o dono antes de compartilhar",
            "Classify the data with the owner before sharing",
            [
              "classific*",
              "classify*",
              "sensibil*",
              "sensitiv*",
              "confidencial",
              "confidential*",
              "dono",
              "owner*",
              "finalidade",
              "purpose*",
            ],
          ),
          c(
            2,
            "Aplicar autenticação, identidade e menor privilégio",
            "Apply authentication, identity and least privilege",
            [
              "autentic*",
              "authenticat*",
              "iam",
              "menor privilegio",
              "least privilege",
              "papel",
              "role*",
              "politica",
              "polic*",
              "identidade",
              "identity*",
              "sso",
              "revisao de acesso",
              "access review*",
            ],
          ),
          c(
            3,
            "Combinar criptografia, auditoria e detecção",
            "Combine encryption, auditing and detection",
            [
              "criptograf*",
              "encrypt*",
              "kms",
              "log",
              "logs",
              "logging",
              "registr*",
              "record*",
              "audit*",
              "monitor*",
              "alert*",
              "dlp",
              "detect*",
              "deteccao",
              "compensator*",
              "compensating*",
            ],
          ),
        ],
      },
      {
        id: "cloud-workload",
        pt: "Uma automação precisa acessar recursos de nuvem. Qual desenho de identidade você recomenda em vez de criar um usuário com chaves estáticas?",
        en: "An automation needs to access cloud resources. Which identity design do you recommend instead of creating a user with static keys?",
        refPt:
          "Recomendo identidade de carga de trabalho com federação OIDC e credenciais temporárias de curta duração, em vez de chaves estáticas. Concedo menor privilégio com escopo específico por recurso e ambiente, e guardo o que não puder evitar em um gerenciador de segredos com rotação. Também reviso permissões periodicamente e monitoro anomalias com auditoria.",
        refEn:
          "I recommend workload identity with OIDC federation and temporary short-lived credentials instead of static keys. I grant least privilege with a specific scope per resource and environment, and keep anything unavoidable in a secrets manager with rotation. I also review permissions periodically and monitor anomalies with auditing.",
        criteria: [
          c(
            1,
            "Usar identidade de carga de trabalho e credenciais de curta duração",
            "Use workload identity and short-lived credentials",
            [
              "identidade de carga",
              "workload identity",
              "federac*",
              "federat*",
              "oidc",
              "instancia gerenciada",
              "managed identity",
              "credencia* temporari*",
              "temporary credential*",
              "curta duracao",
              "short lived",
              "short-lived",
            ],
          ),
          c(
            1,
            "Conceder menor privilégio com escopo específico",
            "Grant least privilege with specific scope",
            [
              "menor privilegio",
              "least privilege",
              "escopo",
              "scope*",
              "permiss* minima*",
              "minimal permission*",
              "especific*",
              "specific*",
              "por recurso",
              "per resource*",
              "por ambiente",
              "per environment*",
            ],
          ),
          c(
            2,
            "Proteger e rotacionar segredos remanescentes",
            "Protect and rotate remaining secrets",
            [
              "rotac*",
              "rotat*",
              "cofre",
              "vault*",
              "secret* manager",
              "gerenciador de segredos",
              "kms",
              "hsm",
              "audit*",
              "sem chave* estatica*",
              "no static key*",
            ],
          ),
          c(
            3,
            "Revisar acessos e monitorar anomalias",
            "Review access and monitor anomalies",
            [
              "revis*",
              "review*",
              "periodic*",
              "recertific*",
              "polic*",
              "inventar*",
              "inventory*",
              "monitor*",
              "anomal*",
              "detect*",
              "segreg*",
              "segregat*",
              "alerta*",
              "alert*",
            ],
          ),
        ],
      },
      {
        id: "cloud-logs",
        pt: "Você percebe que logs de auditoria da conta de nuvem estão armazenados apenas em um bucket que qualquer administrador pode apagar. Como reduzir esse risco?",
        en: "You notice that cloud account audit logs are stored only in a bucket that any administrator can delete. How do you reduce this risk?",
        refPt:
          "Recomendo centralizar os logs em uma conta separada com armazenamento imutável, versionamento e retenção definida, replicando para outro destino. Aplico segregação de funções e menor privilégio para que nem administradores consigam apagar ou alterar os registros, com alertas em tempo real. Por fim, testo a restauração e o acesso periodicamente em um exercício de continuidade.",
        refEn:
          "I recommend centralizing logs in a separate account with immutable storage, versioning and a defined retention, replicating to another destination. I apply segregation of duties and least privilege so that even administrators cannot delete or alter records, with real-time alerts. Finally, I test restoration and access periodically in a continuity exercise.",
        criteria: [
          c(
            1,
            "Centralizar logs com retenção e proteção contra exclusão",
            "Centralize logs with retention and delete protection",
            [
              "centraliz*",
              "centralis*",
              "conta separada",
              "separate account*",
              "imutavel",
              "immutable",
              "retenc*",
              "retention*",
              "worm",
              "version*",
              "replic*",
              "replicat*",
              "copia",
              "copy*",
              "export*",
              "cofre",
              "vault*",
              "write once",
            ],
          ),
          c(
            1,
            "Monitorar e alertar em tempo real",
            "Monitor and alert in real time",
            [
              "alert*",
              "monitor*",
              "detec*",
              "detect*",
              "tempo real",
              "real time",
              "real-time",
              "siem",
              "anomal*",
              "revis*",
              "review*",
              "painel",
              "paineis",
              "dashboard*",
              "metrica*",
              "metric*",
            ],
          ),
          c(
            2,
            "Separar funções e impedir exclusão até por administradores",
            "Separate duties and prevent deletion even by administrators",
            [
              "segregac*",
              "segregat*",
              "separac* de funcoes",
              "separation of duties",
              "segregation of duties",
              "menor privilegio",
              "least privilege",
              "negar exclusao",
              "deny delete",
              "negar",
              "nego",
              "negado",
              "deny",
              "denies",
              "denied",
              "papel",
              "role*",
              "mfa",
              "somente leitura",
              "read only",
              "read-only",
            ],
          ),
          c(
            3,
            "Testar restauração e manter continuidade",
            "Test restoration and maintain continuity",
            [
              "backup*",
              "restaur*",
              "restor*",
              "test*",
              "simulad*",
              "tabletop",
              "exercicio",
              "exercise*",
              "plano",
              "plan*",
              "continuidade",
              "continuity*",
              "rto",
              "rpo",
              "verific*",
              "verif*",
              "auditoria independente",
              "independent audit*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "forensics",
    pt: "Forense digital",
    en: "Digital forensics",
    questions: [
      {
        id: "for-power",
        pt: "Um notebook fictício suspeito de comprometimento será recolhido pela equipe. Quais cuidados você toma para preservar as evidências?",
        en: "A fictional laptop suspected of compromise will be collected by the team. What precautions do you take to preserve the evidence?",
        refPt:
          "Mantenho o notebook ligado ou isolado conforme o plano, sem desligar, e documento a cadeia de custódia com identificação, lacre e registro de cada transferência. Coleto primeiro os dados voláteis, como memória, e depois faço imagem bit a bit com bloqueador de escrita, registrando hashes e a ferramenta usada. Tudo segue uma metodologia reproduzível, com escopo autorizado e relatório claro.",
        refEn:
          "I keep the laptop powered on or isolated according to the plan, without shutting it down, and document the chain of custody with identification, seals and a record of every transfer. I collect volatile data such as memory first, then acquire a bit-by-bit image with a write blocker, recording hashes and the tool used. Everything follows a reproducible methodology with an authorized scope and a clear report.",
        criteria: [
          c(
            1,
            "Evitar ligar, desligar ou alterar o equipamento",
            "Avoid powering on, shutting down or altering the device",
            [
              "nao ligar",
              "not power on",
              "do not power",
              "nao desligar",
              "sem desligar",
              "without shutting",
              "not shut down",
              "do not shut down",
              "nao mexer",
              "not alter",
              "do not alter",
              "isol*",
              "isolat*",
              "desconect*",
              "disconnect*",
              "modo aviao",
              "airplane mode",
              "bloqueador",
              "blocker*",
            ],
          ),
          c(
            1,
            "Documentar a cadeia de custódia",
            "Document the chain of custody",
            [
              "cadeia de custodia",
              "chain of custody",
              "document*",
              "registr*",
              "record*",
              "etiqueta",
              "label*",
              "lacre",
              "seal*",
              "hash*",
              "transferenc*",
              "transfer*",
              "identificacao unica",
              "unique id*",
            ],
          ),
          c(
            2,
            "Coletar voláteis e obter imagem com integridade",
            "Collect volatile data and acquire an image with integrity",
            [
              "memoria",
              "memory",
              "volatil",
              "volatile*",
              "imagem",
              "image*",
              "bit a bit",
              "bit by bit",
              "bit-by-bit",
              "write blocker",
              "bloqueador de escrita",
              "hash*",
              "ordem de volatilidade",
              "order of volatility",
              "ferramenta",
              "tool*",
            ],
          ),
          c(
            3,
            "Seguir metodologia, autorização e relatório reproduzível",
            "Follow a methodology, authorization and reproducible report",
            [
              "metodologia",
              "methodology",
              "plano",
              "plan*",
              "escopo",
              "scope*",
              "perito",
              "especialista",
              "expert*",
              "advogado",
              "legal*",
              "privacidade",
              "privacy*",
              "autorizac*",
              "authoriz*",
              "aprovac*",
              "approv*",
              "reprodu*",
              "reproduc*",
              "relatorio",
              "report*",
            ],
          ),
        ],
      },
      {
        id: "for-logs",
        pt: "Durante uma investigação, você percebe que os logs de autenticação do servidor afetado foram sobrescritos pela rotação. Como prosseguir?",
        en: "During an investigation, you notice that the affected server's authentication logs were overwritten by rotation. How do you proceed?",
        refPt:
          "Registro a limitação e a incerteza no relatório, separando fatos de hipóteses, sem especular além do que a evidência sustenta. Busco fontes alternativas, como logs de proxy, firewall, EDR, DNS e nuvem, sincronizados no tempo, para correlacionar os eventos. Também recomendo centralizar e ampliar a retenção, e comunico às partes interessadas o impacto da lacuna na confiança das conclusões.",
        refEn:
          "I record the limitation and uncertainty in the report, separating facts from hypotheses without speculating beyond what the evidence supports. I look for alternative sources such as proxy, firewall, EDR, DNS and cloud logs synchronized in time to correlate events. I also recommend centralizing and extending retention, and I communicate the impact of the gap on confidence in the conclusions to stakeholders.",
        criteria: [
          c(
            1,
            "Registrar a limitação e separar fatos de hipóteses",
            "Record the limitation and separate facts from hypotheses",
            [
              "limitac*",
              "limitation*",
              "incertez*",
              "uncertain*",
              "nao especular",
              "not speculate",
              "fato*",
              "fact*",
              "hipotese*",
              "hypothes*",
              "transparen*",
              "document*",
              "registr*",
              "record*",
            ],
          ),
          c(
            1,
            "Buscar fontes alternativas e correlacionar eventos",
            "Seek alternative sources and correlate events",
            [
              "fontes alternativas",
              "alternative source*",
              "outros logs",
              "other logs",
              "proxy*",
              "firewall*",
              "edr",
              "siem",
              "netflow",
              "dns",
              "nuvem",
              "cloud*",
              "correlacion*",
              "correlat*",
              "artefat*",
              "artifact*",
              "endpoint*",
            ],
          ),
          c(
            2,
            "Corrigir retenção, centralização e sincronização de tempo",
            "Fix retention, centralization and time synchronization",
            [
              "retenc*",
              "retention*",
              "centraliz*",
              "centralis*",
              "encaminh*",
              "forward*",
              "siem",
              "ntp",
              "sincroniz*",
              "synchroni*",
              "relogio",
              "clock*",
              "aumentar*",
              "ampli*",
              "increase*",
              "extend*",
              "configur*",
            ],
          ),
          c(
            3,
            "Comunicar o impacto da lacuna na confiança das conclusões",
            "Communicate the gap's impact on confidence in conclusions",
            [
              "conclus*",
              "conclusion*",
              "confianc*",
              "confidence*",
              "impacto",
              "impact*",
              "comunic*",
              "communicat*",
              "partes interessadas",
              "stakeholder*",
              "decis*",
              "decision*",
              "recomendac*",
              "recommendation*",
              "risco",
              "risk*",
            ],
          ),
        ],
      },
      {
        id: "for-report",
        pt: "Você precisa entregar um relatório de análise forense para uma área não técnica. O que não pode faltar?",
        en: "You must deliver a forensic analysis report to a non-technical audience. What must it include?",
        refPt:
          "O relatório deve usar linguagem clara, com resumo, fatos e cronologia sem jargão desnecessário. Descrevo a metodologia, as fontes, os hashes e a cadeia de custódia, com anexos que permitam revisar a evidência. Declaro limitações, hipóteses alternativas, conclusões e recomendações, e submeto o texto à revisão por pares antes do compartilhamento seguro com controle de acesso.",
        refEn:
          "The report should use plain language with a summary, facts and a timeline without unnecessary jargon. I describe the methodology, sources, hashes and chain of custody, with appendices that allow the evidence to be reviewed. I state limitations, alternative hypotheses, conclusions and recommendations, and submit the text to peer review before secure sharing with access control.",
        criteria: [
          c(
            1,
            "Usar linguagem clara com fatos e cronologia",
            "Use plain language with facts and a timeline",
            [
              "linguagem clara",
              "plain language",
              "clar*",
              "clear*",
              "objetiv*",
              "objective*",
              "fato*",
              "fact*",
              "cronologia",
              "timeline*",
              "resumo",
              "summary",
              "sem jargao",
              "no jargon",
              "explic*",
              "explain*",
            ],
          ),
          c(
            1,
            "Descrever metodologia, evidências e integridade",
            "Describe methodology, evidence and integrity",
            [
              "metodologia",
              "methodology",
              "evidencia*",
              "evidence*",
              "hash*",
              "ferramenta*",
              "tool*",
              "fonte*",
              "source*",
              "integridade",
              "integrity*",
              "cadeia de custodia",
              "chain of custody",
              "anexo*",
              "appendix*",
              "appendices",
              "artefat*",
              "artifact*",
            ],
          ),
          c(
            2,
            "Declarar limitações, conclusões e recomendações",
            "State limitations, conclusions and recommendations",
            [
              "limitac*",
              "limitation*",
              "incertez*",
              "uncertain*",
              "conclus*",
              "conclusion*",
              "recomendac*",
              "recommendation*",
              "hipotese*",
              "hypothes*",
              "alternativ*",
              "alternative*",
              "confianc*",
              "confidence*",
            ],
          ),
          c(
            3,
            "Passar por revisão por pares e compartilhar com controle de acesso",
            "Go through peer review and share with access control",
            [
              "revis*",
              "review*",
              "peer*",
              "segunda pessoa",
              "second person",
              "valid*",
              "validat*",
              "qualidade",
              "quality",
              "confidencial*",
              "confidential*",
              "compartilhamento seguro",
              "secure sharing",
              "distribuic*",
              "distribution*",
              "controle de acesso",
              "access control",
              "redig*",
              "redact*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "appsec",
    pt: "AppSec",
    en: "AppSec",
    questions: [
      {
        id: "app-ssdlc",
        pt: "Uma nova funcionalidade de comentários será lançada em duas semanas. Como você integra segurança ao processo sem travar a entrega?",
        en: "A new comments feature will launch in two weeks. How do you integrate security into the process without blocking delivery?",
        refPt:
          "Começo com modelagem de ameaças e casos de abuso para transformar riscos em requisitos de segurança verificáveis. Integro SAST, SCA e testes de dependências ao pipeline e faço revisão de código focada em risco, priorizando o que é bloqueante pelo impacto. Registro critérios de aceite e exceções com prazo e responsável, e capacito o time com guias e retrospectiva.",
        refEn:
          "I start with threat modeling and abuse cases to turn risks into verifiable security requirements. I integrate SAST, SCA and dependency tests into the pipeline and do risk-focused code review, prioritizing what is blocking by impact. I record acceptance criteria and exceptions with deadlines and owners, and enable the team with guides and a retrospective.",
        criteria: [
          c(
            1,
            "Levantar ameaças e requisitos de segurança desde o início",
            "Identify threats and security requirements early",
            [
              "modelagem de ameac*",
              "threat model*",
              "ameac*",
              "threat*",
              "requisit* de seguranca",
              "security requirement*",
              "abuso",
              "abuse*",
              "risco",
              "riscos",
              "risk*",
              "arquitetura",
              "architecture*",
            ],
          ),
          c(
            1,
            "Automatizar testes de segurança no pipeline",
            "Automate security tests in the pipeline",
            [
              "test*",
              "sast",
              "dast",
              "sca",
              "analise estatica",
              "static analysis",
              "pipeline*",
              "ci cd",
              "ci/cd",
              "automac*",
              "automat*",
              "regress*",
              "revisao de codigo",
              "code review*",
            ],
          ),
          c(
            2,
            "Priorizar por risco e registrar critérios de aceite e exceções",
            "Prioritize by risk and record acceptance criteria and exceptions",
            [
              "prioriz*",
              "prioritiz*",
              "risco",
              "riscos",
              "risk*",
              "aceite",
              "acceptance*",
              "criteri*",
              "criteria*",
              "bloque*",
              "block*",
              "severidade",
              "severity*",
              "excecao",
              "excecoes",
              "exception*",
              "prazo",
              "prazos",
              "deadline*",
              "responsavel",
              "responsaveis",
              "owner*",
            ],
          ),
          c(
            3,
            "Desenvolver capacitação e cultura de segurança",
            "Build developer enablement and security culture",
            [
              "treinament*",
              "training*",
              "capacit*",
              "enable*",
              "desenvolvedor*",
              "developer*",
              "guia",
              "guias",
              "guide*",
              "padrao",
              "padroes",
              "standard*",
              "checklist",
              "lista de verificacao",
              "licao",
              "licoes",
              "lesson*",
              "retrospectiv*",
              "cultura",
              "culture*",
              "mentoria",
              "mentor*",
            ],
          ),
        ],
      },
      {
        id: "app-xss",
        pt: "Um teste aponta que um campo de comentário reflete HTML sem tratamento. Explique a causa e a correção adequada.",
        en: "A test finds that a comment field reflects raw HTML. Explain the cause and the proper fix.",
        refPt:
          "A causa provável é a saída de HTML sem codificação em um contexto inadequado. Corrijo codificando a saída conforme o contexto no servidor e validando a entrada com allowlist, sem confiar apenas em filtros no navegador. Como defesa em profundidade, aplico uma Content Security Policy restritiva e cookies HttpOnly e SameSite. Para prevenir recorrência, uso autoescape do framework, testes de regressão e revisão de padrões.",
        refEn:
          "The likely cause is HTML output without encoding in an inadequate context. I fix it by encoding output according to context on the server and validating input with an allowlist, without relying only on browser filters. As defense in depth, I apply a restrictive Content Security Policy and HttpOnly and SameSite cookies. To prevent recurrence, I use framework autoescape, regression tests and pattern review.",
        criteria: [
          c(
            1,
            "Explicar a causa: saída sem codificação no contexto correto",
            "Explain the cause: output not encoded for the right context",
            [
              "xss",
              "cross site",
              "cross-site",
              "script*",
              "html",
              "codific*",
              "encod*",
              "escap*",
              "escape*",
              "sanitiz*",
              "saida",
              "output*",
              "contexto",
              "context*",
              "causa",
              "cause*",
            ],
          ),
          c(
            1,
            "Validar a entrada também no servidor",
            "Validate input on the server as well",
            [
              "valid*",
              "validat*",
              "allowlist",
              "lista permitida",
              "entrada",
              "input*",
              "rejeit*",
              "reject*",
              "servidor",
              "server*",
              "limite de tamanho",
              "size limit*",
              "limitar",
            ],
          ),
          c(
            2,
            "Reforçar com CSP e cookies seguros",
            "Reinforce with CSP and secure cookies",
            [
              "csp",
              "content security policy",
              "politica de seguranca de conteudo",
              "cookie*",
              "httponly",
              "http only",
              "http-only",
              "samesite",
              "same site",
              "same-site",
              "defesa em profundidade",
              "defense in depth",
              "cabecalh*",
              "header*",
            ],
          ),
          c(
            3,
            "Prevenir recorrência com padrão seguro, testes e revisão",
            "Prevent recurrence with secure defaults, tests and review",
            [
              "framework*",
              "autoescape",
              "auto escape",
              "escape automatico",
              "automatic escap*",
              "padrao seguro",
              "secure by default",
              "secure default*",
              "biblioteca",
              "library*",
              "revis*",
              "review*",
              "test* de regressao",
              "regression test*",
              "treinament*",
              "training*",
            ],
          ),
        ],
      },
      {
        id: "app-program",
        pt: "Você coordena iniciativas de AppSec em várias equipes. Como medir a melhoria da postura de segurança sem criar métricas injustas?",
        en: "You coordinate AppSec initiatives across several teams. How do you measure security posture improvement without creating unfair metrics?",
        refPt:
          "Uso métricas de tendência, como tempo de remediação e cobertura de correções, sempre contextualizadas por risco e criticidade do negócio. Evito métricas de vaidade e qualquer uso para culpabilizar pessoas, porque isso incentiva jogos de números e esconde problemas. Compartilho painéis transparentes, dou feedback às equipes e reviso o programa em retrospectivas para melhoria contínua.",
        refEn:
          "I use trend metrics such as remediation time and fix coverage, always contextualized by business risk and criticality. I avoid vanity metrics and any use to blame individuals, because that encourages number games and hides problems. I share transparent dashboards, give feedback to teams and review the program in retrospectives for continuous improvement.",
        criteria: [
          c(
            1,
            "Acompanhar métricas de processo e tendência ao longo do tempo",
            "Track process metrics and trends over time",
            [
              "metric*",
              "metrica*",
              "tendenc*",
              "trend*",
              "tempo de correc*",
              "tempo de remediac*",
              "remediation time*",
              "mttr",
              "taxa",
              "taxas",
              "rate*",
              "cobertur*",
              "coverage*",
              "evidencia*",
              "evidence*",
            ],
          ),
          c(
            1,
            "Contextualizar por risco de negócio e criticidade",
            "Contextualize by business risk and criticality",
            [
              "risco",
              "riscos",
              "risk*",
              "context*",
              "criticidade",
              "criticality*",
              "negocio",
              "business*",
              "explor*",
              "exploit*",
              "impacto",
              "impact*",
              "prioriz*",
              "prioritiz*",
              "ativo",
              "ativos",
              "asset*",
            ],
          ),
          c(
            2,
            "Evitar métricas de vaidade e culpa individual",
            "Avoid vanity metrics and individual blame",
            [
              "vaidade",
              "vanity*",
              "culpabiliz*",
              "blame*",
              "punir",
              "punish*",
              "pessoas",
              "people*",
              "individual*",
              "jogo",
              "jogos",
              "gaming",
              "manipulac*",
              "manipulat*",
              "incentiv*",
              "encourag*",
              "incentive*",
            ],
          ),
          c(
            3,
            "Usar transparência, feedback e melhoria contínua",
            "Use transparency, feedback and continuous improvement",
            [
              "transparen*",
              "feedback",
              "retrospectiv*",
              "melhoria continua",
              "continuous improvement*",
              "painel",
              "paineis",
              "dashboard*",
              "comunic*",
              "communicat*",
              "treinament*",
              "training*",
              "revis*",
              "review*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "architecture",
    pt: "Arquitetura de segurança",
    en: "Security architecture",
    questions: [
      {
        id: "arch-segment",
        pt: "Uma empresa fictícia quer reduzir o impacto de um incidente entre a rede corporativa e o ambiente de produção. Como você propõe a segmentação?",
        en: "A fictional company wants to reduce the impact of an incident between the corporate network and production. How do you propose segmentation?",
        refPt:
          "Começo classificando ativos e fluxos em zonas, como usuários, aplicações e dados, para definir o que é crítico. Adoto política padrão negar com allowlist específica por porta e protocolo, aplicando menor privilégio entre zonas. Incluo inspeção e visibilidade do tráfego, inclusive saída, e implanto em fases com piloto, testes, rollback e documentação da arquitetura.",
        refEn:
          "I start by classifying assets and flows into zones such as users, applications and data to define what is critical. I adopt a default deny policy with an allowlist specific to ports and protocols, applying least privilege between zones. I include traffic inspection and visibility, including egress, and roll out in phases with a pilot, tests, rollback and architecture documentation.",
        criteria: [
          c(
            1,
            "Classificar ativos e fluxos em zonas",
            "Classify assets and flows into zones",
            [
              "zona",
              "zonas",
              "zone*",
              "segment*",
              "dmz",
              "camada*",
              "tier*",
              "fluxo",
              "fluxos",
              "flow*",
              "inventar*",
              "inventory*",
              "mapa",
              "map*",
              "critic*",
              "ativo",
              "ativos",
              "asset*",
              "classific*",
              "classify*",
            ],
          ),
          c(
            1,
            "Adotar padrão negar com permissões específicas",
            "Adopt default deny with specific permissions",
            [
              "negar por padrao",
              "default deny",
              "padrao negar",
              "negar",
              "nego",
              "negado",
              "deny",
              "denies",
              "denied",
              "allowlist",
              "lista permitida",
              "menor privilegio",
              "least privilege",
              "porta",
              "portas",
              "port",
              "ports",
              "protocolo*",
              "protocol*",
              "especific*",
              "specific*",
            ],
          ),
          c(
            2,
            "Inspecionar e monitorar o tráfego entre zonas",
            "Inspect and monitor traffic between zones",
            [
              "firewall*",
              "inspec*",
              "inspect*",
              "ids",
              "ips",
              "proxy*",
              "egress*",
              "saida",
              "monitor*",
              "log",
              "logs",
              "logging",
              "microssegmentac*",
              "microsegment*",
              "detec*",
              "detect*",
              "visibilidade",
              "visibility*",
            ],
          ),
          c(
            3,
            "Implantar em fases com piloto, rollback e documentação",
            "Roll out in phases with pilot, rollback and documentation",
            [
              "pilot*",
              "fase",
              "fases",
              "phase*",
              "test*",
              "rollback",
              "dependenc*",
              "continuidade",
              "continuity*",
              "document*",
              "arquitetura",
              "architecture*",
              "governanc*",
              "governance*",
              "revis*",
              "review*",
              "adr",
            ],
          ),
        ],
      },
      {
        id: "arch-zt",
        pt: "Usuários remotos precisam acessar aplicações internas sem VPN tradicional. Quais princípios de Zero Trust você aplica?",
        en: "Remote users need to access internal applications without a traditional VPN. Which Zero Trust principles do you apply?",
        refPt:
          "Aplico verificação contínua da identidade e da postura do dispositivo, com MFA e contexto, em vez de confiar apenas na rede. Concedo acesso mínimo por aplicação com sessões temporárias just in time via broker ZTNA, sem expor serviços internos. Monitoro telemetria e comportamento para políticas adaptativas, e cuido da experiência do usuário com plano de contingência e comunicação clara.",
        refEn:
          "I apply continuous verification of identity and device posture with MFA and context, instead of trusting the network alone. I grant minimum access per application with temporary just-in-time sessions through a ZTNA broker, without exposing internal services. I monitor telemetry and behavior for adaptive policies, and I care for user experience with a contingency plan and clear communication.",
        criteria: [
          c(
            1,
            "Verificar continuamente identidade e postura do dispositivo",
            "Continuously verify identity and device posture",
            [
              "zero trust",
              "verific*",
              "verif*",
              "verification*",
              "continuous verification",
              "identidade",
              "identity*",
              "mfa",
              "autentic*",
              "authenticat*",
              "dispositivo",
              "device*",
              "postura",
              "posture*",
              "contexto",
              "context*",
              "sso",
            ],
          ),
          c(
            1,
            "Conceder acesso mínimo por aplicação, de forma temporária",
            "Grant least-privilege, temporary access per application",
            [
              "menor privilegio",
              "least privilege",
              "acesso minimo",
              "minimum access",
              "minimal access",
              "por aplicac*",
              "per application*",
              "just in time",
              "just-in-time",
              "temporari*",
              "temporary*",
              "broker*",
              "ztna",
              "segment*",
              "exposic*",
              "exposure*",
            ],
          ),
          c(
            2,
            "Monitorar comportamento e aplicar política adaptativa",
            "Monitor behavior and apply adaptive policy",
            [
              "telemetria",
              "telemetry*",
              "monitor*",
              "log",
              "logs",
              "logging",
              "comportament*",
              "behavior*",
              "anomal*",
              "adaptativ*",
              "adaptive*",
              "risco",
              "risk*",
              "alerta*",
              "alert*",
              "siem",
              "detec*",
              "detect*",
            ],
          ),
          c(
            3,
            "Cuidar da experiência do usuário e da continuidade",
            "Care for user experience and continuity",
            [
              "experienc*",
              "experience*",
              "usuario",
              "usuarios",
              "user*",
              "fricc*",
              "friction*",
              "continuidade",
              "continuity*",
              "indisponibilidade",
              "outage*",
              "plano",
              "plan*",
              "fallback",
              "contingenc*",
              "comunic*",
              "communicat*",
              "autoatendimento",
              "self service",
              "self-service",
              "treinament*",
              "training*",
            ],
          ),
        ],
      },
      {
        id: "arch-legacy",
        pt: "A liderança pede uma arquitetura nova em três meses, mas o legado tem dívida técnica relevante. Como você conduz a decisão?",
        en: "Leadership asks for a new architecture in three months, but the legacy system carries significant technical debt. How do you lead the decision?",
        refPt:
          "Antes de desenhar, esclareço requisitos, restrições e riscos de negócio com a liderança, para separar o que é essencial do que pode esperar. Comparo opções com trade-offs de custo, prazo e risco e registro a decisão em um ADR. Proponho evolução incremental por fatias, com piloto e rollback, alinhando expectativas e critérios de aceite com as partes interessadas.",
        refEn:
          "Before designing, I clarify requirements, constraints and business risks with leadership to separate what is essential from what can wait. I compare options with trade-offs of cost, time and risk and record the decision in an ADR. I propose an incremental evolution in slices, with a pilot and rollback, aligning expectations and acceptance criteria with stakeholders.",
        criteria: [
          c(
            1,
            "Esclarecer requisitos, restrições e riscos de negócio",
            "Clarify requirements, constraints and business risks",
            [
              "requisit*",
              "requirement*",
              "risco",
              "riscos",
              "risk*",
              "negocio",
              "business*",
              "caso de negocio",
              "business case",
              "cenario",
              "cenarios",
              "scenario*",
              "ameac*",
              "threat*",
              "restric*",
              "constraint*",
              "criteri*",
              "criteria*",
            ],
          ),
          c(
            1,
            "Comparar opções e registrar trade-offs",
            "Compare options and record trade-offs",
            [
              "opcao",
              "opcoes",
              "option*",
              "alternativ*",
              "alternative*",
              "trade off*",
              "trade-off*",
              "tradeoff*",
              "compar*",
              "compare*",
              "custo",
              "cost*",
              "beneficio",
              "benefit*",
              "adr",
              "decisao documentada",
              "documented decision*",
            ],
          ),
          c(
            2,
            "Evoluir de forma incremental com redução de risco",
            "Evolve incrementally with risk reduction",
            [
              "incremental*",
              "evoluc*",
              "evolution*",
              "fase",
              "fases",
              "phase*",
              "fatia",
              "fatias",
              "slice*",
              "migr*",
              "migrat*",
              "strangler",
              "coexistenc*",
              "coexistence*",
              "pilot*",
              "rollback",
              "reversiv*",
              "reversible*",
            ],
          ),
          c(
            3,
            "Alinhar expectativas e critérios de aceite com as partes interessadas",
            "Align expectations and acceptance criteria with stakeholders",
            [
              "stakeholder*",
              "partes interessadas",
              "lideranc*",
              "leadership*",
              "alinh*",
              "align*",
              "comunic*",
              "communicat*",
              "expectativ*",
              "expectation*",
              "aceite",
              "acceptance*",
              "patrocinador",
              "sponsor*",
              "governanc*",
              "governance*",
              "comite",
              "committee*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "governance",
    pt: "Governança",
    en: "Governance",
    questions: [
      {
        id: "gov-policy",
        pt: "Uma política de segurança recém-publicada tem baixa adesão nas equipes. Como você diagnostica e age?",
        en: "A newly published security policy has low adoption across teams. How do you diagnose and act?",
        refPt:
          "Primeiro ouço as equipes para diagnosticar as barreiras reais à adesão, em vez de presumir descuido. Reescrevo a política com linguagem clara, exemplos, papéis e procedimentos aplicáveis, e ofereço treinamento. Defino indicadores de adesão com dono e patrocinador, trato exceções de forma explícita e reviso o ciclo em comitê de governança para melhoria contínua.",
        refEn:
          "First I listen to teams to diagnose the real barriers to adoption instead of assuming carelessness. I rewrite the policy with clear language, examples, roles and applicable procedures, and offer training. I define adoption indicators with an owner and sponsor, handle exceptions explicitly and review the cycle in a governance committee for continuous improvement.",
        criteria: [
          c(
            1,
            "Ouvir as equipes e diagnosticar as barreiras reais",
            "Listen to teams and diagnose the real barriers",
            [
              "diagnostic*",
              "diagnos*",
              "causa raiz",
              "root cause*",
              "causa",
              "cause*",
              "ouvir",
              "listen*",
              "feedback",
              "envolver",
              "involv*",
              "time",
              "times",
              "equipe",
              "equipes",
              "team*",
              "usuari*",
              "user*",
              "entrevist*",
              "interview*",
              "pesquis*",
              "survey*",
              "barreira*",
              "barrier*",
            ],
          ),
          c(
            1,
            "Reescrever com clareza, exemplos e aplicabilidade",
            "Rewrite with clarity, examples and applicability",
            [
              "clar*",
              "clear*",
              "objetiv*",
              "objective*",
              "linguagem",
              "language*",
              "exemplo",
              "exemplos",
              "example*",
              "aplicav*",
              "applicab*",
              "papel",
              "papeis",
              "role*",
              "responsabilidade*",
              "responsibility*",
              "procediment*",
              "procedure*",
              "checklist",
              "treinament*",
              "training*",
            ],
          ),
          c(
            2,
            "Medir adesão com indicadores, dono e incentivos",
            "Measure adoption with indicators, ownership and incentives",
            [
              "indicador*",
              "indicator*",
              "metric*",
              "metrica*",
              "medir",
              "measur*",
              "adesao",
              "adoption*",
              "monitor*",
              "incentiv*",
              "incentive*",
              "consequenc*",
              "consequence*",
              "excecao",
              "excecoes",
              "exception*",
              "dono",
              "owner*",
              "patrocinador",
              "sponsor*",
            ],
          ),
          c(
            3,
            "Revisar em ciclo de governança e melhoria contínua",
            "Review in a governance cycle and continuous improvement",
            [
              "revis*",
              "review*",
              "ciclo",
              "cycle*",
              "melhoria continua",
              "continuous improvement*",
              "governanc*",
              "governance*",
              "comite",
              "committee*",
              "responsavel",
              "accountable*",
              "accountability*",
              "atualiz*",
              "updat*",
              "comunic*",
              "communicat*",
              "licao",
              "licoes",
              "lesson*",
            ],
          ),
        ],
      },
      {
        id: "gov-metrics",
        pt: "Quais indicadores você levaria a uma diretoria para demonstrar a efetividade do programa de segurança, sem prometer risco zero?",
        en: "Which indicators would you bring to a board to demonstrate the effectiveness of the security program without promising zero risk?",
        refPt:
          "Levo indicadores ligados a risco e tendência, como exposição de ativos críticos, tempo de remediação e cobertura de controles testados, sempre comparados ao apetite a risco. Combino métricas de processo e resultado, com contexto, limitações e incerteza dos dados, sem prometer risco zero. Apresento uma narrativa executiva simples com recomendações de priorização e investimento para apoiar a decisão da diretoria.",
        refEn:
          "I bring indicators tied to risk and trend, such as exposure of critical assets, remediation time and coverage of tested controls, always compared with the risk appetite. I combine process and outcome metrics with context, limitations and data uncertainty, without promising zero risk. I present a simple executive narrative with prioritization and investment recommendations to support the board's decision.",
        criteria: [
          c(
            1,
            "Conectar indicadores a risco, exposição e tendência",
            "Connect indicators to risk, exposure and trend",
            [
              "risco",
              "riscos",
              "risk*",
              "tendenc*",
              "trend*",
              "reduc*",
              "reduction*",
              "exposic*",
              "exposure*",
              "criticidade",
              "criticality*",
              "cenario",
              "cenarios",
              "scenario*",
              "apetite a risco",
              "risk appetite",
              "residual*",
            ],
          ),
          c(
            1,
            "Combinar métricas de processo e resultado",
            "Combine process and outcome metrics",
            [
              "tempo de remediac*",
              "remediation time*",
              "mttr",
              "cobertur*",
              "coverage*",
              "incidente",
              "incidentes",
              "incident*",
              "control*",
              "eficac*",
              "effectiveness*",
              "test*",
              "exercic*",
              "exercise*",
              "simulad*",
              "simulation*",
            ],
          ),
          c(
            2,
            "Explicitar contexto, limitações e incerteza",
            "Make context, limitations and uncertainty explicit",
            [
              "limitac*",
              "limitation*",
              "contexto",
              "context*",
              "incertez*",
              "uncertain*",
              "qualidade dos dados",
              "data quality",
              "risco zero",
              "zero risk",
              "premiss*",
              "assumption*",
              "confianc*",
              "confidence*",
            ],
          ),
          c(
            3,
            "Apoiar a decisão executiva com recomendações claras",
            "Support executive decisions with clear recommendations",
            [
              "decis*",
              "decision*",
              "acao",
              "acoes",
              "action*",
              "investiment*",
              "investment*",
              "prioriz*",
              "prioritiz*",
              "recomendac*",
              "recommendation*",
              "narrativ*",
              "narrative*",
              "executiv*",
              "executive*",
              "diretoria",
              "board*",
              "simples",
              "simple*",
              "painel",
              "paineis",
              "dashboard*",
            ],
          ),
        ],
      },
      {
        id: "gov-exception",
        pt: "Uma área pede uma exceção permanente a um controle obrigatório para não atrasar um projeto. Como conduzir o pedido?",
        en: "A business area requests a permanent exception to a mandatory control to avoid delaying a project. How do you handle the request?",
        refPt:
          "Não aceito uma exceção permanente: peço justificativa de negócio e avalio o risco com o dono do controle. Exijo um controle compensatório, com prazo definido e plano de remediação, aprovado pela autoridade competente e com segregação entre quem solicita e quem aprova. A exceção temporária entra em monitoramento, com indicadores e reavaliação antes da expiração.",
        refEn:
          "I do not accept a permanent exception: I request a business justification and assess the risk with the control owner. I require a compensating control with a defined deadline and remediation plan, approved by the proper authority and with segregation between the requester and the approver. The temporary exception is monitored with indicators and reassessed before expiry.",
        criteria: [
          c(
            1,
            "Exigir justificativa de negócio e avaliação de risco",
            "Require a business justification and risk assessment",
            [
              "justificativ*",
              "justification*",
              "risco",
              "riscos",
              "risk*",
              "impacto",
              "impact*",
              "avali*",
              "assess*",
              "analise",
              "analysis*",
              "necessidade",
              "necessity*",
              "negocio",
              "business*",
              "registr*",
              "record*",
            ],
          ),
          c(
            1,
            "Limitar a exceção no tempo com controle compensatório",
            "Limit the exception in time with a compensating control",
            [
              "compensator*",
              "compensating*",
              "alternativ*",
              "alternative*",
              "mitigac*",
              "mitigation*",
              "temporari*",
              "temporary*",
              "prazo",
              "prazos",
              "deadline*",
              "expir*",
              "expiry*",
              "revis*",
              "review*",
              "data limite",
            ],
          ),
          c(
            2,
            "Garantir aprovação proporcional e segregação de funções",
            "Ensure proportionate approval and separation of duties",
            [
              "aprov*",
              "approv*",
              "aprovador",
              "approver*",
              "dono",
              "owner*",
              "autoridade",
              "authority*",
              "segregac*",
              "segregat*",
              "separac* de funcoes",
              "separation of duties",
              "segregation of duties",
            ],
          ),
          c(
            3,
            "Monitorar, reavaliar e encerrar a exceção",
            "Monitor, reassess and close the exception",
            [
              "monitor*",
              "indicador*",
              "indicator*",
              "relatorio",
              "relatorios",
              "report*",
              "encerr*",
              "clos*",
              "reavali*",
              "reassess*",
              "renov*",
              "renew*",
              "remediac*",
              "remediation*",
              "plano",
              "plan*",
              "auditoria",
              "audit*",
            ],
          ),
        ],
      },
    ],
  },
  {
    key: "risk",
    pt: "Riscos",
    en: "Risk",
    questions: [
      {
        id: "risk-vendor",
        pt: "Um novo fornecedor crítico será contratado com acesso a dados internos fictícios. Como você avalia o risco?",
        en: "A new critical vendor will be hired with access to fictional internal data. How do you assess the risk?",
        refPt:
          "Começo classificando os dados e a criticidade do fornecedor para o processo, com due diligence proporcional. Avalio os controles por evidências, como certificações, relatório de auditoria independente, questionário e testes, sem aceitar apenas a resposta comercial. Negocio em contrato cláusulas de notificação de incidentes, direito de auditoria e privacidade, e mantenho monitoramento contínuo com indicadores, revisão periódica e plano de saída.",
        refEn:
          "I start by classifying the data and the vendor's criticality to the process, with proportionate due diligence. I assess controls through evidence such as certifications, an independent audit report, a questionnaire and tests, without accepting only the sales response. I negotiate contract clauses for incident notification, audit rights and privacy, and keep continuous monitoring with indicators, periodic review and an exit plan.",
        criteria: [
          c(
            1,
            "Classificar dados e criticidade com due diligence proporcional",
            "Classify data and criticality with proportionate due diligence",
            [
              "classific*",
              "classify*",
              "criticidade",
              "criticality*",
              "sensibil*",
              "sensitiv*",
              "due diligence",
              "proporcional*",
              "proportional*",
              "dependenc*",
              "dependency*",
            ],
          ),
          c(
            1,
            "Avaliar controles por evidências independentes",
            "Assess controls through independent evidence",
            [
              "certificac*",
              "certification*",
              "iso",
              "soc 2",
              "soc2",
              "auditoria",
              "auditorias",
              "audit*",
              "questionario",
              "questionnaire*",
              "evidencia*",
              "evidence*",
              "postura",
              "posture*",
              "pentest",
              "test*",
              "testes",
            ],
          ),
          c(
            2,
            "Exigir cláusulas de incidente, auditoria e privacidade",
            "Require incident, audit and privacy clauses",
            [
              "contrat*",
              "contract*",
              "clausul*",
              "clause*",
              "notificac*",
              "notification*",
              "incident*",
              "auditoria",
              "audit*",
              "sla",
              "responsabilidade",
              "liability*",
              "subcontratad*",
              "subcontractor*",
              "lgpd",
              "privacidade",
              "privacy*",
              "termo",
              "agreement*",
            ],
          ),
          c(
            3,
            "Monitorar continuamente e ter plano de saída",
            "Monitor continuously and keep an exit plan",
            [
              "monitor*",
              "continu*",
              "continuous*",
              "revis*",
              "review*",
              "anual",
              "annual*",
              "indicador*",
              "indicator*",
              "plano de saida",
              "exit plan*",
              "saida",
              "exit*",
              "contingenc*",
              "substitu*",
              "replace*",
              "risco residual",
              "residual risk*",
            ],
          ),
        ],
      },
      {
        id: "risk-accept",
        pt: "Uma equipe de negócio diz que aceita um risco alto identificado no registro de riscos. O que você verifica antes de considerar o aceite válido?",
        en: "A business team says it accepts a high risk identified in the risk register. What do you check before considering the acceptance valid?",
        refPt:
          "Verifico se quem aceita tem autoridade e alçada dentro do apetite a risco aprovado, e se entende o cenário, a probabilidade e o impacto das consequências. Confirmo que as opções de tratamento foram avaliadas e registro o aceite com prazo, validade, indicadores, gatilhos e data de reavaliação. O aceite é temporário, transparente e reportado ao comitê ou à liderança, com escalonamento se o risco sair da tolerância.",
        refEn:
          "I check whether the person accepting the risk has the authority and mandate within the approved risk appetite, and whether they understand the scenario, likelihood and impact of consequences. I confirm that treatment options were evaluated and record the acceptance with a deadline, validity, indicators, triggers and reassessment date. The acceptance is temporary, transparent and reported to the committee or leadership, with escalation if the risk exceeds tolerance.",
        criteria: [
          c(
            1,
            "Confirmar autoridade e aderência ao apetite a risco",
            "Confirm authority and alignment with risk appetite",
            [
              "autoridade",
              "authority*",
              "alcad*",
              "mandate*",
              "autoriz*",
              "authoriz*",
              "apetite a risco",
              "risk appetite",
              "toleranc*",
              "tolerance*",
              "criteri*",
              "criteria*",
              "accountab*",
              "responsabiliz*",
              "dono",
              "owner*",
              "governanc*",
              "governance*",
            ],
          ),
          c(
            1,
            "Verificar entendimento do cenário e das opções de tratamento",
            "Verify understanding of the scenario and treatment options",
            [
              "entend*",
              "understand*",
              "cenario",
              "cenarios",
              "scenario*",
              "consequenc*",
              "consequence*",
              "probabilidade",
              "likelihood*",
              "impacto",
              "impact*",
              "opcao",
              "opcoes",
              "option*",
              "tratamento",
              "treatment*",
              "mitig*",
              "mitigat*",
              "transfer*",
              "evit*",
              "avoid*",
            ],
          ),
          c(
            2,
            "Registrar prazo, validade, monitoramento e reavaliação",
            "Record deadline, validity, monitoring and reassessment",
            [
              "registr*",
              "record*",
              "document*",
              "prazo",
              "prazos",
              "deadline*",
              "validade",
              "validity*",
              "revis*",
              "review*",
              "reavali*",
              "reassess*",
              "temporari*",
              "temporary*",
              "monitor*",
              "indicador*",
              "indicator*",
              "gatilho*",
              "trigger*",
            ],
          ),
          c(
            3,
            "Assegurar transparência e escalonamento à liderança",
            "Ensure transparency and escalation to leadership",
            [
              "transparen*",
              "comunic*",
              "communicat*",
              "escal*",
              "escalat*",
              "report*",
              "comite",
              "committee*",
              "auditoria",
              "audit*",
              "conselho",
              "board*",
              "lideranc*",
              "leadership*",
              "evidencia*",
              "evidence*",
            ],
          ),
        ],
      },
      {
        id: "risk-emerging",
        pt: "Um novo risco emergente surge durante um projeto estratégico e precisa de resposta rápida. Como você organiza a avaliação e a comunicação?",
        en: "A new emerging risk appears during a strategic project and requires a rapid response. How do you organize assessment and communication?",
        refPt:
          "Faço uma triagem rápida com base em fatos e fontes confirmadas, registrando incertezas e hipóteses separadamente. Modelo cenários de impacto e probabilidade, incluindo dependências e continuidade do negócio, e aciono um plano proporcional com papéis e responsáveis claros. Estabeleço uma cadência de comunicação com atualizações breves à liderança e às partes interessadas, e depois conduzo uma retrospectiva para capturar lições e melhorias.",
        refEn:
          "I run a rapid triage based on confirmed facts and sources, recording uncertainties and hypotheses separately. I model impact and likelihood scenarios, including dependencies and business continuity, and activate a proportionate plan with clear roles and owners. I set a communication cadence with brief updates to leadership and stakeholders, then run a retrospective to capture lessons and improvements.",
        criteria: [
          c(
            1,
            "Fazer triagem rápida com fatos, fontes e incertezas",
            "Triage quickly with facts, sources and uncertainties",
            [
              "triagem",
              "triage*",
              "rapid*",
              "fast*",
              "fato",
              "fatos",
              "fact*",
              "evidencia*",
              "evidence*",
              "fonte",
              "fontes",
              "source*",
              "confirm*",
              "hipotese",
              "hipoteses",
              "hypothes*",
              "incertez*",
              "uncertain*",
            ],
          ),
          c(
            1,
            "Modelar cenários de impacto, probabilidade e dependências",
            "Model scenarios of impact, likelihood and dependencies",
            [
              "cenario",
              "cenarios",
              "scenario*",
              "impacto",
              "impact*",
              "probabilidade",
              "likelihood*",
              "propagac*",
              "spread*",
              "dependenc*",
              "dependency*",
              "continuidade",
              "continuity*",
              "negocio",
              "business*",
              "partes interessadas",
              "stakeholder*",
            ],
          ),
          c(
            2,
            "Acionar resposta proporcional com papéis e decisão claros",
            "Activate a proportionate response with clear roles and decisions",
            [
              "plano",
              "plan*",
              "resposta",
              "response*",
              "papel",
              "papeis",
              "role*",
              "responsavel",
              "responsaveis",
              "owner*",
              "acion*",
              "activat*",
              "contingenc*",
              "mitigac*",
              "mitigation*",
              "proporcional*",
              "proportional*",
              "escal*",
              "escalat*",
              "comite",
              "committee*",
              "decis*",
              "decision*",
            ],
          ),
          c(
            3,
            "Definir cadência de comunicação e aprender com o ocorrido",
            "Set a communication cadence and learn from the event",
            [
              "comunicac*",
              "communicat*",
              "caden*",
              "cadence*",
              "atualizac*",
              "update*",
              "boletim",
              "briefing*",
              "lideranc*",
              "leadership*",
              "transparen*",
              "licao",
              "licoes",
              "lesson*",
              "pos crise",
              "post incident",
              "post-incident",
              "retrospectiv*",
              "melhori*",
              "improv*",
            ],
          ),
        ],
      },
    ],
  },
];

const PT = {
  eyebrow: "GDS Career · Simulação formativa",
  title: "Entrevista simulada",
  lead: "Treine perguntas defensivas originais por função e senioridade. A devolutiva é formativa, explicável e não concede XP nem nota oficial.",
  privacy:
    "Suas respostas ficam apenas na memória desta página e são descartadas ao sair, recarregar ou reiniciar. Nada é enviado, salvo ou compartilhado.",
  langLabel: "Idioma da entrevista",
  langName: { pt: "Português (Brasil)", en: "English" },
  setupTitle: "Configure a entrevista",
  roleLabel: "Função",
  levelLabel: "Senioridade",
  focusTitle: "Foco esperado nesta senioridade",
  focus: {
    junior:
      "Descreva o procedimento passo a passo, com os fundamentos e as evidências essenciais.",
    mid: "Explique o raciocínio, os trade-offs e como a evidência sustenta cada decisão.",
    senior:
      "Considere impacto no negócio, prioridades, comunicação e alinhamento com partes interessadas.",
  },
  rules:
    "Cada pergunta tem critérios observáveis. A análise local procura evidências no seu texto e mostra o que foi atendido, o que faltou e por quê. Não há modelo externo nem gabarito oculto.",
  start: "Iniciar entrevista",
  questionProgress: (n: number, total: number) =>
    `Pergunta ${n} de ${total}`,
  answerLabel: "Sua resposta",
  answerPlaceholder:
    "Ex.: Primeiro confirmo o contexto, depois contenho o risco sem perder evidências…",
  answerHint:
    "Responda com suas palavras: o que faria, por quê e qual evidência confirmaria a decisão.",
  charCount: (n: number, max: number) => `${n}/${max} caracteres`,
  submit: "Enviar resposta",
  clear: "Limpar resposta",
  abort: "Encerrar entrevista",
  feedbackTitle: "Devolutiva formativa",
  feedbackScore: (met: number, total: number) =>
    `${met} de ${total} critérios esperados demonstrados`,
  metLabel: "Critério atendido",
  missLabel: "Lacuna",
  evidence: (term: string) => `Evidência encontrada no texto: “${term}”.`,
  noEvidence: "O critério não foi identificado no texto.",
  criteriaTitle: "Critérios avaliados",
  referenceTitle: "Resposta de referência",
  referenceNote:
    "Compare a estrutura e os argumentos. A referência cobre todos os critérios esperados para esta senioridade.",
  next: "Próxima pergunta",
  finish: "Ver relatório final",
  reportEyebrow: "Resultado formativo · sem XP ou certificação",
  reportTitle: "Relatório da entrevista",
  reportMeta: (role: string, level: string, count: number) =>
    `${role} · ${level} · ${count} perguntas`,
  overall: (pct: number) => `${pct}% de evidências demonstradas`,
  overallDetail: (met: number, total: number, count: number) =>
    `${met} de ${total} critérios esperados em ${count} pergunta(s).`,
  bands: {
    good: "Evidência consistente",
    partial: "Evidência parcial",
    low: "Evidência insuficiente",
  },
  nextSteps: {
    good: "Você pode avançar para a próxima senioridade ou repetir a entrevista no outro idioma.",
    partial:
      "Reforce as lacunas do plano de desenvolvimento antes de avançar.",
    low: "Priorize os fundamentos e repita a entrevista depois de praticar o plano.",
  },
  gapsTitle: "Lacunas prioritárias",
  noGaps:
    "Todos os critérios esperados foram demonstrados. Repita a entrevista em outra função ou senioridade para ampliar a evidência.",
  gapMeta: (questionNumber: number, level: string) =>
    `Pergunta ${questionNumber} · nível esperado: ${level}`,
  planTitle: "Plano de desenvolvimento",
  planIntro:
    "Atividades práticas derivadas das lacunas observadas, com complexidade crescente conforme o nível esperado do critério.",
  planLevel: { 1: "Fundamento", 2: "Prática", 3: "Aprofundamento" },
  planAction: (level: CriterionLevel, label: string, questionNumber: number) => {
    if (level === 1)
      return `Revise o fundamento “${label}” em uma ficha de uma página e reescreva a resposta da pergunta ${questionNumber} incluindo uma evidência concreta.`;
    if (level === 2)
      return `Pratique “${label}” em um exercício escrito curto: compare duas alternativas e registre o trade-off escolhido.`;
    return `Aplique “${label}” em um simulado cronometrado, comunicando a decisão e o critério de sucesso a uma parte interessada.`;
  },
  maintenanceMeta: "Próximo passo",
  maintenance: [
    {
      title: "Consolidar evidências",
      text: "Regrave uma resposta de 90 segundos para cada pergunta destacando contexto, decisão e evidência de verificação.",
    },
    {
      title: "Aumentar a complexidade",
      text: "Repita a entrevista em uma senioridade acima ou em outra função para comparar lacunas.",
    },
  ],
  breakdownTitle: "Resumo por pergunta",
  breakdownMeta: (met: number, total: number) => `${met}/${total} critérios`,
  yourAnswerTitle: "Sua resposta",
  refAnswerTitle: "Resposta de referência",
  restart: "Refazer entrevista",
  newConfig: "Nova configuração",
  questionShort: (n: number) => `Pergunta ${n}`,
  criterionLevel: (level: CriterionLevel): string =>
    level === 1 ? "Júnior" : level === 2 ? "Pleno" : "Sênior",
};

type Copy = typeof PT;
const EN: Copy = {
  eyebrow: "GDS Career · Formative simulation",
  title: "Interview simulator",
  lead: "Practise original defensive questions by role and seniority. Feedback is formative, explainable and grants no XP or official score.",
  privacy:
    "Your answers stay only in this page's memory and are discarded when you leave, reload or restart. Nothing is sent, saved or shared.",
  langLabel: "Interview language",
  langName: { pt: "Portuguese (Brazil)", en: "English" },
  setupTitle: "Configure the interview",
  roleLabel: "Role",
  levelLabel: "Seniority",
  focusTitle: "Expected focus at this seniority",
  focus: {
    junior:
      "Describe the procedure step by step, with the essentials and the key evidence.",
    mid: "Explain your reasoning, the trade-offs and how evidence supports each decision.",
    senior:
      "Consider business impact, priorities, communication and alignment with stakeholders.",
  },
  rules:
    "Each question has observable criteria. Local analysis looks for evidence in your text and shows what was met, what was missing and why. There is no external model or hidden answer key.",
  start: "Start interview",
  questionProgress: (n: number, total: number) => `Question ${n} of ${total}`,
  answerLabel: "Your answer",
  answerPlaceholder:
    "E.g.: First I confirm the context, then contain the risk without losing evidence…",
  answerHint:
    "Answer in your own words: what you would do, why and which evidence would confirm the decision.",
  charCount: (n: number, max: number) => `${n}/${max} characters`,
  submit: "Submit answer",
  clear: "Clear answer",
  abort: "End interview",
  feedbackTitle: "Formative feedback",
  feedbackScore: (met: number, total: number) =>
    `${met} of ${total} expected criteria demonstrated`,
  metLabel: "Criterion met",
  missLabel: "Gap",
  evidence: (term: string) => `Evidence found in your text: “${term}”.`,
  noEvidence: "Criterion not identified in the text.",
  criteriaTitle: "Criteria assessed",
  referenceTitle: "Reference answer",
  referenceNote:
    "Compare the structure and reasoning. The reference covers every criterion expected at this seniority.",
  next: "Next question",
  finish: "View final report",
  reportEyebrow: "Formative result · no XP or certification",
  reportTitle: "Interview report",
  reportMeta: (role: string, level: string, count: number) =>
    `${role} · ${level} · ${count} questions`,
  overall: (pct: number) => `${pct}% of evidence demonstrated`,
  overallDetail: (met: number, total: number, count: number) =>
    `${met} of ${total} expected criteria across ${count} question(s).`,
  bands: {
    good: "Consistent evidence",
    partial: "Partial evidence",
    low: "Insufficient evidence",
  },
  nextSteps: {
    good: "You can move up to the next seniority or repeat the interview in the other language.",
    partial: "Strengthen the gaps in the development plan before moving on.",
    low: "Prioritise the foundations and repeat the interview after practising the plan.",
  },
  gapsTitle: "Priority gaps",
  noGaps:
    "Every expected criterion was demonstrated. Repeat the interview in another role or seniority to broaden the evidence.",
  gapMeta: (questionNumber: number, level: string) =>
    `Question ${questionNumber} · expected level: ${level}`,
  planTitle: "Development plan",
  planIntro:
    "Practical activities derived from the observed gaps, with growing complexity according to each criterion's expected level.",
  planLevel: { 1: "Foundation", 2: "Practice", 3: "Advanced application" },
  planAction: (level: CriterionLevel, label: string, questionNumber: number) => {
    if (level === 1)
      return `Review the foundation “${label}” on a one-page sheet and rewrite the answer to question ${questionNumber} with concrete evidence.`;
    if (level === 2)
      return `Practise “${label}” in a short written exercise: compare two alternatives and record the trade-off you chose.`;
    return `Apply “${label}” in a timed simulation, communicating the decision and the success criterion to a stakeholder.`;
  },
  maintenanceMeta: "Next step",
  maintenance: [
    {
      title: "Consolidate evidence",
      text: "Record a 90-second answer for each question highlighting context, decision and verification evidence.",
    },
    {
      title: "Increase complexity",
      text: "Repeat the interview one seniority level up or in another role to compare gaps.",
    },
  ],
  breakdownTitle: "Question summary",
  breakdownMeta: (met: number, total: number) => `${met}/${total} criteria`,
  yourAnswerTitle: "Your answer",
  refAnswerTitle: "Reference answer",
  restart: "Retake interview",
  newConfig: "New configuration",
  questionShort: (n: number) => `Question ${n}`,
  criterionLevel: (level: CriterionLevel): string =>
    level === 1 ? "Junior" : level === 2 ? "Mid-level" : "Senior",
};
const COPY: Record<Lang, Copy> = { pt: PT, en: EN };

type BandKey = "good" | "partial" | "low";

function normalize(value: string) {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

function escapeRegex(value: string) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function findEvidence(haystack: string, term: string) {
  const marked = term
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\*/g, "\u0000")
    .replace(/[^a-z0-9\u0000]+/g, " ")
    .trim();
  const pattern = marked
    .split("\u0000")
    .map(escapeRegex)
    .join("[a-z0-9]*");
  if (!pattern) return "";
  const match = new RegExp(`(?:^| )(${pattern})(?= |$)`).exec(haystack);
  return match?.[1] ?? "";
}

function percentOf(met: number, total: number) {
  return total > 0 ? Math.round((met / total) * 100) : 0;
}

function bandOf(pct: number): BandKey {
  if (pct >= 80) return "good";
  if (pct >= 50) return "partial";
  return "low";
}

function evaluateQuestion(
  question: Question,
  text: string,
  rank: CriterionLevel,
): Evaluation {
  const haystack = normalize(text);
  const expected = question.criteria
    .map((criterion, index) => ({ criterion, index }))
    .filter(({ criterion }) => criterion.level <= rank);
  const outcomes: CriterionOutcome[] = expected.map(({ criterion, index }) => {
    for (const term of criterion.terms) {
      const evidence = findEvidence(haystack, term);
      if (evidence) return { index, met: true, evidence };
    }
    return { index, met: false, evidence: "" };
  });
  const met = outcomes.filter((outcome) => outcome.met).length;
  return { questionId: question.id, met, total: outcomes.length, outcomes };
}

function collectGaps(results: Evaluation[], questions: Question[]): Gap[] {
  const gaps: Gap[] = [];
  const seen = new Set<string>();
  for (const result of results) {
    const questionIndex = questions.findIndex(
      (question) => question.id === result.questionId,
    );
    const question = questions[questionIndex];
    if (!question) continue;
    for (const outcome of result.outcomes) {
      if (outcome.met) continue;
      const key = `${question.id}:${outcome.index}`;
      if (seen.has(key)) continue;
      seen.add(key);
      gaps.push({
        questionIndex,
        questionId: question.id,
        criterionIndex: outcome.index,
      });
    }
  }
  return gaps;
}

function buildPlan(
  gaps: Gap[],
  questions: Question[],
  t: Copy,
  lang: Lang,
): PlanItem[] {
  if (!gaps.length) {
    return t.maintenance.map((item) => ({
      title: item.title,
      meta: t.maintenanceMeta,
      text: item.text,
    }));
  }
  return gaps.flatMap((gap) => {
    const question = questions[gap.questionIndex];
    const criterion = question?.criteria[gap.criterionIndex];
    if (!question || !criterion) return [];
    const questionNumber = gap.questionIndex + 1;
    return [
      {
        title: `${t.planLevel[criterion.level]} · ${criterion[lang]}`,
        meta: t.gapMeta(questionNumber, t.criterionLevel(criterion.level)),
        text: t.planAction(criterion.level, criterion[lang], questionNumber),
      },
    ];
  });
}

function refOf(question: Question, lang: Lang) {
  return lang === "pt" ? question.refPt : question.refEn;
}

export function Interview() {
  const [lang, setLang] = useState<Lang>("pt");
  const [role, setRole] = useState<RoleKey>("soc");
  const [level, setLevel] = useState<LevelKey>("junior");
  const [stage, setStage] = useState<Stage>("setup");
  const [index, setIndex] = useState(0);
  const [draft, setDraft] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [results, setResults] = useState<Evaluation[]>([]);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const mounted = useRef(false);

  const t = COPY[lang];
  const roleData = ROLES.find((item) => item.key === role) ?? ROLES[0]!;
  const questions = roleData.questions;
  const rank = LEVEL_RANK[level];
  const current = questions[index];
  const evaluation = current
    ? results.find((item) => item.questionId === current.id)
    : undefined;

  useEffect(() => {
    if (!mounted.current) {
      mounted.current = true;
      return;
    }
    headingRef.current?.focus();
  }, [stage, index]);

  function start() {
    setIndex(0);
    setDraft("");
    setAnswers({});
    setResults([]);
    setStage("question");
  }

  function configure() {
    setIndex(0);
    setDraft("");
    setAnswers({});
    setResults([]);
    setStage("setup");
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || !current) return;
    const outcome = evaluateQuestion(current, text, rank);
    setAnswers((previous) => ({ ...previous, [current.id]: text }));
    setResults((previous) => [
      ...previous.filter((item) => item.questionId !== current.id),
      outcome,
    ]);
    setStage("feedback");
  }

  function advance() {
    if (index + 1 >= questions.length) {
      setStage("report");
      return;
    }
    setIndex(index + 1);
    setDraft("");
    setStage("question");
  }

  const feedbackPct = evaluation ? percentOf(evaluation.met, evaluation.total) : 0;
  const feedbackBand = bandOf(feedbackPct);
  const finalMet = results.reduce((sum, item) => sum + item.met, 0);
  const finalTotal = results.reduce((sum, item) => sum + item.total, 0);
  const finalPct = percentOf(finalMet, finalTotal);
  const finalBand = bandOf(finalPct);
  const gaps = collectGaps(results, questions);
  const plan = buildPlan(gaps, questions, t, lang);

  return (
    <div className="grid gap-5" lang={lang === "pt" ? "pt-BR" : "en"}>
      <Panel className="grid gap-3">
        <p className="eyebrow">{t.eyebrow}</p>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <h2 className="text-2xl font-bold tracking-tight">{t.title}</h2>
          <label className="grid w-full gap-1 text-sm font-medium sm:w-60">
            {t.langLabel}
            <select
              className={field}
              value={lang}
              onChange={(event) => setLang(event.target.value as Lang)}
            >
              <option value="pt">{t.langName.pt}</option>
              <option value="en">{t.langName.en}</option>
            </select>
          </label>
        </div>
        <p>{t.lead}</p>
        <p className="text-sm text-muted">{t.privacy}</p>
      </Panel>

      {stage === "setup" && (
        <Panel className="grid gap-4">
          <h3
            ref={headingRef}
            tabIndex={-1}
            className="text-xl font-semibold tracking-tight"
          >
            {t.setupTitle}
          </h3>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid content-start gap-1 text-sm font-medium">
              {t.roleLabel}
              <select
                className={field}
                value={role}
                onChange={(event) => setRole(event.target.value as RoleKey)}
              >
                {ROLES.map((item) => (
                  <option key={item.key} value={item.key}>
                    {item[lang]}
                  </option>
                ))}
              </select>
            </label>
            <label className="grid content-start gap-1 text-sm font-medium">
              {t.levelLabel}
              <select
                className={field}
                value={level}
                onChange={(event) => setLevel(event.target.value as LevelKey)}
              >
                {LEVELS.map((item) => (
                  <option key={item.key} value={item.key}>
                    {item[lang]}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="grid gap-1 rounded-xl border border-line bg-raised p-4">
            <p className="text-sm font-semibold">{t.focusTitle}</p>
            <p className="text-sm text-muted">{t.focus[level]}</p>
          </div>
          <p className="text-sm text-muted">{t.rules}</p>
          <div className="flex flex-wrap gap-3">
            <Button variant="primary" onClick={start}>
              {t.start}
            </Button>
          </div>
        </Panel>
      )}

      {stage === "question" && current && (
        <Panel className="grid gap-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="eyebrow">
              {t.questionProgress(index + 1, questions.length)} ·{" "}
              {t.criterionLevel(rank)}
            </p>
            <span className="text-sm text-muted">{roleData[lang]}</span>
          </div>
          <h3
            ref={headingRef}
            tabIndex={-1}
            className="text-xl font-semibold leading-snug"
          >
            {current[lang]}
          </h3>
          <p className="text-sm text-muted">{t.focus[level]}</p>
          <form className="grid gap-3" onSubmit={submit}>
            <label className="grid gap-1 text-sm font-medium">
              {t.answerLabel}
              <textarea
                className={field}
                name="answer"
                rows={6}
                value={draft}
                maxLength={MAX_ANSWER}
                required
                aria-describedby="interview-answer-hint interview-answer-count"
                placeholder={t.answerPlaceholder}
                onChange={(event) => setDraft(event.target.value)}
              />
            </label>
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
              <p id="interview-answer-hint" className="max-w-xl">
                {t.answerHint}
              </p>
              <p id="interview-answer-count">
                {t.charCount(draft.length, MAX_ANSWER)}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Button type="submit" variant="primary" disabled={!draft.trim()}>
                {t.submit}
              </Button>
              <Button onClick={() => setDraft("")} disabled={!draft}>
                {t.clear}
              </Button>
              <Button variant="ghost" onClick={configure}>
                {t.abort}
              </Button>
            </div>
          </form>
        </Panel>
      )}

      {stage === "feedback" && current && evaluation && (
        <Panel className="grid gap-4" aria-live="polite">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="grid gap-1">
              <p className="eyebrow">
                {t.questionProgress(index + 1, questions.length)} ·{" "}
                {roleData[lang]}
              </p>
              <h3
                ref={headingRef}
                tabIndex={-1}
                className="text-xl font-semibold tracking-tight"
              >
                {t.feedbackTitle}
              </h3>
            </div>
            <span className="eyebrow">{t.bands[feedbackBand]}</span>
          </div>
          <div className="grid gap-1">
            <p className="text-lg font-semibold">
              {feedbackPct}% ·{" "}
              {t.feedbackScore(evaluation.met, evaluation.total)}
            </p>
            <p className="text-sm text-muted">{current[lang]}</p>
          </div>
          <div className="grid gap-2">
            <h4 className="font-semibold">{t.criteriaTitle}</h4>
            <ul className="grid gap-2">
              {evaluation.outcomes.map((outcome) => {
                const criterion = current.criteria[outcome.index];
                if (!criterion) return null;
                return (
                  <li
                    key={outcome.index}
                    className={
                      "grid gap-1 rounded-xl border p-3 " +
                      (outcome.met
                        ? "border-line bg-raised"
                        : "border-warning")
                    }
                  >
                    <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
                      <span aria-hidden="true">
                        {outcome.met ? "✓" : "△"}
                      </span>
                      <span>
                        {outcome.met ? t.metLabel : t.missLabel} ·{" "}
                        {criterion[lang]}
                      </span>
                    </p>
                    <p className="text-sm text-muted">
                      {outcome.met
                        ? t.evidence(outcome.evidence)
                        : t.noEvidence}
                    </p>
                  </li>
                );
              })}
            </ul>
          </div>
          <details className="rounded-xl border border-line p-3">
            <summary className="cursor-pointer text-sm font-semibold">
              {t.referenceTitle}
            </summary>
            <p className="mt-2 text-sm text-muted">{t.referenceNote}</p>
            <p className="mt-2">{refOf(current, lang)}</p>
          </details>
          <div className="flex flex-wrap gap-3">
            <Button variant="primary" onClick={advance}>
              {index + 1 >= questions.length ? t.finish : t.next}
            </Button>
            <Button variant="ghost" onClick={configure}>
              {t.abort}
            </Button>
          </div>
        </Panel>
      )}

      {stage === "report" && (
        <Panel className="grid gap-5" aria-live="polite">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="grid gap-1">
              <p className="eyebrow">{t.reportEyebrow}</p>
              <h3
                ref={headingRef}
                tabIndex={-1}
                className="text-xl font-semibold tracking-tight"
              >
                {t.reportTitle}
              </h3>
            </div>
            <p className="text-sm text-muted">
              {t.reportMeta(
                roleData[lang],
                t.criterionLevel(rank),
                questions.length,
              )}
            </p>
          </div>
          <div className="grid gap-1 rounded-xl border border-line bg-raised p-4">
            <p className="text-2xl font-bold">{t.overall(finalPct)}</p>
            <p className="font-semibold">{t.bands[finalBand]}</p>
            <p className="text-sm text-muted">
              {t.overallDetail(finalMet, finalTotal, results.length)}
            </p>
            <p className="text-sm">{t.nextSteps[finalBand]}</p>
          </div>
          <div className="grid gap-3">
            <h4 className="text-lg font-semibold">{t.gapsTitle}</h4>
            {gaps.length ? (
              <ul className="grid list-disc gap-2 pl-5">
                {gaps.map((gap) => {
                  const question = questions[gap.questionIndex];
                  const criterion = question?.criteria[gap.criterionIndex];
                  if (!question || !criterion) return null;
                  return (
                    <li key={`${gap.questionId}:${gap.criterionIndex}`}>
                      <strong>{criterion[lang]}</strong>{" "}
                      <span className="text-sm text-muted">
                        ({t.gapMeta(gap.questionIndex + 1, t.criterionLevel(criterion.level))})
                      </span>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p>{t.noGaps}</p>
            )}
          </div>
          <div className="grid gap-3">
            <h4 className="text-lg font-semibold">{t.planTitle}</h4>
            <p className="text-sm text-muted">{t.planIntro}</p>
            <ol className="grid list-decimal gap-3 pl-5">
              {plan.map((item, planIndex) => (
                <li key={planIndex} className="grid gap-1">
                  <strong>{item.title}</strong>
                  <span className="text-sm text-muted">{item.meta}</span>
                  <span>{item.text}</span>
                </li>
              ))}
            </ol>
          </div>
          <div className="grid gap-3">
            <h4 className="text-lg font-semibold">{t.breakdownTitle}</h4>
            {results.map((result, resultIndex) => {
              const question = questions.find(
                (item) => item.id === result.questionId,
              );
              if (!question) return null;
              const pct = percentOf(result.met, result.total);
              const band = bandOf(pct);
              return (
                <article
                  key={question.id}
                  className="grid gap-2 border-t border-line pt-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h5 className="font-semibold">
                      {t.questionShort(resultIndex + 1)} · {t.bands[band]}
                    </h5>
                    <span className="eyebrow">
                      {pct}% · {t.breakdownMeta(result.met, result.total)}
                    </span>
                  </div>
                  <p className="text-sm">{question[lang]}</p>
                  <details>
                    <summary className="cursor-pointer text-sm font-medium">
                      {t.yourAnswerTitle}
                    </summary>
                    <p className="mt-2 whitespace-pre-wrap text-sm">
                      {answers[question.id] ?? ""}
                    </p>
                  </details>
                  <details>
                    <summary className="cursor-pointer text-sm font-medium">
                      {t.refAnswerTitle}
                    </summary>
                    <p className="mt-2 text-sm text-muted">
                      {refOf(question, lang)}
                    </p>
                  </details>
                </article>
              );
            })}
          </div>
          <div className="flex flex-wrap gap-3">
            <Button variant="primary" onClick={start}>
              {t.restart}
            </Button>
            <Button onClick={configure}>{t.newConfig}</Button>
          </div>
        </Panel>
      )}
    </div>
  );
}
