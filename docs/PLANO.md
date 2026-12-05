# Cérebro de Triagem – DJ XI de Agosto (BLIS II) — Plano de estruturação

## 1. Lacunas frente ao Guia dos Participantes

| Item do guia | Situação atual (texto + mockup) | O que falta |
|---|---|---|
| Demo funcional ("mockup não substitui a demo") | Só existe mockup | Protótipo rodando com IA consultando a camada em execução + vídeo de backup |
| Dor real (usuário, tarefa, consequência) | Dor implícita | Usuário: estagiário(a) na triagem + advogado(a) orientador(a). Consequência: assistido volta várias vezes por falta de documento, conhecimento se perde na troca de turma. Trazer 1–2 números (mesmo estimados) |
| ≥ 2 entradas + regra de vínculo | "Atendimentos anteriores" e "orientações internas" citados, sem regra | Definir as 2 fontes e a regra: relato → (área, tipo de demanda, polo do assistido) → orientação vigente → checklist; casos ligados pelos mesmos campos |
| C / Capture | "Ver fontes" genérico | Cada sugestão com ID do caso / ID+versão da orientação + trecho |
| F / Freshness | Ausente | Orientações com versão e vigência (v1 revogada, v2 vigente); a camada só usa a vigente |
| G / Govern | Ausente | Selo "dados fictícios", perfis (estagiário lê/sugere, orientador aprova), "não é parecer", gatilhos de revisão humana |
| R / Retrieve – lacunas e conflitos | Só % de similaridade | Bloco "Informações faltantes" e "Conflitos" (ex.: casos parecidos com desfechos diferentes) |
| Dois testes documentados | Só 1 alteração no mockup | Tabela: entrada / esperado / observado / fonte, para 2+ rodadas |
| Pitch 4 slides | Não iniciado | Dor · Solução · Fluxo · Evidência + 1 limitação real |

## 2. Inconsistências no mockup

1. **Polo invertido (o mais grave).** O relato é do *inquilino* que recebeu notificação de despejo, mas a orientação pede "comprovante de inadimplência", "ação de despejo por inadimplência" e "minuta de petição inicial" — isso é a ótica do *locador*. Para um inquilino assistido o caminho seria defesa/negociação/purgação da mora, não petição de despejo. O sistema precisa saber **quem é o assistido**.
2. **"Por que mudou?" sem fonte e juridicamente vago**: "prazo do contrato indica maior segurança jurídica para a ação de despejo". A explicação deve citar a orientação/caso que gerou a mudança.
3. **Checklist não reage à nova informação**: o usuário informou que há contrato, mas "Solicitar contrato" continua ("Manter solicitações anteriores"). Deveria virar "Contrato informado — anexar cópia".
4. **Similaridade sem explicação**: 92/78/71% sem mostrar quais campos coincidem/divergem.
5. **Sem sinal de revisão humana / confiança / lacunas** na tela de orientação — peça central do guia (20 pts de rastreabilidade e risco).
6. **Navegação lateral inconsistente**: "Resultados da busca" destaca *Histórico*; orientação destaca *Nova demanda*.
7. **Status do histórico "Resolvido"**: o sistema faz triagem, não resolve casos. Melhor: "Triado", "Aguardando documentos", "Em revisão", "Encaminhado".
8. **Sem versão/data da orientação** citada no rodapé ("Locação – Inadimplência" — qual versão? vigente desde quando?).
9. **Sem selo de dados simulados** (o guia exige identificar o que foi simulado).
10. "Notificação de despejo" é ambígua: notificação extrajudicial ≠ citação em ação judicial. Se já houve citação, há urgência → revisão humana imediata.

## 3. Agentes que podem usar o sistema

Usuários humanos: estagiário(a) de triagem, advogado(a) orientador(a), coordenação do DJ.

| Agente | Função | Consome da camada |
|---|---|---|
| Triagem/Extração | Transforma relato livre em campos (polo, área, tipo, datas, valores, documentos citados) | Esquema de campos |
| Busca de casos | Casos semelhantes + por que são semelhantes | Casos anteriores (filtros + embeddings) |
| Lacunas/Checklist | Compara o que foi informado com a orientação vigente | Orientação vigente + campos |
| Próximos passos/Minuta | Sugere passos e checklist de requisitos para petição inicial | Orientação + casos |
| Revisor/Guardião | Confere se toda sugestão tem fonte, detecta conflitos, decide "pedir revisão humana" | Saída dos outros + regras |
| Elegibilidade/Conflito | Verifica se o DJ atende (área, critério de renda) e se a parte contrária já é/foi assistida | Cadastro de partes |
| Comunicação com assistido | Lista de documentos em linguagem simples (impresso/WhatsApp) | Checklist |
| Curador de conhecimento | Ao encerrar um caso, propõe atualização de orientação (aprovação humana) | Casos encerrados + orientações |

Para a demo: **1 agente orquestrador com 3–4 ferramentas** (busca, orientação vigente, lacunas, revisão) basta. Complexidade não dá bônus.

## 4. Ferramentas (AWS verificada nesta conta)

Conta Workshop Studio (`WSParticipantRole`, us-east-1). Testado e funcionando:
- **Bedrock LLM**: Claude Sonnet 4.5 / 4.6 / 5, Haiku 4.5, Opus 4.7 (via inference profile `us.`/`global.`), Amazon Nova Lite/Pro.
- **Embeddings**: Titan Embed v2 (1024 dim) e Cohere Embed Multilingual v3 (bom para PT-BR).
- **S3, DynamoDB, Lambda, S3 Vectors, Bedrock Knowledge Bases/Agents, AgentCore**: acessíveis (vazios).
- Kiro IDE e VS Code server já provisionados na conta.
- Credenciais são temporárias (session token): vão expirar; nunca colocar em repositório/slides.

### Caminho recomendado (simples e determinístico)

```
casos.json (20–30 casos fictícios)  ┐
orientacoes/*.md (versão, vigência) ┴─> Camada de contexto (Python/FastAPI ou Lambda)
                                         1. extrai campos do relato (Claude, saída estruturada)
                                         2. busca híbrida: filtro (área/tipo/polo) + embeddings
                                         3. regras: orientação vigente, checklist − informados,
                                            gatilhos de revisão humana (determinísticos)
                                         4. devolve "pacote de contexto" com IDs e trechos
                                                │
                       Claude (Bedrock Converse + tool use / MCP)
                                                │
                       UI (Streamlit rápido, ou o front do mockup em React)
                       → resposta com fontes clicáveis + selo de revisão
```

Princípio: **decisões (lacunas, revisão humana, orientação vigente) em regras; o LLM só extrai e redige.** Isso torna os testes reproduzíveis (25 pts de funcionamento).

Alternativa gerenciada: Bedrock Knowledge Base + S3 Vectors com filtro por metadados. Menos código, menos controle sobre vigência e determinismo.

### Esquema mínimo de dados
- **Caso**: id, data, área, tipo_demanda, polo_assistido (autor/réu), partes (ids), fatos-chave, documentos_apresentados, orientação_aplicada (id+versão), desfecho, status.
- **Orientação**: id, título, versão, vigente_desde, revogada_em, área, tipo_demanda, polo, documentos_obrigatórios, perguntas_obrigatórias, próximos_passos, gatilhos_revisão.
- **Parte**: id, nome fictício, papel em cada caso (para conflito de interesses).

## 5. Roteiro de testes sugerido

| Rodada | Entrada | Esperado | Fonte a abrir |
|---|---|---|---|
| 1 – normal | Inquilino assistido, aluguel atrasado, recebeu notificação extrajudicial, contrato escrito | Casos similares de *inquilino*; checklist (contrato, notificação, comprovantes de pagamento); lacuna: valor do débito, data da notificação | Caso #… + Orientação Locação-Inquilino v2 |
| 2 – muda a orientação | Mesmo relato, mas "já recebeu citação judicial" | Urgência + **revisão humana obrigatória**; passos mudam de negociação para defesa | Gatilho de revisão da orientação v2 |
| 3 – muda o polo | Assistido passa a ser o *locador* | Outra orientação (despejo por falta de pagamento), outro checklist | Orientação Locação-Locador v1 |
| 4 – freshness | Publicar orientação v3 que adiciona um documento | Só o checklist muda; resposta cita v3 e indica v2 revogada | Orientações v2 → v3 |
| 5 – conflito | Parte contrária já é assistida em outro caso | Bloqueia sugestão e pede revisão (conflito de interesses) | Caso da parte contrária |

Validar o conteúdo jurídico das orientações fictícias com alguém do DJ.

## 6. Ideias

- **Polo do assistido como vínculo central** (corrige a inconsistência e vira um teste forte).
- **Cartão "por que é semelhante"**: campos iguais em verde, divergentes em amarelo.
- **Semáforo**: verde (completo), amarelo (lacunas), vermelho (revisão humana obrigatória + motivo).
- **Versionamento de orientações** com linha do tempo (demonstra Freshness).
- **Checagem de conflito de interesses** por resolução de identidade das partes.
- **Lista de documentos para o assistido** em linguagem simples, pronta para imprimir/WhatsApp — reduz retornos.
- **Perguntas que faltam fazer** ao assistido na entrevista (não só documentos).
- **Diff antes/depois** com fonte de cada linha alterada (já existe no mockup; acrescentar fontes).
- **Feedback do orientador** (aceitar/corrigir sugestão) que alimenta o curador de conhecimento.
- **Log de auditoria**: qual versão de orientação e quais casos sustentaram cada resposta.
- **Exposição via MCP** da camada (o guia cita MCP; mostra que qualquer IA pode consumir).

## 7. Pitch (4 slides)
1. Dor: estagiário na triagem, assistido retorna por falta de documento, conhecimento perdido a cada semestre.
2. Solução: cérebro que liga casos anteriores + orientações vigentes e diz o que falta, com fonte.
3. Fluxo: relato → camada (casos + orientações + regras) → Claude → resposta com evidência e selo de revisão.
4. Evidência: tabela das rodadas (esperado × observado) + limitação real (ex.: similaridade depende da qualidade do registro; orientações fictícias).
