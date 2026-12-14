"""Fuanoh relay server (M3) – hra přes internet s kódem místnosti.

Hostitel i hráči se připojují VEN na tento server přes WebSocket, takže hostitel nepotřebuje veřejnou IP
ani přesměrovaný port. Relay data jen přeposílá, nic z nich nečte a nic neukládá.

Protokol (textové rámce, jeden rámec = jeden řádek protokolu hry):
  (#leave ID kick = relay hráče vyhodil za zahlcení nebo velkou zprávu)
  Hostitel:  /host?v=<verze sítě>                      → relay pošle "#room KÓD TOKEN"
             /host?v=..&code=KÓD&token=TOKEN             → obnovení místnosti po výpadku (do HOST_GRACE s), pak "#sync 1,3,…"
             relay → hostitel: "#join ID", "#leave ID", "ID|řádek"
             hostitel → relay: "ID|řádek" (jednomu hráči), "*|řádek" (všem), "#kick ID"
             /host?v=..&public=1&name=JMÉNO&level=N       → veřejná místnost (GET /rooms?v= ji vypíše), "#meta N" mění level
  Hráč:      /join/KÓD?v=<verze sítě>                    → relay pošle "#ok", pak už jen řádky hry oběma směry
             relay → hráč i "#hostlost" / "#hostback", když hostitel na chvíli vypadne
Kódy zavření (WebSocket close code): 4401 vyhozen, 4403 špatný token, 4404 místnost neexistuje,
  4409 jiná verze hry, 4410 hostitel odešel, 4413 moc velká zpráva, 4429 limit (místa, místnosti, pokusy), 4508 zahlcení.

Spuštění (za Caddy, který dělá HTTPS):  uvicorn relay:app --host 127.0.0.1 --port 8765 --proxy-headers --forwarded-allow-ips 127.0.0.1
Lokální test bez Caddy:                 python relay.py  (ws://127.0.0.1:8765)
"""
import asyncio
import os
import secrets
import time
from collections import defaultdict, deque

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # bez 0/O a 1/I, ať se kód nedá splést
CODE_LEN = 6
MAX_ROOMS = int(os.environ.get("FUANOH_MAX_ROOMS", "200"))
MAX_CLIENTS = int(os.environ.get("FUANOH_MAX_CLIENTS", "16"))
MAX_FRAME = 64 * 1024              # největší povolený řádek od hráče (znaky)
MAX_HOST_FRAME = 16 * 1024 * 1024  # hostitel posílá i úplný stav všech monster (~600 → přes 64 kB)
HOST_GRACE = 30.0                  # jak dlouho místnost čeká na hostitele po výpadku
QUEUE_MAX = 4000                   # zprávy čekající na pomalého příjemce; víc = odpojit
JOIN_PER_MIN = 20                  # pokusů o připojení / založení z jedné IP za minutu (proti hádání kódů)
HOST_MSG_PER_S = 4000              # limit zpráv od hostitele za sekundu
CLIENT_MSG_PER_S = 300             # limit zpráv od hráče za sekundu

app = FastAPI(title="Fuanoh relay", docs_url=None, redoc_url=None, openapi_url=None)


class Peer:
    """Jedno WebSocket spojení s vlastní frontou odesílání (pomalý příjemce nezdrží ostatní)."""

    def __init__(self, ws: WebSocket):
        self.ws = ws
        self.queue: asyncio.Queue = asyncio.Queue(QUEUE_MAX)
        self.task = asyncio.create_task(self._writer())
        self.closed = False

    async def _writer(self):
        try:
            while True:
                msg = await self.queue.get()
                if msg is None:
                    break
                if isinstance(msg, tuple):      # zavřít až po odeslání všeho, co je ve frontě (např. důvod vyhození)
                    await self.ws.close(code=msg[0], reason=msg[1])
                    break
                await self.ws.send_text(msg)
        except Exception:
            pass
        self.closed = True

    def send(self, msg: str):
        if self.closed:
            return
        try:
            self.queue.put_nowait(msg)
        except asyncio.QueueFull:
            asyncio.create_task(self.close(4508, "zahlceni"))

    def close_after_queue(self, code: int, reason: str):
        if self.closed:
            return
        try:
            self.queue.put_nowait((code, reason))
        except asyncio.QueueFull:
            asyncio.create_task(self.close(code, reason))

    async def close(self, code=1000, reason=""):
        if self.closed:
            return
        self.closed = True
        try:
            self.queue.put_nowait(None)
        except asyncio.QueueFull:
            pass
        try:
            await self.ws.close(code=code, reason=reason)
        except Exception:
            pass


class Room:
    def __init__(self, code: str, version: int):
        self.code = code
        self.token = secrets.token_urlsafe(24)
        self.version = version
        self.host: Peer | None = None
        self.clients: dict[int, Peer] = {}
        self.next_cid = 1
        self.host_lost_at = 0.0
        self.public = False      # veřejná místnost = je v seznamu /rooms (M5)
        self.name = ""
        self.level = 1


def clean_name(s: str) -> str:
    """Název místnosti do seznamu: bez řídicích a HTML/rich-text znaků, max. 24 znaků."""
    s = "".join(ch for ch in (s or "") if ch.isprintable() and ch not in "<>\"|")
    return s.strip()[:24] or "Fuanoh"


rooms: dict[str, Room] = {}
attempts: dict[str, deque] = defaultdict(deque)


def new_code() -> str:
    while True:
        c = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LEN))
        if c not in rooms:
            return c


def client_ip(ws: WebSocket) -> str:
    return ws.client.host if ws.client else "?"


def allow_attempt(ip: str) -> bool:
    now = time.monotonic()
    q = attempts[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= JOIN_PER_MIN:
        return False
    q.append(now)
    return True


class Rate:
    """Počítadlo zpráv za poslední sekundu."""

    def __init__(self, limit: int):
        self.limit, self.n, self.t = limit, 0, time.monotonic()

    def ok(self) -> bool:
        now = time.monotonic()
        if now - self.t >= 1.0:
            self.t, self.n = now, 0
        self.n += 1
        return self.n <= self.limit


async def expire_room(room: Room):
    await asyncio.sleep(HOST_GRACE)
    if room.host is None and rooms.get(room.code) is room:
        del rooms[room.code]
        for p in list(room.clients.values()):
            await p.close(4410, "hostitel odesel")
        room.clients.clear()


@app.get("/health")
async def health():
    return {"ok": True, "rooms": len(rooms), "players": sum(len(r.clients) for r in rooms.values())}


@app.get("/rooms")
async def list_rooms(v: int = 0):
    """Veřejné místnosti pro danou verzi hry (M5): jen s připojeným hostitelem, nejvýš 50, plné na konci."""
    out = [{"code": r.code, "name": r.name, "players": len(r.clients) + 1, "max": MAX_CLIENTS + 1, "level": r.level}
           for r in rooms.values() if r.public and r.host is not None and r.version == v]
    out.sort(key=lambda r: (r["players"] >= r["max"], -r["players"]))
    return {"rooms": out[:50]}


@app.websocket("/host")
async def host_endpoint(ws: WebSocket, v: int = 0, code: str = "", token: str = "", public: int = 0, name: str = "", level: int = 1):
    await ws.accept()
    if not allow_attempt(client_ip(ws)):
        await ws.close(4429, "moc pokusu")
        return
    if code:
        room = rooms.get(code.upper())
        if room is None:
            await ws.close(4404, "mistnost neexistuje")
            return
        if not secrets.compare_digest(room.token, token):
            await ws.close(4403, "spatny token")
            return
        if room.host is not None:
            await room.host.close(4401, "nahrazen")
        resumed = True
    else:
        if len(rooms) >= MAX_ROOMS:
            await ws.close(4429, "plno")
            return
        room = Room(new_code(), v)
        room.public = public == 1
        room.name = clean_name(name)
        room.level = max(1, min(99, level))
        rooms[room.code] = room
        resumed = False
    me = Peer(ws)
    room.host = me
    me.send(f"#room {room.code} {room.token}")
    if resumed:
        for p in room.clients.values():
            p.send("#hostback")
        # kdo je pořád v místnosti (hostitel zavře ty, kteří mezitím odešli)
        me.send("#sync " + ",".join(str(cid) for cid in room.clients))
    rate = Rate(HOST_MSG_PER_S)
    try:
        while True:
            msg = await ws.receive_text()
            if len(msg) > MAX_HOST_FRAME:
                await me.close(4413, "moc velka zprava")
                break
            if not rate.ok():
                continue   # hostitele neodpojujeme, jen zahodíme přebytek
            if msg.startswith("#meta "):         # hostitel hlásí svůj level pro seznam veřejných her
                if msg[6:].strip().isdigit():
                    room.level = max(1, min(99, int(msg[6:].strip())))
                continue
            if msg.startswith("#kick "):
                p = room.clients.get(int(msg[6:]) if msg[6:].isdigit() else -1)
                if p:
                    p.close_after_queue(4401, "vyhozen")
                continue
            sep = msg.find("|")
            if sep <= 0:
                continue
            target, line = msg[:sep], msg[sep + 1:]
            if target == "*":
                for p in room.clients.values():
                    p.send(line)
            elif target.isdigit():
                p = room.clients.get(int(target))
                if p:
                    p.send(line)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        await me.close()
        if room.host is me:
            room.host = None
            room.host_lost_at = time.monotonic()
            for p in room.clients.values():
                p.send("#hostlost")
            asyncio.create_task(expire_room(room))


@app.websocket("/join/{code}")
async def join_endpoint(ws: WebSocket, code: str, v: int = 0):
    await ws.accept()
    if not allow_attempt(client_ip(ws)):
        await ws.close(4429, "moc pokusu")
        return
    room = rooms.get(code.strip().upper())
    if room is None:
        await ws.close(4404, "mistnost neexistuje")
        return
    if room.version != v:
        await ws.close(4409, "jina verze")
        return
    if room.host is None:
        await ws.close(4410, "hostitel neni pripojen")
        return
    if len(room.clients) >= MAX_CLIENTS:
        await ws.close(4429, "mistnost je plna")
        return
    cid = room.next_cid
    room.next_cid += 1
    me = Peer(ws)
    room.clients[cid] = me
    me.send("#ok")
    room.host.send(f"#join {cid}")
    rate = Rate(CLIENT_MSG_PER_S)
    kicked = False
    try:
        while True:
            msg = await ws.receive_text()
            if len(msg) > MAX_FRAME:
                kicked = True
                await me.close(4413, "moc velka zprava")
                break
            if not rate.ok():
                kicked = True
                await me.close(4508, "zahlceni")
                break
            if room.host is not None:
                room.host.send(f"{cid}|{msg}")
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        await me.close()
        if room.clients.get(cid) is me:
            del room.clients[cid]
            if room.host is not None:   # "kick" = vyhodil ho relay (zahlcení) → hostitel nečeká na jeho návrat
                room.host.send(f"#leave {cid}" + (" kick" if kicked else ""))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.environ.get("FUANOH_HOST", "127.0.0.1"), port=int(os.environ.get("FUANOH_PORT", "8765")),
                ws_ping_interval=15, ws_ping_timeout=15, ws_max_size=MAX_HOST_FRAME * 4, log_level="warning")
