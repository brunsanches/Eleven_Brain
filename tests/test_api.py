import json

import pytest
from fastapi.testclient import TestClient

from app import ai_provider
from app.main import app, reset_login_throttling
from app.seed_data import DEMO_DEMANDA, DEMO_MINUTA


@pytest.fixture(autouse=True)
def reset_limiters():
    ai_provider.reset_ai_quota()
    reset_login_throttling()
    yield
    ai_provider.reset_ai_quota()
    reset_login_throttling()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "eleven_brain.db"))
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    with TestClient(app) as test_client:
        login = test_client.post("/api/login", json={"usuario": "ESTAGIARIO1", "senha": "DJXI"})
        assert login.status_code == 200
        yield test_client


def _demo(client):
    return client.get("/api/demo").json()


def test_ai_quota_sliding_window_is_scoped_by_key(monkeypatch):
    monkeypatch.setenv("AI_RATE_LIMIT", "2")
    monkeypatch.setenv("AI_RATE_WINDOW_S", "600")
    assert ai_provider.consume_ai_quota("session-a") is True
    assert ai_provider.consume_ai_quota("session-a") is True
    assert ai_provider.consume_ai_quota("session-a") is False
    assert ai_provider.consume_ai_quota("session-b") is True


def test_demo_retrieval_freshness_and_exclusion(client):
    demo = _demo(client)
    initial = client.post("/api/contexto", json={"demanda": demo["demanda"]}).json()
    comparable = {
        item["caso"]["id"]: item["caso"]["resultado"]
        for item in initial["casos_semelhantes"]
        if item["caso"]["id"] in {"DJ-SINT-0001", "DJ-SINT-0003", "DJ-SINT-0005"}
    }
    assert comparable == {
        "DJ-SINT-0001": "Favorável",
        "DJ-SINT-0003": "Favorável",
        "DJ-SINT-0005": "Acordo",
    }
    assert initial["estatistica_comparavel"]["concluidos_com_resultado"] == 3
    assert not any(alert["tipo"] in {"amostra_pequena", "conflito_resultados"} for alert in initial["alertas"])
    assert "ORI-SINT-LOC-02" in {item["id"] for item in initial["orientacoes"]}
    old = client.get("/api/orientacoes/ORI-SINT-LOC-02-V1").json()
    assert old["vigente"] == 0
    assert "termo_vistoria_saida" not in old["documentos_exigidos"]

    excluded = client.post(
        "/api/contexto",
        json={"demanda": demo["demanda"], "excluir_caso_id": "DJ-SINT-0001"},
    ).json()
    assert "DJ-SINT-0001" not in {item["caso"]["id"] for item in excluded["casos_semelhantes"]}

    changed = dict(demo["demanda"])
    changed["fatos"] = changed["fatos"] + ["locador_alega_danos"]
    new_context = client.post("/api/contexto", json={"demanda": changed}).json()
    assert {"amostra_pequena", "conflito_resultados", "registro_inconsistente"}.issubset(
        {alert["tipo"] for alert in new_context["alertas"]}
    )
    assert "ORI-SINT-LOC-03" in {item["id"] for item in new_context["orientacoes"]}
    changed["documentos_apresentados"] = changed["documentos_apresentados"] + ["termo_vistoria_saida"]
    changed["documentos_pendentes"] = []
    generated = client.post("/api/orientacao", json={"demanda": changed}).json()
    assert not any("Termo de vistoria de saída" in item["texto"] and item["texto"].startswith("Solicitar:")
                   for item in generated["documentos_a_solicitar"])


def test_case_search_is_accent_insensitive_and_supports_filters(client):
    results = client.get("/api/casos", params={"q": "caucao", "area": "Locação"}).json()
    assert results["total"] > 0
    assert all(case["area"] == "Locação" for case in results["casos"])
    no_result = client.get("/api/casos", params={"resultado": "sem_resultado"}).json()
    assert no_result["total"] > 0
    assert all(case["resultado"] is None for case in no_result["casos"])


def test_create_and_update_case_rebuild_relations(client):
    payload = {
        "area": "Locação", "tipo_demanda": "Devolução de caução",
        "resumo_fatos": "Assistida fictícia relata caução não devolvida após desocupação.",
        "questao_juridica": "Análise da caução",
        "encaminhamento": "Organizar comprovantes.", "situacao": "Em triagem",
        "resultado": None, "fatos": ["nao_devolucao_caucao"],
        "documentos_apresentados": ["contrato_locacao"], "documentos_pendentes": [],
    }
    created = client.post("/api/casos", json=payload)
    assert created.status_code == 200
    case = created.json()
    assert case["id"].startswith("DJ-SINT-")
    assert any(relation["relacao"] == "fato é semelhante a outro caso" for relation in case["relacoes"])
    assert any(relation["relacao"] == "documento pertence ao caso" for relation in case["relacoes"])
    payload["fatos"] = ["imovel_desocupado"]
    payload["documentos_pendentes"] = ["termo_vistoria_saida"]
    updated = client.put(f"/api/casos/{case['id']}", json=payload)
    assert updated.status_code == 200
    assert [item["chave"] for item in updated.json()["fatos"]] == ["imovel_desocupado"]
    assert any(item["chave"] == "termo_vistoria_saida" for item in updated.json()["documentos"])


def test_indicators_exclusions_small_sample_and_consumption_percentages(client):
    work = client.get("/api/indicadores", params={"area": "Trabalho"}).json()
    assert work["percentuais"] is None
    assert work["mensagem"] == "Amostra insuficiente: os dados não permitem uma estimativa confiável"
    assert work["excluidos"]["indeterminado"] == 1
    assert work["denominador"] == 1

    consumption = client.get(
        "/api/indicadores", params={"area": "Consumo", "tipo": "Negativação indevida"},
    ).json()
    assert consumption["amostra_suficiente"] is True
    assert consumption["percentuais"] is not None
    assert consumption["contagens"]["Acordo"] == 1
    assert consumption["denominador"] == sum(consumption["contagens"].values())


def test_orientation_and_minute_items_always_have_sources_and_minute_flags(client):
    demo = _demo(client)
    response = client.post("/api/orientacao", json={"demanda": demo["demanda"]}).json()
    for category in (
        "informacoes_a_confirmar", "documentos_a_solicitar", "proximos_passos", "observacoes",
    ):
        assert all(item["fontes"] for item in response[category])
    reviewed = client.post(
        "/api/revisar-minuta",
        json={"demanda": demo["demanda"], "minuta": demo["minuta"]},
    ).json()
    assert all(item["fontes"] for item in reviewed["apontamentos"])
    texts = [item["texto"] for item in reviewed["apontamentos"]]
    assert any("valor da causa" in text for text in texts)
    assert any("gratuidade da justiça" in text for text in texts)
    assert any("valores em reais divergem" in text for text in texts)
    assert any("registrado como pendente" in text for text in texts)


def test_ai_validation_drops_unknown_sources_and_fallbacks_on_exception(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "bedrock")

    def valid_response(system, user):
        return {"output": {"message": {"content": [{
            "text": json.dumps({
                "informacoes_a_confirmar": [
                    {"texto": "Fonte válida", "fontes": ["ORI-SINT-GER-01"], "confianca": "sustentado"},
                    {"texto": "Fonte inventada", "fontes": ["DJ-SINT-9999"], "confianca": "parcial"},
                ],
                "documentos_a_solicitar": [],
                "proximos_passos": [],
                "observacoes": [],
            }),
        }]}}}

    monkeypatch.setattr(ai_provider, "converse", valid_response)
    demo = _demo(client)
    response = client.post("/api/orientacao", json={"demanda": demo["demanda"]}).json()
    assert response["modo"] == "ia"
    assert [item["texto"] for item in response["informacoes_a_confirmar"]] == ["Fonte válida"]
    assert response["informacoes_a_confirmar"][0]["fontes"][0]["id"] == "ORI-SINT-GER-01"

    def failure(system, user):
        raise RuntimeError("Bedrock indisponível")

    monkeypatch.setattr(ai_provider, "converse", failure)
    fallback = client.post("/api/orientacao", json={"demanda": demo["demanda"]}).json()
    assert fallback["modo"] == "demonstracao"
    assert fallback["falha_ia"] == "Bedrock indisponível"


def test_orientation_quota_falls_back_without_calling_bedrock(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "bedrock")
    monkeypatch.setenv("AI_RATE_LIMIT", "30")
    calls = []

    def offline(system, user):
        calls.append((system, user))
        raise RuntimeError("offline")

    monkeypatch.setattr(ai_provider, "converse", offline)
    demand = _demo(client)["demanda"]
    fallback = client.post("/api/orientacao", json={"demanda": demand}).json()
    assert fallback["modo"] == "demonstracao"
    assert "offline" in fallback["falha_ia"]

    monkeypatch.setenv("AI_RATE_LIMIT", "0")
    calls_before_quota = len(calls)
    limited = client.post("/api/orientacao", json={"demanda": demand}).json()
    assert limited["modo"] == "demonstracao"
    assert limited["falha_ia"] == ai_provider.AI_QUOTA_MESSAGE
    assert len(calls) == calls_before_quota


def test_simulation_quota_falls_back_without_calling_bedrock(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "bedrock")
    monkeypatch.setenv("AI_RATE_LIMIT", "0")
    calls = []
    monkeypatch.setattr(ai_provider, "converse", lambda *args, **kwargs: calls.append(True))

    response = client.post("/api/casos/DJ-SINT-0001/simulacao", json={"historico": []}).json()
    assert response["modo"] == "demonstracao"
    assert response["falha_ia"] == ai_provider.AI_QUOTA_MESSAGE
    assert calls == []


def test_ai_retries_truncated_max_tokens_response_once(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "bedrock")
    calls = []

    def converse(system, user):
        calls.append(user)
        if len(calls) == 1:
            return {
                "stopReason": "max_tokens",
                "output": {"message": {"content": [{"text": '{"informacoes_a_confirmar":[{"texto":"cortado"'}]}},
            }
        return {
            "stopReason": "end_turn",
            "output": {"message": {"content": [{
                "text": json.dumps({
                    "informacoes_a_confirmar": [{
                        "texto": "Resposta concisa", "fontes": ["ORI-SINT-GER-01"],
                        "confianca": "sustentado",
                    }],
                    "documentos_a_solicitar": [],
                    "proximos_passos": [],
                    "observacoes": [],
                }),
            }]}},
        }

    monkeypatch.setattr(ai_provider, "converse", converse)
    response = client.post("/api/orientacao", json={"demanda": _demo(client)["demanda"]}).json()
    assert response["modo"] == "ia"
    assert [item["texto"] for item in response["informacoes_a_confirmar"]] == ["Resposta concisa"]
    assert len(calls) == 2
    assert calls[1].endswith(ai_provider.RETRY_INSTRUCTION)


def test_demo_is_a_copy_of_seed_payload(client):
    demo = _demo(client)
    assert demo["demanda"] == DEMO_DEMANDA
    assert demo["minuta"] == DEMO_MINUTA


def test_login_is_required_and_logout_ends_session(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "eleven_brain.db"))
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    with TestClient(app) as anonymous:
        assert anonymous.get("/api/status").status_code == 200
        assert anonymous.get("/api/casos").status_code == 401
        assert anonymous.get("/api/me").status_code == 401
        assert anonymous.post("/api/login", json={"usuario": "ESTAGIARIO1", "senha": "errada"}).status_code == 401
        assert anonymous.post("/api/login", json={"usuario": "ESTAGIARIO2", "senha": "DJXI"}).status_code == 401
        logged = anonymous.post("/api/login", json={"usuario": "ESTAGIARIO1", "senha": "DJXI"})
        assert logged.json()["usuario"]["id"] == "ESTAGIARIO1"
        assert anonymous.get("/api/me").json()["usuario"]["id"] == "ESTAGIARIO1"
        assert anonymous.get("/api/casos").status_code == 200
        assert anonymous.post("/api/logout").status_code == 200
        assert anonymous.get("/api/casos").status_code == 401


def test_login_throttles_after_ten_failed_attempts(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "eleven_brain.db"))
    with TestClient(app) as anonymous:
        for _ in range(10):
            assert anonymous.post(
                "/api/login", json={"usuario": "ESTAGIARIO1", "senha": "incorreta"},
            ).status_code == 401
        response = anonymous.post(
            "/api/login", json={"usuario": "ESTAGIARIO1", "senha": "DJXI"},
        )
        assert response.status_code == 429
        assert response.json()["detail"] == "Muitas tentativas de login. Aguarde alguns minutos."


def test_case_responsaveis_are_listed_filtered_and_updated(client):
    users = {item["id"]: item for item in client.get("/api/usuarios").json()["usuarios"]}
    assert users["ESTAGIARIO1"]["pode_entrar"] is True
    assert users["ESTAGIARIO2"]["pode_entrar"] is False

    case = client.get("/api/casos/DJ-SINT-0005").json()
    assert [item["id"] for item in case["responsaveis"]] == ["ESTAGIARIO1", "ESTAGIARIO2"]

    filtered = client.get("/api/casos", params={"responsavel": "ESTAGIARIO2"}).json()
    assert filtered["total"] > 0
    assert all(
        "ESTAGIARIO2" in [item["id"] for item in row["responsaveis"]] for row in filtered["casos"]
    )

    updated = client.put("/api/casos/DJ-SINT-0005/responsaveis", json={"responsaveis": ["ESTAGIARIO3"]}).json()
    assert [item["id"] for item in updated["responsaveis"]] == ["ESTAGIARIO3"]
    assert client.put("/api/casos/DJ-SINT-0005/responsaveis", json={"responsaveis": ["NAO_EXISTE"]}).status_code == 422

    cleared = client.put("/api/casos/DJ-SINT-0005/responsaveis", json={"responsaveis": []}).json()
    assert cleared["responsaveis"] == []
    without = client.get("/api/casos", params={"responsavel": "sem_responsavel"}).json()
    assert "DJ-SINT-0005" in {row["id"] for row in without["casos"]}


def test_judge_simulation_asks_sourced_questions_and_ends(client):
    url = "/api/casos/DJ-SINT-0001/simulacao"
    first = client.post(url, json={"historico": []}).json()
    assert first["modo"] == "demonstracao"
    assert first["perguntas_feitas"] == 1
    message = first["mensagem"]
    assert message["pergunta"] and not message["encerrada"]
    assert {"tipo": "caso", "id": "DJ-SINT-0001", "rotulo": "Caso DJ-SINT-0001"} in message["fontes"]

    history = [
        {"papel": "juiz", "texto": message["pergunta"]},
        {"papel": "estagiario", "texto": "O contrato de locação foi apresentado."},
    ]
    second = client.post(url, json={"historico": history}).json()
    assert second["perguntas_feitas"] == 2
    assert second["mensagem"]["pergunta"] != message["pergunta"]

    ended = client.post(url, json={"historico": history, "encerrar": True}).json()
    assert ended["mensagem"]["encerrada"] is True
    assert ended["mensagem"]["pergunta"] == ""

    assert client.post(url, json={"historico": "x"}).status_code == 422
    assert client.post("/api/casos/NAO-EXISTE/simulacao", json={}).status_code == 404
