"""Envio dos mesmos eventos à Meta pelo servidor (API de Conversões). Só liga com META_TOKEN no servidor.
O código do evento é o mesmo do pixel, então a Meta junta os dois e não conta em dobro."""
import hashlib, json, logging, os, queue, re, threading, time, urllib.error, urllib.request

PIXEL = os.environ.get("META_PIXEL", "776532458708522").strip()
TOKEN = os.environ.get("META_TOKEN", "").strip()
TESTE = os.environ.get("META_TESTE", "").strip()
API = os.environ.get("META_API", "https://graph.facebook.com/v25.0").rstrip("/")
PROD = {"content_name": "Bussola Astrologica", "content_category": "bussola-2", "value": 47, "currency": "BRL"}
DADOS = {"ViewContent": PROD, "InitiateCheckout": PROD, "Lead": {"content_name": "Carta da Bussola"}}
log = logging.getLogger("meta")
fila = queue.Queue(maxsize=5000)
estado = {"ligado": bool(TOKEN), "enviados": 0, "falhas": 0, "erro": "", "quando": 0}


def monta(etapa, id_, ts, aid, ip, ua, fbp, fbc, url):
    u = {"external_id": [hashlib.sha256(aid.encode()).hexdigest()], "client_ip_address": ip, "client_user_agent": ua}
    if re.fullmatch(r"fb\.\d\.\d{6,}\.\d+", fbp or ""):
        u["fbp"] = fbp
    if re.fullmatch(r"fb\.\d\.\d{6,}\.[\w-]{5,500}", fbc or ""):
        u["fbc"] = fbc
    base = {"event_time": int(ts), "action_source": "website", "event_source_url": url, "user_data": u}
    out = []
    if etapa["meta"]:
        out.append({**base, "event_name": etapa["meta"], "event_id": id_, "custom_data": {"etapa": etapa["cod"]}})
    if etapa["padrao"]:
        out.append({**base, "event_name": etapa["padrao"], "event_id": id_ + "-p", "custom_data": DADOS.get(etapa["padrao"], {})})
    return out


def poe(evs):
    for e in evs if TOKEN else ():
        try:
            fila.put_nowait(e)
        except queue.Full:
            estado["falhas"] += 1


def _envia(lote):
    corpo = {"data": lote, "access_token": TOKEN, **({"test_event_code": TESTE} if TESTE else {})}
    for vez in range(3):
        try:
            r = urllib.request.Request(f"{API}/{PIXEL}/events", json.dumps(corpo).encode(), {"Content-Type": "application/json"})
            urllib.request.urlopen(r, timeout=15).read()
            estado.update(enviados=estado["enviados"] + len(lote), erro="", quando=time.time())
            return
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("error", {}).get("message", "")
            except Exception:
                msg = ""
            erro = f"{e.code} {msg}"[:200]
            if e.code < 500 and e.code != 429:
                break
        except Exception as e:
            erro = type(e).__name__
        time.sleep(2 * (vez + 1))
    erro = erro.replace(TOKEN, "***")
    estado.update(falhas=estado["falhas"] + len(lote), erro=erro)
    log.warning("Meta recusou %d eventos: %s", len(lote), erro)


def _roda():
    while True:
        lote = [fila.get()]
        time.sleep(1)
        while len(lote) < 200 and not fila.empty():
            lote.append(fila.get())
        _envia(lote)


def liga():
    if TOKEN:
        threading.Thread(target=_roda, daemon=True).start()
