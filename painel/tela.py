"""A tela do painel, com o mesmo visual do painel da Bússola."""
import html, pathlib, time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import banco, meta

AQUI = pathlib.Path(__file__).parent
BSB = timezone(timedelta(hours=-3))
CSS = (AQUI / "estilo.css").read_text(encoding="utf-8") + """
.tempo-real{color:#58B982;font-weight:700}.card.bom b{color:#58B982}.pix{font:11.5px ui-monospace,Consolas,monospace;color:var(--sand2);white-space:nowrap}
tr.marco td{background:rgba(229,169,60,.07);font-weight:700}tr.marco .pix{font-weight:400}.bar{min-width:110px}td{vertical-align:middle}.nw{white-space:nowrap}
.sair{background:none;border:1px solid var(--line);color:var(--sand2);border-radius:8px;padding:8px 12px;font:inherit;font-size:12px;cursor:pointer}.sidebar-footer{opacity:1}
.sidebar-btn{text-decoration:none}.resumo{font-size:15px;line-height:1.6;margin:18px 0 0;padding:14px 16px;background:var(--card);border:1px solid var(--line);border-left:3px solid var(--amber);border-radius:12px}
@media(min-width:1100px){.cards{grid-template-columns:repeat(7,1fr)}}
@media(max-width:850px){.sidebar-painel{position:static;flex-wrap:wrap;gap:8px}.sidebar-nav{order:3;width:100%;overflow-x:auto}.sidebar-btn{white-space:nowrap}.sidebar-footer{display:block;border:0;padding:0}.form-filtro-datas{margin-left:0;border-radius:12px;flex-wrap:wrap}.cards{grid-template-columns:repeat(2,1fr)}th,td{padding:9px 10px}}
"""
VISOES = [("funil", "📊", "Funil"), ("pessoas", "👤", "Pessoas"), ("anuncios", "📣", "Anúncios"), ("meta", "🎯", "Pixel da Meta")]
MARCOS = {"capa", "carta", "vsl", "oferta", "checkout"}
FILTROS = {"todos": ("Todas", lambda v: True), "clicou": ("✦ Clicou para comprar", lambda v: v["clicou"]),
           "quase": ("Viu a oferta e não clicou", lambda v: v["oferta"] and not v["clicou"]),
           "carta": ("Recebeu a carta e não abriu a VSL", lambda v: v["parou"]["cod"] == "carta"), "vivo": ("🟢 Ao vivo agora", lambda v: v["vivo"])}
e = lambda x: html.escape(str(x or ""), quote=True)


def tempo(s):
    if s is None:
        return "—"
    s = int(round(s))
    return f"{s}s" if s < 60 else f"{s // 60}min {s % 60:02d}s" if s < 3600 else f"{s // 3600}h {s % 3600 // 60:02d}min"


def porc(p):
    return "—" if p is None else f"{p:.1f}%".replace(".", ",")


def tabela(cab, linhas, marcos=()):
    if not linhas:
        return '<p class="vazio">Ainda sem dados neste período.</p>'
    c = [' class="n"' if h.startswith("#") else "" for h in cab]
    th = "".join(f"<th{k}>{e(h.lstrip('#'))}</th>" for h, k in zip(cab, c))
    tr = "".join(f"<tr{' class=marco' if i in marcos else ''}>" + "".join(f"<td{k}>{x}</td>" for x, k in zip(l, c)) + "</tr>" for i, l in enumerate(linhas))
    return f'<div class="tbl-wrap"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def dia(ts):
    return datetime.fromtimestamp(ts, BSB).strftime("%d/%m %H:%M")


def periodo(q):
    """Devolve (de, ate, nome do atalho), dias no horário de Brasília."""
    hoje = datetime.now(BSB).replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        if q.get("de") and q.get("ate"):
            a, b = (datetime.strptime(q[k], "%Y-%m-%d").replace(tzinfo=BSB) for k in ("de", "ate"))
            if a <= b:
                return a, b, ""
    except ValueError:
        pass
    p = q.get("p", "7")
    if p == "ontem":
        return hoje - timedelta(1), hoje - timedelta(1), p
    n = {"hoje": 0, "7": 6, "30": 29, "90": 89}.get(p, 6)
    return hoje - timedelta(n), hoje, p if p in ("hoje", "30", "90") else "7"


def origem(v):
    return " / ".join(x for x in (v["utm_source"] or v["src"], v["utm_campaign"], v["utm_content"]) if x) or "sem etiqueta"


def pagina(q):
    ver = q.get("ver") if q.get("ver") in {x[0] for x in VISOES} else "funil"
    a, b, atalho = periodo(q)
    bots, testes = q.get("bots") == "1", q.get("testes") == "1"
    vs = banco.le(a.timestamp(), (b + timedelta(1)).timestamp(), bots, testes)
    fixo = {k: q[k] for k in ("p", "de", "ate", "bots", "testes", "f") if q.get(k)}

    def link(**m):
        d = {**fixo, "ver": ver, **m}
        return "/painel?" + e(urlencode({k: x for k, x in d.items() if x}))

    f = banco.funil(vs)
    n = {x["cod"]: x["n"] for x in f}
    total = len(vs)
    vivos = sum(1 for v in vs if v["vivo"])
    p = [f'<h1>Quiz da Bússola</h1><p class="sub">{a:%d/%m/%Y} a {b:%d/%m/%Y} · conta a pessoa no dia em que ela chegou · <span class="tempo-real">atualiza sozinho</span></p><div class="filtros">']
    for k, r in (("hoje", "hoje"), ("ontem", "ontem"), ("7", "7 dias"), ("30", "30 dias"), ("90", "90 dias")):
        p.append(f'<a class="{"on" if atalho == k else ""}" href="{link(p=k, de="", ate="")}">{r}</a>')
    p.append(f'<a class="{"on" if testes else ""}" href="{link(testes="" if testes else "1")}">meus testes</a><a class="{"on" if bots else ""}" href="{link(bots="" if bots else "1")}">robôs</a>')
    esc = "".join(f'<input type="hidden" name="{k}" value="{e(x)}">' for k, x in {**fixo, "ver": ver}.items() if k not in ("p", "de", "ate"))
    p.append(f'<form class="form-filtro-datas" action="/painel">{esc}<label class="lbl-campo">De <input type="date" name="de" value="{a:%Y-%m-%d}"></label><label class="lbl-campo">Até <input type="date" name="ate" value="{b:%Y-%m-%d}"></label><button class="btn-filtrar-datas">Filtrar</button></form></div><div class="cards">')
    for x, r, cl in ((total, "abriram a página", ""), (n["genero"], "começaram o quiz", ""), (n["carta"], "receberam a carta", ""), (n["vsl"], "abriram a VSL", ""), (n["oferta"], "viram a oferta", ""), (n["checkout"], "clicaram para comprar", " bom"), (vivos, "ao vivo agora", "")):
        p.append(f'<div class="card{cl}"><b>{x}</b><span>{r}</span></div>')
    p.append("</div>")
    if 0 < total < 20:
        p.append('<div class="alerta">Menos de 20 pessoas no período. As porcentagens ficam escondidas, porque com pouca gente elas enganam. Os números valem.</div>')

    if ver == "funil":
        perdas = [(f[i]["queda"], ant, f[i]) for i in range(1, len(f)) if f[i]["queda"] for ant in [next(x for x in reversed(f[:i]) if not x["exato"])]]
        if perdas and total >= 20:
            d, de_, para = max(perdas, key=lambda x: x[0])
            clic = banco.pct(n["checkout"], n["oferta"])
            p.append(f'<p class="resumo">Onde mais gente saiu: <b>{e(de_["nome"])}</b>. {d} {"pessoa não seguiu" if d == 1 else "pessoas não seguiram"} para “{e(para["nome"])}”.' + (f' De quem viu a oferta, <b>{porc(clic)}</b> clicou para comprar.' if clic is not None else "") + "</p>")
        p.append("<h2>Até onde as pessoas foram</h2>")
        p.append(tabela(["etapa", "", "#pessoas", "#% do total", "#saíram antes", "#pararam aqui", "tempo na etapa", "tempo até aqui"],
                        [[e(x["nome"]), f'<div class="bar"><i style="width:{x["n"] * 100 / total if total else 0:.1f}%"></i></div>', x["n"], porc(x["pct"]), f'−{x["queda"]}' if x["queda"] else "—", x["parou"] or "—", f'<span class="nw">{tempo(x["tempo"])}</span>', f'<span class="nw">{tempo(x["ate"])}</span>'] for x in f],
                        {i for i, x in enumerate(f) if x["cod"] in MARCOS}))
        p.append('<p class="nota"><b>Pararam aqui:</b> foi a última etapa da pessoa, sem contar quem está na página agora. <b>Tempo:</b> valor do meio, metade levou menos e metade levou mais. As linhas de vídeo contam só quem assistiu até aquele ponto.</p>')
        areas = {}
        for v in vs:
            if v["area"]:
                z = areas.setdefault(v["area"], [0, 0, 0, 0]); z[0] += 1; z[1] += v["max"] >= banco.ORDEM["carta"]; z[2] += v["oferta"]; z[3] += v["clicou"]
        p.append("<h2>Por assunto escolhido</h2>" + tabela(["assunto", "#pessoas", "#receberam a carta", "#viram a oferta", "#clicaram"], [[e(k), *z] for k, z in sorted(areas.items(), key=lambda x: -x[1][0])]))
    elif ver == "pessoas":
        fil = q.get("f") if q.get("f") in FILTROS else "todos"
        p.append('<h2>Uma por uma</h2><div class="filtros-leituras">')
        for k, (r, t) in FILTROS.items():
            p.append(f'<a class="btn-filtro-leituras {"chk" if k in ("clicou", "vivo") else ""} {"on" if k == fil else ""}" href="{link(f=k, pag="")}">{r} <span class="badge-count">{sum(map(t, vs))}</span></a>')
        p.append(f'<a class="btn-exportar-fin" href="/painel/exportar.csv?{e(urlencode({**fixo, "f": fil}))}">Baixar planilha</a></div>')
        sel = [v for v in vs if FILTROS[fil][1](v)]
        pags = max(1, -(-len(sel) // 50))
        pag = min(max(int(q["pag"]) if q.get("pag", "").isdecimal() and len(q["pag"]) < 6 else 1, 1), pags)
        p.append(tabela(["chegou", "pessoa", "foi até", "viu a oferta", "clicou", "assunto", "tempo", "aparelho", "de onde veio"],
                        [[f'<span class="nw">{dia(v["primeiro"])}</span>', f'<span class="pix">{v["aid"][:6]}</span>' + (' <span class="tag-ao-vivo">ao vivo</span>' if v["vivo"] else ""),
                          f'<span class="tag-etapa{" oferta" if v["oferta"] else ""}">{v["max"] + 1}. {e(v["parou"]["nome"])}</span>',
                          "sim" if v["oferta"] else "não", f'<span class="tag-checkout {"sim" if v["clicou"] else "nao"}">{"sim" if v["clicou"] else "não"}</span>',
                          e(v["area"]) or "—", f'<span class="nw">{tempo(max(v["passos"].values(), default=v["primeiro"]) - v["primeiro"])}</span>', e(v["disp"]), e(origem(v))] for v in sel[(pag - 1) * 50:pag * 50]]))
        if pags > 1:
            p.append('<div class="filtros">' + (f'<a href="{link(pag=pag - 1)}">← mais novas</a>' if pag > 1 else "") + f'<span class="nota">página {pag} de {pags}</span>' + (f'<a href="{link(pag=pag + 1)}">mais antigas →</a>' if pag < pags else "") + "</div>")
        p.append('<p class="nota">O quiz não pede WhatsApp nem e-mail, por isso cada pessoa aparece com um código. O nome e a data de nascimento ficam só no aparelho dela.</p>')
    elif ver == "anuncios":
        g = {}
        for v in vs:
            z = g.setdefault((v["utm_source"] or v["src"], v["utm_campaign"], v["utm_medium"], v["utm_content"]), [0] * 5)
            for i, t in enumerate((True, v["max"] >= 1, v["max"] >= banco.ORDEM["carta"], v["oferta"], v["clicou"])):
                z[i] += t
        p.append("<h2>Qual anúncio leva gente até a oferta</h2>" + tabela(["origem", "campanha", "conjunto", "anúncio", "#pessoas", "#começaram", "#carta", "#oferta", "#clicaram", "#% que clicou"],
                 [[e(k[0]) or "sem etiqueta", *[e(x) or "—" for x in k[1:]], *z, porc(banco.pct(z[4], z[0]))] for k, z in sorted(g.items(), key=lambda x: (-x[1][4], -x[1][3], -x[1][0]))[:200]]))
        p.append('<p class="nota">Vem das etiquetas do link do anúncio. No Gerenciador, em “Parâmetros de URL”, usar: <span class="pix" style="white-space:normal;overflow-wrap:anywhere">utm_source=meta&amp;utm_campaign={{campaign.name}}&amp;utm_medium={{adset.name}}&amp;utm_content={{ad.name}}</span></p>')
    else:
        s = meta.estado
        if s["ligado"]:
            p.append(f'<p class="resumo">Envio pelo servidor: <b>ligado</b>. {s["enviados"]} eventos aceitos desde que o servidor subiu, {s["falhas"]} com falha.' + (f' Último erro: {e(s["erro"])}' if s["erro"] else "") + (" <b>Está em modo de teste.</b>" if meta.TESTE else "") + "</p>")
        else:
            p.append('<p class="resumo">Envio pelo servidor: <b>desligado</b>. O pixel do navegador funciona sem ele. Para ligar, o dev coloca a chave <span class="pix">META_TOKEN</span> no servidor.</p>')
        p.append("<h2>Nome de cada etapa no pixel</h2>" + tabela(["etapa", "evento da etapa", "evento padrão da Meta", "#pessoas no painel"],
                 [[e(x["nome"]), f'<span class="pix">{x["meta"] or "—"}</span>', f'<span class="pix">{x["padrao"] or "—"}</span>', x["n"]] for x in f], {i for i, x in enumerate(f) if x["padrao"]}))
        p.append('<p class="nota">Os números daqui e os da Meta nunca batem certinho: a Meta conta visitas e só atribui o que consegue ligar a um anúncio; o painel conta pessoas.</p>')
    nav = "".join(f'<a class="sidebar-btn{" on" if k == ver else ""}" href="{link(ver=k, f="", pag="")}"><span class="sidebar-icon">{i}</span><span>{r}</span></a>' for k, i, r in VISOES)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Painel do quiz</title><style>{CSS}</style></head><body><div class="layout-painel">
<aside class="sidebar-painel"><div class="sidebar-marca"><div class="sidebar-logo">🧭</div><div class="sidebar-marca-texto"><div class="sidebar-titulo">Bússola</div><div class="sidebar-subtitulo">Painel do quiz</div></div></div>
<nav class="sidebar-nav">{nav}</nav><div class="sidebar-footer"><form method="post" action="/painel/sair"><button class="sair">Sair</button></form></div></aside>
<main class="conteudo-painel"><div class="w" id="miolo">{"".join(p)}</div></main></div>
<script>setInterval(async()=>{{if(document.hidden||document.activeElement?.type==="date")return;try{{const r=await fetch(location.href);if(!r.ok)return location.reload();const d=new DOMParser().parseFromString(await r.text(),"text/html").querySelector("#miolo"),m=document.querySelector("#miolo"),x=[...m.querySelectorAll(".tbl-wrap")].map(t=>t.scrollLeft);if(d){{m.innerHTML=d.innerHTML;m.querySelectorAll(".tbl-wrap").forEach((t,i)=>t.scrollLeft=x[i]||0);}}}}catch(_){{}}}},20000)</script></body></html>"""


def planilha(q):
    import csv, io
    a, b, _ = periodo(q)
    vs = banco.le(a.timestamp(), (b + timedelta(1)).timestamp(), q.get("bots") == "1", q.get("testes") == "1")
    t = FILTROS.get(q.get("f"), FILTROS["todos"])[1]
    s = io.StringIO(); w = csv.writer(s, delimiter=";")
    w.writerow(["chegou", "pessoa", "etapa numero", "foi ate", "viu a oferta", "clicou para comprar", "assunto", "aparelho", *banco.ORIG])
    limpo = lambda x: "'" + x if x[:1] in ("=", "+", "-", "@", "\t", "\r") else x
    for v in filter(t, vs):
        w.writerow([dia(v["primeiro"]), v["aid"][:6], v["max"] + 1, v["parou"]["nome"], "sim" if v["oferta"] else "nao", "sim" if v["clicou"] else "nao", limpo(v["area"]), v["disp"], *[limpo(v[k]) for k in banco.ORIG]])
    return "\ufeff" + s.getvalue()
