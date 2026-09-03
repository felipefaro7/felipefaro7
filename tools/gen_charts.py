#!/usr/bin/env python3
"""Gera os SVGs de charts/ a partir da API publica do GitHub.

Os graficos do README sao arquivos estaticos hospedados no proprio repo, e nao
cartoes de servico de terceiros -- um deles (github-readme-stats) ja saiu do ar
e deixou o perfil com imagem quebrada. O custo dessa escolha e que os numeros
nao se atualizam sozinhos: rode este script para regerar.

    python tools/gen_charts.py

Requer apenas a biblioteca padrao.
"""
import collections
import datetime as dt
import json
import math
import os
import urllib.request

USER = "felipefaro7"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "charts")

MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif"

THEMES = {
    "light": dict(panel="#F2F6F8", edge="#D8E1E8", ink="#10202B", muted="#5C7383",
                  grid="#E1E9EE", steel="#33566B", steel2="#6E97AD", accent="#C77E1A"),
    "dark": dict(panel="#111C25", edge="#223240", ink="#E6EDF3", muted="#8CA0AE",
                 grid="#1C2A35", steel="#7FA8BE", steel2="#4E7288", accent="#E9A93F"),
}


# ---------------------------------------------------------------- coleta

def api(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gen-charts"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def coletar():
    repos = api("https://api.github.com/users/%s/repos?per_page=100" % USER)
    bytes_por_lang = collections.Counter()
    projetos = []
    vazios = 0
    for r in repos:
        if r["fork"]:
            continue
        langs = api(r["languages_url"])
        total = sum(langs.values())
        bytes_por_lang.update(langs)
        if total == 0:
            vazios += 1
            continue
        projetos.append(dict(nome=r["name"], criado=r["created_at"][:10],
                             lang=r["language"], bytes=total))
    projetos.sort(key=lambda p: p["criado"])
    return bytes_por_lang, projetos, vazios


# ---------------------------------------------------------------- helpers

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def num(n):
    return "{:,}".format(n).replace(",", ".")


def pct(x):
    return ("%.1f%%" % x).replace(".", ",")


def texto(x, y, s, fill, size=11, family=MONO, anchor="start", weight="400"):
    a = ['x="%.1f"' % x, 'y="%.1f"' % y, 'fill="%s"' % fill,
         'font-family="%s"' % family, 'font-size="%s"' % size,
         'font-weight="%s"' % weight]
    if anchor != "start":
        a.append('text-anchor="%s"' % anchor)
    return "  <text %s>%s</text>" % (" ".join(a), esc(s))


def moldura(w, h, t):
    return ('  <rect x="0.5" y="0.5" width="%.1f" height="%.1f" rx="10" '
            'fill="%s" stroke="%s"/>' % (w - 1, h - 1, t["panel"], t["edge"]))


def cabecalho(t, titulo, sub):
    return [texto(24, 34, titulo, t["ink"], 14, SANS, weight="600"),
            texto(24, 52, sub, t["muted"], 10.5)]


def envolver(w, h, corpo):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" role="img">\n%s\n</svg>\n'
            % (w, h, w, h, "\n".join(corpo)))


# ---------------------------------------------------- grafico 1: trajetoria

# Um eixo de data linear nao funciona aqui: os tres repos de 2022 nasceram em
# tres semanas e os tres exercicios de LP2 no mesmo dia, entao os marcadores se
# empilham num eixo de quatro anos. As fases sao a unidade real da historia.
ERAS = [
    ("HTML / CSS", ("HTML", "CSS"), u"primeiros projetos, curso", None),
    ("Java", ("Java",), u"graduação, LP2 na UERJ", None),
    ("Python", ("Python",), u"automação — o que faço hoje",
     u"o resto está em repositório privado"),
]

W1 = 880
COL_X = (24, 316, 608)
COL_W = 248
LINHA = 27
TOPO = 128


def _periodo(gp):
    anos = sorted({p["criado"][:4] for p in gp})
    return anos[0] if len(anos) == 1 else "%s-%s" % (anos[0], anos[-1][2:])


def trajetoria(projetos, vazios, tema):
    t = THEMES[tema]
    grupos = [[p for p in projetos if p["lang"] in langs] for _, langs, _, _ in ERAS]
    maior = max(p["bytes"] for p in projetos)
    h = TOPO + LINHA * max(len(g) for g in grupos) + 60

    o = [moldura(W1, h, t)]
    o += cabecalho(t, u"Trajetória",
                   u"os repositórios públicos por fase; a barra acompanha o volume de código")

    for i, ((rotulo, _, nota, extra), gp) in enumerate(zip(ERAS, grupos)):
        x = COL_X[i]
        atual = i == len(ERAS) - 1
        cor = t["accent"] if atual else (t["steel"] if i == 1 else t["steel2"])

        o.append('  <rect x="%d" y="82" width="%d" height="2" fill="%s"/>' % (x, COL_W, cor))
        o.append(texto(x, 100, rotulo, t["ink"], 11.5, weight="600" if atual else "400"))
        o.append(texto(x + COL_W, 100, _periodo(gp), t["muted"], 10, anchor="end"))
        o.append(texto(x, 116, nota, t["muted"], 9.5))

        for j, p in enumerate(sorted(gp, key=lambda q: -q["bytes"])):
            y = TOPO + LINHA * j + 12
            o.append(texto(x, y, p["nome"], t["ink"] if atual else t["muted"], 9.5))
            o.append(texto(x + COL_W, y, num(p["bytes"]) + " B", t["muted"], 8.5, anchor="end"))
            largura = max(2.0, COL_W * (p["bytes"] / maior))
            o.append('  <rect x="%d" y="%.1f" width="%.1f" height="3" rx="1.5" fill="%s" '
                     'fill-opacity="%s"/>' % (x, y + 6, largura, cor, "1" if atual else "0.75"))

        if extra:
            o.append(texto(x, TOPO + LINHA * len(gp) + 20, extra, t["muted"], 9))

    o.append('  <line x1="24" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>'
             % (h - 38, W1 - 24, h - 38, t["grid"]))
    o.append(texto(24, h - 17, u"Sem repositório público em 2023.", t["muted"], 9.5))
    o.append(texto(W1 - 24, h - 17,
                   u"%d repositórios com código · %d ainda vazios" % (len(projetos), vazios),
                   t["muted"], 9.5, anchor="end"))
    return envolver(W1, h, o)


# ---------------------------------------------------- grafico 2: linguagens

W2 = 880


def linguagens(bytes_por_lang, tema):
    t = THEMES[tema]
    itens = bytes_por_lang.most_common()
    total = sum(v for _, v in itens)
    linha, topo = 34, 94
    h = topo + linha * len(itens) + 54
    o = [moldura(W2, h, t)]
    o += cabecalho(t, "Linguagens", u"bytes de código nos repositórios públicos")

    x0, x1 = 176, W2 - 178
    maior = itens[0][1]
    for i, (lang, v) in enumerate(itens):
        y = topo + linha * i
        atual = lang == "Python"
        cor = t["accent"] if atual else t["steel"]
        largura = max(2.0, (x1 - x0) * (v / maior))
        o.append('  <line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>'
                 % (x0, y + 9, x1, y + 9, t["grid"]))
        o.append('  <rect x="%d" y="%.1f" width="%.1f" height="12" rx="2" fill="%s" '
                 'fill-opacity="%s"/>' % (x0, y - 3, largura, cor, "1" if atual else "0.8"))
        o.append(texto(24, y + 8, lang, t["ink"], 11.5, weight="600" if atual else "400"))
        o.append(texto(W2 - 98, y + 8, pct(100 * v / total),
                       t["ink"] if atual else t["muted"], 11, anchor="end",
                       weight="600" if atual else "400"))
        o.append(texto(W2 - 24, y + 8, num(v) + " B", t["muted"], 10, anchor="end"))

    o.append('  <line x1="24" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>'
             % (h - 42, W2 - 24, h - 42, t["grid"]))
    o.append(texto(24, h - 21,
                   u"O peso de HTML/CSS vem dos projetos de curso de 2021-22. "
                   u"O código recente é Python.", t["muted"], 10))
    o.append(texto(W2 - 24, h - 21, "total " + num(total) + " B", t["muted"], 10, anchor="end"))
    return envolver(W2, h, o)


# ---------------------------------------------------------------- main

def main():
    bytes_por_lang, projetos, vazios = coletar()
    os.makedirs(OUT, exist_ok=True)
    for tema in THEMES:
        gerados = (("trajetoria", trajetoria(projetos, vazios, tema)),
                   ("linguagens", linguagens(bytes_por_lang, tema)))
        for nome, svg in gerados:
            caminho = os.path.join(OUT, "%s-%s.svg" % (nome, tema))
            with open(caminho, "w", encoding="utf-8", newline="\n") as f:
                f.write(svg)
            print("escrito charts/%s-%s.svg  %d bytes" % (nome, tema, len(svg)))


if __name__ == "__main__":
    main()
