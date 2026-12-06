<div align="center">

<img src="docs/assets/banner.svg" alt="ELEVEN BRAIN — Memória, contexto e apoio à decisão" width="100%">

<a href="#-sobre-o-projeto">
  <img src="https://readme-typing-svg.demolab.com?font=Inter&weight=600&size=22&duration=3200&pause=900&color=6D4AFF&center=true&vCenter=true&width=760&lines=E+se+o+conhecimento+do+DJ+estivesse+vivo%3F;Nascido+em+um+hackathon+na+USP;Busca+casos+semelhantes+e+explica+o+porqu%C3%AA;Aponta+documentos+pendentes+%E2%80%94+sempre+com+fontes;Revisa+minutas+sem+decidir+pelo+advogado;Treina+estagi%C3%A1rios+com+um+juiz+simulado" alt="Frases animadas sobre o ELEVEN BRAIN">
</a>

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/SQLite-local-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Amazon_Bedrock-opcional-FF9900?style=for-the-badge&logo=amazonwebservices&logoColor=white" alt="Amazon Bedrock opcional">
  <img src="https://img.shields.io/badge/pytest-15_testes-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="pytest">
  <img src="https://img.shields.io/badge/dados-100%25_sint%C3%A9ticos-12A47A?style=for-the-badge" alt="Dados 100% sintéticos">
</p>

<p>
  <a href="#-como-tudo-começou">Origem</a> ·
  <a href="#-demonstração">Demonstração</a> ·
  <a href="#-funcionalidades">Funcionalidades</a> ·
  <a href="#-como-funciona">Como funciona</a> ·
  <a href="#-começando">Começando</a> ·
  <a href="#-api">API</a> ·
  <a href="#-testes">Testes</a>
</p>

</div>

---

## 🧠 Sobre o projeto

O **ELEVEN BRAIN** (11BRAIN) é o *Cérebro do DJ*: um hub de conhecimento do **Departamento Jurídico XI de Agosto** que apoia estagiários(as) na **triagem de demandas** e na **revisão de minutas**.

Ele combina o acervo de casos anteriores, orientações internas e uma busca determinística para entregar, em uma única tela, **contexto com fontes verificáveis**. A IA é opcional e entra como camada de redação: toda sugestão é validada pelo servidor e o sistema nunca prevê resultado nem probabilidade de vitória.

> [!IMPORTANT]
> **Protótipo acadêmico.** Todos os registros, pessoas, documentos, orientações e minutas deste repositório são **fictícios e sintéticos**. Não há nomes reais, CPFs nem números reais de processos. A ferramenta **não substitui** a análise de advogados(as) e supervisores(as).

## 💡 Como tudo começou

O ELEVEN BRAIN nasceu em um **hackathon na USP**. A ideia foi atacar um problema real do Departamento Jurídico XI de Agosto: não perder o conhecimento acumulado a cada caso atendido, já que, quando estagiários(as) se formam e saem, vão embora junto o contexto das demandas, os documentos que costumam faltar e as orientações aplicadas.

A pergunta que guiou o time durante a maratona foi: ***"E se o conhecimento do DJ estivesse vivo?"*** Dela saiu o primeiro MVP, construído, publicado na AWS e apresentado no pitch final do hackathon. Este repositório guarda essa versão e a evolução do projeto depois do evento.

## 🎬 Demonstração

<div align="center">
  <img src="docs/assets/demo.gif" alt="Demonstração do ELEVEN BRAIN: painel, nova demanda, casos semelhantes, revisão de minuta, juiz simulado, chat e indicadores" width="92%">
  <br>
  <sub>Prévia acelerada (4×) do vídeo narrado de 1min34s gravado no MVP publicado na AWS.</sub>
</div>

## ✨ Funcionalidades

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>📋 Painel e histórico</h3>
      Acompanhe casos em triagem, em análise, em andamento e concluídos. Filtre por área, situação e responsável.
    </td>
    <td width="50%" valign="top">
      <h3>📝 Nova demanda</h3>
      Cadastre fatos, documentos (apresentados ou pendentes) e responsáveis usando um vocabulário controlado.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>🔎 Casos semelhantes</h3>
      Recuperação determinística com pontuação transparente: cada caso vem com o <b>motivo</b> de ter sido recuperado.
    </td>
    <td valign="top">
      <h3>📎 Orientação com fontes</h3>
      Documentos a solicitar, informações a confirmar e próximos passos, sempre citando o caso ou a orientação de origem.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>✍️ Revisão de minuta</h3>
      Aponta lacunas, divergências de valor e menções a documentos pendentes para a equipe conferir.
    </td>
    <td valign="top">
      <h3>⚖️ Simulador de Juiz</h3>
      Treino educacional: até seis perguntas críticas sobre o caso aberto, somente leitura e sem prever decisões.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>📊 Indicadores descritivos</h3>
      Histórico de resultados e frequência de documentos, com amostra mínima de cinco casos. Nunca chance de êxito.
    </td>
    <td valign="top">
      <h3>☁️ IA opcional na AWS</h3>
      Amazon Bedrock (Claude) no backend, com limite de uso por sessão e fallback automático para o modo por regras.
    </td>
  </tr>
</table>

## ⚙️ Como funciona

```mermaid
flowchart LR
    A([👩‍🎓 Estagiário<br/>cadastra a demanda]) --> B[🔎 Recuperação determinística<br/>sem IA]
    B --> C[(🗂️ Acervo SQLite<br/>casos · fatos · documentos<br/>orientações · relações)]
    C --> B
    B --> D[📎 Contexto com fontes<br/>casos semelhantes · alertas]
    D --> E{IA habilitada?}
    E -- não --> F[🧩 Sugestões por regras]
    E -- sim --> G[🤖 Amazon Bedrock]
    G --> H[🛡️ Validação no servidor<br/>descarta fontes inexistentes]
    F --> I([👩‍⚖️ Revisão humana])
    H --> I
```

<details>
<summary><b>🔢 Pontuação da busca de casos semelhantes</b></summary>

<br>

`POST /api/contexto` executa a recuperação sem IA. O texto é normalizado (minúsculas, sem acentos, sem tokens de até três caracteres e sem stopwords em português). Para cada caso da mesma área:

| Critério | Pontos |
| --- | --- |
| Mesma área | `+2` |
| Mesmo tipo de demanda | `+3` |
| Cada fato compartilhado | `+2` |
| Fato presente só no caso | `−1` |
| Cada documento compartilhado (apresentado ou pendente) | `+0,5` |
| Cada termo compartilhado entre resumo e questão | `+0,5` (máx. `+2`) |

Entram candidatos com pontuação mínima **4**; são retornados até **oito**, ordenados por pontuação e data. Os comparáveis são casos da mesma área e tipo, sem fatos divergentes e com no máximo um fato da demanda ausente; só casos concluídos com resultado definido entram nas contagens.

Os alertas sinalizam amostra pequena, resultados conflitantes, inconsistências de registro, informação insuficiente e ausência de orientação específica. Qualquer alerta pede revisão humana. Resultados anteriores não são previsão nem relação causal.

</details>

<details>
<summary><b>🛡️ Guarda-corpos da geração com IA</b></summary>

<br>

- `POST /api/orientacao` e `POST /api/revisar-minuta` geram primeiro uma **base determinística**.
- Com Bedrock habilitado, a IA pode reescrever ou complementar as sugestões, mas **fontes que não correspondem a ids do contexto recuperado são descartadas** e o rótulo é reconstruído pelo servidor.
- Se uma categoria ficar vazia, os itens determinísticos daquela categoria são mantidos.
- Erros do provedor ou limite de uso atingido retornam ao modo `demonstracao`; o conteúdo dos casos não é registrado em logs.
- Credenciais AWS ficam **somente no backend**, nunca na SPA ou no repositório.

</details>

## 🧱 Stack

| Camada | Tecnologia |
| --- | --- |
| API | Python 3.10+, FastAPI, Uvicorn (documentação OpenAPI em `/docs`) |
| Persistência | `sqlite3` da biblioteca padrão, com seed sintético na primeira requisição |
| Frontend | SPA em HTML, CSS e JavaScript puro, servida em `/` |
| IA (opcional) | Amazon Bedrock via `boto3` (`bedrock-runtime.converse`, temperatura zero) |
| Deploy | Script para EC2 + S3 + IAM + SSM (`deploy/deploy_ec2.py`) |
| Testes | pytest + httpx |

```text
app/
├── main.py          # FastAPI: autenticação e rotas /api/*; serve static/
├── db.py            # SQLite e seed
├── seed_data.py     # casos, orientações e minutas sintéticos
├── vocabulario.py   # áreas, tipos, fatos e documentos controlados
├── retrieval.py     # recuperação de contexto (sem IA)
├── generation.py    # orientação e revisão de minuta
├── ai_provider.py   # modo demonstração × Bedrock, limite de uso
├── simulador.py     # Simulador de Juiz (somente leitura)
└── indicators.py    # estatísticas descritivas
static/              # SPA (index.html, app.js, styles.css)
deploy/              # publicação na AWS (EC2)
docs/                # contrato da API e assets da README
tests/               # pytest
```

## 🚀 Começando

```bash
git clone https://github.com/brunsanches/Eleven_Brain.git
cd Eleven_Brain
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abra <http://127.0.0.1:8000> e entre com a conta de demonstração **`ESTAGIARIO1` / `DJXI`**. A documentação interativa da API fica em <http://127.0.0.1:8000/docs>.

O banco é criado e preenchido com dados de demonstração na primeira requisição, em `data/eleven_brain.db` (ou no caminho de `DB_PATH`). O modo padrão é determinístico e **não exige credenciais nem chamadas externas**.

<details>
<summary><b>🔧 Variáveis de ambiente</b></summary>

<br>

| Variável | Uso |
| --- | --- |
| `DB_PATH` | Caminho do arquivo SQLite (padrão `data/eleven_brain.db`). |
| `AI_PROVIDER=bedrock` | Habilita a geração via Amazon Bedrock. Sem ela, o modo é `demonstracao`. |
| `BEDROCK_MODEL_ID` | Modelo Bedrock; padrão `us.anthropic.claude-sonnet-4-5-20250929-v1:0`. |
| `AWS_REGION` ou `AWS_DEFAULT_REGION` | Região do Bedrock; padrão `us-east-1`. |
| `AI_RATE_LIMIT` | Chamadas de IA permitidas por sessão na janela móvel (padrão `30`). |
| `AI_RATE_WINDOW_S` | Duração da janela móvel, em segundos (padrão `600`). |
| Credenciais AWS padrão | `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_SESSION_TOKEN`, ou role/perfil reconhecidos pelo SDK. |

O SDK usa limite de 4.096 tokens e timeout de leitura de 45 segundos. A integração fica isolada em `app/ai_provider.py`: para adicionar outro provedor, implemente cliente, configuração e parsing ali, preservando a assinatura de `request_suggestions` e a validação de fontes no servidor.

</details>

<details>
<summary><b>☁️ Publicação na AWS (EC2)</b></summary>

<br>

```bash
python deploy/deploy_ec2.py
```

Requer credenciais AWS no ambiente e cria ou atualiza a demonstração: envia o pacote para um bucket S3 privado, configura uma role IAM mínima (pacote + Bedrock), cria um security group com HTTP na porta 80 e inicia uma instância `t3.small` com `AI_PROVIDER=bedrock`. Em instâncias existentes, a atualização é enviada pelo Systems Manager (SSM).

> [!WARNING]
> O script cria recursos e pode gerar custos na conta AWS.

</details>

## 🔐 Login e responsáveis

O login existe **somente para demonstração**. A conta disponível é `ESTAGIARIO1` / `DJXI`; `ESTAGIARIO2`, `ESTAGIARIO3` e `ESTAGIARIO4` podem ser atribuídos a casos, mas não entram no sistema. As senhas usam PBKDF2, as sessões usam cookie `HttpOnly` e `SameSite=Lax`, e o login bloqueia o IP após 10 falhas em 10 minutos.

> [!CAUTION]
> Essa autenticação **não é segura para produção**: há uma única senha de demonstração e o cookie não usa `Secure`, pois o MVP roda por HTTP. Antes de qualquer uso real, substitua o fluxo por SSO USP ou Amazon Cognito e configure HTTPS e controles de acesso.

Casos podem ter um ou mais responsáveis. O histórico filtra por responsável ou por casos sem responsável, e a atribuição aparece na página do caso e no grafo.

## 🔌 API

<details>
<summary><b>Ver rotas principais</b></summary>

<br>

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/api/status` | Modo atual (demonstração ou Bedrock) |
| `POST` | `/api/login` · `/api/logout` | Sessão de demonstração |
| `GET` | `/api/me` · `/api/usuarios` | Usuário logado e responsáveis disponíveis |
| `GET` | `/api/vocabulario` | Áreas, tipos, fatos e documentos controlados |
| `GET` | `/api/painel` | Resumo do painel inicial |
| `GET` · `POST` | `/api/casos` | Lista com filtros e cadastro de casos |
| `GET` · `PUT` | `/api/casos/{id}` | Detalhe e edição de um caso |
| `PUT` | `/api/casos/{id}/responsaveis` | Atribuição de responsáveis |
| `POST` | `/api/casos/{id}/simulacao` | Pergunta do Simulador de Juiz |
| `GET` | `/api/orientacoes` · `/api/orientacoes/{id}` | Orientações internas simuladas |
| `POST` | `/api/contexto` | Recuperação de casos semelhantes (sem IA) |
| `POST` | `/api/orientacao` | Documentos, informações e próximos passos |
| `POST` | `/api/revisar-minuta` | Revisão de minuta |
| `GET` | `/api/indicadores` | Indicadores descritivos |
| `GET` | `/api/demo` | Demanda e minuta da demonstração |

O contrato completo, com o modelo de dados e os formatos de entrada e saída, está em [`docs/CONTRATO_API.md`](docs/CONTRATO_API.md).

</details>

<details>
<summary><b>🗂️ Dados e relações</b></summary>

<br>

- `casos`: demanda sintética, situação, resultado, encaminhamento e origem;
- `fatos` e `documentos`: chaves controladas ligadas a casos; documentos podem estar `apresentado` ou `pendente`;
- `orientacoes`: orientações simuladas com versões, gatilhos factuais, checklists e vigência;
- `minutas`: textos fictícios de demonstração;
- `relacoes`: vínculos entre fatos/documentos e casos, orientações e categorias, resultados, encaminhamentos, minutas e casos que compartilham fatos.

O seed contém **24 casos fictícios**, duas minutas e orientações internas simuladas, identificados como `Law Office (simulado) — export sintético de 2026-11-28`. As relações entre casos que compartilham um fato são reconstruídas a cada cadastro ou edição. Orientações substituídas continuam acessíveis pelo id, mas só as vigentes entram na recuperação. Cadastros novos recebem IDs sequenciais `DJ-SINT-…`.

`GET /api/indicadores` exclui do denominador casos não concluídos, sem resultado ou `Indeterminado`; `Acordo` é uma categoria própria. Percentuais só aparecem com pelo menos cinco casos válidos.

</details>

## 🧭 Roteiro de demonstração

1. Inicie o backend e abra `/api/demo` para carregar a demanda e a minuta fictícias de **devolução de caução**.
2. Consulte `/api/contexto`: veja os casos comparáveis, as orientações vigentes e a amostra inicial.
3. Consulte `/api/orientacao`: confira os documentos pendentes e as referências com fonte identificada.
4. Consulte `/api/revisar-minuta`: observe lacunas de valor da causa/gratuidade, divergência de valor e menção a documento pendente.
5. Aplique `adicionar_fato=locador_alega_danos` e repita a recuperação: a orientação sobre alegação de danos aparece e os comparáveis passam a exigir revisão.
6. Aplique `mover_documento_para_apresentados=termo_vistoria_saida` e repita a orientação: o documento deixa de aparecer como pendente. Compare também `/api/casos` e `/api/indicadores`.

## 🧪 Testes

```bash
pytest
```

## 🤝 Equipe

Projeto criado em um **hackathon na USP** para o **Departamento Jurídico XI de Agosto**.

<a href="https://github.com/brunsanches/Eleven_Brain/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=brunsanches/Eleven_Brain" alt="Contribuidores do ELEVEN BRAIN">
</a>

<div align="center">

<br>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:6d4aff,100:12a47a&height=110&section=footer&text=Mem%C3%B3ria%20%C2%B7%20Contexto%20%C2%B7%20Revis%C3%A3o%20humana&fontSize=22&fontColor=ffffff&animation=twinkling" alt="Rodapé animado" width="100%">

</div>
