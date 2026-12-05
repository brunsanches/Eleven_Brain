# ELEVEN BRAIN — contrato interno (backend ↔ frontend)

Todos os dados são SINTÉTICOS. IDs: casos `DJ-SINT-0001`…, orientações `ORI-SINT-LOC-01`…, documentos/fatos/relações com IDs inteiros.

## Layout
```
app/main.py          FastAPI; autenticação e APIs /api/*; serve static/ em /
app/db.py            SQLite (arquivo data/eleven_brain.db; recriado com seed se não existir; env DB_PATH)
app/seed_data.py     casos, fatos, documentos, orientações, minutas sintéticos
app/vocabulario.py   áreas, tipos por área, catálogo de documentos e fatos (chaves controladas)
app/retrieval.py     recuperar_contexto(demanda) -> dict   (RECUPERAÇÃO — sem IA)
app/generation.py    gerar_orientacao(demanda, contexto), revisar_minuta(demanda, minuta, contexto) (GERAÇÃO)
app/ai_provider.py   modo demonstração vs Bedrock (env)
app/simulador.py     Simulador de Juiz (somente leitura)
app/indicators.py    estatísticas descritivas
static/              index.html, styles.css, app.js (frontend, SPA hash-router)
tests/               pytest
```

## Modelo de dados (SQLite)
- `casos(id, area, tipo_demanda, resumo_fatos, questao_juridica, encaminhamento, situacao, resultado NULL, fonte, data_registro 'YYYY-MM-DD', responsavel, sintetico 1)`
  - situacao ∈ `Em triagem | Em análise | Em andamento | Concluído | Arquivado`
  - resultado ∈ `NULL | Favorável | Parcialmente favorável | Desfavorável | Acordo | Indeterminado`
  - fonte ex.: `Law Office (simulado) — export sintético de 2026-11-28`; responsavel ex.: `Estagiário(a) fictício(a) R.M.`
- `fatos(id, caso_id, chave, descricao)` — chave do vocabulário (ex. `nao_devolucao_caucao`) ou `livre`
- `documentos(id, caso_id, chave, nome, status)` — status ∈ `apresentado | pendente`
- `orientacoes(id, titulo, area, tipo_demanda NULL=toda a área, texto, documentos_exigidos JSON[chaves], informacoes_confirmar JSON[str], proximos_passos JSON[str], checklist_peticao JSON[{chave, item, palavras_chave:[str]}], versao, vigente_desde, fonte)`
- `minutas(id, caso_id NULL, texto, criado_em)`
- `relacoes(id, origem_tipo, origem_id, relacao, destino_tipo, destino_id, criado_em)` — relações usadas:
  `documento pertence ao caso`, `fato pertence ao caso`, `orientação se aplica à categoria` (destino_tipo `categoria`, destino_id `Locação/Devolução de caução`), `fato é semelhante a outro caso` (gravada para pares de casos com mesma chave de fato), `resultado foi classificado como` (destino_tipo `resultado`), `minuta pertence ao caso`, `encaminhado para` (destino_tipo `encaminhamento`), `tem_responsavel` (caso → usuário).
  Relações são (re)geradas ao salvar/editar um caso.
- `usuarios(id, nome, senha_hash, ativo)` — senha de login com hash PBKDF2; usuários sem senha são apenas responsáveis.
- `sessoes(token, usuario_id, criado_em)` — sessão de demonstração identificada pelo cookie `eb_sessao`.
- `caso_responsaveis(caso_id, usuario_id)` — atribuições com chave primária composta; relações `tem_responsavel` são mantidas ao atualizar atribuições.

## Objeto `demanda` (entrada da busca/orientação/revisão; pode não estar salva)
```json
{"area":"Locação","tipo_demanda":"Devolução de caução","resumo_fatos":"...","questao_juridica":"...",
 "fatos":["nao_devolucao_caucao","imovel_desocupado"],          // chaves do vocabulário
 "documentos_apresentados":["contrato_locacao","comprovante_caucao"],
 "documentos_pendentes":["termo_vistoria_saida"]}
```

## Endpoints
- `GET /api/status` → `{"modo":"demonstracao"|"ia","provedor":null|"bedrock","modelo":null|"...","aviso":"..."}`
- `GET /api/vocabulario` → `{"areas":[...],"tipos":{"Locação":[...]},"situacoes":[...],"resultados":[...],"documentos":{"Locação":[{"chave","nome"}],...},"fatos":{"Locação":[{"chave","descricao"}],...}}` (documentos/fatos comuns a todas as áreas na chave `"Geral"`)
- `GET /api/painel` → `{"total_casos","em_analise" (situacao ∈ Em triagem/Em análise),"em_andamento","concluidos","recentes":[caso_resumo x5 por data desc],"por_area":{"Locação":n,...},"data_dos_dados"}`; casos recentes incluem `responsaveis`.
- `GET /api/casos?q=&area=&tipo=&situacao=&resultado=&responsavel=` → `{"casos":[caso_resumo],"total"}`; q busca em id, resumo, questão, encaminhamento, nomes de documentos e descrições de fatos (case/acento-insensível). resultado=`sem_resultado` filtra NULL; responsavel aceita id de usuário ou `sem_responsavel`.
  - `caso_resumo` = `{id, area, tipo_demanda, resumo_fatos, situacao, resultado, encaminhamento, data_registro, fonte, responsaveis:[{id,nome}]}`
- `GET /api/casos/{id}` → caso completo: campos + `fatos:[{id,chave,descricao}]`, `documentos:[{id,chave,nome,status}]`, `minutas:[...]`, `relacoes:[...]`, `orientacoes_aplicaveis:[{id,titulo}]`, `responsaveis:[{id,nome}]`.
- `POST /api/casos` (body = campos do caso + `fatos:[chaves]`, `fatos_livres:[str]` opcional, `documentos_apresentados:[chaves]`, `documentos_pendentes:[chaves]`, `responsaveis:[ids]` opcional) → caso completo (id gerado sequencial, fonte `Cadastro no ELEVEN BRAIN (sintético)`, data_registro hoje, sintetico=1). Responsáveis desconhecidos geram 422 `Responsável inválido`.
- `PUT /api/casos/{id}` mesmo body → caso completo; se `responsaveis` estiver ausente, mantém as atribuições atuais; lista vazia remove todas.
- `PUT /api/casos/{id}/responsaveis` body `{"responsaveis":["ESTAGIARIO1"]}` → caso completo; lista vazia remove todas.
- `POST /api/casos/{id}/simulacao` body `{"historico":[{"papel":"juiz"|"estagiario","texto":"..."}],"encerrar":false}`. Mantém apenas as últimas 20 entradas e limita cada texto a 2.000 caracteres. A conversa nunca é persistida e não altera o caso. Retorna modo, falha de IA opcional, aviso educacional, contador (máximo seis perguntas) e mensagem do juiz com pergunta, motivação, referências `{codigo,rotulo}`, fontes e indicador de informação insuficiente/encerramento.
- `POST /api/login` body `{"usuario":"ESTAGIARIO1","senha":"DJXI"}` → `{"usuario":{"id","nome"}}` e cookie `eb_sessao` `HttpOnly`, `SameSite=Lax`, `path=/`; após 10 falhas do mesmo IP em 10 minutos, retorna 429 `Muitas tentativas de login. Aguarde alguns minutos.` até que a janela passe.
- `POST /api/logout` apaga a sessão e limpa o cookie.
- `GET /api/me` → `{"usuario":{"id","nome"}}` ou 401.
- `GET /api/usuarios` → `{"usuarios":[{"id","nome","pode_entrar"}]}`.
- Autenticação de demonstração é exigida para as demais rotas `/api/*`; `/api/login`, `/api/logout`, `/api/me`, `/api/status`, `/` e `/static/*` permanecem públicos. A conta `ESTAGIARIO1` / `DJXI` não é autenticação segura para produção.
- O cookie de sessão não usa `Secure` no MVP HTTP; há somente uma senha de demonstração. A limitação de login é em memória por IP (10 falhas por 10 minutos) e não substitui autenticação ou proteção de produção.
- Com `AI_PROVIDER=bedrock`, cada sessão pode fazer `AI_RATE_LIMIT` chamadas de IA por janela de `AI_RATE_WINDOW_S` segundos (padrões 30 e 600). Ao esgotar a cota, `/api/orientacao`, `/api/revisar-minuta` e `/api/casos/{id}/simulacao` usam as regras determinísticas, retornam `modo="demonstracao"` e informam a mensagem em `falha_ia`; o provedor não é chamado e a resposta não é 429.
- Em `/api/contexto`, `/api/orientacao` e `/api/revisar-minuta`, cada caso semelhante contém `caso.responsaveis:[{id,nome}]`. Responsáveis nunca fazem parte do contexto compacto enviado ao Bedrock.
- `POST /api/casos/{id}/simulacao` usa somente o caso aberto e suas orientações vigentes aplicáveis (sem casos semelhantes). As perguntas e respostas são exclusivamente recebidas no corpo de cada chamada e nunca persistidas.
  - Resposta:
```json
{
  "modo": "ia|demonstracao",
  "falha_ia": null,
  "aviso": "Simulação educacional: o Simulador de Juiz não é juiz, não prevê decisões e não substitui a avaliação de advogado(a) ou supervisor(a).",
  "caso_id": "DJ-SINT-0001",
  "perguntas_feitas": 1,
  "max_perguntas": 6,
  "mensagem": {
    "papel": "juiz",
    "comentario_resposta": null,
    "pergunta": "Pergunta única ou string vazia ao encerrar",
    "motivacao": "Motivo da pergunta",
    "referencias": [{"codigo": "F1", "rotulo": "Fato registrado"}],
    "fontes": [{"tipo": "caso", "id": "DJ-SINT-0001", "rotulo": "Caso DJ-SINT-0001"}],
    "informacao_insuficiente": false,
    "encerrada": false
  }
}
```
  - `historico` aceita papéis `juiz` e `estagiario`; são usados somente os últimos 20 itens e cada `texto` é truncado a 2.000 caracteres. O endpoint é somente leitura; `encerrar=true` ou seis perguntas prévias encerra a rodada. A IA recebe somente fatos, documentos, questão, resumo, encaminhamento, situação/resultado, minutas e orientações aplicáveis; códigos de referência desconhecidos são removidos.
- `GET /api/orientacoes` → lista; `GET /api/orientacoes/{id}` → completa + `casos_relacionados` (ids da mesma categoria).
- `POST /api/contexto` body `{"demanda":{...},"excluir_caso_id":null}` → RECUPERAÇÃO pura:
```json
{"consulta_em":"ISO","demanda":{...},
 "casos_semelhantes":[{"caso":caso_resumo,"pontuacao":7.5,"grupo":"concluido"|"em_andamento",
     "motivos":["Mesma área: Locação","Mesmo tipo de demanda: Devolução de caução","Fatos em comum: Locador não devolveu a caução; Imóvel desocupado","Documentos em comum: Contrato de locação","Termos em comum no resumo: caução, vistoria"],
     "fatos_em_comum":[chave],"documentos_em_comum":[chave],"documentos_pendentes_no_caso":[chave],
     "fonte":"...","inconsistencias":["Situação 'Em andamento' mas resultado 'Acordo' registrado"]}],
 "orientacoes":[{"id","titulo","versao","vigente_desde","fonte","motivo":"Aplica-se à categoria Locação/Devolução de caução"}],
 "alertas":[{"tipo":"amostra_pequena"|"conflito_resultados"|"registro_inconsistente"|"informacao_insuficiente"|"sem_orientacao","mensagem":"...","casos":[ids]}],
 "requer_revisao_humana":true,
 "estatistica_comparavel":{"concluidos_com_resultado":n,"favoravel":n,"parcialmente_favoravel":n,"desfavoravel":n,"acordo":n,"amostra_suficiente":false}}
```
- `POST /api/orientacao` body `{"demanda":{...},"excluir_caso_id":null}` → `{"modo","modelo","contexto":<resposta de /api/contexto>, "informacoes_a_confirmar":[item],"documentos_a_solicitar":[item],"proximos_passos":[item],"observacoes":[item],"aviso":"Sugestões para revisão da equipe; não substituem análise de advogado(a).", "falha_ia":null|"mensagem"}`
  - `item` = `{"texto":"...","fontes":[{"tipo":"orientacao"|"caso","id":"ORI-SINT-LOC-02","rotulo":"Orientação: Caução..."}],"confianca":"sustentado"|"parcial"}` — item sem fonte NÃO é retornado.
- `POST /api/revisar-minuta` body `{"demanda":{...},"minuta":"texto","excluir_caso_id":null}` → `{"modo","modelo","contexto","apontamentos":[{"categoria":"lacuna"|"inconsistencia"|"conferir","texto","trecho":null|"...","fontes":[...]}],"aviso":"Itens para revisão da equipe — não é instrução para protocolar a peça.", "falha_ia":null|"mensagem"}`
- `GET /api/indicadores?area=&tipo=` → 
```json
{"data_dos_dados":"2026-11-28","filtros":{"area":null,"tipo":null},"total_filtrado":n,
 "excluidos":{"em_andamento_ou_sem_resultado":n,"indeterminado":n},"denominador":n,
 "contagens":{"Favorável":n,"Parcialmente favorável":n,"Desfavorável":n,"Acordo":n},
 "percentuais":null|{"Favorável":40.0,...},"amostra_suficiente":bool,"minimo_amostra":5,
 "mensagem":"...", "frequencia_documentos_favoraveis":[{"chave","nome","casos_com_documento":n,"casos_favoraveis":n}]|[],
 "aviso_causalidade":"Frequência não indica causa...","aviso":"Demonstração com dados sintéticos — não representa estatísticas reais do DJ."}
```
