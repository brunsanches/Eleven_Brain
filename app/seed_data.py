FONTE_SEED = "Law Office (simulado) — export sintético de 2026-11-28"

DEMO_DEMANDA = {
    "area": "Locação",
    "tipo_demanda": "Devolução de caução",
    "resumo_fatos": "Assistida (fictícia) desocupou o apartamento alugado em setembro de 2026 e entregou as chaves ao locador. O locador (fictício) não devolveu a caução de R$ 3.600,00, equivalente a três aluguéis, e não respondeu às mensagens enviadas.",
    "questao_juridica": "Cabimento da restituição da caução após a desocupação do imóvel",
    "fatos": ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues"],
    "documentos_apresentados": ["contrato_locacao", "comprovante_caucao", "documento_identidade"],
    "documentos_pendentes": ["termo_vistoria_saida"],
}

DEMO_MINUTA = (
    "Excelentíssimo Juízo competente\n\n"
    "Assistida (fictícia), já qualificada, apresenta pedido relacionado à devolução da caução. "
    "A assistida desocupou o imóvel e entregou as chaves ao locador, que não devolveu a caução "
    "de R$ 3.000,00. Conforme termo de vistoria de saída anexo, o imóvel foi entregue em boas condições.\n\n"
    "Requer a restituição do valor e a produção de provas documentais."
)

DEMO_ALTERACOES = [
    {"rotulo": "Locador passou a alegar danos no imóvel", "adicionar_fato": "locador_alega_danos"},
    {"rotulo": "Termo de vistoria de saída entregue", "mover_documento_para_apresentados": "termo_vistoria_saida"},
]

def _case(number, area, tipo, summary, facts, docs, situation, result, date, encaminhamento, question=None):
    return {
        "id": f"DJ-SINT-{number:04d}", "area": area, "tipo_demanda": tipo,
        "resumo_fatos": summary,
        "questao_juridica": question or f"Análise simulada de {tipo.lower()}",
        "encaminhamento": encaminhamento, "situacao": situation, "resultado": result,
        "fonte": FONTE_SEED, "data_registro": date,
        "responsavel": "Estagiário(a) fictício(a) R.M.", "sintetico": 1,
        "fatos": facts, "documentos": docs,
    }


CASES = [
    _case(1, "Locação", "Devolução de caução", "Assistida (fictícia) desocupou o imóvel, entregou as chaves e não recebeu a caução.", ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_saida": "apresentado", "comprovante_entrega_chaves": "apresentado"}, "Concluído", "Favorável", "2025-03-12", "Reunir comprovantes e encaminhar para análise da equipe."),
    _case(2, "Locação", "Despejo por falta de pagamento", "Locador (fictício) relata aluguéis em atraso e solicita análise da desocupação.", ["alugueis_atrasados"], {"contrato_locacao": "apresentado", "comprovante_aluguel": "pendente", "documento_identidade": "apresentado"}, "Em análise", None, "2025-04-04", "Conferir histórico de pagamentos."),
    _case(3, "Locação", "Devolução de caução", "Assistida (fictícia) desocupou o imóvel, entregou as chaves e não recebeu a caução.", ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_saida": "apresentado", "comprovante_entrega_chaves": "apresentado", "notificacao_locador": "apresentado"}, "Concluído", "Favorável", "2025-05-20", "Organizar documentos de entrada, saída e entrega das chaves."),
    _case(4, "Consumo", "Negativação indevida", "Pessoa consumidora contesta dívida já paga e relata negativação ativa.", ["divida_contestada", "pagamento_comprovado", "negativacao_ativa"], {"relatorio_credito": "apresentado", "comprovante_pagamento": "apresentado", "protocolo_atendimento": "pendente"}, "Concluído", "Favorável", "2025-06-06", "Conferir comprovante e registros de atendimento."),
    _case(5, "Locação", "Devolução de caução", "Assistida (fictícia) desocupou o imóvel, entregou as chaves e não recebeu a caução.", ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_saida": "pendente", "comprovante_entrega_chaves": "apresentado"}, "Concluído", "Acordo", "2025-07-15", "Registrar os documentos ainda pendentes e o acordo informado."),
    _case(6, "Consumo", "Negativação indevida", "Pessoa consumidora informa dívida contestada, registro ativo e ausência de comunicação prévia.", ["divida_contestada", "negativacao_ativa", "ausencia_notificacao"], {"relatorio_credito": "apresentado", "protocolo_atendimento": "apresentado", "comprovante_residencia": "apresentado"}, "Concluído", "Parcialmente favorável", "2025-08-02", "Verificar o histórico das comunicações."),
    _case(7, "Família", "Alimentos", "Assistida (fictícia) apresenta despesas do alimentando e busca organizar informações sobre renda.", ["necessidade_alimentando", "renda_alimentante_conhecida"], {"certidao_nascimento": "apresentado", "comprovantes_despesas": "apresentado", "comprovante_renda_alimentante": "pendente"}, "Concluído", "Favorável", "2025-09-09", "Conferir despesas e documentação de renda."),
    _case(8, "Locação", "Devolução de caução", "Locador (fictício) alega danos; imóvel desocupado, chaves entregues e caução retida.", ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues", "locador_alega_danos"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_saida": "pendente", "comprovante_entrega_chaves": "apresentado", "fotos_imovel": "pendente", "notificacao_locador": "pendente"}, "Concluído", "Desfavorável", "2025-10-18", "Solicitar elementos sobre as condições do imóvel e a alegação de danos."),
    _case(9, "Consumo", "Negativação indevida", "Pessoa consumidora relata pagamento comprovado e inscrição ativa que pretende contestar.", ["divida_contestada", "pagamento_comprovado", "negativacao_ativa"], {"relatorio_credito": "apresentado", "comprovante_pagamento": "apresentado", "fatura_consumo": "apresentado"}, "Concluído", "Favorável", "2025-11-11", "Conferir datas dos pagamentos e da inscrição."),
    _case(10, "Trabalho", "Verbas rescisórias", "Pessoa assistida relata dispensa e pendência de verbas rescisórias.", ["dispensa_sem_pagamento", "verbas_rescisorias_pendentes"], {"ctps": "apresentado", "termo_rescisao": "pendente", "holerites": "apresentado"}, "Concluído", "Favorável", "2025-12-05", "Conferir documentos do vínculo e rescisão."),
    _case(11, "Locação", "Reparos no imóvel", "Assistida (fictícia) relata reparos necessários e divergência sobre responsabilidades.", ["reparo_necessario"], {"contrato_locacao": "apresentado", "fotos_imovel": "apresentado", "orcamentos_reparos": "pendente"}, "Em andamento", None, "2026-01-21", "Solicitar registros dos reparos."),
    _case(12, "Locação", "Devolução de caução", "Locador (fictício) alega danos após desocupação e retenção da caução; chaves foram entregues.", ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues", "locador_alega_danos"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_entrada": "apresentado", "termo_vistoria_saida": "apresentado", "comprovante_entrega_chaves": "apresentado", "fotos_imovel": "apresentado"}, "Concluído", "Favorável", "2026-02-10", "Conferir registros de entrada e saída e os documentos sobre danos."),
    _case(13, "Consumo", "Negativação indevida", "Pessoa consumidora contesta cobrança e informa negativação ativa sem comunicação prévia.", ["divida_contestada", "negativacao_ativa", "ausencia_notificacao"], {"relatorio_credito": "apresentado", "protocolo_atendimento": "pendente"}, "Concluído", "Desfavorável", "2026-03-03", "Localizar registros completos da cobrança."),
    _case(14, "Família", "Guarda", "Assistida (fictícia) descreve rotina de cuidados e divergência sobre convivência.", ["guarda_exercida", "divergencia_convivencia"], {"certidao_nascimento": "apresentado", "relatos_rotina": "apresentado", "comunicacoes_genitores": "pendente"}, "Concluído", "Parcialmente favorável", "2026-04-13", "Organizar informações sobre a rotina e a convivência."),
    _case(15, "Locação", "Devolução de caução", "Imóvel desocupado, locador alega danos e caução não devolvida.", ["nao_devolucao_caucao", "locador_alega_danos", "imovel_desocupado"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_saida": "pendente"}, "Em andamento", None, "2026-05-06", "Aguardar documentos e informações complementares."),
    _case(16, "Consumo", "Negativação indevida", "Pessoa consumidora relata dívida contestada e pagamento comprovado após cobrança.", ["divida_contestada", "pagamento_comprovado", "negativacao_ativa"], {"relatorio_credito": "apresentado", "comprovante_pagamento": "apresentado", "protocolo_atendimento": "apresentado"}, "Concluído", "Acordo", "2026-06-02", "Registrar os termos do acordo informado."),
    _case(17, "Trabalho", "Verbas rescisórias", "Pessoa assistida informa vínculo registrado e verbas rescisórias pendentes.", ["vinculo_registrado", "verbas_rescisorias_pendentes"], {"ctps": "apresentado", "termo_rescisao": "apresentado", "extrato_fgts": "pendente"}, "Concluído", "Indeterminado", "2026-06-19", "Conferir documentos da rescisão."),
    _case(18, "Consumo", "Produto com defeito", "Pessoa consumidora relata defeito em produto e tentativa de reparo.", ["produto_apresenta_defeito", "tentativa_reparo", "garantia_vigente"], {"nota_fiscal": "apresentado", "garantia_produto": "apresentado", "laudo_tecnico": "pendente"}, "Concluído", "Favorável", "2026-07-24", "Conferir registros do produto e do atendimento."),
    _case(19, "Locação", "Devolução de caução", "Imóvel desocupado, chaves entregues, locador alega danos e caução não devolvida.", ["nao_devolucao_caucao", "imovel_desocupado", "chaves_entregues", "locador_alega_danos"], {"contrato_locacao": "apresentado", "comprovante_caucao": "apresentado", "termo_vistoria_saida": "pendente"}, "Em andamento", "Acordo", "2026-08-03", "Verificar a inconsistência entre situação e resultado registrados."),
    _case(20, "Família", "Alimentos", "Assistida (fictícia) informa necessidades do alimentando e despesas documentadas.", ["necessidade_alimentando"], {"certidao_nascimento": "apresentado", "comprovantes_despesas": "apresentado", "documento_identidade": "apresentado"}, "Concluído", None, "2026-08-22", "Complementar registro do resultado."),
    _case(21, "Consumo", "Negativação indevida", "Pessoa consumidora relata pagamento e contestação de cobrança com inscrição ativa.", ["divida_contestada", "pagamento_comprovado", "negativacao_ativa"], {"relatorio_credito": "apresentado", "comprovante_pagamento": "apresentado"}, "Concluído", "Favorável", "2026-09-14", "Conferir datas e comprovantes."),
    _case(22, "Consumo", "Negativação indevida", "Pessoa consumidora contesta dívida e relata inscrição ativa sem comunicação prévia.", ["divida_contestada", "negativacao_ativa", "ausencia_notificacao"], {"relatorio_credito": "apresentado", "fatura_consumo": "apresentado", "protocolo_atendimento": "apresentado"}, "Concluído", "Parcialmente favorável", "2026-10-02", "Conferir documentos e registros de contato."),
    _case(23, "Locação", "Despejo por falta de pagamento", "Locador (fictício) relata parcelas de aluguel em atraso e apresenta comunicações.", ["alugueis_atrasados", "notificacao_despejo"], {"contrato_locacao": "apresentado", "comprovante_aluguel": "pendente", "comunicacao_locador": "apresentado"}, "Concluído", "Desfavorável", "2026-10-25", "Conferir a documentação dos pagamentos e comunicações."),
    _case(24, "Consumo", "Negativação indevida", "Pessoa consumidora informa negativação ativa e dívida contestada.", ["divida_contestada", "negativacao_ativa"], {"relatorio_credito": "apresentado", "comprovante_residencia": "apresentado"}, "Concluído", "Desfavorável", "2026-11-18", "Reunir documentação complementar."),
]

ORIENTACOES = [
    {
        "id": "ORI-SINT-GER-01", "titulo": "Documentação e revisão geral", "area": "Geral", "tipo_demanda": None,
        "texto": "Orientação interna simulada. Confira a identificação, a situação econômica e o endereço informados. Revise a coerência entre triagem, documentos e minuta.",
        "documentos_exigidos": ["documento_identidade", "comprovante_renda", "comprovante_residencia"],
        "informacoes_confirmar": ["Confirmar a identificação, os meios de contato e o endereço da pessoa assistida.", "Confirmar se há informações sobre renda ou hipossuficiência."],
        "proximos_passos": ["Organizar os documentos recebidos e indicar claramente os itens ainda pendentes."],
        "checklist_peticao": [
            {"chave": "enderecamento", "item": "endereçamento", "palavras_chave": ["juízo", "juiz", "vara", "excelentíssimo"]},
            {"chave": "qualificacao", "item": "qualificação das partes", "palavras_chave": ["qualificada", "qualificação", "residente", "assistida"]},
            {"chave": "fatos", "item": "fatos narrados correspondem à triagem", "palavras_chave": ["desocupou", "entregou", "relata", "informa", "ocorreu", "fatos"]},
            {"chave": "valores", "item": "valores conferidos com documentos", "palavras_chave": ["r$", "valor", "reais"]},
            {"chave": "pedidos", "item": "pedidos", "palavras_chave": ["requer", "requerimento", "pedido"]},
            {"chave": "valor_causa", "item": "valor da causa", "palavras_chave": ["valor da causa"]},
            {"chave": "gratuidade", "item": "gratuidade da justiça", "palavras_chave": ["gratuidade", "hipossuficiência", "hipossuficiencia"]},
            {"chave": "provas", "item": "provas/documentos anexos", "palavras_chave": ["documentos anexos", "provas", "anexo", "anexa"]},
        ],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-LOC-01", "titulo": "Despejo por falta de pagamento", "area": "Locação", "tipo_demanda": "Despejo por falta de pagamento",
        "texto": "Orientação interna simulada. Organize o histórico de pagamentos e as comunicações sobre a ocupação do imóvel.",
        "documentos_exigidos": ["contrato_locacao", "comprovante_aluguel", "comunicacao_locador"],
        "informacoes_confirmar": ["Confirmar os meses e valores apontados como em atraso.", "Confirmar as comunicações realizadas entre as partes."],
        "proximos_passos": ["Organizar a cronologia dos pagamentos e das comunicações."],
        "checklist_peticao": [{"chave": "cronologia", "item": "cronologia dos pagamentos", "palavras_chave": ["pagamento", "aluguel", "mês"]}],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-LOC-02-V1", "titulo": "Devolução de caução — versão anterior", "area": "Locação", "tipo_demanda": "Devolução de caução",
        "texto": "Orientação interna simulada, versão substituída. Reúna registros da locação, da caução e da entrega do imóvel.",
        "documentos_exigidos": ["contrato_locacao", "comprovante_caucao", "comprovante_entrega_chaves"],
        "informacoes_confirmar": ["Confirmar quando o imóvel foi desocupado e como ocorreu a entrega das chaves."],
        "proximos_passos": ["Organizar os documentos apresentados e pendentes."],
        "checklist_peticao": [],
        "versao": "1", "vigente_desde": "2026-02-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 0, "substituida_por": "ORI-SINT-LOC-02",
    },
    {
        "id": "ORI-SINT-LOC-02", "titulo": "Caução em locação residencial", "area": "Locação", "tipo_demanda": "Devolução de caução",
        "texto": "Orientação interna simulada. Compare os registros da entrada, da desocupação e da entrega das chaves; registre o que foi apresentado e o que ainda precisa ser confirmado.",
        "documentos_exigidos": ["contrato_locacao", "comprovante_caucao", "termo_vistoria_saida", "comprovante_entrega_chaves"],
        "informacoes_confirmar": ["Confirmar a data da desocupação e a forma de entrega das chaves.", "Confirmar se houve vistoria de saída e se o registro está disponível."],
        "proximos_passos": ["Organizar os comprovantes da caução, da desocupação e da entrega das chaves."],
        "checklist_peticao": [{"chave": "restituicao", "item": "valor e origem da caução", "palavras_chave": ["caução", "caucao", "depósito"]}],
        "versao": "2", "vigente_desde": "2026-08-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-LOC-03", "titulo": "Alegação de danos pelo locador", "area": "Locação", "tipo_demanda": "Devolução de caução",
        "texto": "Orientação interna simulada. Registre separadamente a alegação de danos e os elementos apresentados por cada parte; não trate a alegação como fato comprovado.",
        "documentos_exigidos": ["termo_vistoria_entrada", "fotos_imovel", "notificacao_locador"],
        "informacoes_confirmar": ["Confirmar quais danos foram alegados e quando teriam sido observados.", "Confirmar se existem registros comparáveis da entrada e da saída do imóvel."],
        "proximos_passos": ["Solicitar ao locador orçamentos ou comprovantes dos danos alegados, se disponíveis."],
        "checklist_peticao": [{"chave": "alegacao_danos", "item": "distinção entre alegações e fatos documentados", "palavras_chave": ["alega", "alegação", "documentado"]}],
        "versao": "1", "vigente_desde": "2026-08-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": ["locador_alega_danos"], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-CON-01", "titulo": "Negativação contestada", "area": "Consumo", "tipo_demanda": "Negativação indevida",
        "texto": "Orientação interna simulada. Compare o registro de crédito, a cobrança e os comprovantes de pagamento ou contestação.",
        "documentos_exigidos": ["relatorio_credito", "fatura_consumo", "protocolo_atendimento"],
        "informacoes_confirmar": ["Confirmar a origem da cobrança, as datas relevantes e os protocolos de atendimento."],
        "proximos_passos": ["Organizar comprovantes e comunicações em ordem cronológica."],
        "checklist_peticao": [{"chave": "cronologia", "item": "cronologia da cobrança e da contestação", "palavras_chave": ["cobrança", "contestou", "pagamento", "data"]}],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-CON-02", "titulo": "Produto com defeito", "area": "Consumo", "tipo_demanda": "Produto com defeito",
        "texto": "Orientação interna simulada. Reúna informações sobre o produto, a compra e as tentativas de atendimento ou reparo.",
        "documentos_exigidos": ["nota_fiscal", "garantia_produto", "protocolo_atendimento"],
        "informacoes_confirmar": ["Confirmar quando o defeito foi percebido e quais providências foram tentadas."],
        "proximos_passos": ["Organizar notas, protocolos e registros do produto."],
        "checklist_peticao": [{"chave": "produto", "item": "identificação do produto e histórico de atendimento", "palavras_chave": ["produto", "defeito", "atendimento"]}],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-FAM-01", "titulo": "Alimentos", "area": "Família", "tipo_demanda": "Alimentos",
        "texto": "Orientação interna simulada. Organize as necessidades informadas e os documentos disponíveis sobre despesas e renda.",
        "documentos_exigidos": ["certidao_nascimento", "comprovantes_despesas", "comprovante_renda_alimentante"],
        "informacoes_confirmar": ["Confirmar as despesas regulares e a documentação de renda disponível."],
        "proximos_passos": ["Separar despesas por período e identificar documentos ainda pendentes."],
        "checklist_peticao": [{"chave": "necessidades", "item": "necessidades e despesas informadas", "palavras_chave": ["despesas", "necessidades", "alimentando"]}],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-FAM-02", "titulo": "Guarda", "area": "Família", "tipo_demanda": "Guarda",
        "texto": "Orientação interna simulada. Registre a rotina de cuidados e as informações sobre convivência de forma equilibrada.",
        "documentos_exigidos": ["certidao_nascimento", "relatos_rotina", "comunicacoes_genitores"],
        "informacoes_confirmar": ["Confirmar a rotina de cuidados e os arranjos de convivência relatados."],
        "proximos_passos": ["Organizar registros relacionados à rotina e às comunicações."],
        "checklist_peticao": [{"chave": "rotina", "item": "rotina de cuidados e convivência", "palavras_chave": ["rotina", "cuidados", "convivência"]}],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
    {
        "id": "ORI-SINT-TRA-01", "titulo": "Verbas rescisórias", "area": "Trabalho", "tipo_demanda": "Verbas rescisórias",
        "texto": "Orientação interna simulada. Organize os registros do vínculo, dos pagamentos e do encerramento informado.",
        "documentos_exigidos": ["ctps", "termo_rescisao", "holerites", "extrato_fgts"],
        "informacoes_confirmar": ["Confirmar datas do vínculo e quais parcelas foram informadas como pendentes."],
        "proximos_passos": ["Conferir os documentos de vínculo e rescisão disponíveis."],
        "checklist_peticao": [{"chave": "vinculo", "item": "período do vínculo e parcelas pendentes", "palavras_chave": ["vínculo", "rescisão", "parcelas"]}],
        "versao": "1", "vigente_desde": "2026-01-01", "fonte": "Orientação interna simulada",
        "fatos_gatilho": [], "vigente": 1, "substituida_por": None,
    },
]

MINUTAS = [
    {"id": "MIN-SINT-0001", "caso_id": "DJ-SINT-0001", "texto": "Minuta fictícia. A assistida desocupou o imóvel e entregou as chaves. Requer análise da restituição da caução, com documentos anexos.", "criado_em": "2025-03-13T10:00:00"},
    {"id": "MIN-SINT-0002", "caso_id": "DJ-SINT-0004", "texto": "Minuta fictícia sobre cobrança contestada. A pessoa consumidora informa pagamento e apresenta comprovantes.", "criado_em": "2025-06-07T10:00:00"},
]
