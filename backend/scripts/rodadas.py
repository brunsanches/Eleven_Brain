"""Roda as rodadas da demo contra a API e imprime a tabela de evidências.
Uso: python -m backend.scripts.rodadas https://<app>/api   (ou http://localhost:8787/api)"""
import json
import sys
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8787/api"
RELATO = ("Sou inquilina, estou com 3 meses de aluguel atrasado porque perdi o emprego. Recebi uma notificação da imobiliária "
          "dizendo que se eu não pagar em 30 dias vão entrar com ação de despejo. Tenho o contrato escrito e a notificação aqui comigo.")


TOKEN = None


def call(path, body=None):
    h = {"Content-Type": "application/json"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers=h, method="POST" if body is not None else "GET")
    return json.loads(urllib.request.urlopen(req, timeout=90).read())


TOKEN = call("/login", {"usuario": "ADMIN", "senha": "DJXI"})["token"]


def linha(n, entrada, esperado, r, ok):
    obs = f"semáforo {r['semaforo']}; {r['orientacao']['id']} {r['orientacao']['versao']}; alertas {[g['id'] for g in r['gatilhos']]}; faltando {sum(c['status']=='faltando' for c in r['checklist'])}"
    print(f"| {n} | {entrada} | {esperado} | {obs} | {', '.join(r['fontes'][:4])} | {'OK' if ok else 'DIVERGENTE'} |")


call("/orientacoes/resetar", {})
print("| Rodada | Entrada | Esperado | Observado | Fontes | Resultado |\n|---|---|---|---|---|---|")
r1 = call("/triagem", {"relato": RELATO, "area": "Cível"})
linha(1, "Inquilina, notificação extrajudicial", "amarelo, OI-LOC-INQ v2, sem alerta de revisão", r1,
      r1["semaforo"] == "amarelo" and r1["orientacao"]["versao"] == "v2" and not [g for g in r1["gatilhos"] if g["nivel"] != "aviso"])
r2 = call("/triagem", {"relato": RELATO, "area": "Cível", "anterior_id": r1["id"],
                       "informacao_adicional": "Ontem um oficial de justiça me entregou a citação de uma ação de despejo."})
linha(2, "+ citação judicial", "vermelho, alerta G1, passo P4", r2,
      r2["semaforo"] == "vermelho" and any(g["id"] == "G1" for g in r2["gatilhos"]) and any(p["id"] == "P4" for p in r2["proximos_passos"]))
call("/orientacoes/publicar", {"id": "OI-LOC-INQ", "versao": "v3"})
r3 = call("/triagem", {"relato": RELATO, "area": "Cível", "anterior_id": r1["id"], "informacao_adicional": ""})
linha(3, "Publicada orientação v3", "v3 aplicada; só muda o checklist (+ conversas_acordo)", r3,
      r3["orientacao"]["versao"] == "v3" and [m["tipo"] for m in r3["mudancas"]] == ["orientacao", "documento_novo"])
r4 = call("/triagem", {"relato": RELATO + " O dono do imóvel é o Sr. Carlos Menezes.", "area": "Cível"})
linha(4, "Parte contrária já assistida", "vermelho, bloqueio GERAL-1 (conflito)", r4,
      r4["semaforo"] == "vermelho" and r4["gatilhos"][0]["id"] == "GERAL-1")
call("/orientacoes/resetar", {})
