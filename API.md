# API Dokumentace

Kompletní popis REST API a WebSocket endpointů aplikace.

Služba vystavuje REST API na `http://127.0.0.1:17321` (nebo podle konfigurace v `config.ini`).

## Obsah

- [REST Endpointy](#rest-endpointy)
  - [GET /status](#get-status)
  - [POST /override](#post-override)
  - [POST /autoswitch/toggle](#post-autoswitchtoggle)
  - [POST /restart-mode/reset](#post-restart-modereset)
  - [GET /health](#get-health)
  - [GET /metrics](#get-metrics)
  - [POST /config/reload](#post-configreload)
  - [GET /logging/level](#get-logginglevel)
  - [POST /logging/level](#post-logginglevel)
  - [POST /reset](#post-reset)
  - [POST /shutdown](#post-shutdown)
  - [POST /restart](#post-restart)
  - [GET /api/events](#get-apievents)
  - [GET /api/admin/status](#get-apiadminstatus)
  - [GET /api/admin/activity](#get-apiadminactivity)
- [WebSocket Endpoint](#websocket-endpoint)
  - [WS /ws](#ws-ws)
- [HTML Dashboardy](#html-dashboardy)
  - [GET /studio/](#get-studio)
  - [GET /admin](#get-admin)
  - [GET /gr-status](#get-gr-status)
  - [GET /vr-status](#get-vr-status)
  - [GET /test](#get-test)
  - [GET /overlay](#get-overlay)
  - [GET /overlay/debug](#get-overlaydebug)
  - [GET /overlay/demo](#get-overlaydemo)
  - [GET /config](#get-config)
  - [GET /commentary](#get-commentary)
- [Overlay API](#overlay-api)
  - [WS /ws/overlay](#ws-wsoverlay)
  - [V4 event envelopes (`v2_payload=true`)](#v4-event-envelopes-v2_payloadtrue)
  - [GET /api/overlay/snapshot](#get-apioverlaysnapshot)
  - [POST /overlay/debug/emit](#post-overlaydebugemit)
  - [GET /api/config](#get-apiconfig)
  - [PUT /api/config](#put-apiconfig)

---

## REST Endpointy

### GET /status

Získání aktuálního stavu služby.

**URL**: `http://127.0.0.1:17321/status`

**Method**: `GET`

**Response** (200 OK):
```json
{
  "version": "0.3.0",
  "connected_iracing": true,
  "connected_obs": true,
  "autoswitch": true,
  "override_scene": null,
  "override_until": null,
  "mode": "RACE",
  "target_scene": "Race",
  "current_scene": "Race",
  "last_switch_ts": 1704110400000,
  "reason": "mode:RACE (debounced)",
  "restart_mode_active": false,
  "session_type": "Race",
  "session_name": "NASCAR Cup Series",
  "session_num": 0,
  "session_num_display": "1 of 3",
  "total_sessions": 3,
  "streaming": true,
  "stream_duration_ms": 3600000,
  "stream_duration_seconds": 3600,
  "stream_duration_current_session_seconds": 1800,
  "obs_profile": "RacingProfile",
  "stream_selected": true,
  "stream_ready_selected": true,
  "stream_title": "iRacing Stream - NASCAR Cup Series",
  "stream_description": "Live stream description",
  "youtube_quota_exceeded": false,
  "youtube_api_key_missing": false
}
```

**Pole v response**:
- `version` (string) - verze aplikace ve formátu `major.minor.patch` (např. "0.3.0")
- `connected_iracing` (boolean) - zda je iRacing připojen
- `connected_obs` (boolean) - zda je OBS připojen
- `autoswitch` (boolean) - zda je automatické přepínání zapnuté
- `override_scene` (string | null) - název scény při aktivním override, jinak null
- `override_until` (number | null) - timestamp do kdy trvá override, jinak null
- `mode` (string) - aktuální mód iRacing (IDLE, GARAGE, RACE, REPLAY, QUIT, RESTART)
- `target_scene` (string) - cílová scéna, která by měla být aktivní
- `current_scene` (string) - aktuálně aktivní scéna v OBS
- `last_switch_ts` (number) - timestamp posledního přepnutí scény
- `reason` (string) - důvod aktuálního stavu
- `restart_mode_active` (boolean) - zda je aktivní RESTART mód
- `session_type` (string | null) - typ sessionu (Practice, Qualify, Race, Test)
- `session_name` (string | null) - název sessionu
- `session_num` (number | null) - číslo sessionu (0-based)
- `session_num_display` (string | null) - zobrazení sessionu (např. "1 of 3")
- `total_sessions` (number | null) - celkový počet sessionů
- `streaming` (boolean) - zda OBS právě streamuje
- `stream_duration_ms` (number | null) - délka aktuálního streamu v milisekundách
- `stream_duration_seconds` (number | null) - kumulativní délka streamu v sekundách
- `stream_duration_current_session_seconds` (number | null) - délka streamu v aktuální sessioni v sekundách
- `obs_profile` (string | null) - název aktivního OBS profilu
- `stream_selected` (boolean) - zda je stream vybrán v OBS Broadcast Manager
- `stream_ready_selected` (boolean) - zda je stream vybrán a připraven (má broadcast_id)
- `stream_title` (string | null) - název streamu z YouTube API
- `stream_description` (string | null) - popis streamu z YouTube API
- `stream_status` (string | null) - stav YouTube broadcastu (`live`, `complete`, …) z cache
- `stream_privacy_status` (string | null) - privacy YouTube broadcastu
- `youtube_quota_exceeded` (boolean) - zda byla překročena YouTube API kvóta
- `youtube_api_key_missing` (boolean) - zda chybí YouTube API klíč
- `stream_chapters` (array, pouze když `[stream_chapters] enabled = true`) - in-memory kapitoly aktuálního streamu; každá položka: `title`, `offset_seconds`, `session_type`, `created_at_ms`. SDK `Warmup` vytváří Practice kapitolu (`session_type="Practice"`, Practice title) a sousední Practice/Warmup se deduplikují; původní SDK `session_type` ve statusu zůstává Warmup. Když je feature vypnutá, pole chybí. Při `youtube_vod = true` se stejný seznam po skončení streamu (fail-soft, s retry) zapisuje do YouTube description VOD.

**YouTube status auto-refresh**: při hraně OBS streamu (start / stop) služba force-refreshe `liveBroadcasts` (title/status/privacy) a pushne aktualizovaný status na `WS /ws`. Po stopu ještě jednou po ~45 s (`obs_stream_stopped_delayed`), protože YouTube často krátce drží `live` → `complete`. Vyžaduje OAuth; chyby se logují a main loop nespadne. Manuální `POST /stream/reinit` zůstává.

**Error Response** (503 Service Unavailable):
```json
{
  "error": "Service not initialized"
}
```

---

### POST /override

Dočasné přepnutí scény s časovým limitem.

**URL**: `http://127.0.0.1:17321/override`

**Method**: `POST`

**Content-Type**: `application/json`

**Request Body**:
```json
{
  "scene": "Race",
  "seconds": 120
}
```

**Parametry**:
- `scene` (string, povinné) - název scény, na kterou se má přepnout
- `seconds` (number, volitelné, výchozí: 120) - délka trvání override v sekundách

**Response** (200 OK): Aktualizovaný stav (stejný formát jako `/status`)

**Error Responses**:
- `400 Bad Request` - chybějící nebo neplatný parametr
  ```json
  {
    "error": "scene is required"
  }
  ```
  nebo
  ```json
  {
    "error": "seconds must be a positive integer"
  }
  ```
- `503 Service Unavailable` - služba není inicializovaná
  ```json
  {
    "error": "Service not initialized"
  }
  ```

**Příklad použití** (curl):
```bash
curl -X POST http://127.0.0.1:17321/override \
  -H "Content-Type: application/json" \
  -d '{"scene": "Race", "seconds": 180}'
```

---

### POST /autoswitch/toggle

Přepnutí autoswitch on/off.

**URL**: `http://127.0.0.1:17321/autoswitch/toggle`

**Method**: `POST`

**Response** (200 OK): Aktualizovaný stav s novým `autoswitch` flagem (stejný formát jako `/status`)

**Error Response** (503 Service Unavailable):
```json
{
  "error": "Service not initialized"
}
```

**Příklad použití** (curl):
```bash
curl -X POST http://127.0.0.1:17321/autoswitch/toggle
```

---

### POST /restart-mode/reset

Reset RESTART módu (deaktivuje RESTART mód).

**URL**: `http://127.0.0.1:17321/restart-mode/reset`

**Method**: `POST`

**Response** (200 OK):
```json
{
  "success": true,
  "message": "RESTART mode deactivated"
}
```

**Příklad použití** (curl):
```bash
curl -X POST http://127.0.0.1:17321/restart-mode/reset
```

---

### GET /health

Health check endpoint pro monitoring.

**URL**: `http://127.0.0.1:17321/health`

**Method**: `GET`

**Response** (200 OK):
```json
{
  "status": "healthy",
  "version": "0.3.0",
  "checks": {
    "iracing": {
      "status": "connected",
      "available": true
    },
    "obs": {
      "status": "connected",
      "available": true
    },
    "api": {
      "status": "running",
      "available": true
    }
  },
  "commentary": {
    "status": "disabled",
    "reason": null
  },
  "timestamp": 1704110400000
}
```

**Status hodnoty**:
- `healthy` - oba připojené (iRacing i OBS)
- `degraded` - jeden připojený
- `unhealthy` - žádný připojený

**Commentary** (`#273` / `#284` bounded field via `project_commentary_health_component`):

Frozen goldens: `tests/fixtures/commentary_runtime/health_commentary_*.json` (machine `health_ready` parity + HTTP isolation that commentary `disabled`/`degraded` never flips overall `/health` alone).
- Top-level `{status, reason}` only — never flips overall `/health` alone.
- Resolves process `get_narrative_runtime()` when attached; otherwise library disabled snapshot.
- Full operator detail remains on `GET /api/commentary/runtime`.
- `reason` is null when healthy/idle, otherwise the first freeze-registry actor/recovery or config/runtime health code from `RuntimeStatus.reason_codes` (closed enum in `api-contracts.schema.json` → `HealthCommentarySummary.reason`). Includes mailbox/tape codes such as `mailbox_recovery`, `mailbox_overloaded`, `mailbox_evicted_update`, `deadline_admission_skipped`, `capture_unavailable`, plus config/runtime codes (`component_unavailable`, `admission_timeout`, `history_incomplete`, …).

**Použití**: Pro monitoring a health checks (např. Docker, Kubernetes, load balancery).

---

### GET /metrics

Získání metrik aplikace.

**URL**: `http://127.0.0.1:17321/metrics`

**Method**: `GET`

**Response** (200 OK):
```json
{
  "uptime_seconds": 3600,
  "scene_switches_total": 42,
  "scene_switch_latency_avg_ms": 125.5,
  "iracing_connected_duration_seconds": 3500,
  "iracing_connected_duration_current_session_seconds": 1800,
  "obs_connected_duration_seconds": 3600,
  "obs_connected_duration_current_session_seconds": 3600,
  "stream_duration_seconds": 1800,
  "stream_duration_current_session_seconds": 1800
}
```

**Pole v response**:
- `uptime_seconds` (number) - doba provozu aplikace v sekundách
- `scene_switches_total` (number) - celkový počet přepnutí scén
- `scene_switch_latency_avg_ms` (number | null) - průměrná latence přepnutí scény v milisekundách
- `iracing_connected_duration_seconds` (number | null) - kumulativní doba připojení iRacing v sekundách
- `iracing_connected_duration_current_session_seconds` (number | null) - doba připojení iRacing v aktuální sessioni v sekundách
- `obs_connected_duration_seconds` (number | null) - kumulativní doba připojení OBS v sekundách
- `obs_connected_duration_current_session_seconds` (number | null) - doba připojení OBS v aktuální sessioni v sekundách
- `stream_duration_seconds` (number | null) - kumulativní doba streamování v sekundách
- `stream_duration_current_session_seconds` (number | null) - doba streamování v aktuální sessioni v sekundách

---

### POST /config/reload

Přenačtení konfigurace ze souboru.

**URL**: `http://127.0.0.1:17321/config/reload`

**Method**: `POST`

**Response** (200 OK):
```json
{
  "status": "success",
  "message": "Config reloaded successfully",
  "applied_live": ["switching.debounce_ms", "iracing.poll_hz"],
  "needs_restart": ["app.http_port"],
  "commentary_config": {
    "installed": true,
    "desired_generation": 7,
    "apply_sequence": 21,
    "desired_hash": "sha256:...",
    "effective_hash": "sha256:...",
    "pending_changes": [
      {
        "key": "commentary.tts.voice",
        "boundary": "next_utterance",
        "desired_generation": 7
      }
    ],
    "automatic_enabled": true,
    "speech_language": "en",
    "diagnostics": [],
    "preflights": [{"component": "tts", "generation": 7}]
  }
}
```

| Field | Type | Description |
|-------|------|-------------|
| `applied_live` | `string[]` | Changed keys that apply without process restart (diff old vs new; whitelist from `CONFIG.md`) |
| `needs_restart` | `string[]` | Changed keys that still require a process restart |
| `commentary_config` | `object` | Persistent v2 ConfigLedger projection for this reload |

Prázdné seznamy = žádný tracked klíč se nezměnil, nebo nebylo s čím porovnat (chybí předchozí runtime config).

`commentary_config.installed=false` znamená, že commentary kandidát byl odmítnut bez nové generace. HTTP odpověď přesto zůstává 200 a ostatní validní aplikační domény se reloadují. `diagnostics` obsahuje `reason`, `source_key`, případné `replacement_keys` a bezpečnou zprávu bez hodnoty. `pending_changes` zveřejňuje pouze klíč, přesnou apply boundary a desired generation, nikdy citlivou hodnotu. `command` boundary se aplikuje uvnitř reload coordinatoru; ostatní boundaries čekají na svého runtime ownera. `preflights` jsou generation-tagged požadavky pro změněné LLM/TTS komponenty a `speech_language` je vždy `en`.

**Error Response** (400/500):
```json
{
  "error": "Failed to reload config: ..."
}
```

**Poznámka**: Hot-reload aktualizuje sdílený runtime config + switching (scenes, debounce/cooldown, auto-start/stop, `poll_hz`). **Nepřestartuje** HTTP server ani OBS/OAuth spojení — detaily a whitelist klíčů viz `CONFIG.md` sekce Hot-reload. GR dashboard po reloadu ukáže toast + panel se seznamy `applied_live` / `needs_restart`.

---

### GET /logging/level

Aktuální runtime log level procesu (nepersistuje do `config.ini`).

**URL**: `http://127.0.0.1:17321/logging/level`

**Method**: `GET`

**Response** (200 OK):
```json
{
  "level": "INFO",
  "persistent": false
}
```

---

### POST /logging/level

Dočasná změna log levelu běžícího procesu. Nepíše do `config.ini`; po restartu procesu platí znovu `app.log_level`.

**URL**: `http://127.0.0.1:17321/logging/level`

**Method**: `POST`

**Body**:
```json
{
  "level": "DEBUG"
}
```

Povolené hodnoty: `DEBUG`, `INFO` (case-insensitive).

**Response** (200 OK):
```json
{
  "status": "success",
  "level": "DEBUG",
  "persistent": false,
  "message": "Log level updated for this process only; resets on restart"
}
```

**Error Response** (400):
```json
{
  "error": "level must be DEBUG or INFO"
}
```

**Poznámka**: GR dashboard má badge + „Toggle Debug Logging“. Pro trvalou změnu uprav `app.log_level` v INI a restartuj proces.

---

### POST /reset

Reset všech metrik a stavu aplikace.

**URL**: `http://127.0.0.1:17321/reset`

**Method**: `POST`

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Metrics and state reset"
}
```

**Poznámka**: Resetuje metriky, ale neukončuje aplikaci.

---

### POST /stream/reinit

Vyčistí cache stream info a znovu načte data z OBS (+ YouTube API pokud je OAuth).

**Kdy použít**: Po výběru / založení jiného broadcastu v OBS Manage Broadcast — dashboard jinak může držet starý title.

**URL**: `http://127.0.0.1:17321/stream/reinit`

**Method**: `POST`

**Response** (200 OK):
```json
{
  "status": "ok",
  "message": "Stream info refreshed",
  "stream_title": "My Race Stream",
  "stream_description": "...",
  "connected_obs": true,
  "stream_selected": true
}
```

**Error Response** (503 Service Unavailable) — OBS není připojené:
```json
{
  "error": "OBS not connected",
  "message": "Connect OBS before reinitializing stream info"
}
```

**Poznámka**: Nemění výběr broadcastu v OBS a nespouští/nestopuje stream. Jen refresh app cache + YouTube metadata.

---

### POST /shutdown

Graceful shutdown aplikace.

**URL**: `http://127.0.0.1:17321/shutdown`

**Method**: `POST`

**Response** (200 OK):
```json
{
  "status": "shutting_down",
  "message": "Service shutdown initiated"
}
```

**Poznámka**: Aplikace se ukončí po dokončení aktuálních operací.

---

### POST /restart

Detached respawn stejného procesu (`irswitchd` / aktuální interpreter + `--config`), pak stejný graceful shutdown jako `/shutdown`.

**URL**: `http://127.0.0.1:17321/restart`

**Method**: `POST`

**Response** (200 OK) — spawn OK, shutdown zahájen:
```json
{
  "status": "restarting",
  "message": "Service restart initiated"
}
```

**Response** (500) — spawn selhal (**fail-closed**: služba **zůstane běžet**):
```json
{
  "error": "Failed to spawn restart process: ..."
}
```

**Response** (503) — shutdown/restart wiring není k dispozici:
```json
{
  "error": "Restart not available"
}
```

**Chování**:
1. Nejdřív se pokusí spustit nový detached proces se stejným exe a `--config`.
2. Až když spawn uspěje, provede graceful shutdown (jako `/shutdown`).
3. Při selhání spawnu vrátí 500 a **neukončí** běžící službu.

Krátký backoff před startem child procesu uvolní `http_port`. Task Scheduler po graceful exitu **sám nespouští** app znovu — restart jde přes re-exec, ne přes task trigger. Detail: [BUILD_AND_DEPLOY.md – Restart služby](BUILD_AND_DEPLOY.md#restart-služby-restarting-the-service).

---

### GET /api/events

Získání posledních eventů z event logu.

**URL**: `http://127.0.0.1:17321/api/events?count=50`

**Method**: `GET`

**Query parametry**:
- `count` (number, volitelné, výchozí: 50) - počet eventů k vrácení

**Response** (200 OK):
```json
{
  "events": [
    {
      "timestamp": 1704110400000,
      "type": "scene_switch",
      "message": "Scene switched to Race",
      "data": {
        "scene": "Race",
        "mode": "RACE"
      }
    },
    {
      "timestamp": 1704110300000,
      "type": "connection_restored",
      "message": "iRacing connection restored",
      "data": {}
    }
  ]
}
```

**Pole v event objektu**:
- `timestamp` (number) - timestamp eventu v milisekundách
- `type` (string) - typ eventu (scene_switch, connection_lost, connection_restored, atd.)
- `message` (string) - textová zpráva eventu
- `data` (object) - dodatečná data eventu

---

### GET /api/admin/status

Agregovaný stav pro admin shell (`/admin`): extensions + features + switcher subset + server-side `health`.

**URL**: `http://127.0.0.1:17321/api/admin/status`

**Method**: `GET`

**Response** (200 OK) — klíčová pole (`schemaVersion: 1`, additive):
- `build` (object, top-level) - identita zdroje běžícího procesu: `{commit: string|null, shortCommit: string|null, dirty: boolean|null, source: "embedded"|"source"|"unknown"}`. `commit` obsahuje celý Git hash, `shortCommit` jeho zkrácené zobrazení; `dirty` označuje zaznamenané lokální změny, `null` neznámý stav. Frozen EXE čte pouze vložený `build-identity.json` a nikdy Git v aktuálním pracovním adresáři. Zdrojový běh zachytí identitu jednou při importu modulu pomocí časově omezeného Git dotazu v repozitáři balíčku. Chybějící/neplatná metadata vracejí `source="unknown"` a nullable údaje; pozdější checkout na disku nemění identitu již běžícího procesu. Pole patří pouze do `GET /api/admin/status`; kontrakty `/status` a `/health` se touto změnou nerozšiřují.
- `runtime.overlay` / `runtime.switcher` (bool)
- `health` — server-side aggregation:
  - `ready` (bool) — `false` jen když existuje alespoň jedna **blocking** položka
  - `blocking[]` — `{id, reason, tip}` (např. iRacing/OBS disconnected)
  - `warnings[]` — doporučené závislosti (LHM unreachable, sysinfo degraded, …); samy o sobě `ready` neflipují
- `switcher` (object | null) — legacy snake_case subset: `connected_iracing`, `connected_obs`, `autoswitch`, `mode`, scény, `reason`
- `iracingUi` (optional object) — `{ "running": true | false | null }`; case-insensitive exact process-name match for `iRacingUI.exe`. `false` means the process was not found; `null` means the read-only worker-thread probe was unavailable. Missing `iracingUi` means an older server/unknown state. This is an informational process signal, not SDK session connectivity.
- `companionApps` (optional array) — six rows `{id, label, running: true | false | null, required: bool}` for `dre`, `maira`, `simhub`, `cammus`, `trading_paints`, `virtual_desktop`. One off-loop read-only process-name scan checks all apps; MAIRA matches `MarvinsAIRARefactored.exe`. `required` comes from `[companion_apps]` (default true for all six), independently of overlay. Process presence says nothing about app functionality or device connection.
- `extensions.ble` / `extensions.sysinfo` — karty: `enabled`, `available`, `active`, `busy`, `status`, `severity`, `detail`
- `extensions.sysinfo.detail` — existující bus telemetrie plus aditivní `cpuFrequencyGHz` (GHz) a `gpuClockMHz` (MHz); obě čísla jsou nullable. CPU/GPU vytížení je v %, teplota v °C. Chybějící měření zůstává `null`/nezobrazené, nikdy se neodvozuje z odhadu.
- `extensions.lhm` — `required`, `requirementMode` (`optional`|`recommended`|`required`), ne falešné `enabled`; tip jen když required/recommended a unhealthy
- `extensions.lhm.detail` — cache observability: `checkedAt`, `lastSuccessAt` (wall-clock epoch), `stale`, `errorCode`, `lastBaseUrl`, `sensorRows`, `connection`
- `features.overlay` / `features.commentary` / `features.tape` — stejné osy; commentary `ready` = active+not busy
- `features.eventEngine` — rollout flagy (`v2Payload`, `practice`, …)

Aggregator čte **public** `status_snapshot()` (overlay runtime) + LHM cache (`force=False`). LHM probe je fail-soft (TTL + worker thread); HTTP 200 i při unreachable. Kontrakt: [`docs/admin_dashboard_spec.md`](docs/admin_dashboard_spec.md).

`iracingUi` nemění `switcher.connected_iracing`, `health`, scene control,
commentary ani overlay. Studio dává přednost čerstvému připojení SDK pro zelený
stav. Při čerstvém `iracingUi.running=true` a `connected_iracing=false` ukáže
oranžové „iRacing UI / Čeká na session“. Zastaralá data se označí jako neznámá;
nedostupný procesový probe nikdy nepředstírá běžící UI. Hlavička a přehled
odvozují stejný stav z téže odpovědi.

U `companionApps` je chybějící požadovaná aplikace oranžové upozornění,
chybějící volitelná neutrální. Při žádné požadované aplikaci je souhrn neutrální;
stale nebo nedostupný probe nikdy nezobrazí zelenou. Tyto indikátory nemění
serverové `health` ani nespouštějí/neukončují aplikace.

Ověření #383: skutečně servírované Studio načetlo branding a šest procesových
statusů; browser QA s dočasným configem změnila DRE na volitelnou a souhrn ihned
ukázal pět požadovaných aplikací. EXE smoke porovnal přesné bajty faviconu a
assets. Jde o detekci procesů, nikoli ověření zařízení či spojení.

Studio Přehled vykresluje `sysinfo.detail` jako tabulku CPU/GPU (řádky) ×
vytížení/teplota/takt (sloupce) s popiskem telemetrie celého PC. `null` nebo
nedostupná hodnota je „—“. Při stale odpovědi zůstávají poslední čísla výslovně
označená jako poslední známá a status je neznámý, nikdy zelený.

Ověření #385: 26 nezávislých Python testů pokrylo API jednotky a nullable
hodnoty; živé Studio zobrazilo CPU/GPU řádky se správnými jednotkami. Prázdný
provider vykreslil „—“ a po výpadku zůstal status neznámý s označením
posledních známých údajů. Při 390 px byl bez přetečení ověřen prázdný stav;
číselná živá telemetrie na této šířce ověřena nebyla.

Ověření rozšíření: při běžící nakonfigurované službě vracelo API
`iracingUi.running=true` a `switcher.connected_iracing=false`; Studio zobrazilo
odpovídající oranžový stav a čekání na session. Přechod do skutečné simulátorové
session nebyl ověřen. Testy pokrývají i hodnoty `false`, `null` a stale odpověď;
detaily výsledků jsou v [Studio implementation](docs/studio-implementation.md#iracing-ui-process-status-followup).

---

### GET /api/admin/activity

Merged activity feed (newest-first): switcher EventLog + commentary decisions + overlay **lifecycle ring** (`OverlayActivityLog`; bounded, `dedupeKey`, wall `occurredAt`).

**URL**: `http://127.0.0.1:17321/api/admin/activity?limit=50`

**Query**: `limit` (1–200, default 50; neplatné → 50)

**Response**:
```json
{
  "schemaVersion": 1,
  "items": [
    {
      "occurredAt": 1710000000.12,
      "monoMs": 12345,
      "dedupeKey": "commentary:spoken:overtake:…",
      "source": "commentary",
      "kind": "spoken",
      "message": "He takes P5 from Rossi.",
      "ephemeral": false,
      "data": { "nodeId": "overtake", "reason": "ok" }
    },
    {
      "occurredAt": 1710000001.0,
      "monoMs": 100000,
      "dedupeKey": "overlay:hunting:ENTER:100000",
      "source": "overlay",
      "kind": "hunting",
      "phase": "ENTER",
      "message": "Widget hunting (ENTER)",
      "ephemeral": false
    }
  ]
}
```

`occurredAt` = wall-clock UTC epoch seconds (všechny zdroje). `source`: `switcher` | `commentary` | `overlay`. Overlay items are **lifecycle history**, not a live `active_events` dump.

---

## WebSocket Endpoint

### WS /ws

Real-time updates stavu služby.

**URL**: `ws://127.0.0.1:17321/ws`

**Protokol**: WebSocket

**Zprávy**:
- Po připojení se okamžitě pošle aktuální stav (JSON) — **flat status** stejný jako `/status` (bez obálky `type`)
- Při každé změně stavu se pošle aktualizace (stejný flat status JSON)
- Když je `[stream_chapters] enabled = true` a právě se streamuje, po úvodním statusu přijde historie kapitol:
  ```json
  {"type":"stream_chapters_snapshot","chapters":[{"title":"Stream start","offset_seconds":0,"session_type":null,"created_at_ms":1704110400000}]}
  ```
- Nový marker (start streamu / změna `session_type`) přijde jako **additive** zpráva (ne nahrazuje status):
  ```json
  {"type":"stream_chapter","chapter":{"title":"Race","offset_seconds":842,"session_type":"Race","created_at_ms":1704111242000}}
  ```
- Legacy klienti, kteří každou zprávu parsují jako `/status`, musí **ignorovat** objekty s polem `type` (`stream_chapter` / `stream_chapters_snapshot`) — status snapshoty `type` nemají.
- `offset_seconds` je floor ze společných broadcast hodin. Autoritativní zdroj je OBS WebSocket v5 `outputDuration` v milisekundách; při jeho výpadku hodiny pokračují monotónně a v rámci jednoho broadcastu se nikdy nevrátí zpět.
- Krátký stop (< 2 s) zachová čas i historii. Známý stejný broadcast ID zachová stejnou osu i přes delší reconnect. Historie a čas se resetují společně až při potvrzeném novém broadcastu. Pokud se po reconnectu odstraní dříve přidaný koncový marker, server pošle nový `stream_chapters_snapshot`, aby klient nahradil celou historii.
- Při `[stream_chapters] youtube_vod = true` se timestampy zapisují do YouTube VOD description **až po skončení streamu** (blok `--- irswitch chapters ---`), s retry 0 s / 30 s / 3 min / 10 min. Formát `00:00` první, mezery ≥ 10 s. Vyžaduje OAuth write scope `youtube` (ne jen `readonly`). OBS `CreateRecordChapter` se nepoužívá. Pokud description obsahuje řádek `Track:`, flush ho přepíše display name z `WeekendInfo` (ne šablona Imola).

**Příklad použití** (JavaScript):
```javascript
const ws = new WebSocket('ws://127.0.0.1:17321/ws');

ws.onopen = () => {
  console.log('WebSocket connected');
};

ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.type === 'stream_chapter') {
    console.log('Chapter:', msg.chapter);
    return;
  }
  if (msg.type === 'stream_chapters_snapshot') {
    console.log('Chapters so far:', msg.chapters);
    return;
  }
  // Flat status (same as GET /status)
  console.log('Status update:', msg);
  if (msg.mode === 'RACE') {
    console.log('Race mode detected!');
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('WebSocket disconnected');
};
```

**Příklad použití** (Python):
```python
import asyncio
import websockets
import json

async def listen_to_updates():
    uri = "ws://127.0.0.1:17321/ws"
    async with websockets.connect(uri) as websocket:
        async for message in websocket:
            msg = json.loads(message)
            if msg.get("type") in ("stream_chapter", "stream_chapters_snapshot"):
                print(f"Chapter event: {msg}")
            else:
                print(f"Status update: {msg['mode']}")

asyncio.run(listen_to_updates())
```

---

## HTML Dashboardy

Aplikace poskytuje HTML dashboardy pro vizualizaci stavu.

### GET /studio/

Nativní OBS, Komentář, Overlay a Diagnostika používají existující status/OAuth,
metriky/události, commentary runtime/validate/speak a overlay snapshot/debug API.
Provozní POSTy posílají JSON a `X-Requested-With: irswitch`; akce jsou single-flight
s timeoutem. Po chybě následuje blokace zápisů, explicitní načtení stavu a ruční
potvrzení před další akcí, bez automatického opakování. Lifecycle akce, server TTS
a živé debug emitování vyžadují potvrzení. Kontrakt: [studio-operations.md](docs/studio-operations.md).
Overlay demo nabízí explicitní V4 nebo renderer podle konfigurace služby, který
může být také V4; druhá volba nevynucuje V3. Demo není replay enginu.

Studio: read-only přehled a diagnostika nad `GET /api/admin/status`
a `GET /api/admin/activity`. Hash navigace (např. `/studio/#/diagnostics`) zůstává
v prohlížeči. Katalog, definice, epizody a replay používají verzované Studio projekce. Staré stránky zůstávají dostupné.

Studio Přehled zobrazuje kartu běžícího buildu se zkráceným commitem a plným hashem v detailu. Neznámá identita se nedoplňuje z pracovního adresáře ani z verze balíčku. Při neúspěšném obnovení jsou ponechaná data označena jako zastaralá; karta tak nepotvrzuje, že posledně načtený proces stále běží.

`/studio/#/settings` používá existující `GET /api/config` a `PUT /api/config`.
Editor nabízí jen netajná pole ze `schema` s hodnotami v `overlay`; redigovaná
`switcher` metadata nezobrazuje. Odesílá pouze změněné hodnoty s hlavičkou
`X-Requested-With: irswitch`, poté načte kanonické hodnoty a zobrazí serverové
seznamy `applied_live` / `needs_restart`. Konfiguraci nepolluje. Chyba zachová
draft; při nejistém výsledku nebo timeoutu ukládání vyžaduje nové načtení před
dalším pokusem. Během ukládání jsou úpravy zakázané.

- `GET /studio` → **308** na `/studio/`.
- `GET /studio/` → buildnutý `index.html`; **503**, pokud build chybí.
- `GET /studio/assets/...` → buildnuté JS/CSS soubory; bez výpisu adresáře.

Stávající dashboardy a REST/WS kontrakty zůstávají dostupné.

---

### Studio catalog, episodes, definitions and replay

| Endpoint | Contract |
| --- | --- |
| `GET /api/studio/catalog` | `studio-catalog/1`: narrative catalog, registry events, certified guards, separate overlay catalog, runtime definitions/capabilities; unavailable →503 |
| `GET /api/studio/episodes?limit=50&offset=0` | `studio-episodes/1`: available/runId/items/history/total; current-run only; limit1–100, offset0–10000; invalid→400; optional mismatched runId→409; absent provider has available=false,total=null |
| `GET /api/studio/definitions` | Revision snapshot, builtin, baseRevision generation, effective/pendingRevision, available/runtime |
| `POST /api/studio/definitions/validate` | `{document}` →valid/stories/edges; no persistence |
| `POST /api/studio/definitions/save` | `{document, baseRevision}` saves validated immutable revision; no activation |
| `POST /api/studio/definitions/activate` | `{revision, baseRevision}` selects pending revision for next startup |
| `GET /api/studio/replay` | `studio-replay/1` fixture catalog: 16 overlay scenarios + narrative_world |
| `POST /api/studio/replay` | `{fixture, document?}`; document only for narrative_world; isolated virtual-time output/runId/outputHash, optional episodes/history, effectsExecuted=false; concurrent run→409 |

Definition/replay POSTs require loopback peer/host, same-origin Origin when present,
JSON and `X-Requested-With: irswitch`. Request limit128 KiB, body timeout5s.
Invalid body/definition→400, stale generation→409, unavailable store→503.
Artifact `studio-definitions/1` has exact top-level schemaVersion/baseCatalogHash/
stories/edges; nested fields are snake_case. Atomic bounded store lives beside
config and never writes INI; activation only next startup. Full contracts:
[authoring](docs/studio-authoring.md), [definitions](docs/studio-definitions.md).
### GET /admin

Primární **admin shell** (live): overview + extensions + features + activity.

**URL**: `http://127.0.0.1:17321/admin`

**Podstránky**:
- `/admin/extensions` — BLE, Libre Hardware Monitor, sysinfo
- `/admin/features` — overlay / commentary / tape enabled vs active
- `/admin/activity` — merged live log
- Static: `/admin/web/css/admin.css`, `/admin/web/js/admin.js`

Live data: poll `GET /api/admin/status` + `GET /api/admin/activity` (~2 s); optional WS invalidate (`/ws`, `/ws/overlay`) debounced — stránky otevírají jen potřebné sockety. Overview zobrazuje server-side `health`.

---

### GET /gr-status

Velký dashboard / switcher controls (legacy GR Dashboard).

**URL**: `http://127.0.0.1:17321/gr-status`

**Method**: `GET`

**Popis**: 
- JavaScript auto-update
- Zobrazuje status, event log, streaming info, metrics
- Konfigurovatelné obrázky a loga
- Real-time aktualizace přes JavaScript
- Navigace odkazuje na `/admin`

**Screenshot**: Viz `assets/rg-status-screen.png`

---

### GET /vr-status

Minimalistický dashboard pro VR.

**URL**: `http://127.0.0.1:17321/vr-status`

**Method**: `GET`

**Popis**: 
- Minimalistický design, bílé písmo, větší fonty
- Bez JavaScriptu (pro RaceLab VR)
- ⚠️ **Omezení**: RaceLab VR widgety nepodporují auto-refresh - widget se neaktualizuje automaticky

**Více informací**: Viz [VR_SUPPORT.md](VR_SUPPORT.md) a [RACELAB_VR_SETUP.md](RACELAB_VR_SETUP.md) pro detaily a alternativy.

---

### GET /test

Test widget pro ověření JavaScript funkcionality.

**URL**: `http://127.0.0.1:17321/test`

**Method**: `GET`

**Popis**: 
- Jednoduchý widget pro testování JavaScript funkcionality v běžném webovém prohlížeči
- Zobrazí "JS JEDE" pokud JavaScript funguje správně

**Poznámka**: Tento widget **není určen pro RaceLab VR**, protože RaceLab VR widgety nepodporují JavaScript ani auto-refresh.

---

## Overlay API

Overlay používá **samostatný** WebSocket. Switcher `WS /ws` se nemění.

Envelope:

```json
{ "type": "event", "name": "battle", "phase": "enter", "channel": "battle", "priority": 20, "timestamp": 0, "data": {} }
{ "type": "state", "domain": "system", "data": {} }
{ "type": "snapshot", "race": {}, "bio": {}, "system": {}, "activeEvents": [], "theme": "cyber_racing", "assets": {} }
```

### GET /overlay

OBS Browser Source má průhledné pozadí a rozměry 1920×1080. V návrhu PR #393 zvolí `/overlay` při `[overlay] v5_renderer = true` Buchtanen Broadcast V5 i se zapnutou V4. Jinak platí dosavadní volba rendereru. Ukázky `demo`, `golden` a `preview` používají původní vykreslení.

| Adresa živého zdroje | Zobrazení |
| --- | --- |
| `/overlay?renderer=v5` | Vynutí V5 pro tento zdroj. |
| `/overlay?renderer=v4` | Umožní návrat k zapnuté V4 i při aktivní V5. |
| `/overlay?renderer=v5&sysinfo=compact` | Přepíše `v5_sysinfo` pro tento zdroj. V5 přijímá `off`, `compact` a `full`. |
| `/overlay?view=sysinfo` | Zobrazí pouze SYSINFO. Ve V5 vždy zobrazí úplnou diagnostiku i při `v5_sysinfo = off`. |

Parametry zdroje nemění sběr telemetrie, zprávy na `/ws/overlay` ani automatický komentář.

### GET /overlay/debug

Ruční TEST eventy (HUNTING, LAP, …). Write volá `POST /overlay/debug/emit`.

### GET /overlay/demo

Suchý test HUD v prohlížeči. Tmavé jeviště + iframe `/overlay?demo=1&renderer=v4` (default), auto-scénář V4 (HUNTING → HUNTED → LAP COMPLETE → PB → POSITION → INCIDENT → HR → FINAL → FINISH) v ~28&nbsp;s loopu. Bez OBS a bez iRacing. Theme a renderer (v4 / legacy v3) se přepínají v UI.

### GET /config

Schema-driven editor overlay nastavení. Navigace je i na `/gr-status`.

### GET /commentary

Testovací stránka komentáře / TTS (`src/irswitch/web/commentary/index.html`) — `#273` cutover: page fetches **only** versioned `commentary-runtime/2` contracts.

- **Mluvit v prohlížeči** — Web Speech API (Edge/Chrome), bez serverového enginu
- **Mluvit na serveru** — `POST /api/commentary/speak` (`commentary-runtime/2` body) → NarrativeRuntime manual admit (alias of `/api/commentary/runtime/speak`)
- **Offline validate** — `POST /api/commentary/validate` (`commentary-runtime/2` beat + bindings)
- **Runtime status** — `GET /api/commentary/runtime` (not legacy `/api/commentary/status`)
- **Channel cadence** — `byTapeChannel` on runtime status (kick/accepted/queued/selected/started/expired per catalog channel) rendered on this page; no event-name parsing / no global DEBUG (#273)
- **Proč ticho** — `GET /api/commentary/runtime/decisions` (NarrativeRuntime decision ring; not legacy `/api/commentary/decisions`)
- V2 commentary konfigurace se na této stránce neukládá. Upravuje se v `config.ini` a načítá přes `POST /config/reload`; legacy `commentary.*` ani `commentary.graph_runtime.mode` nejsou v `PUT /api/config` schématu.

**API**

| Method | URL | Poznámka |
| --- | --- | --- |
| `GET` | `/api/commentary/status` | backend, hlasy, nody grafu, rollout nastavení a sample řádek, `audioHint` (VAD) |
| `GET` | `/api/commentary/runtime` | `#284` commentary-runtime/2 subset from `project_runtime_status` (library/disabled when no provider; `APP_NARRATIVE_RUNTIME` or process-level `set_narrative_runtime`; does not start NarrativeRuntime) |
| `GET` | `/api/commentary/runtime/decisions?limit=20` | `#284` / `#273` commentary-runtime/2 decisions ring from NarrativeRuntime (`limit` clamp 1–100; newest-first; capacity `DECISION_CAPACITY=128`; additive to legacy `/api/commentary/decisions`) |
| `POST` | `/api/commentary/runtime/validate` | `#284` / `#273` offline validate against caller bindings (`commentary-runtime/2`; **200** even when `valid=false`; **400** malformed; no live runtime required) |
| `POST` | `/api/commentary/runtime/speak` | `#284` / `#273` manual speak via `NarrativeRuntime.try_manual_speak` + `ManualAdmissionLatch` (**202** accepted / **409** `speech_busy` / **422** `validation_failed` / **503** `component_unavailable`\|`mailbox_overloaded`\|`admission_timeout`; alias of public `/api/commentary/speak`) |
| `GET` | `/api/commentary/decisions?limit=20` | legacy speak/skip decisions; `{decisions, runtime}` |
| `POST` | `/api/commentary/validate` | `#284` / `#273` cut over to NarrativeRuntime offline validate (`commentary-runtime/2`; same handler as `/api/commentary/runtime/validate`) |
| `POST` | `/api/commentary/speak` | `#284` / `#273` cut over to NarrativeRuntime manual speak (`commentary-runtime/2`; same handler as `/api/commentary/runtime/speak`) |

`GET /api/commentary/assignments` was removed in #273: the route is unregistered and returns the server's generic 404 (not a commentary-runtime JSON tombstone; `error_not_found.json` remains a reserved machine golden only). Offline `render_assignments()` in `commentary/assignments.py` remains for CLI/docs.

`speak` nejdřív pustí TTS validator.

### GET /api/commentary/runtime

`#284` read-only mount of the `commentary-runtime/2` status subset produced by `project_runtime_status`.

V návrhu PR #393 čerpá blok `config` při startu i po aktualizaci z ověřené konfigurace komentáře. Zobrazuje generaci, otisky požadované a účinné konfigurace, pořadí změn a čekající klíče bez jejich hodnot. Při neplatné aktualizaci hlásí jinak připravený runtime `status = degraded` a `reason = disabled_invalid_config`. Režie zablokuje nové automatické podklady a zahodí i opožděnou odpověď na původní podklad. Platné `[commentary] enabled = false` také zablokuje novou automatickou řeč, ale nezpůsobí chybu konfigurace.

**URL**: `http://127.0.0.1:17321/api/commentary/runtime`

**Behavior**
- Additive to legacy `GET /api/commentary/status` (TTS test page); does not replace it.
- Status provider resolution: `APP_NARRATIVE_RUNTIME` on the aiohttp app first, then process-level `set_narrative_runtime` / `get_narrative_runtime` (race shadow fanout cutover path). If neither is set, returns a **disabled** library snapshot (no actor loop).
- Does **not** start `NarrativeRuntime.run()`, does **not** speak, and does **not** cut over live `CommentaryConsumer` EventSubscription.
- `#273` identity subset on `timeline` + fixed `language=en` + full idle `speech` shape + bounded `components.{llm,tts,tape,detectors,facts}`: `broadcastEpoch`, `streamEpoch`, `narrativeRunActive`, `streamActive`, `streamState`, `historyComplete`, plus schema-required session identity fields **all-or-none**: `sessionPlan`, `sessionRef`, `occurrenceId`, `lineageId`, `stage`. **Idle / disabled / incomplete context** → all five `null` (feat `f58c992`). **After valid `APPLY_CONTEXT_BATCH`** → live values from context timeline via `_session_identity_from_timeline` on `RuntimeStatus`, projected by `_timeline_session_identity` (feat `ccd0697`; satisfies `session_identity_all_or_none`). `sessionPlan` from timeline `sessionPlan` when valid, else from `sessionPlanRevision` + stages through current `stage` (`practice`|`qualifying`|`race`). Incomplete or invalid identity clears the whole set (including previously live values).
- `#273` catalog/config/episodes/byTapeChannel on `GET /api/commentary/runtime` (stub slice feat `03c34b2`; live wiring feat `bdb9633`; bounded projection feat `466c2f3`; pending-boundary lock feat — this PR): fixed `language: "en"`; `catalog` — packaged `narrative-catalog/2` hash via `load_narrative_catalog().require_catalog().catalog_hash` (fail-soft unloaded digest); const `eventIdentifierCount: 60`, `beatCount: 64`. `config` — live CONFIG_UPDATE ledger from cached `RuntimeStatus.config_ledger` (`desiredGeneration`, `desiredHash`, `effectiveHash`, `applySequence`, `pendingChanges`); invalid or cleared ledger → unloaded zeros. `pendingChanges` is value-free `{key,boundary,desiredGeneration}` only, sorted by `key`, capped at **128**; any malformed pending row fails closed to the unloaded config block. `episodes` — live counts from injected `EpisodeRegistry.status_counts()` via `RuntimeStatus.episode_counts` (`active`, `candidate`, `suspended`, `resolved` + `retainedCurrentCapacity`/`resolvedCapacity`); no registry → empty counts. `byTapeChannel` — live per-channel counters from injected `OpportunityQueue.tape_channel_status_counts()` via `RuntimeStatus.by_tape_channel` and shared `project_by_tape_channel_status` (`events/opportunity_queue.py`; also used by `_by_tape_channel_projection` in `events/narrative_ingress.py`): each row has all six keys `kick`, `accepted`, `queued`, `selected`, `started`, `expired` (internal `ChannelCounters` maps `spoken→accepted`, `consumed→started`); **projection bounds** — omit channels whose six counters are all zero, sort remaining channel IDs lexicographically, cap at **128** entries (`BY_TAPE_CHANNEL_STATUS_CAP`);  no queue or empty counters → `{}`. `queues.opportunities` — live `{depth,capacity,expired,evicted}` from `OpportunityQueue.queue_status_counts()` via `RuntimeStatus.opportunity_queue_counts` (feat decisions/queue-age slice); no queue → zeros with capacity 128. **Cohort funnel rates** are **not** JSON fields on `StatusResponse`; offline/tuning code uses pure helper `cohort_funnel_rates(counters)` in `events/opportunity_queue.py` — `kickToAccepted` = `accepted/kick` when `kick>0`, else `null`; `acceptedToQueued` = `queued/accepted` only when `accepted>0` and the speakable downstream signal `queued+selected+started+expired>0` (visual-only cohorts that end after `accepted` → `null`, not `0.0`); `selectedToStarted` = `started/selected` when `selected>0`, else `null`. `queues.opportunities` (depth 0, capacity 128).

The operator page at `/commentary` surfaces `byTapeChannel` cadence (kick/accepted/queued/selected/started/expired per catalog channel) from this status payload — no event-name parsing and no global DEBUG required (#273).

- `#273` `components.detectors` / `components.facts` (disabled-library zeros feat `03c34b2`; live projection feat `d13d6bd`; fact capacity health feat — branch `cursor/fact-health-273-cad3`, SHA pending): **`components.facts`** — live `viewRevision`, `active` (`len(facts[])`), `historicalSummaries` (`len(compactedSummaryRefs[])`), `historyComplete` from cached `RuntimeStatus` after planning `APPLY_CONTEXT_BATCH` (`fact_view_revision`, `fact_active_count`, `fact_historical_summary_count`, shared `history_complete`); zeros/`historyComplete: true` until first context. **Fact capacity health / recovery** (matches frozen `public-contracts.md`): `status`/`reason` are `ready`/`null` | `degraded`/`fact_capacity_evicted` | `unavailable`/`fact_capacity_exhausted`. **`historyComplete=false`** on FactView latches eviction for the rest of the narrative run (`fact_capacity_evicted`); projected `components.facts.historyComplete` is forced `false` while eviction is latched. Exhaustion (`fact_capacity_exhausted`) is latched via library hook `NarrativeRuntime.note_fact_capacity(...)` — FactView cannot carry diagnostics (frozen field set); upstream FactLedger wiring calls this when capacity is exhausted. A publishable FactView (non-empty `facts[]`) clears exhaustion only (moves `unavailable`→`degraded` if eviction still latched); eviction stays latched until recovery. Latches survive run close; **`narrative_run_opened`** clears both latches before ingesting that batch's FactView (which may immediately re-latch). **`ready`/`null`** restores only on a new lossless run (new narrative run open + lossless FactView with `historyComplete=true`). **`components.detectors`** — `status=ready`, `reason=null`; `disabled` is sorted `{id, reason}` rows from optional injected `DetectorBank.disabled_for_status()` via `NarrativeRuntime(detector_bank=...)` (reasons from `disable_for_run`); without bank → `disabled: []`.
- `#273` `components.llm` / `components.tts` (schema stubs feat `3670502`; live llm/tts residency projection feat `60565ae`; live tts `voice` + `quarantinedGeneration` (when set, `components.tts.reason` is `tts_start_timeout`|`tts_stop_timeout` and status is unavailable until a newer backend generation clears quarantine; `components.tape.enabled` reflects live writer attachment; `components.tape` with drops>0 projects `status=degraded` + `reason=tape_queue_drop`) feat `17a84eb`): `_llm_component_projection` / `_tts_component_projection` in `project_runtime_status`. **Without attached `LlmComponent`:** prior stub defaults — llm `generation=0`, `model="unconfigured"`, `residencyEvidence="not_requested"`, `lastAttempt=null`; tts `backend=null` (or speech backend when in `{sapi,espeak,supertonic}`), `backendGeneration` from speech lane or `0`, `quarantinedGeneration=null`, `voice=null`; both read `configGeneration` from CONFIG_UPDATE ledger `desiredGeneration` when present (else `0`). **With attached warmed `LlmComponent`** (`NarrativeRuntime(llm_component=...)`; race passes post-`warmup_qwen_component` instance): llm `generation=applied_generation`, `model` from component (set in warmup), `residencyEvidence` only public enum `warmup_succeeded`|`not_requested` (failed warmup → `not_requested`, `status=unavailable`, `reason=component_unavailable`); tts still speech-lane `backend`/`backendGeneration`; `configGeneration` from ledger for both. **`components.tts.voice`** (feat `17a84eb`): best-effort from cached CONFIG_UPDATE ledger bags — checks `effectiveValues` then `desiredValues` for `voice` or `commentary.tts.voice`; absent/empty → `null`. **`components.tts.quarantinedGeneration`** (feat `17a84eb`): mirrors `RuntimeStatus.speech_quarantined_generation` after speech **stop-deadline** timeout (`tts_backend_quarantined`); `null` when not quarantined. Cleared only when `COMPONENT_HEALTH_CHANGED` for `tts` arrives with `status=ready` and `generation > quarantinedGeneration` (`tts_quarantine_cleared`); equal/lower generation keeps `tts` `unavailable` (`tts_quarantine_held`). `lastAttempt` is `null` until the first **admitted** Qwen request completes (feat `19887aa`); warmup and authored backend do not set it. When set: `{requestId, outcome, ttfbMs, ttftMs, totalMs, reducerLagMs, terminalReason}` with outcome `succeeded|failed|cancelled|timed_out|stale` (`realization_timeout` → `timed_out`). Recorded by `RealizerService` via `record_qwen_last_attempt` / `build_last_attempt` in `qwen_transport.py`; projected via `RuntimeStatus.llm_last_attempt`.
- `#284` actor loop heartbeats on `GET /api/commentary/runtime`: additive `loop` object — `active` (true only while `NarrativeRuntime.run()` owns the actor; library enable-without-run stays `false`; feat `c2e02d4`), `lastReduceMonoMs` (`null` until first `reduce_next`; monotonic ms; feat `952cc1d`), `reduceCount` (monotonic reduce count; feat `952cc1d`), `supervisors` (camelCase map of attached `WorkerSupervisor.status_snapshot` payloads — `{running, restarts, lastError}`; race attaches `narrativeRuntime` + `narrativeShadow` via `NarrativeRuntime.attach_supervisor_heartbeat`; library without attach → `{}`; feat `952cc1d`).
- Current-fact model adapter adds `loop.supervisors.commentary_model` (the key intentionally retains its underscore). It is a model diagnostic snapshot, not a `{running,restarts,lastError}` worker record: `provider`, `mode`, `model`, `profile`, `enabled`, `busy`, `generation`, `preflight`, `attemptCount`, `lastReason`, `lastAttempt`, `recentAttempts` (last 100 maximum). Attempt records contain input event/beat/revision IDs, bundle/config/prompt hashes, model/mode/generation, monotonic start/completion and elapsed milliseconds, `accepted`, terminal `reason`, and bounded candidate `text`/`modelReported` when parsed. `attemptCount` is the retained deduplication-window count, not a lifetime metric. Shadow text and rejected candidates can appear here but never play. `accepted=true` means acceptance under the recorded wording policy, not confirmed factual accuracy or audio playback. No endpoint, token, headers or raw exception is exposed. The window is memory-only; export regularly for longer reviews. Configuration/status/review limits: [remote M1 guide](docs/v2.0.0/remote-commentary-microplan.md).
- With `[commentary.tape] enabled=true`, `loop.supervisors.commentary_trace` reports the separate `commentary-trace/1` diagnostic journal: `{path,queued,written,drops,bytes,error,complete}`. Its process-unique NDJSON file is under `commentary.tape.output_dir`, alongside the versioned NarrativeTape. Records include `accepted_source`, `runtime_reduction`, `director_decision`, `realization_requested`, `model_input`, `model_outcome`, `speech_selection` and `playback_accepted`, plus manifest/trailer. `model_input` contains structured request messages but no endpoint or headers; the active credential is redacted. `complete=false` or nonzero drops means the journal cannot prove absence of an event. `playback_accepted` is sink acceptance, not completed audible playback. The journal has fixed limits of 2,048 queued records, 256 KiB per record and 128 MiB per file; it is not the NarrativeTape replay schema.
- Model wording diagnostics add `wordingPolicy` (`strict`, `experimental_free`, `director_story`, `director_story_57`, `director_story_58`, or `director_story_59` with local providers restricted to `strict`). For remote text generated under `experimental_free`, `semanticCheck="not_enforced"` explicitly records that the independent whole-sentence grammar is observational; `strictWouldAccept` records whether that grammar would have accepted the text. A false result can coexist with an accepted free-wording candidate. The policy is frozen before model I/O and included in the configuration signature; changing policy cannot authorize an older completion. Shape, length, sentence count, freshness, cancellation and deadline checks still apply. These fields do not claim that the freely generated wording preserves actors, numbers or facts.
- Remote profile `M2/1` (#389) adds typed input facts and bounded playback-accepted history. In `experimental_free`, `groundingGuard` (`passed` or `rejected`) reports the additional partial claim/unit/number guard; rejection records `groundingReasons` and terminal reason `grounding_rejected`. `semanticCheck="not_enforced"` still denotes the full-sentence grammar, independently of this guard. A passed guard is not a complete factual correctness verdict. A valid model skip remains silent instead of selecting authored fallback; transport/shape/guard failures retain the same-current-bundle fallback. See [M2 input and history limits](docs/v2.0.0/remote-commentary-microplan.md#runtime-boundary). The 29 September stream supplied diagnostic evidence; follow-up changes await another audible test.
- Remote `director_story` with Director 5.6 reports `profile=Director/5.6/story`, `creativeFreedom=story` and `accepted_director_story` for accepted original wording. `strictWouldAccept` is diagnostic. `semanticCheck=not_enforced` records that literal sentence membership is not required. `groundingGuard` and `groundingReasons` report partial factual checks. `model_skip` is distinct from rejection. Compare the attempt with the actual speech selection and playback acceptance. The structured request is recorded in the existing model input trace when enabled.
- Remote `director_story_59` reports `profile=Director/5.9` and `accepted_director_story_59` on model success. Attempts expose `targetSeconds` and `maxWords` for the selected story. A finish with sufficient history targets 30–45 seconds. Only the race `FINISH` plan has 12 seconds to start speech. Corrections can invalidate the plan before the first audio output. Compare the selected text with `playback_accepted` and Supertonic output timing. Confirm audibility in the recording. See [Director 5.9](docs/v2.0.0/remote-commentary-microplan.md#director-59).
- Remote `director_story_58` reports `profile=Director/5.8` and `accepted_director_story_58` on success. Duration targets stay in attempt diagnostics. The request omits the on-board driver's name and the 5.7 opening cue. A model rejection can still produce a factual fallback. Check `playback_accepted` for opening delivery. Race positions during green running are estimates from lap progress. The existing `director57` finish projection can include `lowest_observed_position` after a stop. A V5 incident branch of `impact` means possible contact.
- Remote `director_story_57` reports `profile=Director/5.7`. Attempts expose `targetSeconds` (range), `maxWords`, `accepted_director_story_57` on success or `director_skip` for local editorial silence without a remote request. A prepared answer can expire before selection. Check playback separately. Supertonic logs `signalMonoMs` and `eventToSignalMs` at the PCM output boundary, including the estimated leading silence. This excludes hardware and stream buffering. An analysis targets 8–14 seconds with up to 38 words in two sentences. Its traced input includes `opening` and a typed `comparison` in place of competing race history. This does not change the runtime profile.
- [Director 5.6](docs/dokumentace/inflight/README.md#director-56) reports `profile=Director/5.6` and `loop.supervisors.commentary_model.recentAttempts[].creativeFreedom` for its remote `experimental_free` requests. `A` requests precise wording, `B` a controlled paraphrase and `C` a livelier battle call. This field describes the requested style. Check the attempt outcome and playback separately. Model `shadow` mode still allows the Director to select authored speech.
- `#273` decisions ring at `GET /api/commentary/runtime/decisions`; validate/speak at `POST /api/commentary/runtime/validate|speak` (thin slice landed; `ManualAdmissionLatch` rendezvous at feat `ca0f2f6`; public `/api/commentary/validate|speak` cut over to NarrativeRuntime handlers). Tape/`capture_unavailable` + detectors `disabled[]` health projection freeze (#273 goldens `status_component_tape_capture_unavailable.json`, `status_component_detectors_disabled.json`, `status_health_projections_library.json`). Live detectors/facts status projection landed feat `d13d6bd`. **#284 remainder:** master cutover only (human kick).

**Example (disabled / no provider)**

```json
{
  "schemaVersion": "commentary-runtime/2",
  "status": "disabled",
  "reason": null,
  "language": "en",
  "catalog": {
    "schemaVersion": "narrative-catalog/2",
    "hash": "sha256:c2841ece4a985cb99de18f635ab4d891e28c331637584c266fd97dadcb93e58b",
    "eventIdentifierCount": 60,
    "beatCount": 64
  },
  "config": {
    "schemaVersion": "commentary-config/2",
    "desiredGeneration": 0,
    "desiredHash": "sha256:0000000000000000000000000000000000000000000000000000000000000000",
    "effectiveHash": "sha256:0000000000000000000000000000000000000000000000000000000000000000",
    "applySequence": 0,
    "pendingChanges": []
  },
  "episodes": {
    "active": 0,
    "candidate": 0,
    "suspended": 0,
    "retainedCurrentCapacity": 64,
    "resolved": 0,
    "resolvedCapacity": 256
  },
  "byTapeChannel": {},
  "speech": {
    "state": "idle",
    "sourceKind": null,
    "utteranceId": null,
    "beatId": null,
    "opportunityId": null,
    "backend": null,
    "backendGeneration": null,
    "dispatchedAtMonoMs": null,
    "acceptedAtMonoMs": null,
    "lastTerminal": null
  },
  "components": {
    "llm": {
      "status": "ready",
      "reason": null,
      "generation": 0,
      "configGeneration": 0,
      "model": "unconfigured",
      "residencyEvidence": "not_requested",
      "lastAttempt": null
    },
    "tts": {
      "status": "ready",
      "reason": null,
      "backend": null,
      "backendGeneration": 0,
      "configGeneration": 0,
      "quarantinedGeneration": null,
      "voice": null
    },
    "tape": {
      "status": "disabled",
      "reason": null,
      "path": null,
      "size": 0,
      "drops": 0,
      "dropsByPriority": { "sample": 0, "normal": 0, "critical": 0 },
      "purposeCounts": []
    },
    "detectors": { "status": "ready", "reason": null, "disabled": [] },
    "facts": {
      "status": "ready",
      "reason": null,
      "viewRevision": 0,
      "active": 0,
      "historicalSummaries": 0,
      "historyComplete": true
    }
  },
  "queues": {
    "mailbox": { "depth": 0, "capacity": 64, "overflows": 0 },
    "opportunities": { "depth": 0, "capacity": 128, "expired": 0, "evicted": 0 }
  },
  "timeline": {
    "broadcastEpoch": 0,
    "streamEpoch": 0,
    "narrativeRunActive": false,
    "streamActive": null,
    "streamState": "unknown",
    "sessionPlan": null,
    "sessionRef": null,
    "occurrenceId": null,
    "lineageId": null,
    "stage": null,
    "historyComplete": true
  },
  "recovery": {
    "count": 0,
    "lossFirst": null,
    "lossLast": null,
    "safetyEffectCount": 0,
    "cancelledLane": null
  },
  "diagnostics": {
    "lastAdmissionReason": null,
    "admissionDiagnostics": [],
    "reasonCodes": []
  },
  "loop": {
    "active": false,
    "lastReduceMonoMs": null,
    "reduceCount": 0,
    "supervisors": {}
  }
}
```

**Diagnostics (`#284` actor/recovery reason codes):**
- `lastAdmissionReason` — latest mailbox `AdmissionResult.reason` (`accepted`, `coalesced`, `mailbox_evicted_update`, `mailbox_overloaded`, `deadline_admission_skipped`, `mailbox_recovery`, …).
- `admissionDiagnostics` — bounded unique admit-reason ring (overflow/coalesce/recovery visibility).
- `reasonCodes` — closed freeze-registry health set projected by `NarrativeRuntime` for operator/API: `history_incomplete`, `mailbox_history_incomplete`, `mailbox_recovery`, `mailbox_overloaded`, `mailbox_evicted_update`, `deadline_admission_skipped`, `capture_unavailable`, `component_unavailable`, `admission_timeout`, …. Same universe as `/health` `commentary.reason` (schema `HealthCommentarySummary`).
- Mailbox capacity is fixed at **64** (56 ordinary + 7 protected + 1 emergency); overflow surfaces as `mailbox_overloaded` / `mailbox_evicted_update` reason codes — there is no public capacity override INI key.


Golden subset lock: `tests/fixtures/commentary_runtime/status_ready_library.json` (catalog/config/episodes/byTapeChannel/opportunities/detectors/facts disabled-library zeros; feat `03c34b2`); `tests/fixtures/commentary_runtime/status_by_tape_channel.json` (live `byTapeChannel` row shape; feat `466c2f3`; listed in `tests/test_commentary_runtime_goldens.py` `REQUIRED_FIXTURES`); `tests/fixtures/commentary_runtime/status_components_llm_tts.json` (llm/tts schema-complete stubs without attached component; feat `3670502`); live llm warmup/residency rows in `tests/test_narrative_ingress.py` (feat `60565ae`); lastAttempt projection rows (feat `19887aa`); live facts/detectors projection rows (feat `d13d6bd`); `status_speech_idle.json` llm/tts shapes updated in feat `3670502`; `tests/fixtures/commentary_runtime/status_timeline_session_null.json` (timeline session identity all-or-none nulls when idle; feat `f58c992`); `tests/fixtures/commentary_runtime/status_identity_disabled.json` (disabled null session fields); `tests/fixtures/commentary_runtime/status_identity_after_context.json` (live session identity after valid APPLY_CONTEXT; feat `ccd0697`); `tests/fixtures/commentary_runtime/status_config_pending_boundaries.json` (fixed `language=en`, packaged catalog hash, value-free sorted/capped `config.pendingChanges`).

**Example (ready / after APPLY_CONTEXT — timeline session identity subset)**

Golden lock: `tests/fixtures/commentary_runtime/status_identity_after_context.json`.

```json
{
  "schemaVersion": "commentary-runtime/2",
  "status": "ready",
  "timeline": {
    "broadcastEpoch": 4,
    "streamEpoch": 1,
    "narrativeRunActive": true,
    "streamActive": true,
    "streamState": "active",
    "sessionPlan": {
      "revision": 1,
      "valid": true,
      "reason": null,
      "stages": ["practice", "qualifying", "race"]
    },
    "sessionRef": {
      "subSessionId": "42",
      "sessionNum": 2
    },
    "occurrenceId": "1:race:0",
    "lineageId": "1:race:0",
    "stage": "race",
    "historyComplete": true
  }
}
```

### GET /api/commentary/runtime/decisions

`#284` / `#273` read-only mount of the `commentary-runtime/2` decisions ring recorded by `NarrativeRuntime` on each StoryDirector consult (`selected` / `silence` / `replaced`) and on opportunity TTL expiry (`expired` + `terminalReason`, e.g. `expired_ttl`). `candidateSource` includes `event_opportunity` and `story_successor` (plus `episode_beat` / `filler` when seeded).

**URL**: `http://127.0.0.1:17321/api/commentary/runtime/decisions?limit=20`

**Behavior**
- Additive to legacy `GET /api/commentary/decisions` (CommentaryDirector speak/skip log); does not replace it.
- Provider resolution matches `GET /api/commentary/runtime` (`APP_NARRATIVE_RUNTIME` then process-level `set_narrative_runtime`). No provider → `{schemaVersion, runtime:false, decisions:[]}`.
- `limit` defaults to 20 and clamps to 1–100; rows are newest-first; ring capacity is `DECISION_CAPACITY` (128).
- Does **not** start the actor loop. Rows are projected by `build_runtime_decision_entry` / `build_terminal_decision_entry` / `project_runtime_decisions`.
- Goldens: `decisions_selected.json`, `decisions_story_successor.json`, `decisions_expired_ttl.json`.

**Example (selected)**

```json
{
  "schemaVersion": "commentary-runtime/2",
  "runtime": true,
  "decisions": [
    {
      "reducerSequence": 418,
      "atMonoMs": 90231,
      "decision": "selected",
      "reason": "highest_valid_candidate",
      "beatId": "battle.approach",
      "episodeId": "battle-ahead:3:17:22:4",
      "opportunityId": "opp:401",
      "tapeChannel": "race.battle.closing",
      "candidateSource": "event_opportunity",
      "candidateOrder": {"reducerSequence": 417, "sourceOrdinal": 0},
      "relation": "updates_active_episode",
      "urgency": "story",
      "score": 68.5,
      "threshold": 35.0,
      "runnerUp": {"beatId": "battle.pursuit", "score": 56.0},
      "terminalReason": null
    }
  ]
}
```

Invalid `limit` query values fall back to the default **20** (clamped to 1–100); the handler does not return 400.

### POST /api/commentary/runtime/validate

`#284` / `#273` offline validate: projects caller-supplied EN text against one `beatId` and immutable `actorBindings` / `factBindings` via `project_validate_response` (`events/narrative_validate_projection.py`).

**URL**: `http://127.0.0.1:17321/api/commentary/runtime/validate`

**Method**: `POST`

**Content-Type**: `application/json`

**Behavior**
- Write transport: direct loopback peer + exact `X-Requested-With: irswitch` (else **403** `forbidden`); `Content-Type: application/json` and body ≤64 KiB (else **400** `invalid_request`).
- Public `POST /api/commentary/validate` is cut over to this handler; `/api/commentary/runtime/validate` remains an alias.
- **Offline** — does not read live `NarrativeRuntime` state, roster, or Qwen; no provider required.
- Syntactically valid requests always return **200** with a `ValidateResponse` body; `valid` is `false` when any issue has severity `error`.
- Malformed requests (schema/ binding violations) return **400** with `commentary-runtime/2` error envelope `{schemaVersion, error: {code, fields, message}}` (`code`: `invalid_json` | `invalid_request`).

**Request** (`commentary-runtime/2`): exact keys only — `schemaVersion`, `text` (1–512 chars, no control chars), `beatId`, `evaluationAtMonoMs`, `actorBindings` (0–16 actors, 1–8 aliases each), `factBindings` (1–32 full `atomic-fact/2` `AtomicFact` rows validated via `AtomicFact.from_dict` + FactRegistry; actors must cover fact subjects/objects exactly). Unknown top-level fields, incomplete/unknown AtomicFact fields, or unregistered predicates → **400** `invalid_request`.

**Example (supported)** — golden `tests/fixtures/commentary_runtime/validate_supported.json`:

```json
{
  "schemaVersion": "commentary-runtime/2",
  "valid": true,
  "beatId": "battle.approach",
  "issues": [],
  "claims": [
    {
      "predicate": "battle.approaching",
      "subjectId": "hero",
      "objectId": "car:22",
      "verdict": "supported"
    }
  ]
}
```

**Example (rejected, actor reversed)** — golden `tests/fixtures/commentary_runtime/validate_rejected.json`: `valid: false`, issue `actor_reversed`.

### POST /api/commentary/runtime/speak

`#284` / `#273` manual EN speak: admits one utterance through `NarrativeRuntime.try_manual_speak` with a one-shot `ManualAdmissionLatch` (`events/narrative_manual_latch.py`; default `ADMISSION_TIMEOUT_S=1.0`).

**URL**: `http://127.0.0.1:17321/api/commentary/runtime/speak`

**Method**: `POST`

**Content-Type**: `application/json`

**Behavior**
- Public `POST /api/commentary/speak` is cut over to this handler; `/api/commentary/runtime/speak` remains an alias.
- Provider resolution matches status mount (`APP_NARRATIVE_RUNTIME` then `get_narrative_runtime()`). Provider must expose `try_manual_speak`.
- Requires `schemaVersion: commentary-runtime/2` and `language: en`. Does **not** use legacy CSRF middleware (same as public cut-over path).
- Allocates a latch per `requestId`, nonblocking-admits `MANUAL_SPEAK_REQUEST`, then awaits actor resolution (default 1s). `_on_manual` claims the latch before lane mutation and resolves `accepted` / `speech_busy` / `component_unavailable`. On timeout the caller abandons the latch and returns `admission_timeout`; the abandoned latch stays registered so a later reduce cannot speak (`ignored_stale_or_inapplicable` / `manual_abandoned`).
- When the actor loop is **not** running, `try_manual_speak` reduces inline (`reduce_inline` default) so library/HTTP tests stay deterministic; when the actor loop **is** running, admission waits on the latch instead of inline reduce.
- Does **not** start the actor loop by itself (do not call `try_manual_speak` concurrently with `run()` in library tests).

**Request** (`commentary-runtime/2`): exact keys `schemaVersion`, `text`, `language` only (`language` must be `en`; `text` is normalized Unicode length 1–400 with no control characters). Unknown fields (e.g. `force`, backend/voice overrides) → **400** `invalid_request`. `admittedState` on **202** is exactly `committed` after atomic dispatch.

**Responses**

| Status | Body | When |
| --- | --- | --- |
| **202** | `{schemaVersion, accepted: true, requestId, admittedState}` | Manual speak admitted (`admittedState` exactly `committed`) |
| **409** | `{schemaVersion, error: {code: speech_busy, …}}` | Speech lane busy |
| **422** | `{schemaVersion, error: {code: validation_failed, …}}` | Missing/invalid `text` or command construction failed |
| **503** | `{schemaVersion, error: {code: component_unavailable\|mailbox_overloaded\|admission_timeout, …}}` | No provider / no `try_manual_speak` / mailbox full / reduce miss / latch await timed out |
| **400** | `{schemaVersion, error: {code: invalid_json\|invalid_request, …}}` | Bad JSON or wrong `schemaVersion` / `language` |

**Example (accepted)** — shape from golden `tests/fixtures/commentary_runtime/speak_accepted.json` (`requestId` is server-generated, e.g. `manual:7f5b`):

```json
{
  "schemaVersion": "commentary-runtime/2",
  "accepted": true,
  "requestId": "manual:7f5b",
  "admittedState": "committed"
}
```

**Example (mailbox overloaded)** — golden `tests/fixtures/commentary_runtime/error_mailbox_overloaded.json` (and siblings `error_speech_busy.json`, `error_component_unavailable.json`, …) are frozen against `docs/v2.0.0/machine/api-goldens.json` via `tests/test_commentary_runtime_goldens.py`.

**Example (admission timeout)** — golden `tests/fixtures/commentary_runtime/error_admission_timeout.json`:

```json
{
  "schemaVersion": "commentary-runtime/2",
  "error": {
    "code": "admission_timeout",
    "fields": {},
    "message": "Bounded public detail."
  }
}
```

### GET /api/commentary/decisions (legacy)

Legacy CommentaryDirector speak/skip log (`{decisions, runtime}`). Unrelated to the NarrativeRuntime ring above.

 Neplatný řádek → 400, audio se nespustí.

**Decision reason codes** (`action` = `spoken` \| `skipped`):

| reason | Význam |
| --- | --- |
| `spoken` | řádek odeslán do TTS sinku |
| `disabled` | `commentary.enabled=false` |
| `busy` | TTS ještě hraje předchozí řádek |
| `global_cooldown` | `commentary.cooldown_s` |
| `no_speak_phase` | envelope phase není ENTER/RESULT/EXIT |
| `no_node` | žádný uzel v grafu pro event type |
| `node_cooldown` | per-node cooldown |
| `hr_gate` | emoce mimo `hr_states` uzlu |
| `no_variant` | prázdný emotion bucket |
| `slot_unbound` | žádný řádek bez nevyplněných `{slot}` |
| `validator_reject` | `validate_utterance` odmítl |

Config: `commentary.decision_log_size` (default 32). Live readiness matrix: [docs/commentary_live_node_matrix.md](docs/commentary_live_node_matrix.md).

### WS /ws/overlay

Po připojení přijde [úvodní snapshot](#get-apioverlaysnapshot) včetně `theme` a `assets` (relativní cesty pod `/overlay/web/`). V5 využívá stávající zprávy a po připojení obnovuje platné příběhy ze `STATE_SNAPSHOT.activeStories`. Aktualizace stavu se slučují, události odcházejí hned. Frontend opakuje připojení po 1, 2, 5 a 10 sekundách.

Událost `format=v4` může obsahovat nepovinný objekt `director57` s údaji o konkrétním pozorování. Například `closer_side` rozlišuje `ahead` a `behind`, `gap_change` rozlišuje `closing` a `opening`. `class_finish` je pořadí ve třídě a `best_observed_position` nejlepší zachycené pořadí ve stejné klasifikaci. Při chybějících údajích zůstává dosavadní zobrazení. V5 přiřadí údaj ze zprávy ke stejnému ID události v aktivním příběhu a porovná sousedy s aktuálními daty závodu.

Ikony se stavovou barvou (`currentColor`) se na HUD kreslí přes CSS `mask-image`, ne jako `<img>`.

### V4 event envelopes (`v2_payload=true`)

Když je v `config.ini` zapnuto `[event_engine] v2_payload = true`, transientní overlay eventy na `WS /ws/overlay` používají **V4 obálku** místo legacy `{type, name, phase, channel, …}`. Legacy tvar zůstává, dokud je flag vypnutý (výchozí).

**Zprávy na stejném socketu**

| `type` | Kdy | Účel |
|--------|-----|------|
| `snapshot` | hned po connectu | race / bio / system + `activeEvents` (legacy aktivní eventy) |
| `STATE_SNAPSHOT` | vždy po connectu a coalesced po změně V4 stories | autoritativní seznam aktivních V4 příběhů (`activeStories`), i prázdný |
| `state` | coalesced | doménový patch (`race`, `bio`, `system`) |
| `event` | okamžitě | transientní událost — legacy nebo V4 podle flagu |

**Fáze (`phase`) — v1 wire**

| Phase | Význam |
|-------|--------|
| `ENTER` | začátek příběhu / widgetu |
| `ACTIVE` | držení persistentního widgetu (manager může poslat hned po `ENTER`, např. battle / pit) |
| `UPDATE` | in-place refresh metrik / copy |
| `RESULT` | jednorázový výsledek (lap complete, finish, battle won, …) |
| `EXIT` | ukončení příběhu (expirace, preemption, session reset) |

Schéma definuje také `COMPACT`, `SUSPEND`, `RESUME`; v1 je většinou neposílá.

**V4 event tvar** (`format: "v4"`):

```json
{
  "type": "event",
  "format": "v4",
  "schemaVersion": "1.0",
  "eventId": "subsession:0:LAP_COMPLETE:42",
  "sequence": 42,
  "sessionId": "subsession:0",
  "eventType": "LAP_COMPLETE",
  "mode": "RACE",
  "phase": "RESULT",
  "monotonicMs": 120000,
  "priority": 10,
  "dedupeKey": "lap:12",
  "correlationId": "run:1:lap:12",
  "storyKey": "run:1:lap:12",
  "subject": { "carId": "player" },
  "metrics": { "lap": 12, "lapTime": 92.4, "runEpoch": 1 },
  "copy": { "headlineToken": "lap.headline", "statusToken": "lap.status" },
  "presentation": {
    "widget": "lap_complete",
    "zone": "EVENT",
    "preferredState": "RESULT",
    "minHoldMs": 2500,
    "maxHoldMs": 12000
  },
  "reason": { "detector": "lap", "rules": [], "suppressedAlternatives": [] }
}
```

Časy v `metrics` jsou **sekundy** (iRSDK float). HUD je formátuje jako `m:ss.fff` a delty jako `+0.318` / `-0.418`. Do WS neposílej předformátované stringy.

`runEpoch` rozlišuje opakované starty pod stejným iRacing session klíčem. Po potvrzeném přetočení `SessionTime` se zvýší a `correlationId` dostane prefix `run:<epoch>:`. ENTER/UPDATE/EXIT z předchozího runu se proto nemohou spárovat s novým závodem.

Event, který může sdílet commentary a overlay lifecycle, nese objekt `miniStory`:

```json
{
  "storyId": "story:1:42",
  "storyRevision": 2,
  "runEpoch": 1,
  "heroOrderRevision": 3,
  "correlationId": "run:1:battle:hunting:17",
  "eventType": "HUNTING",
  "state": "speaking"
}
```

`state` je `ready`, `building`, `committed`, `speaking`, `resolved`, `completed`, `interrupted` nebo `invalidated`. Vyšší `storyRevision` je autoritativní; opožděný nižší stav se ignoruje.

**`STATE_SNAPSHOT`** — vždy druhá zpráva po reconnectu; dále při změně autoritativního seznamu. Seznam slučuje živý source snapshot s kartami, které drží MiniStory presentation lease. Běžný source `EXIT` leased kartu přepne na `RESULT`, ale odstraní ji až TTS `completed`/`interrupted`/`invalidated` nebo reset. Poslední odstranění a session reset posílají `activeStories: []`. Nezměněný seznam se znovu neposílá:

```json
{
  "type": "STATE_SNAPSHOT",
  "activeStories": [
    {
      "eventType": "HUNTING",
      "phase": "ACTIVE",
      "sequence": 7,
      "correlationId": "run:1:battle:hunting:17"
    }
  ]
}
```

Frontend (`overlay.js`) promítá změny ze snapshotů průběžně. Karta řízená životním cyklem příběhu nepoužívá běžný časovač `minHoldMs`/`maxHoldMs`. Ostatní karty zachovávají původní chování. Při `race.connected = false` přidá frontend `html.overlay-idle` a skryje karty. Ve V4 zůstane SYSINFO viditelné.

### Overlay session tape (JSONL)

Když je `[overlay] session_tape = true` (výchozí), při PRACTICE/QUALIFYING/RACE vzniká soubor `recordings/overlay-<utc>-<subsession>-<sessionNum>.jsonl`. SDK `Warmup` se pro overlay/tape mapuje na `PRACTICE`, ale původní `session_type=Warmup` a číslo session zůstávají v iRacing statusu. Zdroj typu je aktivní řádek `SessionInfo.Sessions[SessionNum]` (YAML) přes `extract_session_type()`; live telemetry `SessionType` v moderním irsdk chybí. `WeekendInfo.EventType` je produkt víkendu (často Race), ne aktuální session — proto se nepoužívá.

Každý řádek má hodiny v sekundách:

| Pole | Význam |
|------|--------|
| `t` | sync clock: `t_stream` jinak `t_session` jinak `t_mono` |
| `t_mono` | od otevření tape — **tohle používá `--replay`** (nespí na VOD offsetu) |
| `t_stream` | od startu OBS streamu (`null` když nestreamuješ) |
| `t_session` | iRacing `SessionTime` |
| `t_green` | od prvního `SessionState=4` (Racing) v aktuálním `run_epoch` |

Každý řádek navíc nese `run_epoch`. Potvrzený restart závodu ve stejné session zachová soubor, `t_mono` i `t_stream`, zapíše řádek `run_reset` a vynuluje pouze původ `t_green` pro nový run.

`type`: `header`, `event` (WS obálka), `decision`, `stories`, `scene`, `green`, `run_reset`, `stream_origin`, `commentary`, `llm_polish`. Telemetry ticky se nezapisují. `--replay` skipne `header`/`decision`/`commentary`/`llm_polish`/`scene`/`green`/`run_reset`.

Řádky `commentary` a `llm_polish` se zapisují **jen při runtime DEBUG** (`GET/POST /logging/level` → `DEBUG`) — pro offline vyhodnocení speak/skip a LLM request/response bez spamu na disk. Ostatní tape typy (`event`, `decision`, …) zůstávají pod `[overlay] session_tape`.

| Typ | Obsah |
|-----|--------|
| `commentary` | enqueue/speak/skip a MiniStory lifecycle (`action`, `reason`, `eventType`, `nodeId`, `text`, `storyId`, `storyRevision`, `runEpoch`, `heroOrderRevision`, …) |
| `llm_polish` | jeden polish pokus (`outcome`, `skeleton`, `spoken`, `request`, `response`, `latencyMs`, …) |

**Event catalog**

Mapování `eventType` → renderer state, debug inject key a family:

- soubor: [`src/irswitch/web/themes-v4/event_catalog.json`](src/irswitch/web/themes-v4/event_catalog.json)
- golden acceptance URLs: [`src/irswitch/web/overlay/GOLDEN_V4.md`](src/irswitch/web/overlay/GOLDEN_V4.md)

V1 catalog: **33** wired states (manifest 35; `composure_test` / `high_load` deferred). Povolené debug názvy: `GET /api/overlay/debug/events`.

Související flagy: viz [CONFIG.md](CONFIG.md) — `[event_engine]` (`v2_payload`, `practice`, `quali_projection`, …) a `[overlay]` (`v4_assets`, `v4_renderer`).

### GET /api/overlay/snapshot

JSON snapshot + `theme` + `assets` (stejný payload jako první WS zpráva). Chybějící soubor je `null`, overlay spadne na CSS desku.

V návrhu PR #393 obsahují HTTP snapshot i úvodní zpráva WebSocketu objekt `v5` pro spuštění rendereru. Pole `renderer` a `sysinfo` odpovídají volbám `v5_renderer` a `v5_sysinfo` v INI i při změně zobrazení přes URL. Pole `language` a `copyCatalog` dodávají jazyk a texty HUD. Při zapnuté V5 a platné konfiguraci komentáře může `driverLabel` obsahovat přezdívku z `[commentary] driver_nickname`. Jinak je prázdné.

Objekt `race` může podle dostupnosti obsahovat také `track_name`, `class_name`, `car_number`, `player_name` a `total_laps`. Číslo vozu je text, který zachovává počáteční nuly.

### POST /overlay/debug/emit

Body: `{ "name": "hunting" }`. Povolené názvy: `GET /api/overlay/debug/events`.

Security: jen localhost + header `X-Requested-With: irswitch`.

### GET /api/config

Vrací `schema`, `overlay` hodnoty a redacted `switcher` (OBS password je `***`).

### PUT /api/config

Body: `{ "values": { "sampling.default_hz": 6 } }`. Atomický zápis INI + `.bak`. Response: `applied`, `applied_live`, `needs_restart`.

Legacy `commentary.*` klíče nejsou součástí tohoto schema-driven endpointu a vrací chybu neznámého klíče. V2 commentary se zapisuje do přesných INI sekcí z `CONFIG.md` a aktivuje přes `POST /config/reload`, který vlastní ConfigLedger generace.

Security: localhost + CSRF header. Neznámé klíče a path traversal se odmítnou.

The model diagnostic block also includes `speechEnabled`, `totalAttempts` and `recentSelections` (100 records). A selection exposes event/bundle identity, source (`remote`, `local`, `authored`), model, text and `played`; only PLAYBACK_ACCEPTED sets `played=true`. A changed configuration makes a previously successful preflight `stale`.
