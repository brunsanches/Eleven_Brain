"""Coleta uma amostra pequena de sentenças públicas (TJSP - Consulta de Julgados de 1º Grau)
que citam o Departamento Jurídico XI de Agosto. Uso: python -m backend.scripts.coletar_tjsp [paginas]"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import http.cookiejar

URL = "https://esaj.tjsp.jus.br/cjpg/pesquisar.do"
OUT = os.path.join(os.path.dirname(__file__), "..", "raw_tjsp.json")


def limpar(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
HDR = {"User-Agent": "Mozilla/5.0 (BLIS II hackathon - pesquisa academica)"}


def pagina(termo, n):
    if n == 1:
        q = urllib.parse.urlencode({"conversationId": "", "dadosConsulta.pesquisaLivre": termo, "dadosConsulta.nuProcesso": ""})
        url = f"{URL}?{q}"
    else:
        url = f"https://esaj.tjsp.jus.br/cjpg/trocarDePagina.do?pagina={n}&conversationId="
    s = OPENER.open(urllib.request.Request(url, headers=HDR), timeout=60).read().decode("utf-8", "ignore")
    out = []
    for bloco in s.split('class="fundocinza1"')[1:]:
        campos = {}
        for rot in ["Classe", "Assunto", "Magistrado", "Comarca", "Foro", "Vara", "Data de Disponibilização"]:
            m = re.search(rot + r":\s*</strong>(.*?)</td>", bloco, re.S)
            if m:
                campos[rot] = limpar(m.group(1))
        proc = re.search(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}", bloco)
        textos = [limpar(x) for x in re.findall(r'<div[^>]*align="justify"[^>]*>(.*?)</div>', bloco, re.S)]
        texto = max(textos, key=len) if textos else limpar(bloco)
        cd = re.search(r"cdProcesso=([A-Z0-9]+)", bloco)
        out.append({"processo": proc.group(0) if proc else None, **campos, "texto": texto[:12000],
                    "cdProcesso": cd.group(1) if cd else None})
    return out


TERMOS = ['"Departamento Jurídico XI de Agosto"', '"XI de Agosto" E despejo', '"XI de Agosto" E alimentos',
          '"XI de Agosto" E usucapião', '"XI de Agosto" E consumidor', '"XI de Agosto" E "dano moral"', '"XI de Agosto" E divórcio']

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    vistos, todos = set(), []
    for termo in TERMOS:
        for p in range(1, n + 1):
            try:
                linhas = pagina(termo, p)
            except Exception as e:
                print("falha", termo, p, e)
                time.sleep(3)
                continue
            for r in linhas:
                if r["processo"] and r["processo"] not in vistos and "XI de Agosto" in r["texto"]:
                    vistos.add(r["processo"])
                    todos.append(dict(r, termo=termo))
            time.sleep(1.5)
        print(termo, len(todos), flush=True)
        json.dump(todos, open(OUT, "w"), ensure_ascii=False, indent=1)
    json.dump(todos, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(len(todos), "sentenças únicas que citam o DJ")
