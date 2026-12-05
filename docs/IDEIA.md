# Eleven Brain — Estrutura da ideia

> Cérebro de conhecimento que ajuda o Departamento Jurídico XI de Agosto a triar novos casos: liga atendimentos anteriores às orientações internas vigentes e diz, com fonte, **o que já se sabe, o que falta e quando um humano precisa revisar.**

Trilha do guia: **2 – Acervo aplicado a uma decisão** (com elementos da 1 – revisão estruturada).

---

## 1. A dor (slide 1)

| Pergunta do guia | Resposta |
|---|---|
| Quem faz a tarefa hoje? | Estagiário(a) do DJ no plantão de triagem, supervisionado(a) por advogado(a) orientador(a) |
| Qual tarefa? | Ouvir o relato do assistido, enquadrar o caso, pedir documentos e definir próximos passos |
| Quando trava? | Quando o estagiário não sabe quais documentos pedir ou como casos parecidos foram tratados; o conhecimento está em fichas antigas, na cabeça de veteranos e em orientações espalhadas |
| O que custa errar/esperar? | O assistido (baixa renda) precisa voltar outras vezes por falta de documento; casos urgentes (ex.: citação judicial) podem perder prazo; cada troca de turma recomeça do zero |
| Métrica para o pitch | Retornos por falta de documento por caso; tempo de triagem; % de triagens que precisaram de correção do orientador (levantar estimativa real com o DJ) |

## 2. A solução (slide 2)

O que o Eleven Brain **faz**:
1. Estrutura o relato livre em campos (polo do assistido, área, tipo de demanda, fatos, datas, documentos citados).
2. Busca casos anteriores semelhantes e explica **por que** são semelhantes.
3. Aplica a **orientação interna vigente** para aquele tipo de caso.
4. Gera checklist de documentos e perguntas que faltam, e próximos passos (incluindo requisitos para a petição inicial).
5. Mostra a **fonte** de cada sugestão (ID do caso, ID + versão da orientação, trecho).
6. Sinaliza **revisão humana obrigatória** quando faltam dados críticos, há urgência, conflito ou baixa confiança.

O que **não faz**: não dá parecer, não decide pelo DJ, não protocola nada, não acessa tribunais, não calcula prazos.

## 3. Fontes e regra de vínculo (C · O · F)

| Fonte | Formato na demo | Campos-chave |
|---|---|---|
| A. Atendimentos anteriores | `data/casos.json` (20–30 casos fictícios) | id, data, área, tipo_demanda, **polo_assistido**, partes, fatos, documentos_apresentados, orientacao_aplicada (id+versão), desfecho, status |
| B. Orientações internas do DJ | `data/orientacoes/*.md` com cabeçalho YAML | id, versão, **vigente_desde / revogada_em**, área, tipo_demanda, polo, documentos_obrigatorios, perguntas_obrigatorias, proximos_passos, gatilhos_revisao |
| C. (opcional) Cadastro de partes | `data/partes.json` | id, nome fictício, casos e papel em cada um → conflito de interesses |

**Regra de vínculo:**
`relato → (área, tipo_demanda, polo_assistido) → orientação VIGENTE na data da triagem → checklist`
`relato → mesmos campos + similaridade de texto → casos anteriores (que citam qual orientação foi aplicada)`

## 4. Fluxo (slide 3)

```
Relato do assistido (texto)
        │
        ▼
[1] Extração de campos ── Claude (Bedrock), saída estruturada
        │
        ▼
[2] Camada de contexto (código, determinística)
     ├─ Busca casos: filtro (área/tipo/polo) + embeddings (Titan/Cohere)
     ├─ Orientação vigente: filtra por vigência na data
     ├─ Lacunas: documentos/perguntas obrigatórios − informados
     └─ Gatilhos de revisão: urgência, campo crítico ausente, conflito, baixa similaridade
        │  → "pacote de contexto" com IDs e trechos
        ▼
[3] Claude redige a orientação usando só o pacote (tool use / MCP)
        │
        ▼
[4] Tela: casos semelhantes · checklist · próximos passos · fontes · selo de revisão
```

Regra de ouro: **regras decidem, a IA redige.** As lacunas e a revisão vêm do código, então os testes são reproduzíveis.

## 5. Escopo do MVP

| Dentro (hoje) | Fora (limitação declarada) |
|---|---|
| 1 área: Locação (lados inquilino e locador) | Outras áreas (Família, Trabalhista) só como casos de distração na base |
| 20–30 casos fictícios + 3–4 orientações com versões | Dados reais de assistidos |
| Busca, checklist, próximos passos, fontes, selo de revisão | Geração de petição completa |
| Antes/depois quando uma entrada muda | Login, perfis reais, integração com sistemas do DJ |

## 6. Telas (a partir do mockup)

1. **Nova demanda**: relato + área opcional + **"O assistido é: inquilino / locador"**.
2. **Resultados**: casos semelhantes com % e chips "coincide: polo, tipo · diverge: garantia".
3. **Orientação recomendada**: semáforo (verde/amarelo/vermelho), checklist (✔ informado / ✖ faltando), perguntas a fazer, próximos passos, **Fontes** (abre o trecho), orientação + versão + vigência.
4. **Busca atualizada**: diff antes/depois, cada linha com a fonte que a causou.
5. **Histórico**: status de triagem (Aguardando documentos, Em revisão, Encaminhado).
Selo fixo: "Dados fictícios — apoio à triagem, não é parecer".

## 7. Roteiro da demo (4 min)

| Tempo | O que mostrar |
|---|---|
| 0:00–0:45 | Dor e solução (slides 1–2) |
| 0:45–1:00 | Fluxo (slide 3) |
| 1:00–2:00 | **Rodada 1**: inquilino com notificação extrajudicial. Mostrar casos, checklist, abrir uma fonte |
| 2:00–2:50 | **Rodada 2**: mudar para "já recebeu citação judicial". Esperado: urgência + revisão humana obrigatória. Mostrar o diff e a fonte do gatilho |
| 2:50–3:30 | **Rodada 3** (se der tempo): publicar orientação v3 → só o checklist muda; v2 aparece como revogada |
| 3:30–4:00 | Evidência (tabela esperado × observado) + 1 limitação real |

## 8. Tabela de evidências (preencher durante os testes)

| Rodada | Entrada | Esperado | Observado | Fonte | Simulado? |
|---|---|---|---|---|---|
| 1 | | | | | Sim (dados fictícios) |
| 2 | | | | | |
| 3 | | | | | |

## 9. Divisão da equipe (sugestão para 4 pessoas)

| Papel | Entregas |
|---|---|
| Conteúdo jurídico | Orientações fictícias (versões), 20–30 casos, validar lógica de locação inquilino × locador, gatilhos de revisão |
| Camada de contexto | Esquema dos dados, busca + regras, pacote de contexto com fontes |
| IA + integração | Bedrock (Claude + embeddings), prompts, tool use/MCP, testes das rodadas |
| Interface + pitch | Telas (Streamlit ou React do mockup), slides, vídeo de backup |

## 10. Cronograma sugerido (ajustar ao horário do evento)

| Bloco | Meta |
|---|---|
| H0–H1 | Fechar decisões (seção 11), esquema de dados, primeiras orientações |
| H1–H3 | Base fictícia pronta; camada de busca + regras rodando no terminal |
| H3–H4 | Claude integrado; rodadas 1 e 2 funcionando de ponta a ponta |
| H4–H5 | Interface; rodada 3; preencher tabela de evidências |
| H5–H6 | Slides, ensaio cronometrado, gravar vídeo de backup |

## 11. Decisões em aberto

1. Lado principal da demo: **inquilino** (mais realista para o DJ) ou locador?
2. Interface: **Streamlit** (rápido) ou o React do mockup?
3. Camada: código próprio (recomendado) ou Bedrock Knowledge Base gerenciada?
4. Quem do grupo valida o conteúdo jurídico?
5. Prazo final de entrega do evento?
