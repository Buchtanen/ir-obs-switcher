# Konfigurace aplikace

Kompletní popis všech konfiguračních parametrů v `config.ini`.

Viz `config/config.example.ini` pro kompletní příklad konfigurace.

Studio ukládá revize story definic do `studio-definitions.json` vedle aktivního
config souboru. Nejde o nové INI klíče ani druhý writer konfigurace; vybraná revize
platí až při příštím startupu. Limity/fallback: [studio-definitions.md](docs/studio-definitions.md).

## Obsah

- [Sekce `[app]`](#sekce-app---základní-nastavení)
- [Sekce `[iracing]`](#sekce-iracing---iracing-detekce)
- [Sekce `[obs]`](#sekce-obs---obs-websocket-připojení)
- [Sekce `[switching]`](#sekce-switching---logika-přepínání-scén)
- [Sekce `[hotkeys]`](#sekce-hotkeys---globální-hotkey-volitelné)
- [Sekce `[scenes]`](#sekce-scenes---mapování-módu-na-obs-scény)
- [Sekce `[dashboards]`](#sekce-dashboards---html-dashboardy-volitelné)
- [Sekce `[companion_apps]`](#sekce-companion_apps---studio-readiness)
- [Sekce `[stream_chapters]`](#sekce-stream_chapters---kapitoly-streamu-přes-ws-volitelné)

---

## Sekce `[app]` - Základní nastavení

### `http_host` (výchozí: `127.0.0.1`)

IP adresa, na které běží HTTP server.

**Kdy použít**: 
- `127.0.0.1` - pouze lokální přístup (výchozí, bezpečnější)
- `0.0.0.0` - přístup z jiných počítačů v síti

**Příklad**: 
```ini
http_host = 0.0.0.0
```

### `http_port` (povinné)

Port pro HTTP server a WebSocket.

**Validace**: musí být v rozsahu **1–65535** (jinak startup selže s `ValueError`).

**Kdy použít**: Změň pokud je port obsazený jinou aplikací.

**Příklad**: 
```ini
http_port = 17321
```

### `log_level` (výchozí: `INFO`)

Úroveň logování: `DEBUG`, `INFO`, `WARNING`, `ERROR`.

**Kdy použít**: 
- `DEBUG` - pro ladění problémů (zobrazuje všechny detaily)
- `INFO` - normální provoz (doporučeno)
- `WARNING` - jen varování a chyby
- `ERROR` - pouze chyby

**Příklad**: 
```ini
log_level = DEBUG
```

**Runtime toggle (nepersistuje)**: `POST /logging/level` s `{"level":"DEBUG"}` nebo `{"level":"INFO"}` změní úroveň jen pro běžící proces (GR badge/tlačítko). Po restartu se znovu použije `app.log_level` z INI. Změna `log_level` v INI + hot-reload **neaplikuje** logging handlers — viz Hot-reload / needs restart.

### `notifications_enabled` (výchozí: `true`)

Zapne/vypne Windows notifikace při změně připojení.

**Kdy použít**: Nastav na `false` pokud nechceš notifikace.

**Příklad**: 
```ini
notifications_enabled = false
```

### `log_file` (volitelné)

Cesta k souboru pro logování s rotací.

**Kdy použít**: Pokud chceš ukládat logy do souboru pro pozdější analýzu.

**Jak to funguje**: Logy se ukládají do souboru s automatickou rotací (když dosáhne `log_max_bytes`, vytvoří se nový soubor).

**Příklad**: 
```ini
log_file = logs/irswitch.log
```

**Poznámka**: Cesty jsou relativní k working directory (adresáři, ze kterého spouštíš aplikaci).

### `log_max_bytes` (výchozí: `10485760` = 10 MB)

Maximální velikost log souboru před rotací (v bajtech).

**Kdy použít**: Uprav podle potřeby - větší soubory = více historie, ale více místa na disku.

**Jak to funguje**: Když log soubor dosáhne této velikosti, vytvoří se nový soubor a starý se přejmenuje.

**Příklad**: 
```ini
log_max_bytes = 10485760  # 10 MB
```

### `log_backup_count` (výchozí: `5`)

Počet backup log souborů, které se uchovávají.

**Kdy použít**: Uprav podle potřeby - více backupů = více historie, ale více místa na disku.

**Jak to funguje**: Aplikace uchovává X nejnovějších rotovaných log souborů, starší se mažou.

**Příklad**: 
```ini
log_backup_count = 5
```

### `log_colors` (výchozí: `true`)

Zapne/vypne barevný výstup v konzoli.

**Kdy použít**: 
- `true` - barevné logy pro lepší čitelnost (doporučeno)
- `false` - prostý text bez barev (např. pokud terminál nepodporuje barvy)

**Jak to funguje**: Používá ANSI escape codes pro barvy (na Windows automaticky aktivuje podporu).

**Příklad**: 
```ini
log_colors = true
```

### `language` (výchozí: `CS`)

Jazyk rozhraní aplikace.

**Podporované jazyky**: 
- `CS` - čeština (výchozí)
- `EN` - angličtina
- `DE` - němčina
- `FR` - francouzština
- `SP` - španělština
- `PL` - polština
- `HU` - maďarština

**Kdy použít**: Nastav podle preferovaného jazyka pro zobrazení textů v dashboardu a event logu.

**Jak to funguje**: Aplikace automaticky použije zvolený jazyk pro všechny texty v HTML dashboardech a event logu.

**Příklad**: 
```ini
language = EN
```

**Poznámka**: Pokud je nastaven neplatný jazyk, použije se výchozí čeština (CS).

**Více informací**: Viz [LOCALIZATION.md](LOCALIZATION.md) pro detailní popis lokalizace.

---

## Sekce `[iracing]` - iRacing detekce

### `poll_hz` (povinné)

Frekvence čtení dat z iRacing SDK (polling rate).

**Validace**: musí být **>= 1** (jinak startup selže s `ValueError`; `0` by způsobilo dělení nulou v main loopu).

**Kdy použít**: 
- Nižší hodnoty (3-5 Hz) = menší zátěž CPU, pomalejší reakce
- Vyšší hodnoty (10-20 Hz) = rychlejší reakce, větší zátěž

**Doporučení**: `5` Hz je dobrý kompromis (200ms interval).

**Příklad**: 
```ini
poll_hz = 5
```

### `quit_stall_seconds` (výchozí: `0.4`)

Práh pro detekci ukončení iRacing (v sekundách).

**Kdy použít**: 
- Pokud se QUIT detekuje příliš brzy → zvyš hodnotu (např. `0.6`)
- Pokud se QUIT nedetekuje → sniž hodnotu (např. `0.3`)

**Jak to funguje**: Aplikace detekuje, když `SessionTime` přestane měnit hodnotu.

**Příklad**: 
```ini
quit_stall_seconds = 0.4
```

---

## Sekce `[obs]` - OBS WebSocket připojení

### `ws_url` (povinné)

WebSocket URL OBS serveru.

**Kdy použít**: Změň pokud OBS běží na jiném počítači nebo portu.

**Příklad**: 
```ini
ws_url = ws://127.0.0.1:4455  # lokální
ws_url = ws://192.168.1.100:4455  # síť
```

### `password` (povinné)

Heslo pro OBS WebSocket server.

**Kdy použít**: Musí odpovídat heslu nastavenému v OBS (Tools → WebSocket Server Settings).

**Příklad**: 
```ini
password = tvé_obs_heslo
```

### `required_profile` (volitelné)

Název OBS profilu, který musí být aktivní.

**Kdy použít**: Pokud máš více OBS profilů a chceš, aby switcher fungoval jen s konkrétním.

**Jak to funguje**: Pokud je nastaven, aplikace kontroluje, zda je aktivní tento profil. Pokud ne, nepřepíná scény.

**Příklad**: 
```ini
required_profile = RacingProfile
```

---

## Sekce `[switching]` - Logika přepínání scén

### `autoswitch_default` (povinné)

Výchozí stav automatického přepínání při startu.

**Kdy použít**: 
- `true` - automatické přepínání zapnuté hned po startu
- `false` - automatické přepínání vypnuté (musíš ho zapnout ručně přes API nebo dashboard)

**Příklad**: 
```ini
autoswitch_default = true
```

### `debounce_ms` (povinné)

Čekací doba před přepnutím scény po změně módu (v milisekundách).

**Validace**: musí být **>= 0**.

**Kdy použít**: 
- Vyšší hodnoty (1000-2000ms) = stabilnější, ale pomalejší reakce
- Nižší hodnoty (500-900ms) = rychlejší reakce, ale může dojít k flappingu

**Jak to funguje**: Po změně módu čeká X ms, než skutečně přepne scénu (zabraňuje flappingu).

**Doporučení**: `900` ms je dobrý kompromis.

**Příklad**: 
```ini
debounce_ms = 900
```

### `cooldown_ms` (povinné)

Minimální interval mezi přepnutími scén (v milisekundách).

**Validace**: musí být **>= 0**.

**Kdy použít**: 
- Vyšší hodnoty (1500-2000ms) = zabraňuje příliš rychlému přepínání
- Nižší hodnoty (500-1000ms) = umožňuje rychlejší přepínání

**Jak to funguje**: Po přepnutí scény musí uplynout X ms před dalším přepnutím.

**Doporučení**: `1000` ms (1 sekunda).

**Příklad**: 
```ini
cooldown_ms = 1000
```

### `override_seconds` (povinné)

Délka trvání manuálního override scény (v sekundách).

**Validace**: musí být **>= 0**.

**Kdy použít**: 
- Vyšší hodnoty (180-300s) = override trvá déle
- Nižší hodnoty (60-120s) = override trvá kratší dobu

**Jak to funguje**: Když použiješ override přes API nebo dashboard, trvá X sekund než se vrátí automatické přepínání.

**Doporučení**: `120` sekund (2 minuty).

**Příklad**: 
```ini
override_seconds = 120
```

### `safe_scene` (povinné)

Název scény, která se použije když není iRacing připojen nebo při chybách.

**Kdy použít**: Nastav na scénu, která je bezpečná pro zobrazení (např. menu, idle scéna).

**Příklad**: 
```ini
safe_scene = Idle
```

### `auto_start_broadcast` (výchozí: `false`)

Automatické spuštění OBS broadcastu během loadingu iRacing.

**Kdy použít**: 
- `true` - pokud chceš automaticky spouštět stream během loadingu
- `false` - pokud chceš spouštět stream ručně

Přenos nejdřív vyber v OBS a switcher spusť před iRacingem. Při načítání se aplikace jednou pokusí spustit připravený přenos podle `auto_start_at_percent`. Pokud se simulátor načte dříve, proběhne stejná kontrola při vstupu do první scény `LOBBY`, `RACE` nebo `REPLAY`. Krátký výpadek SDK během jízdy nezahájí nové měření. Automatické ukončení se zapíná samostatně přes `auto_stop_stream`.

**Co se měří**: Clock startuje, když naskočí proces `iRacingSim64DX11.exe` (SDK ještě není připojené). Do historie se zapíše až první in-sim OBS scéna (`LOBBY` / `RACE` / `REPLAY`) — ne okamžik auto-startu a ne QUIT leftover. Typický cold start na tomhle stroji je ~55 s; při `auto_start_at_percent = 50` tedy stream ~27–28 s po procesu.

**Příklad**: 
```ini
auto_start_broadcast = true
```

### `auto_start_at_percent` (výchozí: `50`)

Procento průměrné doby loadingu, kdy se spustí broadcast (0-100).

**Kdy použít**: 
- `30-50` - spustí se brzy během loadingu
- `70-90` - spustí se později, téměř na konci loadingu

**Jak to funguje**: Pokud průměrný loading (proces → in-sim scéna) trvá 55 s a nastavíš `50`, broadcast se spustí po ~27.5 s. Průměr se bere z `data/loading_history.json` (posledních až 50 záznamů). Bez historie se použije `default_loading_time_seconds`.

**Příklad**: 
```ini
auto_start_at_percent = 50
```

### `default_loading_time_seconds` (výchozí: `12.0`)

Výchozí doba loadingu, pokud nemáš historii (použije se při prvním spuštění).

**Kdy použít**: Nastav podle typické doby loadingu na tvém systému.

**Jak to funguje**: Aplikace zapisuje dobu od naskočení procesu hry do první in-sim scény a z toho počítá průměr. Při prvním spuštění (prázdná historie) použije tuto hodnotu. QUIT / zmizení procesu bez vstupu do hry se nezapisuje.

**Příklad**: 
```ini
default_loading_time_seconds = 12.0
```

### `auto_stop_stream` (výchozí: `false`)

Automatické zastavení OBS streamu po ukončení iRacing (QUIT mód).

**Kdy použít**: 
- `true` - pokud chceš automaticky zastavit stream po ukončení hry
- `false` - pokud chceš zastavit stream ručně

**Příklad**: 
```ini
auto_stop_stream = true
```

### `stop_stream_after_seconds` (výchozí: `30`)

Po přechodu do `QUIT` se odpočítává prodleva pro zastavení právě běžícího přenosu. Návrat na bezpečnou scénu po 15 sekundách časovač neruší. Pokud mezitím znovu spustíš simulátor, vrátíš se do hry nebo OBS ohlásí změnu vysílání, původní odpočet skončí.

**Kdy použít**: 
- Nižší hodnoty (10-20s) - zastaví se rychle po ukončení
- Vyšší hodnoty (30-60s) - zastaví se později (dává čas na ukončení hry)

**Příklad**: 
```ini
stop_stream_after_seconds = 30
```

---

## Sekce `[hotkeys]` - Globální hotkey (volitelné)

### `restart_hotkey` (volitelné)

Globální klávesová zkratka pro RESTART mód.

**Kdy použít**: Pokud chceš mít možnost přepnout na RESTART scénu při ukončení iRacing (např. pro VR restarty).

**Jak to funguje**: Drž tuto kombinaci kláves když ukončuješ iRacing → aplikace detekuje QUIT a přepne na RESTART scénu místo QUIT.

**Formát**: `modifier+modifier+key` (např. `ctrl+shift+f7`, `alt+r`)

**Příklad**: 
```ini
restart_hotkey = ctrl+shift+f7
```

---

## Sekce `[scenes]` - Mapování módu na OBS scény

Mapování jednotlivých módů iRacing na názvy OBS scén.

**Důležité**: Názvy scén musí přesně odpovídat názvům scén v OBS (case-sensitive)!

### `IDLE` (povinné)

Název OBS scény pro IDLE mód (menu/lobby).

**Kdy nastává**: Když je iRacing v menu nebo lobby.

**Příklad**: 
```ini
IDLE = Idle
```

### `GARAGE` (povinné)

Název OBS scény pro GARAGE mód (garáž ve hře).

**Kdy nastává**: Když je vidět iRacing garage screen (`IsGarageVisible`). Samotné `IsInGarage` / `PlayerCarInGarage` nestačí — ty znamenají jen fyziku auta ve stání, což je true i v lobby hned po loadu.

**Příklad**: 
```ini
GARAGE = Pits
```

### `RACE` (povinné)

Název OBS scény pro RACE mód (na trati).

**Kdy nastává**: Když je hráč na trati v autě.

**Příklad**: 
```ini
RACE = Race
```

### `REPLAY` (povinné)

Název OBS scény pro REPLAY mód (přehrávání).

**Kdy nastává**: Když běží replay v iRacing.

**Příklad**: 
```ini
REPLAY = Replay
```

### `QUIT` (povinné)

Název OBS scény pro QUIT mód (ukončení hry).

**Kdy nastává**: Když je iRacing ukončen (detekce přes `quit_stall_seconds`).

**Příklad**: 
```ini
QUIT = End
```

### `RESTART` (volitelné)

Název OBS scény pro RESTART mód.

**Kdy nastává**: Když je detekován QUIT a zároveň je držen `restart_hotkey`.

**Kdy použít**: Pouze pokud používáš `restart_hotkey`.

**Příklad**: 
```ini
RESTART = Restart
```

---

## Sekce `[dashboards]` - HTML dashboardy (volitelné)

### `dashboard_update_fps` (výchozí: `2`)

Frekvence aktualizace HTML dashboardů (FPS).

**Kdy použít**: 
- Nižší hodnoty (1-2 FPS) = menší zátěž, pomalejší aktualizace
- Vyšší hodnoty (5-10 FPS) = rychlejší aktualizace, větší zátěž

**Doporučení**: `2` FPS (500ms interval) je dostatečné.

**Příklad**: 
```ini
dashboard_update_fps = 2
```

### `dashboard_event_log_size` (výchozí: `50`)

Počet posledních eventů zobrazených v GR dashboardu.

**Kdy použít**: 
- Vyšší hodnoty (100-200) = více historie, ale větší paměť
- Nižší hodnoty (20-50) = méně historie, menší paměť

**Příklad**: 
```ini
dashboard_event_log_size = 50
```

### `dashboard_gr_background_image` (volitelné)

Cesta k obrázku pozadí pro GR dashboard (`/gr-status`).

**Kdy použít**: Pokud chceš vlastní pozadí místo výchozího.

**Formát**: Relativní nebo absolutní cesta k PNG/JPG souboru.

**Příklad**: 
```ini
dashboard_gr_background_image = assets/background.png
```

### `dashboard_gr_logo_obs` (volitelné)

Cesta k logu OBS pro GR dashboard.

**Kdy použít**: Pokud chceš zobrazit OBS logo v dashboardu.

**Formát**: Relativní nebo absolutní cesta k PNG/JPG souboru.

**Příklad**: 
```ini
dashboard_gr_logo_obs = assets/obs_logo.png
```

### `dashboard_gr_logo_iracing` (volitelné)

Cesta k logu iRacing pro GR dashboard.

**Kdy použít**: Pokud chceš zobrazit iRacing logo v dashboardu.

**Formát**: Relativní nebo absolutní cesta k PNG/JPG souboru.

**Příklad**: 
```ini
dashboard_gr_logo_iracing = assets/iracing_logo.png
```

### `dashboard_gr_logo_app` (volitelné)

Cesta k logu aplikace pro GR dashboard.

**Kdy použít**: Pokud chceš zobrazit logo aplikace v dashboardu.

**Formát**: Relativní nebo absolutní cesta k PNG/JPG souboru.

**Příklad**: 
```ini
dashboard_gr_logo_app = assets/app_logo.png
```

### `dashboard_vr_icons_path` (volitelné)

Cesta k adresáři s ikonami pro VR dashboard (`/vr-status`).

**Kdy použít**: Pokud chceš vlastní ikony pro VR dashboard místo výchozích.

**Formát**: Relativní nebo absolutní cesta k adresáři obsahujícímu ikony.

**Jak to funguje**: VR dashboard používá ikony z tohoto adresáře pro zobrazení stavu.

**Příklad**: 
```ini
dashboard_vr_icons_path = assets/vr_icons/
```

---

## Sekce `[companion_apps]` - Studio readiness

`dre`, `maira`, `simhub`, `cammus`, `trading_paints` a `virtual_desktop` jsou
volitelné boolean klíče s výchozí hodnotou `true`. Označují, které companion
aplikace chce operátor vidět jako požadované ve Studiu. Lze je měnit za běhu
přes existující FieldSpec nastavení a `PUT /api/config`; nejsou závislé na
`[overlay]` ani na stavu jeho widgetů. Ukázka:

```ini
[companion_apps]
dre = true
maira = true
simhub = true
cammus = true
trading_paints = true
virtual_desktop = true
```

Procesový probe je pouze indikace běžícího programu, ne potvrzení zařízení,
spojení ani funkce. `required=false` vypne upozornění při chybějícím procesu,
nespouští ani nezastavuje aplikaci. Změna těchto klíčů neřídí iRacing SDK,
scény, komentář, overlay ani serverové `health`.

## Sekce `[stream_chapters]` - Kapitoly streamu přes WS (volitelné)

In-memory chapter markery pro aktuální OBS stream. Emitují se jako **additive** zprávy na `WS /ws` (viz `API.md`).

Volitelně (`youtube_vod = true`) se stejné timestampy **po skončení streamu** (s retry, až YouTube zpracuje VOD) zapíšou do YouTube description, do označeného bloku `--- irswitch chapters ---` … `--- end irswitch chapters ---`. Zbytek popisu (ruční text) zůstane. YouTube záložky vzniknou jen na hotovém VOD (ne během live). OBS `CreateRecordChapter` se **nepoužívá**.

Výchozí stav: vypnuto. Bez migrace — existující instalace se chovají stejně, dokud sekci nezapneš.

Zápis na YouTube vyžaduje OAuth scope `https://www.googleapis.com/auth/youtube` (ne jen `youtube.readonly`). Starý readonly token dál stačí na title fetch; VOD kapitoly se přeskočí, dokud znovu neprojdeš `/oauth/initiate`.

### `enabled` (výchozí: `false`)

Master switch. Při `false` se markery neukládají, neposílají se chapter WS zprávy a `/status` pole `stream_chapters` chybí.

### `start_title` (výchozí: `Stream start`)

Titulek start markeru při přechodu na `streaming: true` (`offset_seconds: 0`).

Čas kapitol používá OBS WebSocket v5 `outputDuration` (milisekundy) jako autoritativní čítač a při jeho nedostupnosti pokračuje monotónním časem. Krátký OBS flicker (< 2 s stop) **nevyvolá** nový start marker ani nevynuluje čas. Pokud je znám stejný YouTube broadcast ID, zachová se stejná časová osa i přes delší reconnect. Teprve potvrzený nový broadcast vynuluje současně čas i historii; po ukončení původního streamu seznam do té doby zůstává kvůli YouTube VOD zápisu.

### `end_title` (výchozí: `Stream end`)

Marker na konci streamu, pokud je aspoň 10 s po poslední kapitole. Prázdná hodnota marker vypne. YouTube potřebuje ≥3 timestampy a první `00:00`.

### `trigger_session_types` (výchozí: `Practice,Qualify,Race`)

Čárkou oddělené `session_type` hodnoty, při jejich **změně** (během streamu) se přidá marker. SDK `Warmup` se pro kapitoly vyhodnotí jako `Practice` (stejný název i `chapter.session_type`); navazující Practice/Warmup nevytvoří duplicitní kapitolu. Původní SDK `session_type` v běžném statusu se nemění. `Test` / prázdné / null se ignorují.

### Title templates (volitelné)

- `title_practice`, `title_qualify`, `title_race`, … — prefix `title_` + lowercase session type
- nebo holé klíče `practice` / `qualify` / `race`

Když template chybí, použije se raw `session_type`.

### `youtube_vod` (výchozí: `false`)

Když `true` **a** `enabled = true`, po skončení streamu (OBS stop debounce nebo QUIT auto-stop) se fail-soft updatuje YouTube `videos.update` snippet.description a zopakuje se (0 s / 30 s / 3 min / 10 min), aby VOD stihl processing. Během live se popis **nepřepisuje**. Bez write scope, bez broadcast_id, nebo při API chybě se nic neshodí — jen log (readonly max jednou za 5 min).

**Příklad**:
```ini
[stream_chapters]
enabled = true
youtube_vod = true
start_title = Stream start
end_title = Stream end
trigger_session_types = Practice,Qualify,Race
title_practice = Practice
title_qualify = Qualifying
title_race = Race
```

---

## Cesty v konfiguraci

**Důležité**: Všechny cesty v `config.ini` jsou **relativní vzhledem k working directory** (adresáři, ze kterého spouštíš aplikaci).

**Příklady**:
- Pokud spouštíš z `C:\irswitch\dist\`:
  ```ini
  log_file = logs/irswitch.log              # → C:\irswitch\dist\logs\irswitch.log
  dashboard_gr_background_image = bg.png    # → C:\irswitch\dist\bg.png
  dashboard_vr_icons_path = icons/          # → C:\irswitch\dist\icons\
  ```

- Pokud chceš absolutní cesty, použij plnou cestu:
  ```ini
  log_file = C:/irswitch/logs/irswitch.log
  dashboard_gr_background_image = C:/irswitch/bg.png
  ```

**Tip**: Pro distribuci doporučujeme používat relativní cesty - aplikace pak funguje bez úprav, i když ji přesuneš do jiného adresáře.

---

## Hot-reload (`POST /config/reload`)

Po změně `config.ini` můžeš zavolat `POST /config/reload` (nebo tlačítko v dashboardu, pokud je). Aplikace **nepřepisuje** celý proces — živě se přenačte sdílený runtime config.

Response obsahuje diff vůči předchozímu runtime configu:

- `applied_live` — změněné klíče ze seznamu níže (platí ihned)
- `needs_restart` — změněné klíče ze restart whitelistu (stále vyžadují restart procesu)
- `commentary_config` — v2 ledger stav: zda se kandidát instaloval, desired generation/hash, effective hash/apply sequence, pending boundaries, diagnostics a požadované LLM/TTS preflights

GR dashboard po reloadu zobrazí toast a panel s oběma seznamy.

### Platí ihned (bez restartu)

- `[scenes]` mapování + `switching.safe_scene`
- `switching.debounce_ms`, `cooldown_ms`, `override_seconds`, `autoswitch_default`
- `iracing.poll_hz`
- `switching.auto_start_broadcast`, `auto_start_at_percent`, `default_loading_time_seconds`
- `switching.auto_stop_stream`, `stop_stream_after_seconds`
- většina `[dashboards]` klíčů čtených při requestu
- `[stream_chapters].*` (enabled, titles, end_title, triggers, youtube_vod)
- overlay sampling Hz, battle thresholdy, HR/sysinfo feature flags, theme, event priority (`PUT /api/config` nebo reload INI)
- `overlay.language`, `overlay.v4_*`, `overlay.v5_renderer`, `overlay.v5_sysinfo`, `overlay.session_tape` a všechny `event_engine.*` flagy. Po změně rendereru nebo zobrazení SYSINFO obnov i stránku zdroje v OBS.
- Při reloadu se všechny v2 klíče `commentary.*` ověřují společně. Chyba nevede k částečné změně ani k HTTP 400 pro zbytek aplikace. V návrhu PR #393 neplatná aktualizace zablokuje automatický komentář včetně odpovědí na rozpracované podklady. Oprav INI a zopakuj `POST /config/reload`. Důvod `disabled_invalid_config` ověříš v [diagnostice komentáře](API.md#get-apicommentaryruntime). Platné `[commentary] enabled = false` zabrání zahájení nové automatické řeči.
- `race_observer.leader_pace_cooldown_s`
- `race_observer.incident_classify`
- `race_observer.flags`
- `race_observer.grid_story`

### Vyžaduje restart procesu

- `app.http_host`, `app.http_port`
- `app.log_file` / rotace logů / `log_level` (handler už běží)
- `obs.ws_url`, `obs.password`, `obs.required_profile`
- OAuth / YouTube credentials (env / config)
- `hotkeys.restart_hotkey`
- `system_info.lhm_dll_path`
- `overlay.session_tape_dir`

## Sekce `[commentary.tape]` — NarrativeTape (NDJSON)

**Live race (#349 Slice 5):** `enabled=false` (default) means NarrativeRuntime is composed **without** a live tape writer or companion commentary trace and without sync command-journal I/O on `reduce_next`. Offline/library callers may still pass `command_journal_path=` explicitly.

Samostatný NDJSON zápis narrative runtime stop (ne `app.log_level` a ne overlay `session_tape`).

| Klíč | Význam |
| --- | --- |
| `enabled` | Zapne NarrativeTape writer (default `false`) |
| `output_dir` | Cílová složka NarrativeTape NDJSON / rotovaných `.gz` a samostatného commentary trace |
| `channels` | Allowlist kanálů (katalogové `tape_channel` id) |
| `detail` | Hloubka payloadu (`minimal` / `normal` / `full`) — **nemění** úroveň `app.log_level` |
| `writer_capacity` | Kapacita fronty writeru |
| `flush_interval_ms` / `rotate_mb` / `keep_files` / `compress_rotated` | Flush a rotace |
| `shutdown_flush_timeout_s` | Bounded flush při shutdown |

Podsekce `[commentary.tape.flow]`, `[commentary.tape.llm_eval]`, `[commentary.tape.detector_tuning]` ladí allowlisty a capture detail per účel.

Při `enabled=true` vzniká v `output_dir` také samostatný `commentary-trace-<id>.ndjson` (`commentary-trace/1`). Ten propojuje přijatý zdrojový event, reducer/rozhodnutí, plán, strukturovaný modelový požadavek a výsledek, výběr řeči a `PLAYBACK_ACCEPTED`. Není součástí replay schématu NarrativeTape a nepodléhá jeho `channels`, `detail` ani rotaci: má pevnou frontu 2 048 záznamů, limit 256 KiB na záznam a 128 MiB na soubor. Přetečení/chyba se ukáže v `loop.supervisors.commentary_trace` (`drops`, `error`, `complete`); neúplný trace není úplný podklad pro analýzu. Požadavky jsou uloženy bez URL a hlaviček a aktivní credential se rediguje. Soubor může obsahovat jména jezdců a modelový text; zacházej s ním jako s provozními daty.

**#273 AC:** plný tape (`enabled=true`, `detail=full`) musí zůstat použitelný při `app.log_level=INFO`/`WARN`. Objem tape se řídí jen těmito klíči; writer **neemituje** per-record INFO/WARN do provozního logu. Kanálová kadence (kick→expired) je ve `byTapeChannel` na `GET /api/commentary/runtime` a na `/commentary` — bez parsování event names a bez global DEBUG.

Viz také `config/config.example.ini` a `docs/v2.0.0/public-contracts.md`.

## Overlay / race pipeline

Volitelné sekce v `config.ini` (defaults platí i bez nich). Kompletní klíče jsou v [`config/config.example.ini`](config/config.example.ini).

- `[sampling]` `default_hz` — globální vzorkování; `[sampling.race]`, `[sampling.system]`, `[sampling.bio]` můžou přetížit. `bio` 0 / prázdné = BLE notifications (ne poll). Clamp 0.2–30 Hz.
- `[overlay]` theme (`cyber_racing` | `stealth_graphite` | `night_attack` | `pit_wall_dark` | `pit_wall_light`) — V4 packs in `src/irswitch/web/themes-v4/<theme>/` (V3 legacy assets for the classic three remain under `src/irswitch/web/themes/<theme>/assets/`). Each id must have `src/irswitch/web/overlay/css/themes/<theme>.css` (`applyTheme` 404s without it).
- `[overlay]` `language` (`en` | `cs`, default `en`) — overlay copy language. Event payloads carry copy tokens; the renderer resolves them via `irswitch.overlay.i18n.resolve_copy()`. English is the base catalog, missing translations fall back to it. Independent of `[app]` `language`, which drives the dashboards.
- `[overlay]` `v4_assets`, `v4_renderer` mají v kódu výchozí hodnotu `false`. Ukázkový INI zapíná obě volby pro V4. Karty a SYSINFO pak používají vrstvy z `themes-v4/`.
- `[overlay]` `v5_renderer` (výchozí `false`) zapne na `/overlay` Buchtanen Broadcast V5 s předností před V4. Pro úplný průběh soubojů nastav také `[event_engine] v2_payload = true`. Stávající profily bez nových klíčů zůstanou beze změny. Nastavením `v5_renderer = false` se vrátíš k původní volbě rendereru.
- `[overlay]` `v5_sysinfo` řídí diagnostiku ve V5. Hodnota `off` ji skryje (výchozí), `compact` zobrazí stručný přehled a `full` úplný panel. [Profil pro test ve VR](docs/dokumentace/inflight/README.md#test-ve-vr) používá `compact`. [Parametry URL](API.md#get-overlay) přepíšou nastavení jen v daném zdroji.
- `[overlay]` `session_tape` (default **true**) — session HUD JSONL tape: WS eventy, DecisionLog (emitted/suppressed/preempted), změna OBS scény / driving mode, aktivní V4 stories. Ne telemetry ticky. Soubor `recordings/overlay-<utc>-<subsession>-<session>.jsonl`. Zdroj session je `extract_session_type` z `SessionInfo.Sessions[SessionNum]`; Practice a SDK Warmup se pro overlay mapují na `PRACTICE`, Qualify na `QUALIFYING`, Race na `RACE`. Původní SDK typ a číslo session zůstávají v iRacing statusu; `WeekendInfo.EventType` se nepoužívá. Test tape nezapisuje. Vypni `session_tape = false`. Řádky `commentary` / `llm_polish` se zapisují **jen když je runtime log level DEBUG** (`POST /logging/level`) — ne při běžném INFO/WARN streamu.
- `[overlay]` `session_tape_dir` (default `recordings`) — adresář tape souborů; změna vyžaduje restart. `..` v cestě se ignoruje.
- `[event_engine]` `v2_payload`, `practice`, `quali_projection`, `overtake_classifier`, `pit_story`, `hr_pressure` (`config.example.ini` defaults `true` for full V4 demo; production defaults remain `false` in code) — event-engine rollout flags. Missing `[event_engine]` = all off. With `v2_payload=true`, the overlay bus emits V4 envelopes (wire phases include `ACTIVE`). `practice` / `quali_projection` enable S1/S2(/S3) split callouts (`SECTOR_SPLIT`) in Practice and Quali (absolute sector time; detector uses iRSDK `SplitTimeInfo` sector lines, with geometric 1/3+2/3 only as fallback). Practice still also emits `GAIN_FOUND` / `TIME_LOST` vs a reference lap; `quali_projection` still emits projected lap / position attack / hot lap. Race never announces splits — battles and gaps stay the race overlay. `SessionState` 5 (checkered) is only the **session clock**; widgets stay live on the flying lap until `player_finished` / `mute_field` (S/F post-checkered, eligible pit-rise if the car was on track at checkered, or CoolDown fallback). Already in pits at checkered is not finish. After mute only `finish` / `final_lap` (plus widget EXIT) stay live; hunting, pits, and lap noise are muted. Invalid-lap HUD/commentary is Practice and Quali only (never Race). Pit stories start only after a driven on-track stint (lobby sit-in-car, ESC teleport, and tow do not).
- V2 commentary používá pouze přesné sekce a klíče z [`docs/v2.0.0/public-contracts.md` + `config/config.example.ini`](docs/v2.0.0/public-contracts.md) a z validního příkladu v [`config/config.example.ini`](config/config.example.ini). Neznámý `commentary.*` klíč odmítne celý kandidát; strict INI booleany jsou jen `true`/`false` a číselné exponenty nejsou povolené.
- Legacy flat TTS/LLM klíče, `[commentary.scheduler]`, `[commentary.graph_runtime]` i jejich hodnoty `legacy`/`shadow`/`active` nejsou aliasy ani rollout přepínače. Vyvolají migraci/diagnostiku a nemohou vybrat starý runtime. Automatický komentář již řídí `NarrativeRuntime`; nové `commentary.llm.mode=shadow` znamená pouze tiché vyhodnocení modelu.
- **#284 mailbox/timeouts (reason-code impact):** actor mailbox capacity is fixed at 64 (56+7+1) with **no public INI capacity override**. Overload/eviction/recovery surface as freeze-registry reason codes on `GET /api/commentary/runtime` `diagnostics.reasonCodes` and `/health` `commentary.reason` (`mailbox_overloaded`, `mailbox_evicted_update`, `mailbox_recovery`, `deadline_admission_skipped`, …). Manual speak latch timeout is library-fixed `ADMISSION_TIMEOUT_S=1.0` (not an INI key) and projects `admission_timeout`. Existing `[commentary.llm] timeout_s`, `[commentary.tts] start_timeout_s`/`stop_timeout_s`, and tape `shutdown_flush_timeout_s` remain the transport/flush knobs; they do not change mailbox reservations. Live `timeout_s` is the per-call cap (contract max 10s). The current-fact async adapter uses the ordinary timeout for optional preflight too; historical Qwen 45s warmup and first-call 8s extensions no longer apply to this path. Warm a cold local model externally before a stream if needed.
- `[commentary.llm] provider` (`local` default, `remote`) volí adresní politiku. `local` přijímá localhost, loopback, RFC1918, link-local nebo IPv6 ULA literal; `remote` výslovně povoluje vzdálený HTTPS endpoint s podporovanou `/v1` cestou. URL nesmí obsahovat přihlašovací údaje, query ani fragment. Redirecty a proxy z prostředí jsou vypnuté. `api_key_env` (default `IRSWITCH_LLM_API_KEY`) je pouze jméno proměnné prostředí s Bearer tokenem, nikoli token; remote preflight i generování používají stejnou autentizaci.
- `[commentary.llm] mode` (`live` default, `shadow`) řídí použití modelu. `shadow` má vlastní omezenou async úlohu, nezdržuje authored řeč a jeho výstup nikdy nejde do TTS. `live` může přehrát větu z aktuálního bundle po kontrolách zvolené `wording_policy`; při chybě použije platný authored text stejného bundle, jinak ticho. `enabled=false` vypíná požadavky modelu. Vstupní allowlist je nyní omezený; nepodporované situace jsou tiché i na authored fallback cestě.
- `[commentary.llm] wording_policy` (`strict` default, `experimental_free`, `director_story`, `director_story_57`, `director_story_58`, `director_story_59`) volí kontrolu znění pouze pro remote model. `strict` vyžaduje celou větu z povolené vstupní gramatiky. `experimental_free` neblokuje na obou kontrolách členství v této gramatice; zachovává tvar odpovědi, limit 200 znaků / 32 slov / jedné věty, aktuálnost session/revize/config, deadline a rušení. M2 přidává dílčí kontrolu vybraných nepodložených tvrzení, jednotek/čísel, záměny incidentních bodů za počet incidentů a chybějícího subjektu. Není úplným důkazem správných aktérů ani faktů a může odmítnout správnou formulaci. Diagnostika `groundingGuard`/`groundingReasons` ji odlišuje od `semanticCheck=not_enforced` (úplná gramatika) a `strictWouldAccept`. Lokální provider má vždy efektivní `strict`. Politika se zmrazí před I/O a patří do podpisu konfigurace; změna nesmí dodatečně povolit starý výsledek. Chybějící klíč zachovává `strict`, bez migrace INI. [Provozní režimy a omezení](docs/v2.0.0/remote-commentary-microplan.md#runtime-boundary).
- `wording_policy = director_story` dává zapnutému vzdálenému modelu a Directoru 5.6 vlastní formulaci. Při jiných kombinacích se použije `strict`. Model dostane role, současná fakta, vypočtené vztahy a související historii. Může vrátit vlastní větu do 24 slov a 200 znaků nebo `SKIP`. Kontroly neověří všechny významové chyby. Nejprve vyzkoušej `mode = shadow` podle [návodu k příběhu](docs/dokumentace/inflight/README.md#vlastní-formulace-podle-příběhu).
- Pro [Director 5.9](docs/dokumentace/inflight/README.md#director-59) zapni komentář a v `[commentary.llm]` nastav `enabled = true`, `provider = remote`, `director_56 = true` a `wording_policy = director_story_59`. V režimu `mode = shadow` zkontroluj profil `Director/5.9` a návrhy modelu. Lokální záloha může dál mluvit. Pro přehrávání formulací modelu použij `mode = live`. Režie propojí změny pozic, vývoj odstupů a tempo kol. Dojezd s dostatkem podkladů míří na 30 až 45 s. Pro návrat k verzi 5.8 stačí změnit `wording_policy` na `director_story_58`.
- Pro [Director 5.8](docs/dokumentace/inflight/README.md#director-58) zapni komentář a v `[commentary.llm]` nastav `enabled = true`, `provider = remote`, `director_56 = true` a `wording_policy = director_story_58`. V režimu `mode = live` se mohou přehrát vlastní formulace modelu. V režimu `shadow` se poslouchá lokální záloha. Ověř v diagnostice `Director/5.8`. Uvítání obstarává signál z OBS. Odebraný klíč `commentary.stream_start` by zneplatnil konfiguraci. Návrat k předešlému komentáři umožní hodnota `director_story_57`. Živé pořadí, časomíra a grafika se řídí telemetrií nezávisle na volbě modelu.
- Pro [Director 5.7](docs/dokumentace/inflight/README.md#director-57) nastav v testovacím profilu `[commentary] enabled = true` a v `[commentary.llm]` volby `enabled = true`, `provider = remote`, `director_56 = true`, `wording_policy = director_story_57`. Začni s `mode = shadow`. Vlastní text zazní až v `live`. Ověř v runtime profil `Director/5.7`. Místní model zachovává `strict`. Grafika vyžaduje samostatnou volbu `[overlay] v5_renderer = true` nebo URL `/overlay?renderer=v5`. Zpět se vrátíš předchozí hodnotou `wording_policy`. U podloženého rozboru může model použít dvě věty do 38 slov celkem. Ověř v přehrávce délky pauz a správnost srovnání. Volba `long_silence_s` řídí vyžádání nových dat a nezaručuje okamžitou řeč.
- `[commentary.llm] director_56` (`bool`, výchozí `false`) zapíná výběr témat podle Directora 5.6. Režie zohlední oba sousední jezdce, potlačí opakované hlášky a po automatické řeči se může vrátit k platnému výsledku. Výběr se mění i s vypnutým modelem a v režimu `shadow`. Pouze při zapnutém modelu s `provider = remote` a `wording_policy = experimental_free` se navíc aktivují profily A/B/C s pevnými 512 tokeny a jedinou větou do 24 slov. Výchozí profil M2/1 níže platí pro původní vzdálenou cestu. Bez nového klíče není třeba měnit INI. [Pravidla opakování, postup zkoušky a návrat k původní režii](docs/dokumentace/inflight/README.md#director-56).
- Remote profil `M2/1` (#389) doplňuje čitelné výroky o strukturované hodnoty/jednotky, typ události, expiraci a nejvýše tři hlášky přijaté k přehrání v téže session za posledních 60s. K původním sedmi rodinám přidal `INCIDENT`, `PIT_ENTRY`, `PIT_EXIT`; následná větev doplnila ověřené pozice, finish/final lap, vybrané field facts, stav po incidentu a flags. Stav `off_track`, zastavení, odtah a návrat na trať mají oddělené důkazy; příčiny incidentů ani předjetí se nedovozují. Správně formátovaný modelový `skip` zůstane tichý, chyby používají authored fallback stejného platného bundle. Sampling zůstává 0.3 / `top_p=1` / 192 tokenů / `reasoning_effort=none`, jedna JSON kandidátní věta, bez streamování. `max_tokens` dál nastavuje pouze lokální `tight/1` (0.2 / `top_p=0.8`); `max_profile` nerozšiřuje gramatiku. Bez nových INI klíčů, jeden pokus na bundle, platnost nejvýše 5s od původního eventu. Stream z 29. září poskytl diagnostiku řídkého komentáře; účinnost následných změn vyžaduje další živý test. Podrobnosti vstupu a dílčí kontroly jsou v [kontraktu](docs/v2.0.0/remote-commentary-microplan.md).
- **Migrace remote M1:** nové `provider`, `mode`, `api_key_env` jsou volitelné, mění se na hranici dalšího požadavku; odlišný config podpis znemožní přijetí starého výsledku. Existující lokální INI nové klíče nepotřebuje, ale nová realizace záměrně odmítá nepodporované vstupy. Proměnnou tokenu musí zdědit běžící proces/služba; změna prostředí může vyžadovat restart. [Postup shadow/live, diagnostika, rollback a dosud nesplněné streamové brány](docs/v2.0.0/remote-commentary-microplan.md). Změna sama neupravuje uživatelský `config.ini`.
- `[commentary.tts]` má enum `auto|sapi|espeak|supertonic`; `null` ani prázdný backend nejsou platná konfigurace. V2 řeč je pevně anglická a nezávisí na `[app].language` nebo `[overlay].language`.
- `[race_observer]` `leader_pace_cooldown_s` (default `300`) — minimum seconds between leader field-fact fillers. Other filler kinds (position/gap/weather) still rotate; missing section uses the default. Later incident/flag keys land on this same section.
- `[race_observer] incident_classify` (výchozí `false`) přidává do `INCIDENT` údaj `metrics.branch`. Hodnota `off_track` vyžaduje povrch mimo trať, `impact` přírůstek nejméně dvou bodů spolu s prudkým zpomalením. Jinak platí `unknown`. Samotná blízkost jiného vozu nepotvrzuje kontakt. Pro zobrazení jednobodových výjezdů ve V5 nastav `[events] incident_min_delta = 1` (výchozí 2). Director 5.8 nechá samotný `INCIDENT` bez hlasu a čeká na podklady z `INCIDENT_AFTERMATH`. Aftermath odlišuje `off_track` podle povrchu, `towing` podle aktivního odtahu, `stopped` až po ověřené nízké rychlosti a stabilní pozici, `rolling` podle ověřeného pohybu a `rejoined` po potvrzeném návratu na trať; chybějící rychlost sama o sobě nedokazuje zastavení. `BACK_UNDER_WAY` vyžaduje předchozí ověřené zastavení. Práhy rychlosti v `race/aftermath.py` (≤1,0 / ≥2,5 m/s) nejsou INI. Opravy: SDK `EngineWarnings` hlásí samostatné povinné/volitelné požadavky; zbývající čas se použije jen při `PlayerCarInPitStall=true` a `PlayerCarPitSvStatus=1`. Žádný z těchto signálů sám nepotvrzuje dokončení opravy. No `INCIDENT_RECOVERED`.
- `[race_observer]` `flags` (default `false`) — when true, race `SESSION_FLAG` commentary on rising yellow (coalesced `yellow` / `yellowWaving` / `caution` / `cautionWaving`), green, or checkered. Practice/qualify log only. Start lights (`startHidden`/`Ready`/`Set`/`Go`) are ignored. Checkered **bit** is not `FINISH` and does not `SESSION_WRAP` (N4 finish booleans stay separate). Per-kind cooldown 12 s (code constant). Missing key = off.
- `[race_observer]` `grid_story` (default `false`) — when true, one `QUALI_RECAP` from the stream quali bag (class position + best lap seconds captured during Qualify) and ParadeLaps pads (`PARADE_PAD`, 20 s cooldown, cap 12). Padding stops on `SessionState == 4` or a green flag (N5 still speaks green). Missing bag → skip recap. Replaces `SESSION_INTRO_RACE` (director reason `grid_story_replaces_intro`); does **not** turn on `session_briefs`. Start lights stay silent. Missing key = off.



**V2 migration:** Přenes jen hodnoty, pro které frozen tabulka uvádí náhradní klíč. Legacy klíče se nikdy tiše neinterpretují, celý chybný commentary kandidát se neinstaluje a podrobná diagnostika uvádí zdroj i případné náhradní klíče. Kompletní tabulka 13 migrací je v [`docs/v2.0.0/public-contracts.md` + `config/config.example.ini`](docs/v2.0.0/public-contracts.md).

**Migration:** new optional `[race_observer]` `leader_pace_cooldown_s` (default `300`). Missing section = 300 s between leader field facts; other filler kinds still rotate.

**Migration:** new optional `[race_observer]` `incident_classify` (default `false`). Missing key = generic INCIDENT (no `metrics.branch`). Aftermath still fires on any incident-count rise. `events.incident_min_delta` stays 2.

**Migration:** new optional `[race_observer]` `flags` (default `false`). Missing key = no SESSION_FLAG speech. Checkered bit still does not finish the player.

**Migration:** new optional `[race_observer]` `grid_story` (default `false`). Missing key = no quali recap / parade pad. Independent of `commentary.session_briefs`.

**Full V4 demo profile** (mirrored in `config/config.example.ini`; production code defaults stay off until you opt in):

```ini
[overlay]
theme = cyber_racing
language = cs
v4_assets = true
v4_renderer = true
session_tape = true

[event_engine]
v2_payload = true
practice = true
quali_projection = true
overtake_classifier = true
pit_story = true
hr_pressure = true
```

Golden gallery URL: `/overlay/golden?demo=1&renderer=v4&layout=golden&fixture=all&motion=off`
- `[battle.hunting]` / `[battle.hunted]` hysteresis; hunting also has intensity hold / UPDATE throttle: `min_intensity_hold_s` (default 2.5), `update_min_interval_s` (1.0), `update_gap_epsilon_s` (0.08)
- `[heart_rate]` + `[heart_rate.bluetooth]` — `device=auto` picks a scanner result that **advertises** Heart Rate UUID `0x180D` (bleak `return_adv`, not empty WinRT `metadata.uuids`). Name fallback is only `heart` / `hr` / `hrm`. After GATT connect the provider calls `BleakClient.pair()` (fail-soft) so Windows can bond before `0x2A37` notify. Pin `device` to a name/address substring if more than one HR radio is nearby.
- `[system_info]` (+ cpu/gpu/memory enabled). CPU package on Windows: LibreHardwareMonitor 0.9.5+ HTTP `http://127.0.0.1:8085/data.json` (Remote Web Server; File → Hardware → CPU). If LHM binds a LAN NIC, overlay reads `LibreHardwareMonitor.config`. Older LHM WMI `root\LibreHardwareMonitor`. Stock Windows has no CPU package power class. FPS/frametime come from iRacing (empty in the garage).
- `[events]` / `[events.priorities]` — `leader_change` default **75** (between `position_change` 70 and `overtake` 80). Parade pad repeats until green (cap 12, 20 s).

UI editor: `GET /config` (schema-driven). Zápis jen z localhost s hlavičkou `X-Requested-With: irswitch`.
