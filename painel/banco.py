"""Guarda até onde cada visitante foi. Um arquivo SQLite, sem nome, data de nascimento nem contato."""
import json, os, pathlib, sqlite3, statistics, threading, time
from contextlib import contextmanager

AQUI = pathlib.Path(__file__).parent
ETAPAS = json.loads((AQUI / "etapas.json").read_text(encoding="utf-8"))
ORDEM = {e["cod"]: i for i, e in enumerate(ETAPAS)}
POR_COD = {e["cod"]: e for e in ETAPAS}
DIR = pathlib.Path(os.environ.get("DIR_DADOS", AQUI.parent / "dados"))
GUARDA_DIAS = int(os.environ.get("RETENCAO_DIAS", "180"))
ORIG = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "src", "sck")
_trava = threading.Lock()


@contextmanager
def abre():
    c = sqlite3.connect(DIR / "funil.db", timeout=10)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def prepara():
    DIR.mkdir(parents=True, exist_ok=True)
    with abre() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(f"""
        CREATE TABLE IF NOT EXISTS visitantes(aid TEXT PRIMARY KEY, primeiro REAL, ultimo REAL, area TEXT DEFAULT '', disp TEXT,
          bot INT DEFAULT 0, teste INT DEFAULT 0, {",".join(k + " TEXT DEFAULT ''" for k in ORIG)});
        CREATE INDEX IF NOT EXISTS i_primeiro ON visitantes(primeiro);
        CREATE TABLE IF NOT EXISTS passos(aid TEXT, cod TEXT, ts REAL, PRIMARY KEY(aid, cod)) WITHOUT ROWID;""")
        if GUARDA_DIAS > 0:
            lim = time.time() - GUARDA_DIAS * 86400
            c.execute("DELETE FROM passos WHERE aid IN (SELECT aid FROM visitantes WHERE ultimo<?)", (lim,))
            c.execute("DELETE FROM visitantes WHERE ultimo<?", (lim,))


def grava(aid, eventos, area, origem, disp, bot, teste):
    """eventos: [(cod, ts, pulso)]. A primeira vez em cada etapa é a que vale."""
    agora = time.time()
    ini = min([t for _, t, _ in eventos] or [agora])
    with _trava, abre() as c:
        c.execute(f"INSERT OR IGNORE INTO visitantes(aid,primeiro,ultimo,disp,bot,teste,{','.join(ORIG)}) VALUES(?,?,?,?,?,?{',?' * len(ORIG)})",
                  (aid, ini, agora, disp, bot, teste, *[origem.get(k, "") for k in ORIG]))
        c.execute("UPDATE visitantes SET ultimo=?, area=CASE WHEN ?<>'' THEN ? ELSE area END, teste=MAX(teste,?) WHERE aid=?",
                  (agora, area, area, teste, aid))
        c.executemany("INSERT OR IGNORE INTO passos VALUES(?,?,?)", [(aid, cod, t) for cod, t, p in eventos if not p])


def le(de, ate, bots=False, testes=False):
    """Visitantes que CHEGARAM no período (segundos), cada um com suas etapas."""
    filtro = "v.primeiro>=? AND v.primeiro<?" + ("" if bots else " AND v.bot=0") + ("" if testes else " AND v.teste=0")
    with abre() as c:
        vs = {r["aid"]: {**dict(r), "passos": {}} for r in c.execute(f"SELECT * FROM visitantes v WHERE {filtro} ORDER BY primeiro DESC", (de, ate))}
        for r in c.execute(f"SELECT p.* FROM passos p JOIN visitantes v USING(aid) WHERE {filtro}", (de, ate)):
            if r["aid"] in vs and r["cod"] in ORDEM:
                vs[r["aid"]]["passos"][r["cod"]] = r["ts"]
    agora = time.time()
    for v in vs.values():
        v["max"] = max((ORDEM[c] for c in v["passos"]), default=0)
        v["parou"] = ETAPAS[v["max"]]
        v["vivo"] = agora - v["ultimo"] < 90
        v["clicou"] = "checkout" in v["passos"]
        v["oferta"] = "oferta" in v["passos"] or v["clicou"]
    return list(vs.values())


def mediana(l):
    return statistics.median(l) if l else None


def funil(vs):
    """Etapa comum conta quem chegou nela ou passou dela; as marcadas como exatas (vídeo, clique) só contam quem fez."""
    tempos = {e["cod"]: [] for e in ETAPAS}
    ate = {e["cod"]: [] for e in ETAPAS}
    for v in vs:
        s = sorted(v["passos"].items(), key=lambda x: (x[1], ORDEM[x[0]]))
        for (c, t), (_, t2) in zip(s, s[1:]):
            if 0 <= t2 - t < 1800:
                tempos[c].append(t2 - t)
        for c, t in s:
            if t - v["primeiro"] < 7200:
                ate[c].append(max(0, t - v["primeiro"]))
    out, ant = [], None
    for i, e in enumerate(ETAPAS):
        n = sum(1 for v in vs if (e["cod"] in v["passos"] if e["exato"] else v["max"] >= i))
        if e["cod"] == "oferta":
            n = sum(1 for v in vs if v["oferta"])
        out.append({**e, "n": n, "pct": pct(n, len(vs)), "parou": sum(1 for v in vs if v["max"] == i and not v["vivo"]),
                    "queda": None if ant is None or e["exato"] else ant - n, "tempo": mediana(tempos[e["cod"]]), "ate": mediana(ate[e["cod"]])})
        if not e["exato"]:
            ant = n
    return out


def pct(a, b):
    return round(a * 100 / b, 1) if b >= 20 else None
