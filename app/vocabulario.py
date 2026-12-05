AREAS = ["Locação", "Consumo", "Família", "Trabalho"]

TIPOS = {
    "Locação": ["Devolução de caução", "Despejo por falta de pagamento", "Reparos no imóvel"],
    "Consumo": ["Negativação indevida", "Produto com defeito"],
    "Família": ["Alimentos", "Guarda"],
    "Trabalho": ["Verbas rescisórias"],
}

SITUACOES = ["Em triagem", "Em análise", "Em andamento", "Concluído", "Arquivado"]
RESULTADOS = ["Favorável", "Parcialmente favorável", "Desfavorável", "Acordo", "Indeterminado"]

_DOCS = {
    "Geral": [
        {"chave": "documento_identidade", "nome": "Documento de identidade", "palavras_chave": ["documento de identidade", "rg", "identidade"]},
        {"chave": "comprovante_residencia", "nome": "Comprovante de endereço", "palavras_chave": ["comprovante de endereço", "comprovante de residencia", "reside", "endereço"]},
        {"chave": "comprovante_renda", "nome": "Comprovante de renda/hipossuficiência", "palavras_chave": ["comprovante de renda", "hipossuficiência", "hipossuficiencia", "gratuidade"]},
    ],
    "Locação": [
        {"chave": "contrato_locacao", "nome": "Contrato de locação", "palavras_chave": ["contrato de locação", "contrato de locacao"]},
        {"chave": "comprovante_caucao", "nome": "Comprovante do pagamento da caução", "palavras_chave": ["caução", "caucao", "depósito caução", "deposito caucao"]},
        {"chave": "termo_vistoria_entrada", "nome": "Termo de vistoria de entrada", "palavras_chave": ["vistoria de entrada", "termo de vistoria inicial"]},
        {"chave": "termo_vistoria_saida", "nome": "Termo de vistoria de saída", "palavras_chave": ["vistoria de saída", "vistoria de saida", "termo de vistoria final"]},
        {"chave": "comprovante_entrega_chaves", "nome": "Comprovante de entrega das chaves", "palavras_chave": ["entrega das chaves", "entregou as chaves", "chaves entregues"]},
        {"chave": "fotos_imovel", "nome": "Fotos do imóvel", "palavras_chave": ["fotos do imóvel", "fotos do imovel", "fotografias do imóvel"]},
        {"chave": "notificacao_locador", "nome": "Notificação ao locador", "palavras_chave": ["notificação ao locador", "notificacao ao locador", "mensagem ao locador"]},
        {"chave": "comprovante_aluguel", "nome": "Comprovantes de pagamento do aluguel", "palavras_chave": ["pagamento do aluguel", "comprovante de aluguel"]},
        {"chave": "contrato_locacao_aditivo", "nome": "Aditivo do contrato de locação", "palavras_chave": ["aditivo do contrato"]},
        {"chave": "comunicacao_locador", "nome": "Comunicações com o locador", "palavras_chave": ["mensagens ao locador", "comunicação com o locador"]},
        {"chave": "orcamentos_reparos", "nome": "Orçamentos ou comprovantes dos reparos", "palavras_chave": ["orçamento dos reparos", "comprovantes dos reparos"]},
    ],
    "Consumo": [
        {"chave": "relatorio_credito", "nome": "Relatório de proteção ao crédito", "palavras_chave": ["relatório de proteção ao crédito", "consulta ao cadastro"]},
        {"chave": "comprovante_pagamento", "nome": "Comprovante de pagamento", "palavras_chave": ["comprovante de pagamento", "pagamento da fatura"]},
        {"chave": "protocolo_atendimento", "nome": "Protocolos de atendimento", "palavras_chave": ["protocolo de atendimento", "protocolo"]},
        {"chave": "fatura_consumo", "nome": "Fatura ou cobrança", "palavras_chave": ["fatura", "cobrança"]},
        {"chave": "nota_fiscal", "nome": "Nota fiscal", "palavras_chave": ["nota fiscal"]},
        {"chave": "garantia_produto", "nome": "Comprovante de garantia", "palavras_chave": ["garantia do produto", "comprovante de garantia"]},
        {"chave": "laudo_tecnico", "nome": "Laudo técnico", "palavras_chave": ["laudo técnico", "laudo tecnico"]},
        {"chave": "fotos_produto", "nome": "Fotos do produto", "palavras_chave": ["fotos do produto"]},
    ],
    "Família": [
        {"chave": "certidao_nascimento", "nome": "Certidão de nascimento", "palavras_chave": ["certidão de nascimento"]},
        {"chave": "comprovantes_despesas", "nome": "Comprovantes de despesas", "palavras_chave": ["comprovantes de despesas", "despesas mensais"]},
        {"chave": "comprovante_renda_alimentante", "nome": "Comprovante de renda do alimentante", "palavras_chave": ["renda do alimentante"]},
        {"chave": "comprovante_residencia_crianca", "nome": "Comprovante de residência da criança", "palavras_chave": ["residência da criança"]},
        {"chave": "relatos_rotina", "nome": "Registros da rotina de cuidados", "palavras_chave": ["rotina de cuidados", "registros de cuidados"]},
        {"chave": "comunicacoes_genitores", "nome": "Comunicações entre responsáveis", "palavras_chave": ["comunicações entre responsáveis"]},
    ],
    "Trabalho": [
        {"chave": "ctps", "nome": "Carteira de trabalho", "palavras_chave": ["carteira de trabalho", "ctps"]},
        {"chave": "termo_rescisao", "nome": "Termo de rescisão", "palavras_chave": ["termo de rescisão"]},
        {"chave": "holerites", "nome": "Holerites", "palavras_chave": ["holerites", "contracheques"]},
        {"chave": "extrato_fgts", "nome": "Extrato do FGTS", "palavras_chave": ["extrato do fgts"]},
        {"chave": "comunicacao_empregador", "nome": "Comunicações com o empregador", "palavras_chave": ["comunicações com o empregador"]},
    ],
}

_FATOS = {
    "Geral": [],
    "Locação": [
        ("nao_devolucao_caucao", "Locador não devolveu a caução", ["caução não devolvida", "não devolveu a caução", "retenção da caução"]),
        ("imovel_desocupado", "Imóvel desocupado", ["imóvel desocupado", "desocupou o imóvel", "desocupação"]),
        ("chaves_entregues", "Chaves entregues ao locador", ["chaves entregues", "entrega das chaves"]),
        ("locador_alega_danos", "Locador alega danos no imóvel", ["alega danos", "danos no imóvel", "danos no imovel"]),
        ("alugueis_atrasados", "Aluguéis em atraso", ["aluguéis em atraso", "aluguel não pago"]),
        ("notificacao_despejo", "Notificação sobre desocupação", ["notificação de desocupação"]),
        ("reparo_necessario", "Reparo necessário no imóvel", ["reparo necessário", "reparo no imóvel"]),
    ],
    "Consumo": [
        ("divida_contestada", "Dívida contestada pela pessoa consumidora", ["dívida contestada", "contestou a dívida"]),
        ("pagamento_comprovado", "Pagamento da cobrança comprovado", ["pagamento comprovado", "pagou a cobrança"]),
        ("negativacao_ativa", "Registro de negativação ativo", ["negativação ativa", "nome negativado"]),
        ("ausencia_notificacao", "Ausência de comunicação prévia", ["sem comunicação prévia", "não recebeu notificação"]),
        ("produto_apresenta_defeito", "Produto apresenta defeito", ["produto com defeito", "falha no produto"]),
        ("tentativa_reparo", "Tentativa de reparo do produto", ["tentativa de reparo", "produto enviado para reparo"]),
        ("garantia_vigente", "Garantia vigente", ["garantia vigente"]),
    ],
    "Família": [
        ("necessidade_alimentando", "Necessidades do alimentando registradas", ["necessidades do alimentando", "despesas do alimentando"]),
        ("renda_alimentante_conhecida", "Renda do alimentante documentada", ["renda do alimentante", "renda documentada"]),
        ("guarda_exercida", "Pessoa assistida exerce cuidados cotidianos", ["cuidados cotidianos", "rotina de cuidados"]),
        ("divergencia_convivencia", "Divergência sobre convivência", ["divergência sobre convivência", "conflito de convivência"]),
    ],
    "Trabalho": [
        ("dispensa_sem_pagamento", "Dispensa sem pagamento integral", ["dispensa sem pagamento", "verbas não pagas"]),
        ("verbas_rescisorias_pendentes", "Verbas rescisórias pendentes", ["verbas rescisórias pendentes", "rescisão pendente"]),
        ("vinculo_registrado", "Vínculo de trabalho registrado", ["vínculo registrado", "registro em carteira"]),
    ],
}


def vocabulario_publico():
    return {
        "areas": AREAS,
        "tipos": TIPOS,
        "situacoes": SITUACOES,
        "resultados": RESULTADOS,
        "documentos": {
            area: [{"chave": d["chave"], "nome": d["nome"], "palavras_chave": d["palavras_chave"]} for d in entries]
            for area, entries in _DOCS.items()
        },
        "fatos": {
            area: [
                {"chave": chave, "descricao": descricao, "palavras_chave": words}
                for chave, descricao, words in entries
            ]
            for area, entries in _FATOS.items()
        },
    }


def documentos_catalogo(area=None):
    entries = list(_DOCS["Geral"])
    if area in _DOCS:
        entries += _DOCS[area]
    else:
        for key, values in _DOCS.items():
            if key != "Geral":
                entries += values
    return entries


def fatos_catalogo(area=None):
    entries = list(_FATOS["Geral"])
    if area in _FATOS:
        entries += _FATOS[area]
    else:
        for key, values in _FATOS.items():
            if key != "Geral":
                entries += values
    return entries


def documento_por_chave(chave, area=None):
    return next((d for d in documentos_catalogo(area) if d["chave"] == chave), None)


def fato_por_chave(chave, area=None):
    return next(({"chave": k, "descricao": desc, "palavras_chave": words}
                 for k, desc, words in fatos_catalogo(area) if k == chave), None)


def todas_palavras_documentos():
    return {d["chave"]: d["palavras_chave"] for d in documentos_catalogo()}
