# ELEVEN BRAIN — backend

Hub de conhecimento do Departamento Jurídico XI de Agosto para apoiar a triagem e a revisão de minutas por estagiários. O MVP combina consulta de registros, orientações internas simuladas, busca determinística e indicadores descritivos. Não substitui a análise da equipe.

**Todos os registros, pessoas, documentos, orientações e minutas deste repositório são fictícios e sintéticos.** Não há nomes reais, CPFs nem números reais de processos.

## Vídeo de demonstração

[![Demonstração do 11BRAIN](docs/video/11BRAIN_demo_capa.jpg)](docs/video/11BRAIN_demo.mp4)

[Assista ao vídeo narrado (1min34s)](docs/video/11BRAIN_demo.mp4): login, painel, nova demanda, casos semelhantes, documentos e fontes, revisão de minuta, Juíza Têmis, chat com IA e indicadores, gravados no MVP publicado na AWS. Legendas em [`11BRAIN_demo.srt`](docs/video/11BRAIN_demo.srt).

## Stack e execução

O projeto parte sem uma stack anterior. Usa Python 3.10, FastAPI e Uvicorn para uma API pequena com documentação OpenAPI, `sqlite3` da biblioteca padrão para persistência local simples e boto3 somente para a integração Bedrock opcional. O modo padrão é determinístico e não exige credenciais nem chamadas externas.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

O banco é criado e preenchido com dados de demonstração na primeira solicitação. Por padrão fica em `data/eleven_brain.db`; defina `DB_PATH` para usar outro caminho. A interface frontend, quando presente, é servida em `/` e seus arquivos estáticos em `/static`.

### Variáveis de ambiente

| Variável | Uso |
| --- | --- |
| `DB_PATH` | Caminho do arquivo SQLite (padrão `data/eleven_brain.db`). |
| `AI_PROVIDER=bedrock` | Habilita a geração opcional via Amazon Bedrock. Sem essa variável, o modo é `demonstracao`. |
| `BEDROCK_MODEL_ID` | Modelo Bedrock; padrão `us.anthropic.claude-sonnet-4-5-20250929-v1:0`. |
| `AWS_REGION` ou `AWS_DEFAULT_REGION` | Região do Bedrock; padrão `us-east-1`. |
| `AI_RATE_LIMIT` | Chamadas de IA permitidas por sessão na janela móvel (padrão `30`). |
| `AI_RATE_WINDOW_S` | Duração da janela móvel de chamadas de IA, em segundos (padrão `600`). |
| Credenciais AWS padrão | Variáveis `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/`AWS_SESSION_TOKEN` ou role/perfil reconhecidos pelo SDK. |

O SDK usa `bedrock-runtime.converse`, limite de 4.096 tokens, temperatura zero e timeout de leitura de 45 segundos. A integração é isolada em `app/ai_provider.py`. Para adicionar outro provedor, mantenha essa fronteira: implemente cliente, configuração e parsing ali, preservando a assinatura de `request_suggestions` e a validação de fontes no servidor. Credenciais AWS e configuração Bedrock ficam somente no backend; nunca coloque chaves na SPA ou no repositório.

## Login, responsáveis e Simulador de Juiz

O login é somente para demonstração. A conta disponível é `ESTAGIARIO1` / `DJXI`; `ESTAGIARIO2`, `ESTAGIARIO3` e `ESTAGIARIO4` podem ser atribuídos a casos, mas não entram no sistema. As senhas são armazenadas com PBKDF2 e as sessões usam cookie `HttpOnly` e `SameSite=Lax`.

**Essa autenticação não é segura para produção:** há uma única senha de demonstração e o cookie não usa `Secure` porque o MVP roda por HTTP. O login bloqueia o IP após 10 falhas em 10 minutos; isso é apenas uma proteção básica para a demonstração. Substitua o fluxo por SSO USP ou por um provedor como Amazon Cognito antes de qualquer uso real, além de configurar HTTPS e controles de acesso apropriados.

Casos podem ter um ou mais responsáveis selecionados entre os quatro usuários fictícios. O histórico pode ser filtrado por responsável ou por casos sem responsável; a atribuição também aparece na página do caso e no grafo.

O Simulador de Juiz é treinamento educacional, não é juiz, não prevê decisões e não substitui advogado(a) ou supervisor(a). Faz até seis perguntas, usa apenas o caso aberto e orientações internas aplicáveis, é somente leitura e mantém a conversa apenas na memória da SPA. O modo padrão gera perguntas por regras; com Bedrock habilitado, a IA recebe as fontes vinculadas, mas as referências retornadas são filtradas pelo servidor.

Para habilitar IA, configure `AI_PROVIDER=bedrock`, `BEDROCK_MODEL_ID` e credenciais AWS por variáveis de ambiente ou role no backend. Não envie credenciais ou tokens do provedor ao navegador.

## Publicação na AWS (EC2)

`python deploy/deploy_ec2.py` requer credenciais AWS disponíveis no ambiente e cria ou atualiza a demonstração. O script envia o pacote para um bucket S3 privado, configura uma role IAM mínima para acessar o pacote e invocar o Bedrock, cria um security group com acesso HTTP pela porta 80 e inicia uma instância `t3.small`. O serviço roda com `AI_PROVIDER=bedrock`; para uma instância existente, a atualização é enviada pelo Systems Manager (SSM). A chamada pode gerar recursos e custos na conta AWS.

## Dados e relações

O schema segue `docs/CONTRATO_API.md`. As tabelas principais são:

- `casos`: demanda sintética, situação, resultado, encaminhamento e origem;
- `fatos` e `documentos`: chaves controladas do vocabulário ligadas a casos; documentos podem estar `apresentado` ou `pendente`;
- `orientacoes`: orientações simuladas com versões, gatilhos factuais, checklists e estado de vigência;
- `minutas`: textos fictícios de demonstração;
- `relacoes`: vínculos entre fatos/documentos e casos, orientações e categorias, resultados, encaminhamentos, minutas e casos que compartilham fatos.

As relações entre casos que compartilham um fato são geradas no seed e reconstruídas quando um caso é criado ou editado. Orientações substituídas continuam acessíveis pelo id, mas somente as vigentes entram na recuperação. A orientação geral se aplica a todas as áreas. Os cadastros novos recebem IDs sequenciais `DJ-SINT-…` e a fonte `Cadastro no ELEVEN BRAIN (sintético)`.

O seed contém 24 casos fictícios, duas minutas e orientações internas simuladas; os dados de origem são identificados como `Law Office (simulado) — export sintético de 2026-11-28`. A demanda e a minuta da demonstração estão disponíveis em `GET /api/demo`.

## Busca e geração

`POST /api/contexto` executa a recuperação sem IA. A normalização textual converte para minúsculas, remove acentos, descarta tokens com até três caracteres e stopwords em português. Para cada caso da mesma área, a pontuação é:

- mesma área: `+2`;
- mesmo tipo de demanda: `+3`;
- cada fato compartilhado: `+2`; fato presente só no caso: `−1`;
- cada documento compartilhado, apresentado ou pendente: `+0,5`;
- cada termo compartilhado entre resumo e questão: `+0,5`, limitado a `+2`.

Só entram candidatos da mesma área com pontuação mínima 4; são retornados até oito, ordenados por pontuação e data mais recente. O contexto também informa motivos, documentos pendentes e inconsistências de registro. Os comparáveis são casos da mesma área e tipo, sem fatos divergentes e com no máximo um fato da demanda ausente; apenas casos concluídos com resultado definido entram nas contagens comparáveis.

Os alertas apontam amostra comparável pequena, resultados conflitantes, inconsistências, informações insuficientes e ausência de orientação específica. Qualquer alerta pede revisão humana. Resultados anteriores não são previsão nem relação causal.

`POST /api/orientacao` e `POST /api/revisar-minuta` geram primeiro uma base determinística. Com Bedrock habilitado, a IA pode reescrever ou complementar sugestões, mas cada item passa por validação: fontes que não correspondem a ids do contexto recuperado são descartadas e o rótulo é reconstruído pelo servidor. Se uma categoria ficar vazia, os itens determinísticos daquela categoria são mantidos. Erros do provedor retornam o modo `demonstracao` e `falha_ia`; conteúdo de casos não é registrado em logs.

## Indicadores e limites

`GET /api/indicadores` apresenta contagens descritivas. Casos não concluídos ou sem resultado e registros `Indeterminado` ficam fora do denominador; `Acordo` é uma categoria própria. Percentuais e frequências documentais só aparecem com pelo menos cinco casos válidos; abaixo disso, os percentuais são `null`. A frequência de documentos contabiliza presença nos casos, mas não explica resultados nem estima chance de êxito. Todos os dados são sintéticos e não representam estatísticas reais do DJ.

## Roteiro de demonstração (6 passos)

1. Inicie o backend e abra `/api/demo` para carregar a demanda e a minuta fictícias de devolução de caução.
2. Consulte `/api/contexto` com a demanda: veja os casos comparáveis, orientações vigentes e a amostra inicial.
3. Consulte `/api/orientacao`: confira solicitações de documentos pendentes e referências com fonte identificada.
4. Consulte `/api/revisar-minuta`: observe lacunas de valor da causa/gratuidade, divergência de valor e menção a documento pendente.
5. Aplique a alteração `adicionar_fato=locador_alega_danos` e repita a recuperação: a orientação de alegação de danos aparece e os registros comparáveis passam a exigir revisão por conflito/amostra pequena.
6. Aplique `mover_documento_para_apresentados=termo_vistoria_saida` e repita a orientação: a solicitação desse documento deixa de aparecer como pendente; compare também filtros e indicadores em `/api/casos` e `/api/indicadores`.

## Testes

Com o ambiente virtual ativado:

```bash
pytest
```
