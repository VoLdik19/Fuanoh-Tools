# Fuanoh relay server (hra přes internet)

Malý server ve FastAPI, přes který se hráči připojují k hostiteli **kódem místnosti** (např. `K7Q2MX`).
Hostitel ani hráči nepotřebují veřejnou IP ani přesměrování portů – všichni se připojují ven na relay.
Relay data jen přeposílá, nic neukládá. Před ním běží **Caddy**, který zařídí HTTPS (`wss://`) na portu 443,
takže spojení je šifrované a projde i školní sítí.

## Nasazení na Linux server (např. Ubuntu, Oracle Cloud Always Free, levný VPS)
1. Doména: DNS záznam `A` (např. `relay.mojedomena.cz`) na veřejnou IP serveru. Otevřít porty 80 a 443.
2. Relay:
   ```bash
   sudo useradd -r -s /usr/sbin/nologin fuanoh
   sudo mkdir -p /opt/fuanoh-relay && sudo cp relay.py requirements.txt /opt/fuanoh-relay/
   cd /opt/fuanoh-relay && sudo python3 -m venv venv && sudo venv/bin/pip install -r requirements.txt
   sudo cp fuanoh-relay.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now fuanoh-relay
   ```
3. Caddy (https://caddyserver.com/docs/install): v `Caddyfile` přepsat `relay.example.cz` na svou doménu, zkopírovat do
   `/etc/caddy/Caddyfile` a `sudo systemctl reload caddy`.
4. Kontrola: `https://relay.mojedomena.cz/health` vrátí `{"ok":true,...}`.
5. Ve hře: hlavní menu → **Přes internet** → pole *Relay server* = `wss://relay.mojedomena.cz`.

## Nasazení přes Docker (nejjednodušší)
Na serveru stačí Docker s Compose, Python ani Caddy se instalovat nemusí:
```bash
cp .env.example .env          # nastav RELAY_DOMAIN=relay.mojedomena.cz
docker compose up -d --build  # relay + Caddy s HTTPS (porty 80 a 443)
docker compose logs -f        # kontrola
```
- Kontejner relay běží bez práv roota, s jen pro čtení souborovým systémem a ven není jeho port vidět. Dostane se k němu jen Caddy.
- Certifikát si Caddy uloží do svazku `caddy_data`, takže přežije restart.
- Aktualizace: `git pull && docker compose up -d --build`.
- Zkouška na vlastním PC bez domény: `docker compose -f docker-compose.local.yml up --build`, ve hře Relay = `ws://127.0.0.1:8765`.

## Lokální test
`python relay.py` → `ws://127.0.0.1:8765` (bez šifrování, jen pro testy na jednom PC).

## Ochrana
- Kód místnosti 6 znaků (32^6 ≈ 1 miliarda možností), max. 20 pokusů o připojení z jedné IP za minutu.
- Hostitel dostane tajný token; jen s ním může místnost po výpadku převzít zpět (do 30 s).
- Limity: 200 místností, 16 hráčů v místnosti, zpráva od hráče max. 64 kB (od hostitele 16 MB), hráč max. 300 zpráv/s (jinak odpojen),
  pomalý příjemce s frontou nad 4000 zpráv se odpojí. Kontrola verze hry už při připojení.
- Proměnné prostředí: `FUANOH_MAX_ROOMS`, `FUANOH_MAX_CLIENTS`.
- Kontroly proti podvádění (rychlost pohybu, dosah a síla zásahů, sbírání…) dělá hostitel ve hře, relay do dat nevidí.

## Veřejné hry (v0.14.0)
Hostitel s `public=1&name=JMÉNO&level=N` se objeví v `GET /rooms?v=<verze sítě>` (JSON `{"rooms":[{code,name,players,max,level}]}`, jen místnosti s připojeným hostitelem a stejnou verzí, nejvýš 50). Hostitel posílá `#meta N` (level) každých 15 s.
