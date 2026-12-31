"""Roteiros originais da estação Aurora. Dados inertes, versão 1."""

# ruff: noqa: E501
CRITERIA = [
    ("Problema", 20, "Que hipótese explica o alerta?"),
    ("Evidências", 25, "Que informações você vai confrontar?"),
    ("Prioridade", 15, "Qual é a urgência?"),
    ("Decisão", 20, "Como agir com os dados disponíveis?"),
    ("Comunicação", 10, "Que mensagem enviar na simulação?"),
    ("Documentação", 10, "O que fica no registro?"),
]


def login(confirmed):
    return {
        "title": "Acesso suspeito",
        "asset": "Conta DEMO-07 · dispositivo A7",
        "brief": "Você acompanha o plantão. Há um novo aparelho conectado. Decida se a sessão exige investigação.",
        "timeline": [
            "09h02 · Três falhas consecutivas",
            "09h06 · Sucesso em A7, sem histórico",
            "09h10 · Retorno pelo contato cadastrado",
        ],
        "inbox": "Titular · Confirmo o acesso pelo aparelho novo."
        if confirmed
        else "Titular · Não reconheço esse acesso.",
        "panel": "A7 consta na entrega de hoje. Local previsto e operações habituais."
        if confirmed
        else "A7 sem entrega registrada. Há operação fora do perfil.",
        "steps": [
            (
                "Investigar uma sequência atípica",
                "Atribuir tudo a erro de digitação",
                "O sucesso em aparelho novo exige avaliar a sessão.",
            ),
            (
                "Conferir relato pelo canal cadastrado, inventário e atividade",
                "Considerar só a resposta da titular",
                "Uma segunda fonte reduz a incerteza do relato.",
            ),
            (
                (
                    "Reduzir a urgência, mantendo observação",
                    "Interromper o serviço de toda a equipe",
                    "A entrega e o uso corroboram a titular.",
                )
                if confirmed
                else (
                    "Priorizar a suspeita e acionar o plantão",
                    "Adiar até a próxima revisão mensal",
                    "A negativa e os sinais independentes elevam a gravidade.",
                )
            ),
            (
                (
                    "Registrar a confirmação e monitorar a sessão",
                    "Declarar fraude confirmada",
                    "O contexto sustenta uso esperado, ainda sujeito a revisão.",
                )
                if confirmed
                else (
                    "Escalar a sessão ao responsável por contenção e acompanhar",
                    "Encerrar sem encaminhamento",
                    "O risco justifica uma resposta proporcional, sem assumir autoria.",
                )
            ),
            (
                "Informar sinais e próxima verificação ao responsável",
                "Divulgar a identidade em conversa aberta",
                "A comunicação restrita protege a titular.",
            ),
            (
                "Vincular horários, hipótese, incertezas e responsável",
                "Anotar apenas o desfecho",
                "A cronologia permite reavaliar a decisão.",
            ),
        ],
    }


CASES = {
    "login": login(True),
    "message": {
        "title": "Mensagem suspeita",
        "asset": "Caixa comum · M12",
        "brief": "Uma colega pede orientação sobre uma cobrança inesperada.",
        "timeline": ["10h00 · Recebimento", "10h05 · Colega pede ajuda antes de agir"],
        "inbox": "Financeiro urgente · Aprove em dez minutos. Use o contato desta mensagem.",
        "panel": "Nome conhecido, remetente diferente. Não há fatura em aberto.",
        "steps": [
            (
                "Classificar como suspeita de fraude",
                "Validar pelo nome exibido",
                "O remetente diverge do cadastro.",
            ),
            (
                "Conferir o registro de faturas e o canal oficial",
                "Perguntar ao remetente se é legítimo",
                "O canal original ainda não foi validado.",
            ),
            (
                "Priorizar a triagem antes do prazo alegado",
                "Aguardar o fechamento do mês",
                "A pressão de tempo aumenta o risco de erro.",
            ),
            (
                "Reter para análise e comunicar ao canal interno",
                "Liberar a aprovação pela aparência",
                "Não há correspondência com cobrança esperada.",
            ),
            (
                "Aguarde a validação pelo financeiro cadastrado.",
                "Aprove agora para evitar multa.",
                "Uma orientação breve reduz a pressão.",
            ),
            (
                "Registrar M12, divergência e encaminhamento",
                "Apagar a referência do caso",
                "O parecer precisa de uma referência verificável.",
            ),
        ],
    },
    "access": {
        "title": "Permissões excessivas",
        "asset": "Relatório R3 · equipe temporária",
        "brief": "Configure a matriz de acesso fictícia para uma auditoria de dois dias.",
        "timeline": ["Dia 1 · Demanda aprovada para consulta", "Dia 2 · Fim às 18h"],
        "inbox": "Coordenação · Precisamos consultar os totais de R3.",
        "panel": "Perfil atual permite editar todos os setores. Há um perfil de leitura por relatório.",
        "steps": [
            (
                "Identificar excesso de escopo",
                "Assumir que toda auditoria exige edição",
                "A demanda é apenas de leitura.",
            ),
            (
                "Comparar a aprovação com a matriz vigente",
                "Copiar a autorização de outro time",
                "As funções dos times podem divergir.",
            ),
            (
                "Corrigir antes da primeira consulta",
                "Esperar a auditoria acabar",
                "O excesso já está vigente.",
            ),
            (
                "Equipe temporária · leitura de R3 até dia 2 às 18h",
                "Equipe temporária · edição geral permanente",
                "Escopo e prazo correspondem ao pedido.",
            ),
            (
                "Confirmar limite e prazo com a coordenação",
                "Omitir a expiração da equipe",
                "O prazo define quando solicitar revisão.",
            ),
            (
                "Registrar aprovador, perfil e conferência na expiração",
                "Usar a palavra liberado como registro",
                "A revisão precisa de responsável e data.",
            ),
        ],
    },
    "recovery": {
        "title": "Continuidade",
        "asset": "Agenda Sol · serviço de reservas",
        "brief": "Coordene a volta do serviço após uma interrupção de energia.",
        "timeline": ["14h00 · Interrupção", "14h15 · Portal disponível, reservas em validação"],
        "inbox": "Atendimento · Há dois horários em duplicidade.",
        "panel": "A agenda depende de identidade e base de reservas. Atendimento manual disponível.",
        "steps": [
            (
                "Investigar inconsistências na retomada",
                "Declarar normalidade pela página inicial",
                "A página não comprova integridade dos horários.",
            ),
            (
                "Comparar registros com o controle manual",
                "Usar só a cor do indicador do portal",
                "Reservas manuais podem ainda estar ausentes.",
            ),
            (
                "Priorizar identidade e base antes do portal",
                "Priorizar primeiro a página de notícias",
                "As reservas dependem dos dois serviços.",
            ),
            (
                "Reconciliar e validar uma reserva de teste antes de reabrir",
                "Reabrir antes de conferir as duplicidades",
                "Uma verificação funcional reduz conflitos.",
            ),
            (
                "Informar alternativa manual e horário da próxima posição",
                "Atribuir culpa sem confirmação",
                "A equipe precisa de instruções práticas.",
            ),
            (
                "Registrar ordem de retorno, conferências e aceite",
                "Registrar só o horário de início",
                "O aceite sustenta o encerramento.",
            ),
        ],
    },
    "vendor": {
        "title": "Risco de fornecedor",
        "asset": "Arquivo Lua · propostas A e B",
        "brief": "Avalie dois serviços fictícios de guarda de documentos.",
        "timeline": ["Dia 3 · Recebimento das propostas", "Dia 5 · Reunião de decisão"],
        "inbox": "Compras · A é mais barata. B inclui comprovação de descarte.",
        "panel": "A não descreve descarte. B define prazo e auditoria. Ambas omitem continuidade.",
        "steps": [
            (
                "Apontar risco de retenção e interrupção",
                "Resumir o problema ao preço",
                "Há lacunas nas duas ofertas.",
            ),
            (
                "Comparar contratos e comprovantes com requisitos",
                "Aceitar o slogan de cada empresa",
                "Compromissos verificáveis permitem comparação.",
            ),
            (
                "Priorizar continuidade antes da assinatura",
                "Revisar após o primeiro incidente",
                "O contrato precisa prever o retorno do serviço.",
            ),
            (
                "Condicionar B à comprovação de continuidade",
                "Aprovar A somente pelo custo",
                "B já demonstra descarte e ainda precisa tratar a outra lacuna.",
            ),
            (
                "Solicitar evidência de recuperação a compras",
                "Anunciar risco zero",
                "Ainda falta comprovação.",
            ),
            (
                "Registrar risco, tratamento, responsável e revisão",
                "Guardar apenas a proposta preferida",
                "O registro permite acompanhar o risco residual.",
            ),
        ],
    },
}


def case_for(run):
    if run.scenario == "login":
        return login(run.variant == "confirm")
    return CASES[run.scenario]
