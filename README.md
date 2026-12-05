# Eleven_Brain

Cérebro de conhecimento para apoiar a triagem de novos casos do Departamento Jurídico XI de Agosto (BLIS II).

Liga **atendimentos anteriores** e **orientações internas versionadas** do DJ a uma IA (Claude via Amazon Bedrock). Para cada nova demanda mostra casos semelhantes, a orientação vigente, documentos e perguntas que faltam, próximos passos e **quando é obrigatória a revisão humana** — sempre com a fonte de cada sugestão. Base: 58 sentenças públicas do TJSP em que o DJ atuou (resumidas por IA, partes anonimizadas) + 15 casos fictícios de demonstração. As orientações internas são fictícias.

- Estrutura da ideia: [docs/IDEIA.md](docs/IDEIA.md)
- Plano de estruturação: [docs/PLANO.md](docs/PLANO.md)

## Arquitetura (AWS us-east-1)

```
CloudFront ─┬─ /*      → S3 (front React)
            └─ /api/*  → Lambda (Python) ─┬─ Bedrock: Claude Haiku 4.5 (extração), Claude Sonnet 4.6 (redação), Cohere multilingual (embeddings)
                                         └─ DynamoDB (histórico de triagens e estado das orientações)
Dados: backend/app/data/ (casos.json, orientacoes.json, partes.json, documentos.json)
```

Fluxo: relato → extração de campos (IA) → **camada de regras** (orientação vigente na data, checklist, lacunas, gatilhos de revisão, conflito de interesses) + busca de casos (filtros + embeddings) → IA redige usando só o pacote de contexto, citando fontes (fontes não permitidas são descartadas).

## Gestão e permissões

Aba **Gestão**: colaboradores, perfis (Administrador, Supervisor (juiz/orientador), Analista de processos, Estagiário, Visualizador ou novos) e permissões: visualizar, criar triagem, aprovar revisão, publicar orientação, gerir usuários. A API aplica as permissões pelo cabeçalho `x-usuario` (login simulado pelo seletor no rodapé do menu).

## Atualizar a base pública

```bash
python -m backend.scripts.coletar_tjsp 2      # amostra da consulta pública de sentenças do TJSP (texto bruto fica fora do git)
python -m backend.scripts.estruturar_tjsp     # Claude estrutura e anonimiza -> backend/app/data/casos_publicos.json
python -m backend.scripts.build_embeddings
```

## Rodar localmente

```bash
# credenciais AWS no ambiente (nunca commitar)
pip install boto3
python -m backend.local_server          # API em http://localhost:8787/api
cd frontend && npm install && npm run dev   # http://localhost:5173 (proxy /api)
```

## Deploy

```bash
python infra/deploy.py   # cria/atualiza DynamoDB, IAM, Lambda, S3 e CloudFront; imprime a URL
```

Depois de mudar `casos.json`, recalcule os embeddings: `python -m backend.scripts.build_embeddings`.

## Roteiro da demo e evidências

`python -m backend.scripts.rodadas https://<url-do-app>/api` roda as 4 rodadas e imprime a tabela:

| Rodada | Entrada | Esperado |
|---|---|---|
| 1 | Inquilina com notificação extrajudicial | Semáforo amarelo, OI-LOC-INQ v2, documentos faltando |
| 2 | + "oficial de justiça entregou a citação" | Vermelho, alerta de revisão no mesmo dia, passo de contestação/purgação |
| 3 | Publicar OI-LOC-INQ v3 (Base de conhecimento → Publicar) | Só o checklist muda; v2 aparece revogada |
| 4 | Locador é "Carlos Menezes" (já assistido no caso #4512) | Bloqueio por conflito de interesses |

Na interface: **Base de conhecimento → Restaurar estado da demo** volta a v2 como vigente.
