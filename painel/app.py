"""Quiz da Bússola: entrega o site, recebe as etapas e mostra o painel em /painel."""
import asyncio, hashlib, hmac, json, logging, os, pathlib, re, time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

import banco, meta, tela

AQUI = pathlib.Path(__file__).parent
SITE = pathlib.Path(os.environ.get("DIR_SITE", AQUI.parent / "site"))
USUARIO = os.environ.get("PAINEL_USUARIO", "crassus").strip()
SENHA = os.environ.get("PAINEL_SENHA", "").strip()
FRACA = len(SENHA) < 10
CHAVE = hashlib.sha256(b"painel-quiz:" + SENHA.encode()).digest()
COOKIE, VALE = "quiz_painel", 7 * 86400
SEGURO = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}
BOT = re.compile(r"bot|crawl|spider|preview|facebookexternalhit|whatsapp/|slackbot|python-|curl|wget|headlesschrome|lighthouse|pingdom", re.I)
AREAS = {"Dinheiro", "Trabalho", "Relacionamento", "Família", "Corpo e rotina", "Direção"}
log = logging.getLogger("quiz")
_ritmo, _erros = defaultdict(deque), defaultdict(deque)


@asynccontextmanager
async def vida(_):
    banco.prepara()
    meta.liga()
    if FRACA:
        log.warning("PAINEL_SENHA ausente ou com menos de 10 letras: o painel fica fechado. O quiz funciona normal.")
    yield


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=vida)


def cabe(mapa, ip, maximo, janela):
    """Limite por endereço dentro de uma janela de segundos."""
    agora = time.time()
    if len(mapa) > 20000:
        mapa.clear()
    d = mapa[ip]
    while d and agora - d[0] > janela:
        d.popleft()
    return len(d) < maximo


@app.get("/health")
def saude():
    return PlainTextResponse("OK\n")


@app.post("/api/evento", status_code=204)
async def evento(req: Request):
    """Responde 204 sempre: nada daqui pode atrapalhar quem está no quiz."""
    vazio = Response(status_code=204, headers={"Cache-Control": "no-store"})
    try:
        corpo = b""
        async for parte in req.stream():
            corpo += parte
            if len(corpo) > 16384:
                return vazio
        d = json.loads(corpo)
        ip = req.client.host if req.client else ""
        aid = str(d.get("aid"))
        if not re.fullmatch(r"[a-f0-9]{24}", aid) or not cabe(_ritmo, ip, 600, 60):
            return vazio
        _ritmo[ip].append(time.time())
        ua, agora, evs, metas = req.headers.get("user-agent", "")[:500], time.time(), [], []
        bot, teste = int(bool(not ua or BOT.search(ua))), int(d.get("teste") is True)
        host = urlsplit(req.headers.get("origin", "")).hostname or ""
        oficial = host == "crassusastrologo.com.br" or host.endswith(".crassusastrologo.com.br")
        for x in d.get("eventos", [])[:40]:
            et = banco.POR_COD.get(x.get("cod"))
            if not et:
                continue
            ts = agora - min(max(float(x.get("ha") or 0), 0), 60000) / 1000
            evs.append((et["cod"], ts, bool(x.get("pulso"))))
            if d.get("px") is True and oficial and not bot and not teste and not x.get("pulso") and re.fullmatch(r"[a-f0-9]{24}", str(x.get("id"))):
                metas += meta.monta(et, x["id"], ts, aid, ip, ua, str(d.get("fbp")), str(d.get("fbc")), f"https://{host}/")
        if not evs:
            return vazio
        o = d.get("origem") if isinstance(d.get("origem"), dict) else {}
        disp = "celular" if re.search("iphone|android|ipad|mobile", ua, re.I) else "computador"
        await asyncio.to_thread(banco.grava, aid, evs, d.get("area") if d.get("area") in AREAS else "", {k: str(o.get(k) or "")[:120] for k in banco.ORIG}, disp, bot, teste)
        meta.poe(metas)
    except Exception as e:
        log.warning("evento descartado: %s", type(e).__name__)
    return vazio


def assina(ate):
    return f"{ate}." + hmac.new(CHAVE, str(ate).encode(), "sha256").hexdigest()


def entrou(req):
    ate, _, _r = (req.cookies.get(COOKIE) or "").partition(".")
    return not FRACA and ate.isdecimal() and len(ate) < 12 and int(ate) > time.time() and hmac.compare_digest(assina(ate).encode(), req.cookies[COOKIE].encode())


@app.get("/painel")
def painel(req: Request):
    if FRACA:
        return PlainTextResponse("Painel fechado: falta definir PAINEL_SENHA (10 letras ou mais) no servidor.", 503, SEGURO)
    if not entrou(req):
        return HTMLResponse((AQUI / "login.html").read_text(encoding="utf-8"), 401, SEGURO)
    return HTMLResponse(tela.pagina(dict(req.query_params)), headers=SEGURO)


@app.get("/painel/exportar.csv")
def exportar(req: Request):
    if not entrou(req):
        return RedirectResponse("/painel", 303)
    return Response(tela.planilha(dict(req.query_params)), media_type="text/csv; charset=utf-8", headers={**SEGURO, "Content-Disposition": "attachment; filename=quiz-bussola.csv"})


@app.post("/painel/login")
async def login(req: Request):
    ip = req.client.host if req.client else ""
    if FRACA:
        return JSONResponse({"detail": "Painel fechado: falta a senha no servidor."}, 503, SEGURO)
    if not cabe(_erros, ip, 10, 900):
        return JSONResponse({"detail": "Muitas tentativas. Espera 15 minutos."}, 429, SEGURO)
    try:
        d = await req.json()
        u, s = str(d.get("email", "")).strip(), str(d.get("senha", "")).strip()
    except Exception:
        return JSONResponse({"detail": "Pedido inválido."}, 400, SEGURO)
    if not (hmac.compare_digest(u.encode(), USUARIO.encode()) & hmac.compare_digest(s.encode(), SENHA.encode())):
        _erros[ip].append(time.time())
        await asyncio.sleep(0.4)
        return JSONResponse({"detail": "Usuário ou senha incorretos."}, 401, SEGURO)
    r = JSONResponse({"ok": True}, headers=SEGURO)
    r.set_cookie(COOKIE, assina(int(time.time()) + VALE), max_age=VALE, httponly=True, samesite="lax", path="/painel", secure=req.url.scheme == "https")
    return r


@app.post("/painel/sair")
def sair():
    r = RedirectResponse("/painel", 303, SEGURO)
    r.delete_cookie(COOKIE, path="/painel")
    return r


class Site(StaticFiles):
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        ext = path.rsplit(".", 1)[-1]
        r.headers["Cache-Control"] = ("public, max-age=2592000, no-transform" if ext in ("webp", "png", "jpg", "svg", "woff2", "mp3", "ico") else "public, max-age=86400" if ext in ("js", "css") else "no-cache")
        r.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "SAMEORIGIN", "Referrer-Policy": "strict-origin-when-cross-origin"})
        return r


class SoTexto:
    """Comprime só página e código. Som e imagem passam direto, para o pedido por pedaços do iPhone funcionar."""
    def __init__(self, app):
        self.cru, self.zip = app, GZipMiddleware(app, minimum_size=1000, compresslevel=6)

    async def __call__(self, scope, receive, send):
        p = scope.get("path", "")
        await (self.zip if p == "/" or p.startswith("/painel") or p.endswith((".html", ".js", ".css")) else self.cru)(scope, receive, send)


app.add_middleware(SoTexto)
app.mount("/", Site(directory=SITE, html=True))
