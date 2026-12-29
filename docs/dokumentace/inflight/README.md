# In-flight documentation — `codex/commentary-story-flow-spec`

## Director 5.6

Větev `feat/director-5-6` navazuje na [návrh 5.5](../../v2.0.0/director-5-5.md). Laboratorní měření popisují syntetické situace. Ověření načasování řeči vyžaduje celý závod se zvukem.

### Výběr tématu

Volba `[commentary.llm] director_56 = true` mění výběr řeči i bez generování modelem. Režie porovnává způsobilé podklady M2 s rozpracovanou přípravou. Přednost mají dojezd, vlajky a incidenty, poté změna pozice, živý souboj a běžné kolo. Opakování téhož útoku nemá rušit platnou přípravu. Změnu pozice lze hlásit jen v režimu události `RACE`. Pokud právě zní automatická řeč, režie po jejím dokončení znovu posoudí poslední platný výsledek. Odklad neprodlužuje platnost.

Pokud se v témže souboji dvojice jezdců (`HUNTING`, fáze `ACTIVE`, `UPDATE` nebo `COMPACT`) změní odstup, režie jednou nahradí rozpracovanou větu s číslem popisem ověřeného přibližování. Další potvrzení stejného trendu neprodlouží platnost věty a staré číslo nezazní, zatímco HUD dál ukazuje aktuální odstup.

Jakmile přehrávač přijme větu o přibližování bez čísla, další průběžné aktualizace stejné dvojice do konce původní platnosti nevyvolají nový požadavek na komentář. Změnu soupeře nebo ukončení souboje zpracuje režie ihned.

V závodě má potvrzené pořadí tří jezdců (`BATTLE_FOR_POSITION`) přednost před samostatným hlášením o útoku nebo tlaku. Jsou potřeba tři různí jezdci, sousední pozice a oba kladné odstupy z téže události. Změna pozice má vyšší prioritu. U pohybu nebo výjezdu mimo trať po incidentu smí zaznít celkový počet trestných bodů, pokud zdroj dodá platný přírůstek i součet.

Paměť se mění, až když přehrávač přijme větu. Změna identifikátoru souboje sama o sobě nestačí k novému hlášení.

| Situace | Kdy dostane znovu prostor |
|---|---|
| Stejný útok, přibližování, tlak nebo pořadí trojice | Po 75 s. Při stíhání může dřív zaznít první změřený odstup nebo zisk alespoň 0,25 s. |
| Stejná průběžná pozice nebo stejný čas běžného kola | Po 150 s. Změna čísla kola sama o sobě nestačí k opakování pozice. |
| Stejný stav pohybu nebo jízdy mimo trať po incidentu | Po 60 s. Změna stavu se vyhodnotí hned. |
| Běžný čas kola během souboje | Nejdříve 60 s po hlášení souboje téhož jezdce. Osobní rekord a změna pozice mohou zaznít hned. |

Po dojezdu se pro danou relaci potlačí běžné údaje o pořadí, kolech a soubojích. Vlajky a incidenty zůstávají způsobilé.

Při zmenšení odstupu za stejným soupeřem může režie místo dvou dlouhých desetinných údajů nabídnout ověřené meze. Například při zisku 0,407 s a odstupu 0,336 s lze říct „získal přes čtyři desetiny a je do půl sekundy“. Při přesně 0,400 s zisku se tato věta nesmí použít. Grafika si zachová vlastní přesnost.

### Formulace

Pro generování A/B/C použij funkční vzdálené připojení podle [návodu k modelu](../../v2.0.0/remote-commentary-microplan.md). V existující sekci uprav následující klíče a zachovej nastavení HTTPS adresy, modelu a proměnné s klíčem.

```ini
[commentary.llm]
director_56 = true
enabled = true
provider = remote
wording_policy = experimental_free
mode = shadow
```

**Pozor na živý výběr tématu.** `shadow` oddělí jen výstup modelu. Režie může dál vybírat připravené věty pro hlas. První kontrolu proveď mimo vysílání. Použij `mode = live` až po vyhodnocení vět. Návrat k původní režii provedeš nastavením `director_56 = false` a obnovením původních voleb modelu.

Režie určí obsah a vybere A pro přesné znění citlivých údajů, B pro běžnou aktualizaci nebo C pro živější formulaci souboje. Model dostane až tři ověřené varianty a vybere jednu anglickou větu do 24 slov. Pokud existuje jiná možnost, režie vynechá začátky posledních tří přijatých vět z posledních 120 s. Starší údaje se do výběru formulací nekopírují. Rozpočet 512 tokenů je pevný. Role jezdců, čísla a jednotky se kontrolují proti platnému podkladu. Při odmítnutí může zaznít připravená věta ze stejného podkladu.

### Director 5.9

[Profil `director_story_59`](../../../CONFIG.md) navazuje na 5.8. Režie sleduje, kam se vůz posunul od první známé pozice, jak se vyvíjelo první kolo a kdy se ze soupeře vpředu stal pronásledovatel. Posun z P20 na P13 znamená čistý zisk sedmi míst. Startovní rošt ani počet předjetí z něj odvodit nelze. Výpočet pořadí a grafika V5 zůstávají stejné.

V `src/irswitch/events/` ukládá `director_arc.py` pozorování i v době, kdy komentátor mlčí. Změna relace, části víkendu, běhu nebo sledovaného jezdce paměť oddělí. `director_memory.py` omezuje opakování podle přijatých promluv. `director_59.py` připravuje [podklady pro model](../../v2.0.0/remote-commentary-microplan.md#director-59), kontroluje odpověď a nabízí místní zálohu. Dříve změřený odstup se popisuje v minulém čase. Změna pořadí či výměna soupeře může čekající hlášení souboje zneplatnit ještě před začátkem řeči.

Při dostatku podkladů míří shrnutí prvního kola na 20 až 35 s a závěrečný rozbor na 30 až 45 s. Skutečná délka závisí na odpovědi a hlasu. Pouze závodní `FINISH` má na zahájení řeči 12 s. Ostatní lhůty pro začátek řeči se nemění. Při testu porovnej první kolo, změnu rolí soupeřů a celý dojezd v záznamu se stopou komentáře. Ověř i poslední větu před koncem přenosu.

### Director 5.8

[Volitelný profil](../../../CONFIG.md) rozlišuje uvítání streamu v OBS a úvod do každé části víkendu. Úvod má až tři pokusy s odstupem 9 s. Další čekající úvod dostane prostor 13 s po potvrzeném přehrání. Projev vychází z pohledu palubní kamery. Jméno vlastního jezdce se do zadání ani zálohy nedává. Jména soupeřů zůstávají pro rozlišení vztahů. Rozbor obou odstupů míří na 8 až 14 s. Při chybějících podkladech režie vynechá pouhé zopakování pořadí.

Během závodu ve stavu `SessionState=4` řadíme vozy podle `CarIdxLapCompleted + CarIdxLapDistPct` v celkovém pořadí i ve třídách. Výpočet zachovává místa neznámých vozů, krátký výpadek překlene až na 2 s a při skoku do boxů podrží poslední polohu. Po změně stavu závodu a mimo závod platí pořadí SDK. Odstupy jsou odhady. Při testu sleduj průjezd cílem, odtah, smíšené třídy a zpožděný výsledek. Samotný záznam IBT bez polí soupeřů pro tento test nestačí.

Ověřený výjezd mimo trať za jeden bod řešíme stručně. Při přírůstku alespoň dvou bodů a poklesu rychlosti alespoň 9 m/s během nejvýše 0,45 s při zpomalení nejméně 24 m/s² připouštíme možný kontakt. Prahy jsou pracovní a vyžadují další ověření. Bez důkazů se nehlásí příčina ani viník. Po zastavení čeká hlášení ztráty pozic na ustálení nejméně 6,5 s. Čas kola se při nesouladu s časomírou nevysílá.

Pro zobrazení jednobodových výjezdů ve V5 použij `[events] incident_min_delta = 1` a `[race_observer] incident_classify = true`. V5 zobrazuje kartu událostí vpravo dole nad technickými údaji. Ve scéně VR umísti obrázek HF8 nad kartu. Po ukončení souboje může stejný blízký vůz zůstat ještě 1,5 s se současným odstupem. Změna soupeře, pořadí nebo ztráta dat kartu ruší. V cíli se počítají dokončená kola. Při testu v OBS ověř souběh s HF8 a porovnej potvrzení přehrání s tím, co je skutečně slyšet.

### Director 5.7

Při obrácení rolí ve stejném souboji přebírají navazující aktualizace informaci o změně nejvýše 4,5 s od prvního pozorování. První aktualizace ve stejném snímku tak údaj nesmaže. Nový vztah jej nezdědí.

Pro oddělený test nastav [profil 5.7](../../../CONFIG.md) a v OBS ověř adresu zdroje `/overlay?renderer=v5`. Zkontroluj v API profil `Director/5.7` i skutečný obraz na výstupu scény. Záznam událostí sám viditelnost v OBS nedokládá.

Režie sleduje nejvýše 64 soupeřů, změnu strany souboje, návrat po zastavení, rozdíl mezi sousedními koly a vývoj pořadí. Výchozí údaj pochází ze zelené vlajky nebo prvního pozorování a nedokládá startovní rošt. Změna klasifikace ruší porovnání pozic. V5 a komentář dostávají stejná pozorování a samostatně určují, co zobrazí nebo vysloví. Úspěšné přijetí přehrávání posouvá historii řeči.

| Situace | Cílová délka v sekundách | Nejvýše slov |
|---|---:|---:|
| Naléhavá zpráva | 1–2 | 6 |
| Změna pozice | 2–3 | 8 |
| Souboj | 3–5 | 12 |
| Vývoj příběhu nebo stručný výsledek | 5–8 | 18 |
| Čas kola bez doloženého srovnání | 8–12 | 24 |
| Rozbor tempa, pořadí nebo zastávky s doloženým srovnáním | 8–14 | 38 |
| Dojezd s doloženým dřívějším lepším pořadím | 12–20 | 44 |

Délka je vodítko. Model střídá začátky vět podle dění na trati, času nebo pozice. Při rozboru dostane aktuální stav a jedno srovnání, které Director spočítal. První věta patří aktuálnímu dění, druhá může navázat zájmenem. U kola se zvlášť kontroluje přesný čas, rozdíl v sekundách, směr a vztah k předchozímu kolu nebo osobnímu maximu. Model smí vrátit kratší větu nebo `SKIP`. Při odmítnutí může zaznít záložní text, dokud je podklad platný.

V profilu 5.7 se pravidla opakování z 5.6 rozšiřují takto.

- Po 27 s od přijetí poslední řeči může čerstvý vzorek zasadit pořadí do souvislostí s dřívějším maximem nebo prvním pozorováním. Při stejné pozici ve stejném kole po 27–150 s může zaznít čas minulého kola, případně srovnání obou měření. Dvě měření nedokládají nepřetržité držení pozice. Stejná souvislost se ve stejném kole neopakuje jen kvůli změně času měření.
- Při tlaku zezadu může přijít další vstup po 32 s, pokud se odstup změnil alespoň o 0,2 s. Běžné hlášení času kola dál ustupuje souboji na 60 s. Během této doby má průběžná pozice prostor jen na krátkou větu do 12 slov. Výjezd mimo trať, návrat na trať nebo zastavení zahájí nové sledování pozice.
- Když se během přípravy stíhání rychle mění odstup, může režie vypustit číslo. Nové potvrzení zmenšujícího se odstupu mezi stejnými jezdci může takovou větu podržet až do původní lhůty. Při doloženém růstu odstupu režie zruší hlášku o přibližování včetně záložní věty. Změna rolí nebo soupeře vyžaduje nové posouzení.
- Po 32 s potvrzovaného stání v boxech může během následujících 5 s zaznít zpráva, pokud od posledního vstupu uplynulo alespoň 20 s. Výjezd s doloženým pořadím při vjezdu a výjezdu může čekat na dokončení řeči. Délku servisu z těchto údajů neodvozujeme.

V režimu live se může během řeči připravovat jedna další odpověď. Supertonic kontroluje aktuálnost i po syntéze před zahájením přehrávání. U rozboru nebo souhrnu může přehrát první větu před dokončením druhé. Porovnej čas události, první signál, přesnost rolí a čísel, opakování a viditelnost v OBS. Kontroly významu zůstávají částečné.


### Vlastní formulace podle příběhu

V testovacím profilu ponech `director_56 = true`, `enabled = true`, `provider = remote` a adresu vzdáleného modelu. Nastav `wording_policy = director_story` a pro první kontrolu `mode = shadow`. Po načtení nastavení ověř v `/api/commentary/runtime` profil `Director/5.6/story`. Režim `shadow` dovoluje místní připravenou řeč. Pro zkoušku zcela bez zvuku použij izolované prostředí bez zvukového výstupu a bez připojení k OBS.

Director popíše událost, současné role, vztahy a související historii. U stíhání rozliší odstup od zisku za stejným jezdcem. U trojice spočítá bližší stranu, ale z jediného měření nevyvozuje směr pohybu. Historie navazuje na přijaté přehrávání ve stejné relaci a běhu. Z posledních 120 s obsahuje nejvýše čtyři související okamžiky. Vstup neobsahuje věty pro přečtení, starý text ani obecný výpis telemetrie.

Model může formulovat jednu vlastní anglickou větu nebo vrátit `SKIP`. Limity jsou 24 slov, 200 znaků a 512 tokenů na odpověď. Kontrola sleduje mimo jiné jména, směr, hodnoty a jednotky. Může odmítnout dobrou formulaci nebo propustit nepodloženou interpretaci. Při hodnocení porovnej původní fakta, skutečnou odpověď a konečný zdroj řeči. V `live` zůstane při `SKIP` ticho. Při selhání nebo odmítnutí může zaznít záložní věta ze stále platné události.

Pro návrat k výběru z variant A/B/C nastav `wording_policy = experimental_free`. Nastavení `strict` obnoví kontrolu proti schváleným větám.

### Test ve VR

**Buchtanen Broadcast V5** podle storyboardu 5.1 je v návrhu PR #393 samostatný volitelný renderer. Pro společný test grafiky a hlasu uprav stávající sekce v odděleném profilu pro VR. Zachovej výše uvedené nastavení vzdáleného modelu včetně `director_56 = true`. Po kontrole výstupů změň v `[commentary.llm]` režim na `mode = live`.

```ini
[overlay]
enabled = true
v5_renderer = true
v5_sysinfo = compact

[event_engine]
v2_payload = true

[commentary]
enabled = true

[commentary.tts]
backend = supertonic
```

Pro zkoušku bez iRacingu používá `--mock` v umělé telemetrii fiktivního jezdce jménem Morgan. Skutečný seznam jezdců se do ní nepřenáší. Použij [samostatný testovací profil](../../../README.md#race-overlay-obs-browser-source). Podle nastavení může služba i při `--mock` volat LLM, přehrát hlas přes TTS a ovládat OBS.

1. Po změně INI načti konfiguraci přes `POST /config/reload`. Ve scéně VR ponech OBS Browser Source na `http://127.0.0.1:17321/overlay` s rozlišením 1920×1080 a použij **Refresh cache of current page**. Přípona `?v=1.2.25` v adresách JS a CSS slouží jen k obnově mezipaměti.
2. Ve vlastnostech zdroje zkontroluj vlastní CSS. Staré pravidlo `body > :not(#sysinfo-widget)` s `display: none` skryje celý panel `#broadcast`. Průhledné pozadí může zůstat. Aktivuj scénu VR s dostupnou telemetrií a zkontroluj přímo v náhledu OBS červenou hlavičku s třídou, tratí, fází a kolem. Při souboji ověř společnou tabulku s pozicemi a odstupy. Grafika čerpá z `/ws/overlay` včetně `STATE_SNAPSHOT` a funguje i bez LLM.
3. V [diagnostice komentáře](../../../API.md#get-apicommentaryruntime) zkontroluj stav konfigurace a hlasu. V krátké nahrávce ověř, že je současně vidět grafika a slyšet Supertonic. Samotné přijetí věty k přehrání slyšitelnost nepotvrzuje.

Pro zkoušku mimo vysílání ponech `[switching] auto_start_broadcast` a `auto_stop_stream` vypnuté. Před závodem zkontroluj obě volby přímo v profilu použitém při startu. Pro automatický přenos vyber vysílání v OBS a spusť switcher před iRacingem. Po ukončení simulátoru se čeká na stav `QUIT` a interval `stop_stream_after_seconds`. Dojezd do cíle sám přenos neukončuje. [Podrobnosti k automatice](../../../CONFIG.md#auto_start_broadcast-výchozí-false).

**Návrat k Pit Wall V4.** V témže profilu ponech `v2_payload = true` a uprav následující volby. Pro světlý Pit Wall lze zvolit `pit_wall_light`. Znovu načti konfiguraci a obnov zdroj.

```ini
[overlay]
enabled = true
theme = pit_wall_dark
v4_assets = true
v4_renderer = true
v5_renderer = false
```

Při startu V4 přeskočí staré karty z HTTP `activeEvents` a obnoví platné příběhy ze zprávy `STATE_SNAPSHOT`. Při odpojení iRacingu zůstane SYSINFO. Pro porovnání obou rendererů nebo zobrazení samostatného SYSINFO použij [parametry zdroje](../../../API.md#get-overlay). Výběr grafiky neovlivní komentář.

Ve zdrojích pod `src/irswitch/` doplňuje `race/pipeline.py` údaje o trati a jezdci. Modul `overlay/http.py` vybírá stránku `web/overlay/broadcast-v5.html` a připravuje [úvodní data pro V5](../../../API.md#get-apioverlaysnapshot).

Při startu a po načtení změn INI předává `config_reload.py` přes `race/runtime.py` a `events/narrative_shadow_consumer.py` režii ověřený stav konfigurace se skrytými citlivými údaji. Při neplatné aktualizaci režie přestane připravovat nové věty a nepřehraje ani opožděnou odpověď modelu. Po opravě zopakuj `POST /config/reload`. Nastavením `[commentary] enabled = false` zabráníš zahájení nové automatické řeči.

### Ověření před přenosem

1. Porovnej stejnou stopu se zapnutou a vypnutou funkcí. Při opakování útoku stejného soupeře zkontroluj ID rozpracovaného požadavku a původní lhůtu. Při výměně soupeře nesmí zaznít stará odpověď.
2. Během řeči potvrď posun ze sedmého na šesté místo. Po doznění má zaznít stále platný výsledek nejvýše jednou. Opakuj s odvolaným výsledkem a s vypnutím komentáře. V obou případech musí následovat ticho.
3. V modelových odpovědích kontroluj jména, směr změny, hodnoty i jednotky. Při změně pořadí bez doloženého předjetí nesmí hlas ohlásit předjetí. V [diagnostice](../../../API.md) odliš přijetí věty od skutečného přehrání a čas do vyslovení údaje ověř v záznamu OBS.

## Studio integration (open work)

UI followup [#379](https://github.com/Buchtanen/ir-obs-switcher/issues/379):
compact overview status LEDs from existing admin facts and defined scenario path
navigation. Verified integration followup: independent GREEN, 28 frontend tests,
CUA status/path behavior and rebuilt EXE smoke PASS. Exact scope/limits in
[studio-implementation.md](../../studio-implementation.md) and
[studio-authoring.md](../../studio-authoring.md); no API/config delta or master-merge claim.
Studio P3–P6 pathmap and evidence: [studio-authoring.md](../../studio-authoring.md).
Server `studio_data.py` projects catalog/episodes; `studio_authoring.py` owns bounded
local transport; `studio_replay.py` owns isolated fixture jobs. Domain
`contracts/studio_definitions.py` validates/stores revisions; `runtime_catalog.py`
installs next-startup catalog; `events/studio_story_projection.py` observes registered
routes into `episode_registry.py`. Native `Catalog.tsx`/`Definitions.tsx`/`Replay.tsx`
live in `frontend/studio/src/`. No shipped-master or legacy-retirement claim.

`feat/studio-integration` accumulates Studio stages; this is not shipped-master
documentation. Lookup: [roadmap](../../studio-roadmap.md),
[shell](../../studio-implementation.md), [settings](../../studio-settings.md),
[operations](../../studio-operations.md), [parity matrix](../../studio-parity.md).

Path map: `frontend/studio/src/Operations.tsx` + `operations-api.ts` own native
OBS/commentary/overlay/diagnostics adapters; `poll.ts` owns reads;
`frontend/studio/qa/operations-browser.cjs` owns fixture browser QA.
`src/irswitch/web/studio/` is the generated packaged build; existing server APIs
remain the write owners. Stage evidence and remaining P6 gates live in the linked docs.

**Status:** v2 narrative runtime Wave A–B (#235–#246) and Wave C [#247](https://github.com/Buchtanen/ir-obs-switcher/issues/247)–[#256](https://github.com/Buchtanen/ir-obs-switcher/issues/256) remain implemented; Wave D [#257](https://github.com/Buchtanen/ir-obs-switcher/issues/257)–[#262](https://github.com/Buchtanen/ir-obs-switcher/issues/262) plus [#263](https://github.com/Buchtanen/ir-obs-switcher/issues/263) and [#283](https://github.com/Buchtanen/ir-obs-switcher/issues/283) are **closed** on this branch; [#264](https://github.com/Buchtanen/ir-obs-switcher/issues/264) is **closed**; [#265](https://github.com/Buchtanen/ir-obs-switcher/issues/265) is **closed**; [#266](https://github.com/Buchtanen/ir-obs-switcher/issues/266) is **closed**; [#267](https://github.com/Buchtanen/ir-obs-switcher/issues/267) is **closed**; [#268](https://github.com/Buchtanen/ir-obs-switcher/issues/268) is **closed**; [#269](https://github.com/Buchtanen/ir-obs-switcher/issues/269) is **closed**; [#270](https://github.com/Buchtanen/ir-obs-switcher/issues/270) is **closed**; [#271](https://github.com/Buchtanen/ir-obs-switcher/issues/271) is **closed**; [#284](https://github.com/Buchtanen/ir-obs-switcher/issues/284) is **closed** — library StoryDirector composition + shadow NarrativeIngress + enabled shadow fanout cutover (live batch adapter) + actor-owned `NarrativeRuntime.run()` + commentary-runtime HTTP status mount + true CommentaryConsumer EventSubscription cutover + NarrativeRuntime-owned `tts_effect` + live `realization_effect` / StoryDirector composition + live StoryDirector world/candidate seed + authored-pack live realization + CommentaryConsumer idle-lane speech cutover + optional Qwen realization path + Qwen enable+warmup + library reducer-trace replay harness + command journal file→command reconstruction + **owned tape flush effect** (`tape_effect` / `build_tape_flush_effect`; race wired `fc6e394`) + **#273 golden-health identity slice** (`RuntimeStatus`/`NarrativeRuntime` timeline identity, `project_commentary_health_component` on `GET /health`, goldens `tests/fixtures/commentary_runtime/status_identity_*.json`) + **#273 speech/language/components status slice** (fixní `language=en`, plný `speech` tvar včetně retained `lastTerminal`, bounded `components.{llm,tts,tape}`, golden `tests/fixtures/commentary_runtime/status_speech_idle.json`) + **#273 golden-health decisions slice** (bounded decision ring `DECISION_CAPACITY=128` on each `_consult_director`, `NarrativeRuntime.decisions(limit)` newest-first, `GET /api/commentary/runtime/decisions`, golden `tests/fixtures/commentary_runtime/decisions_selected.json`) + **#273 golden-health validate/speak slice** (`project_validate_response`, `NarrativeRuntime.try_manual_speak` + `ManualSpeakOutcome`, additive `POST /api/commentary/runtime/validate|speak`, goldens `validate_*` + `speak_*`; **legacy validate/speak public-path cutover** — public `POST /api/commentary/validate|speak` share runtime handlers; CSRF/sequence-graph removed; feat `f2c1f1b`) + **#273 ManualAdmissionLatch thin slice** (`events/narrative_manual_latch.py`; latch rendezvous in `try_manual_speak` + `_on_manual`; HTTP 503 `admission_timeout`; **#273 components llm/tts slice** (schema stubs feat `3670502` + live residency projection feat `60565ae` + live `lastAttempt` projection feat `19887aa`; golden `tests/fixtures/commentary_runtime/status_components_llm_tts.json`) + **#273 timeline session identity slice** (null stubs feat `f58c992` + live wiring from APPLY_CONTEXT feat `ccd0697`; goldens `status_timeline_session_null.json`, `status_identity_after_context.json`) + **#273 components detectors/facts slice** (live FactView counts + DetectorBank `disabled` list feat `d13d6bd`) + **#273 remainder still open** (master cutover only — human kick; loop supervisor heartbeats landed feat `952cc1d`)) slices landed** on branch `cursor/narrative-runtime-284-matrix-cad3` (ManualAdmissionLatch feat SHA `ca0f2f6`; golden-health validate/speak feat SHA `65651bc`; speech/language/components feat SHA `93f9fb8`; golden-health decisions feat SHA `51dc1d1`; golden-health identity feat SHA `9362084`; command journal file→command reconstruction feat SHA `2a555df`; library reducer-trace replay harness feat SHA `1f509b8`; Qwen enable+warmup feat SHA `ddc3b80`; optional Qwen realization path feat SHA `edd0ad6`; idle-lane speech cutover feat SHA `1a5e651`; authored-pack live realization feat SHA `44b37f6`; live StoryDirector seed feat SHA `79a7966`; live detectors/facts status projection feat SHA `d13d6bd`; loop supervisor heartbeats feat SHA `952cc1d`; live TTS voice/quarantine projection feat SHA `17a84eb`; command journal race append + replay fingerprint fix feat SHA `b0f7646`; optional #270 SemanticVerifier live-wiring via NarrativeRuntime feat SHA `447382c2aa4a667891539407049521c5a30d03c8`; owned tape flush effect feat SHA `fed99d1d2095301c7771250a8e1097cade784439`; **planningCycleId/streamEpoch library slice** feat SHA `d80a319`; **ExposureStore sole-writer slice** feat SHA `c6ffbe3`; **EventSubscription full-replace slice** feat SHA `44dab2f`; **replay-closure slice** feat SHA `b86a336`; **actor-transition model-tests slice** feat SHA `fe70f2a`; **health/API reason-code schema slice** feat SHA `cffaab1`; **fact-only wait / coalesce / callback-branches slice** feat SHA `dd64047`; **live #270 verify-frame attachment slice** feat SHA `a1ba998`; **overflow linearization / deadline-skip / quarantine model-tests slice** test SHA `f465bfd`; **cancel-on-disable / transition / config-boundary slice** test SHA `d9089a1`; **ordering+races verification slice** test SHA `5f4eb61`; **AC5 actor command + transition matrices embed** docs SHA `9b0c860` (`actor-transition-contract.md` complete **17**-command inventory + **85** disposition rows); **upstream snapshot immutability slice** test SHA `78a1aeb`; **333** related tests — `tests/test_narrative_runtime.py` **157** + `tests/test_coalesce_policy.py` **3** + `tests/test_narrative_ingress.py` **45** + `tests/test_narrative_shadow_consumer.py` **6** + `tests/test_narrative_runtime_http.py` **16** + `tests/test_commentary_http.py` **7** + `tests/test_narrative_fanout_cutover.py` **8** + `tests/test_narrative_shadow_adapter.py` **4** + `tests/test_narrative_tts_bridge.py` **3** + `tests/test_narrative_realization_bridge.py` **5** + `tests/test_narrative_director_bridge.py` **8** + `tests/test_narrative_authored_realization.py` **7** + `tests/test_commentary_idle_speech_cutover.py` **4** + `tests/test_narrative_qwen_realization.py` **6** + `tests/test_narrative_qwen_warmup.py` **4** + `tests/test_narrative_reducer_replay.py` **5** + `tests/test_narrative_command_journal.py` **9** + `tests/test_actor_transition_goldens.py` **32** + `tests/test_narrative_tape_bridge.py` **4**; AC **41/41**; issue **CLOSED** (human close gate; PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) **merged** @ `77452a9` → `codex/commentary-story-flow-spec`; **no master merge**); prior realization_effect + StoryDirector composition feat `bc26d4c`; prior tts_effect feat `c0f324c`; prior EventSubscription cutover feat `95e6def`; prior actor-run activation feat `dfd5a8e`; prior enabled shadow cutover feat `16c0e66`; prior shadow fanout cutover reduce+status attach feat `975d3e1`; prior NarrativeRuntime HTTP feat `f4d1725`; prior NarrativeShadowConsumer feat `eaa58c9`; prior NarrativeIngress feat `13b744a`; prior StoryDirector feat `5fb8041` / docs `4be8415`; prior EpisodeRegistry slice `5d59554` / docs `155fae4`; prior OpportunityQueue slice `b306deb` / docs `c9d423a`; prior FreshnessGate slice `08472ed` / **114**; prior deadline-timer slice `8d4e11d`; **#284 CLOSED** — live path shadow adapt → `SpeechDraftCache` → context admit → `_refresh_director_from_live` (`director_live_seeded`) → `_consult_director` runs `StoryDirector.evaluate` → plan → `realization_effect` → `tts_effect` prefers #267 AuthoredPack via `realize_authored_text` / `build_realization_effect(..., prefer_authored=True)` with humanized templates fallback for unmapped beats; `_dispatch_plan` attaches `beatId` on the realization token (idle lane impulse=`event`, building lane impulse=`accepted_event`; `seed_director_for_test` sets `_director_manual_seed` and is not overwritten); Qwen enabled with soft-fail warmup (`_narrative_qwen_enabled=True`; `warmup_qwen_component(..., generation=1, timeout_ms=500)` via `RealizerService(StdlibTransport())` + `LlmComponent`; `allow_qwen=self._narrative_qwen_enabled`; authored/template still work when not ready; no INI key); `GET /api/commentary/runtime` falls back to process-level `set_narrative_runtime` when `APP_NARRATIVE_RUNTIME` absent; `race.runtime` **`_narrative_subscription_cutover=True`** (human kick): `_commentary_subscription=None` (no fanout subscribe for commentary); shadow path **`_narrative_shadow_enabled=True`**: fanout → `_adapt_batch_for_shadow_with_drafts` → ingress → mailbox → actor-owned `NarrativeRuntime.run()` via `WorkerSupervisor("narrative_runtime", _run_narrative_runtime_actor)` with `NarrativeRuntime(..., realization_effect=build_realization_effect(cache, prefer_authored=True), tts_effect=build_tts_effect(...), story_director=StoryDirector(), opportunity_queue=..., episode_registry=..., freshness_gate=..., semantic_verifier=SemanticVerifier(), exposure_store=ExposureStore())`; `NarrativeShadowConsumer(..., publication_adapter=_adapt_batch_for_shadow_with_drafts, legacy_stream_handler=None, reduce_after_admit=False)` — no SessionReset/ConfigUpdate/batch mirror into `CommentaryConsumer` (feat `44dab2f`); sole stream ingress is shadow admit → mailbox; `_drain_consumer_queues` tolerates None commentary subscription; CommentaryConsumer supervisor still spawned with `idle_speech_enabled=False` — TTS sink/status/filler only, no `_idle_tick`/`director.tick`/filler); **not shipped on `master`**. **[#272](https://github.com/Buchtanen/ir-obs-switcher/issues/272) is closed** — complete harness on branch `cursor/legacy-v2-shadow-272-cad3` (feat `6cfce0c`; prior first slice `f72eb8c`): observational legacy↔v2 shadow compare with event/episode/director aspects, RaceState/EventEnvelope adapters, fail-soft `observe_family_safely`, removal manifest in `events/legacy_v2_shadow_compare.py` (**not** exported; race **not** wired); AC **4/4**; `tests/test_legacy_v2_shadow_compare.py` **16**; stack PR [#290](https://github.com/Buchtanen/ir-obs-switcher/pull/290) → base `codex/commentary-story-flow-spec`; **Docs: `CONFIG.md` none; `API.md` none; harness in `final-pr-exclusion-manifest.md`**; detail [§ #272 shadow harness complete](#272-legacyv2-shadow-harness-complete-2026-09-11).

## #362 live silence (branch `fix/narrative-live-silence`)

14 Sep 2026 hold-stream: overlay stories worked; commentary never spoke. Root cause was **not** `FAMILY_ROUTE["battle"]=legacy` (observational harness only; HUNTING/OVERTAKE already have a commentary audience).

| Fix | Where |
| --- | --- |
| Publication `sourceOrdinal` = commentary-audience index in batch order | `events/narrative_shadow_adapter.py`, optional override on `adapt_accepted_event` |
| Kill-switch from v2 `commentary.enabled` (overlay parse strips it) | `race.runtime.commentary_live_enabled` + `_overlay_with_v2_commentary` |
| Qwen/warmup only when `commentary.llm.enabled` | `race.runtime.commentary_llm_enabled` → `_narrative_qwen_enabled` |
| Next listen | operator INI: `commentary.tape.enabled=true`, `commentary.llm.enabled=true` |
| Qwen URL | warmup + `RealizerService` use `commentary.llm.base_url` / model / `timeout_s` (not localhost) |
| Slice 2 (2026-09-15) | Realize deadline from `commentary.llm.timeout_s` via `qwen_timeout_ms`; first Qwen call `max(2×timeout, 8s)`. `StoryDirector.begin_cycle()` on new planning impulse. Qwen miss → authored/template + VerifyFrame (not bare `REALIZATION_FAILED`). Six battle beats → `authored` (39-pack / 156 lines). Detail: [§ #362 lookup](#362-live-qwen-timeout--director-reset--battle-authored-lookup) |
| Slice 3 (2026-09-16) | Cold Ollama load ~39s; live `timeout_s` stays the per-call cap. Warmup uses `max(timeout_s, 45s)` (`commentary_llm_warmup_timeout_ms`). Do not raise INI `timeout_s` (contract max 10s) — that would stall TTS on a dead LLM. Live prompt length is not the bottleneck (warm full FACT_LOCK ~0.5s). Overlay: `overlay-idle` no longer hides SYSINFO (`?v=1.2.19`). |

`FAMILY_ROUTE` stays unchanged. Merge back to `codex/commentary-story-flow-spec` after verify. Issue [#362](https://github.com/Buchtanen/ir-obs-switcher/issues/362).

## Where to look on this branch

| Need | Authority on this branch | Not shipped here |
| --- | --- | --- |
| Issue index, waves, dependencies | [docs/v2.0.0/README.md](../../v2.0.0/README.md) | `domeny/commentary.md` as master truth |
| Resume identity, closing SHAs, scope boundaries | [docs/v2.0.0/implementation-handover.md](../../v2.0.0/implementation-handover.md) | Public CONFIG/API/README product contracts (unchanged for #239–#271) |
| DTO/tape/schema freeze | [docs/v2.0.0/schema-contracts.md](../../v2.0.0/schema-contracts.md), [machine/](../../v2.0.0/machine/README.md) | Rewriting `machine/` hashes |
| Master domain pages (`domeny/*.md`, `architektura.md`, `mapa-souboru.md`, `stav.md`) | See `master` — **absent on this branch by design** | Copying master pages as if v2 were shipped |

## Implementation lookup (#239–#284, #272 branch-only, #274 Wave G closeout open)

| Issue | Module placement | Key files | Tests |
| --- | --- | --- | --- |
| #239 NarrativeTape schema | contracts / DTO freeze (no writer) | `src/irswitch/contracts/schemas/v2/dto-contracts.schema.json`, `docs/v2.0.0/schema-contracts.md` | `tests/test_narrative_tape_schema.py` |
| #240 Tape writer | commentary | `commentary/tape_writer.py`, `commentary/tape_queue.py` | `tests/test_narrative_tape_queue.py`, `tests/test_narrative_tape_writer.py` |
| #241 CapturePlan | commentary | `commentary/capture_plan.py`, `capture_safety.py`, `tape_safety.py` | `tests/test_narrative_capture_plan.py`, `tests/test_narrative_capture_safety.py` |
| #242 Replay / labels | commentary | `commentary/tape_replay.py` | `tests/test_narrative_tape_replay.py` |
| #243 StreamTimeline | logic | `logic/stream_timeline.py`, `contracts/session.py` (SessionPlan) | `tests/test_stream_timeline.py` |
| #244 SessionOccurrence | logic + contracts + events | `contracts/session.py` (SessionOccurrence), `logic/stream_timeline.py`, `events/timeline_facts.py` | `tests/test_session_occurrence.py`, `tests/test_timeline_facts.py` |
| #245 AtomicFact ledger | events | `events/fact_ledger.py`, `events/timeline_facts.py` | `tests/test_fact_ledger.py`, `tests/test_timeline_facts.py` |
| #246 inheritance / summaries | events FactLedger | `events/fact_ledger.py` (`inherited_facts`, `historical`, `occurrence_summary`, `compactedSummaryRefs`) | `tests/test_fact_inheritance.py` |
| #247 FeatureEngine | contracts + events | `contracts/feature.py`, `events/feature_engine.py` — detail below | `tests/test_feature_engine.py` (**10**) |
| #248 gap estimators | events | `events/gap_estimators.py`, `events/feature_engine.py` (integration) — detail below | `tests/test_gap_estimators.py` (**13**) + `tests/test_feature_engine.py` (**10**) |
| #249 predicate AST | contracts + events | `contracts/predicate.py`, `events/predicate_ast.py` — detail below | `tests/test_predicate_ast.py` (**14**) |
| #250 DetectorBank FSM | events | `events/detector_bank.py` — detail below | `tests/test_detector_bank.py` (**19**) |
| #251 direct lap/sector edges | events | `events/direct_edges.py` — detail below | `tests/test_direct_edges.py` (**13**) |
| #252 stream/session lifecycle edges | events | `events/lifecycle_edges.py` — detail below | `tests/test_lifecycle_edges.py` (**13**) |
| #253 CLOSING temporal detector | events | `events/closing.py` — detail below | `tests/test_closing.py` (**19**) |
| #254 UNDER_PRESSURE temporal detector | events | `events/pressure.py` — detail below | `tests/test_pressure.py` (**14**) |
| #255 composite two-front battle detector | events | `events/two_front.py` — detail below | `tests/test_two_front.py` (**18**) |
| #256 event-family coverage matrix | contracts | `src/irswitch/contracts/coverage_matrix.py` — [§ lookup](#256-event-family-coverage-matrix-lookup) | `tests/test_coverage_matrix.py` (**15**) |
| #257 StoryDefinition catalog loader | contracts | `src/irswitch/contracts/catalog_loader.py` — [§ lookup](#257-storydefinition-catalog-loader-lookup) | `tests/test_catalog_loader.py` (**29**) |
| #258 lineage-aware EpisodeRegistry | events | `src/irswitch/events/episode_registry.py` — [§ lookup](#258-lineage-aware-episoderegistry-lookup) | `tests/test_episode_registry.py` (**13**) |
| #259 resolved-episode retention | events | `src/irswitch/events/episode_retention.py` — [§ lookup](#259-resolved-episode-retention-lookup) | `tests/test_episode_retention.py` (**9**) |
| #260 long-silence / filler opportunities | events | `src/irswitch/events/silence_clock.py` — [§ lookup](#260-long-silence-lifecycle-lookup) | `tests/test_silence_clock.py` (**14**) |
| #261 immutable BeatPlan / just-in-time planner | events | `src/irswitch/events/beat_plan.py` — [§ lookup](#261-immutable-beatplan-lookup) | `tests/test_beat_plan.py` (**14**) |
| #263 ExposureStore / base-2 fatigue | events | `src/irswitch/events/exposure_store.py` — [§ lookup](#263-exposure-store-lookup) | `tests/test_exposure_store.py` (**13**) |
| #283 expiring EventOpportunity queue | events | `src/irswitch/events/opportunity_queue.py` — [§ lookup](#283-expiring-event-opportunities-lookup) | `tests/test_opportunity_queue.py` (**15**) |
| #262 StoryDirector eligibility / scoring | events | `src/irswitch/events/story_director.py` — [§ lookup](#262-storydirector-eligibility-lookup) | `tests/test_story_director.py` (**13**) |
| #264 single in-flight speech lane | events | `src/irswitch/events/speech_lane.py` — [§ lookup](#264-speech-lane-lookup) | `tests/test_speech_lane.py` (**14**) |
| #265 freshness commit gate | events | `src/irswitch/events/freshness_commit.py` — [§ lookup](#265-freshness-commit-lookup) | `tests/test_freshness_commit.py` (**14**) |
| #266 EN-only RealizationCatalog | contracts | `src/irswitch/contracts/realization_catalog.py` — [§ lookup](#266-realization-catalog-lookup) | `tests/test_realization_catalog.py` (**13**) |
| #267 authored critical/lifecycle pack | contracts | `src/irswitch/contracts/authored_pack.py` — [§ lookup](#267-authored-pack-lookup) | `tests/test_authored_pack.py` (**11**) |
| #268 compiled PromptOptions / prompt profiles | events | `src/irswitch/events/prompt_compiler.py` — [§ lookup](#268-prompt-compiler-lookup) | `tests/test_prompt_compiler.py` (**12**) |
| #269 bounded Qwen transport / warm-up | events | `src/irswitch/events/qwen_transport.py` — [§ lookup](#269-qwen-transport-lookup) | `tests/test_qwen_transport.py` (**13**) |
| #270 family-specific SemanticVerifier | events | `src/irswitch/events/semantic_verifier.py` — [§ lookup](#270-semantic-verifier-lookup) | `tests/test_semantic_verifier.py` (**12**) |
| #271 LLM evaluation corpus / latency report | events | `src/irswitch/events/eval_corpus.py` — [§ lookup](#271-eval-corpus-lookup) | `tests/test_eval_corpus.py` (**12**) |
| #284 / #270 live verify-frame side-stash | events | `src/irswitch/events/narrative_verify_frame.py` (`VerifyFrame`, `stash_live_verify_frame`, `take_live_verify_frame`; keyed by `requestId`/`requestOrdinal`/`dispatchGeneration`; separate module to avoid import cycle) — consumed by `narrative_realization_bridge.py` + `narrative_runtime.py` — [§ live verify-frame slice](#284-live-verify-frame-attachment-slice-2026-09-10) | `tests/test_narrative_runtime.py` (**2** live rows) + `tests/test_narrative_realization_bridge.py` (**2** bridge rows); related **315** |
| #284 coalesce policy (shared allowlist) | contracts | `src/irswitch/contracts/coalesce_policy.py` (`COALESCE_FIELD_PATHS`, `coalesce_key_for`; consumed by `NarrativeCommand.coalesce_key` + `machine/build_actor_transition_model.py`) — [§ fact-only wait slice](#284-fact-only-wait--coalesce--callback-branches-slice-2026-09-10) | `tests/test_coalesce_policy.py` (**3**) |
| #284 NarrativeRuntime actor reducer (library) | events + commentary mailbox | `src/irswitch/events/narrative_runtime.py` (`command_journal_path=`, live append on `reduce_next`; optional `semantic_verifier=`; optional `tape_effect=`, `shutdown_flush_timeout_s=2.0`; optional `exposure_store=`) — [§ lookup](#284-narrative-runtime-lookup) · [§ planningCycleId + streamEpoch](#284-planningcycleid--streamepoch-slice-2026-09-10) · [§ ExposureStore sole-writer](#284-exposurestore-sole-writer-slice-2026-09-10) · [§ actor-transition model-tests](#284-actor-transition-model-tests-slice-2026-09-10) · [§ overflow linearization model-tests](#284-overflow-linearization-model-tests-slice-2026-09-10) · [§ cancel-on-disable / transition / config-boundary](#284-cancel-on-disable--transition--config-boundary-slice-2026-09-10) · [§ ordering+races verification](#284-orderingraces-verification-slice-2026-09-10) · [§ upstream snapshot immutability](#284-upstream-snapshot-immutability-slice-2026-09-10) · [§ health/API reason-code schema](#284-healthapi-reason-code-schema-slice-2026-09-10) · [§ fact-only wait / coalesce / callbacks](#284-fact-only-wait--coalesce--callback-branches-slice-2026-09-10) · [§ live verify-frame attachment](#284-live-verify-frame-attachment-slice-2026-09-10) · [§ ManualAdmissionLatch](#284-273-manual-admission-latch-slice-lookup) · [§ NarrativeTapeBridge](#284-narrative-tape-bridge-lookup) | `tests/test_narrative_runtime.py` (**146**) + `tests/test_actor_transition_goldens.py` (**32**) + `tests/test_coalesce_policy.py` (**3**); runtime+goldens **181** |
| #284 actor-transition goldens model-tests (machine) | docs machine builder | `docs/v2.0.0/machine/build_actor_transition_model.py`, frozen `actor-transition-goldens.json` / `actor-transition-model.json` — [§ model-tests slice](#284-actor-transition-model-tests-slice-2026-09-10) · [§ overflow linearization model-tests](#284-overflow-linearization-model-tests-slice-2026-09-10) | `tests/test_actor_transition_goldens.py` (**32**) |
| #284 NarrativeIngress shadow fanout→mailbox (library-adjacent) | events + commentary mailbox | `src/irswitch/events/narrative_ingress.py` (`_tts_voice_from_ledger`, live `quarantinedGeneration`) — [§ lookup](#284-narrative-ingress-shadow-lookup) · [§ golden-health speech](#284-273-golden-health-speech-slice-lookup) · [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup) · [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup) · [§ status_ready](#284-273-status-ready-slice-lookup) · [§ components llm/tts](#284-273-components-llm-tts-slice-lookup) · [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup) · [§ timeline session identity](#284-273-timeline-session-identity-slice-lookup) | `tests/test_narrative_ingress.py` (**45**); related **306** |
| #284 NarrativeShadowConsumer shadow peer (race-adjacent) | events + race | `src/irswitch/events/narrative_shadow_consumer.py`, `race/runtime.py` (`_narrative_shadow_enabled=True`, `legacy_stream_handler=None`, `reduce_after_admit=False`) — [§ lookup](#284-narrative-shadow-consumer-lookup) | `tests/test_narrative_shadow_consumer.py` (**6**); related **237** |
| #284 CommentaryConsumer EventSubscription cutover (race-adjacent) | race + commentary + events | `race/runtime.py` (`_narrative_subscription_cutover=True`, `_commentary_subscription=None`), `commentary/consumer.py` (`subscription` optional, `idle_speech_enabled=False`), `events/narrative_shadow_consumer.py` (`legacy_stream_handler=None` under cutover) — [§ lookup](#284-commentary-subscription-cutover-lookup) · [§ full replace](#284-eventsubscription-full-replace-slice-2026-09-10) | `tests/test_narrative_fanout_cutover.py` (**8** cutover rows); related **237** |
| #284 CommentaryConsumer idle-lane speech cutover (race-adjacent) | race + commentary | `commentary/consumer.py` (`idle_speech_enabled`, default True), `race/runtime.py` (`idle_speech_enabled=False` under cutover) — [§ lookup](#284-commentary-idle-speech-cutover-lookup) | `tests/test_commentary_idle_speech_cutover.py` (**4**); related **237** |
| #284 optional Qwen realization path (race-adjacent) | events + race | `events/narrative_realization_bridge.py` (`realize_qwen_text`, `warmup_qwen_component`, `build_realization_effect(..., allow_qwen=)`), `race/runtime.py` (`_narrative_qwen_enabled=True`, `RealizerService(StdlibTransport())` + `LlmComponent`, `warmup_qwen_component(..., generation=1, timeout_ms=500)`) — [§ lookup](#284-optional-qwen-realization-lookup) | `tests/test_narrative_qwen_realization.py` (**6**) + `tests/test_narrative_qwen_warmup.py` (**4**); related **237** |
| #284 reducer-state tape replay harness + command journal | events + race | `events/narrative_reducer_replay.py` (`append_command_journal_row`, `_STATUS_FINGERPRINT_VOLATILE`, `COMMAND_JOURNAL_SCHEMA`, `command_from_dict` incl. `REALIZATION_SUCCEEDED`/`FAILED`, optional `runtime_factory` on capture/replay/journal, `write_command_journal`, `read_commands_from_journal`, `replay_command_journal`, `capture_reducer_trace`, `replay_reducer_trace`, `traces_equivalent`, `ReducerTrace.to_tape_rows`; not exported); `race/runtime.py` (`command_journal_path=…/narrative-command-journal.ndjson`) — [§ lookup](#284-reducer-replay-lookup) · [§ replay closure](#284-replay-closure-slice-2026-09-10) | `tests/test_narrative_reducer_replay.py` (**5**) + `tests/test_narrative_command_journal.py` (**9**); related **306** |
| #284 NarrativeShadowAdapter live batch (race-adjacent) | events + race | `src/irswitch/events/narrative_shadow_adapter.py` (`adapt_batch_for_shadow`; not exported) — [§ lookup](#284-narrative-shadow-adapter-lookup) | `tests/test_narrative_shadow_adapter.py` (**4**); related **237** |
| #284 NarrativeRuntime HTTP status mount (server-adjacent) | events + commentary/http | `src/irswitch/events/narrative_runtime_http.py`, `commentary/http.py` (`register_commentary_routes`), `server/api.py` (`GET /health` `commentary`) — [§ lookup](#284-narrative-runtime-http-lookup) · [§ golden-health identity](#284-273-golden-health-identity-slice-lookup) · [§ timeline session identity](#284-273-timeline-session-identity-slice-lookup) · [§ golden-health speech](#284-273-golden-health-speech-slice-lookup) · [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup) · [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup) · [§ assignments route removal](#273-assignments-route-removal-slice-lookup) · [§ dashboard versioned-contracts](#273-dashboard-versioned-contracts-slice-lookup) · [§ ManualAdmissionLatch](#284-273-manual-admission-latch-slice-lookup) · [§ status_ready](#284-273-status-ready-slice-lookup) · [§ components llm/tts](#284-273-components-llm-tts-slice-lookup) · [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup) | `tests/test_narrative_runtime_http.py` (**16**); related **306** |
| #273 / #284 golden-health identity (HTTP + ingress subset) | events + server | `events/narrative_runtime.py` (identity on `RuntimeStatus`), `events/narrative_ingress.py` (`project_runtime_status` timeline + `project_commentary_health_component`), `server/api.py` — [§ lookup](#284-273-golden-health-identity-slice-lookup) | `tests/test_narrative_ingress.py` (**3** identity rows); goldens `tests/fixtures/commentary_runtime/status_identity_*.json`; related **237** |
| #273 / #284 golden-health speech/language/components (HTTP + ingress subset) | events + server | `events/narrative_runtime.py` (speech projection + `lastTerminal` on `RuntimeStatus`), `events/narrative_ingress.py` (`project_runtime_status` `language`/`speech`/`components`) — [§ lookup](#284-273-golden-health-speech-slice-lookup) | `tests/test_narrative_ingress.py` (**3** speech rows); golden `tests/fixtures/commentary_runtime/status_speech_idle.json`; related **237** |
| #273 / #284 golden-health decisions (HTTP + ingress subset) | events + server | `events/narrative_decision_projection.py` (`build_runtime_decision_entry`, `project_runtime_decisions`), `events/narrative_runtime.py` (bounded decision ring + `decisions(limit)`), `events/narrative_runtime_http.py` (`GET /api/commentary/runtime/decisions`) — [§ lookup](#284-273-golden-health-decisions-slice-lookup) | `tests/test_narrative_ingress.py` (**3** decision rows) + `tests/test_narrative_runtime_http.py` (**3** decisions rows); golden `tests/fixtures/commentary_runtime/decisions_selected.json`; related **237** |
| #273 / #284 golden-health validate/speak + public-path cutover (HTTP + ingress subset) | events + server + commentary/http | `events/narrative_validate_projection.py`, `events/narrative_runtime.py`, `events/narrative_runtime_http.py`, `commentary/http.py` — public `POST /api/commentary/validate|speak` + runtime aliases share `handle_commentary_runtime_validate|speak` (legacy CSRF/sequence-graph handlers removed; feat `f2c1f1b`; operator page posts same paths — [§ dashboard versioned-contracts](#273-dashboard-versioned-contracts-slice-lookup); speak body freeze — [§ manual speak body](#273-manual-speak-body-slice-lookup)) — [§ lookup](#284-273-golden-health-validatespeak-slice-lookup) | `tests/test_narrative_ingress.py` (**3** validate rows) + `tests/test_narrative_runtime_http.py` (**9** validate/speak/cutover/body rows) + `tests/test_commentary_http.py` (**9**); goldens `tests/fixtures/commentary_runtime/validate_*`, `speak_*`; related **237** (+ **2** body rows on `cursor/manual-speak-body-273-cad3`) |
| #273 / #284 ManualAdmissionLatch (HTTP + runtime subset) | events + server | `events/narrative_manual_latch.py` (`ManualAdmissionLatch`), `events/narrative_runtime.py` (`try_manual_speak` latch rendezvous, `_on_manual` claim/resolve), `events/narrative_runtime_http.py` (503 `admission_timeout`) — [§ lookup](#284-273-manual-admission-latch-slice-lookup) | `tests/test_narrative_runtime.py` (**3** latch rows) + `tests/test_narrative_runtime_http.py` (**1** admission-timeout row); golden `tests/fixtures/commentary_runtime/error_admission_timeout.json`; related **237** |
| #273 / #284 status_ready catalog/config/episodes (HTTP + ingress subset) | events + server | `events/narrative_ingress.py` + `events/narrative_runtime.py` (`_config_projection`, `_episodes_projection`, `_by_tape_channel_projection` from CONFIG_UPDATE ledger / `EpisodeRegistry.status_counts()` / `OpportunityQueue.tape_channel_status_counts()` when injected; fallbacks via `_unloaded_config_projection`, `_empty_episodes_projection`, `{}`) — [§ lookup](#284-273-status-ready-slice-lookup) | `tests/test_narrative_ingress.py` (**4** status_ready rows = **1** golden + **3** live wiring); golden `tests/fixtures/commentary_runtime/status_ready_library.json`; related **237** |
| #273 byTapeChannel funnel bounds + cohort rates (HTTP + ingress subset) | events | `events/opportunity_queue.py` (`project_by_tape_channel_status`, `cohort_funnel_rates`, `BY_TAPE_CHANNEL_STATUS_CAP=128`); `events/narrative_ingress.py` (`_by_tape_channel_projection` → shared projector) — [§ lookup](#273-bytapechannel-funnel-bounds-slice-lookup) | **landed** @ integration tip `b01f7a6` (feat `466c2f3`, docs `25c7204`, style `b01f7a6`); `tests/test_narrative_ingress.py` (**3** rows: live counters golden, projection bounds, cohort rates); golden `tests/fixtures/commentary_runtime/status_by_tape_channel.json`; `tests/test_commentary_runtime_goldens.py` `REQUIRED_FIXTURES`; PR [#291](https://github.com/Buchtanen/ir-obs-switcher/pull/291) **MERGED** → `codex/commentary-story-flow-spec` |
| #273 decisions/queue-age (HTTP + ingress subset) | events | `events/narrative_decision_projection.py` (`build_terminal_decision_entry`, `source`/`terminalReason`), `events/narrative_runtime.py` (`story_successor` decisions, expired TTL terminal ring entries), `events/opportunity_queue.py` (live expired/evicted counters), `events/narrative_ingress.py` (`queues.opportunities` live projection) — [§ lookup](#273-decisions-queue-age-slice-lookup) | **landed** @ integration tip `75e128d` (feat `75e128d`); `tests/test_narrative_ingress.py` (**3** rows: story_successor golden, expired_ttl golden, opportunities queue); goldens `decisions_story_successor.json`, `decisions_expired_ttl.json`, `status_opportunities_queue.json`; PR [#292](https://github.com/Buchtanen/ir-obs-switcher/pull/292) **MERGED** → `codex/commentary-story-flow-spec` |
| #273 fact-health continuation (HTTP + ingress subset) | events + server | `events/narrative_runtime.py` (`fact_capacity_evicted`/`fact_capacity_exhausted` on `RuntimeStatus`, `_ingest_fact_view_counts`, `note_fact_capacity`, latch clear on `narrative_run_opened`), `events/narrative_ingress.py` (`components.facts` status/reason + forced `historyComplete`) — [§ lookup](#273-fact-health-continuation-slice-lookup) | **landed** on branch `cursor/fact-health-273-cad3` (base `codex/commentary-story-flow-spec`; feat SHA `7e65cf1`); `tests/test_narrative_ingress.py` (**3** rows: eviction via `historyComplete=false`, exhaustion via `note_fact_capacity`, ready only on new lossless run); related **252** (= prior **249** + **3**); **not** on integration tip yet |
| #273 manual speak body freeze (HTTP subset) | events + server + commentary/http | `events/narrative_runtime_http.py` (`_parse_manual_speak_body`, `_SPEAK_BODY_KEYS`; `handle_commentary_runtime_speak` → **202** `admittedState: committed`) — public `POST /api/commentary/speak` + `/api/commentary/runtime/speak` share handler — [§ lookup](#273-manual-speak-body-slice-lookup) | **open** on branch `cursor/manual-speak-body-273-cad3` (base `codex/commentary-story-flow-spec`; feat SHA **pending commit**); `tests/test_narrative_runtime_http.py` (**2** rows: unknown-field **400**, **202** admittedState committed); related **18** http rows; **not** on integration tip yet |
| #273 validate AtomicFact/registry reuse (offline validate + versioned write bodies) | events + server + commentary/http | `events/narrative_validate_projection.py` (`_parse_fact_bindings` → `AtomicFact.from_dict` + FactRegistry; exact `_VALIDATE_REQUEST_KEYS`) — public `POST /api/commentary/validate` + `/api/commentary/runtime/validate` share handler — [§ lookup](#273-validate-atomicfact-registry-slice-lookup) | **open** on branch `cursor/validate-atomicfact-registry-273-cad3` (base `codex/commentary-story-flow-spec`; feat SHA `abcbebc`; docs `55875c7`); `tests/test_narrative_ingress.py` (**4** new rows: incomplete/unknown/unregistered fact + unknown request field; **7** validate rows total); **11** ingress+http validate rows locally; **not** on integration tip yet |
| #273 public-contracts status goldens (null session / episode capacities / bounded facts reason) | events + docs/v2 | `tests/fixtures/commentary_runtime/status_ready.json`, `status_unknown_invalid_plan.json`, `status_component_facts_evicted.json` — [§ lookup](#273-public-contracts-status-goldens-slice-lookup) | **open** on `cursor/public-contracts-goldens-273-cad3`; machine parity + REQUIRED_FIXTURES; **not** on integration tip yet |
| #273 transport error HTTP goldens (invalid_json/invalid_request/validation_failed) | events + server | `tests/test_commentary_runtime_goldens.py` (+ existing `error_*.json`) — [§ lookup](#273-transport-error-http-goldens-slice-lookup) | **open** on `cursor/error-http-goldens-273-cad3`; **3** new HTTP golden rows; **not** on integration tip yet |
| #273 golden coverage close-out (forbidden transport + success HTTP goldens) | events + server | `narrative_runtime_http.py` transport guard + goldens tests — [§ lookup](#273-golden-coverage-close-out-slice-lookup) | **landed** @ feat `dc0db7b` on `cursor/golden-coverage-273-cad3` (pending FF → `codex/commentary-story-flow-spec`) |
| #273 bounds/preflight HTTP verification (limits/invalid/unavailable/mixed-boundary/preflight) | events + server | `tests/test_narrative_runtime_http.py` (+12 HTTP rows) — [§ lookup](#273-bounds-preflight-http-verification-slice-lookup) | **landed** @ feat `e6ee7b8` on `cursor/bounds-preflight-verify-273-cad3` (pending FF → `codex/commentary-story-flow-spec`) |
| #273 INFO/WARN + channel cadence observability (dashboard byTapeChannel + tape log lock) | web + commentary + docs | `web/commentary/index.html` `summarizeByTapeChannel`; `CONFIG.md` `[commentary.tape]`; caplog tape quietness — [§ lookup](#273-info-warn-channel-cadence-slice-lookup) | **landed** @ feat `f19330e` on `cursor/info-warn-cadence-273-cad3` (pending FF → `codex/commentary-story-flow-spec`) |
| #273 final docs/config close-out (API/dashboard/behavior + CONFIG/example) | docs | `API.md` / `CONFIG.md` / `config/config.example.ini` / `COMMENTARY_ENGINE.md` / `domeny/{server,events}.md` — [§ lookup](#273-final-docs-config-close-out-slice-lookup) | **landed** @ feat `f613064` on `cursor/final-docs-273-cad3` (FF → `codex/commentary-story-flow-spec`) |
| #274 race-outcome closeout | contracts + events | `race_outcome_activation_evidence.py` + family map/verifier/shadow — [§ lookup](#274-race-outcome-closeout-lookup) · [race-outcome-migration.md](../../v2.0.0/race-outcome-migration.md) | **open** on `cursor/race-outcome-closeout-274-cad3` |
| #275 timing family map (slice 8) | contracts + events | observational `FAMILY_ROUTE[timing]=shadow` + inventory `migration_status=shadow` — [§ lookup](#275-timing-family-map-slice-8-lookup) · [timing-family-migration.md](../../v2.0.0/timing-family-migration.md) | **closed** on `cursor/timing-shadow-activate-275-cad3` |
| #276 ops family map (slice 6) | contracts | `ops_family_map.py` — pit + incident + SESSION_FLAG + checkered/finish/wrap + unknown/tow/teleport + EN patterns/TTS adversarial curation (observational `shadow`; `OPS_WIRE_IDS` **13**) — [§ slice 1 lookup](#276-ops-family-map-slice-1-lookup) · [§ slice 2 lookup](#276-ops-family-map-slice-2-lookup) · [§ slice 3 lookup](#276-ops-family-map-slice-3-lookup) · [§ slice 4 lookup](#276-ops-family-map-slice-4-lookup) · [§ slice 5 lookup](#276-ops-family-map-slice-5-lookup) · [§ slice 6 lookup](#276-ops-family-map-slice-6-lookup) · [ops-family-migration.md](../../v2.0.0/ops-family-migration.md) | **open** on `cursor/ops-unknown-tow-teleport-276-cad3` (slice 4 on `cursor/ops-finish-separation-276-cad3`; slice 3 on `cursor/ops-flag-inventory-276-cad3`; slice 2 on `cursor/ops-incident-inventory-276-cad3`; slice 1 on `cursor/ops-family-map-276-cad3`) |
| #277 context family map (slice 7) | contracts | `context_family_map.py` + `context_family_activation_evidence.py` — inventory `shadow` for 10 wires + EN/silence locks; **no** `FAMILY_ROUTE` flip — [§ slice 7 lookup](#277-context-family-map-slice-7-lookup) · [context-family-migration.md](../../v2.0.0/context-family-migration.md) | **closed** on tip (`cursor/context-shadow-activation-277-cad3`; issue **CLOSED**) |
| #278 vertical-slice acceptance (slice 1–23) | docs machine + pytest | Slice 1–22 + Slice 23 F19 recovery barrier — [§ slice 22 lookup](#278-vertical-slice-config-boundary-runtime-slice-22-lookup) · [§ slice 23 lookup](#278-vertical-slice-recovery-barrier-runtime-slice-23-lookup) · [vertical-slice-acceptance.md § Slice 23](../../v2.0.0/vertical-slice-acceptance.md#slice-23--f19-refreshed-recovery-barrier-runtime-drivers) · [`tests/test_vertical_slice_recovery_barrier_runtime.py`](../../../tests/test_vertical_slice_recovery_barrier_runtime.py) · live smoke [`stream-test-checklist-24.9.md`](../../v2.0.0/stream-test-checklist-24.9.md) | **open** (**44/44** offline wired; composition cleared via #349 @ `a063143`; live §24.9 smoke/GO pending; **`CONFIG.md` unchanged**; #362 retargeted catalog hash example in `API.md` + beat-catalog-dependent `machine/*`) |
| #349 live-path composition safety (slices 1–5) | race + events | Slices 1–5 on tip @ `a063143` — [§ lookup](#349-live-path-http-mediums-slice-5-lookup) · [`tests/test_live_path_http_mediums.py`](../../../tests/test_live_path_http_mediums.py) · stream checklist [`stream-test-checklist-24.9.md`](../../v2.0.0/stream-test-checklist-24.9.md) | **open** (slices 1–5 landed; §24.9 smoke under #278; parent #234) |
| #273 / #284 components llm/tts projection (HTTP + ingress subset) | events + server + race | `events/narrative_ingress.py` (`_llm_component_projection`, `_tts_component_projection`, `_tts_voice_from_ledger`, live `quarantinedGeneration`), `events/narrative_runtime.py` (`llm_component=`, `speech_quarantined_generation`, quarantine on stop-timeout), `race/runtime.py` (passes warmed `LlmComponent`) — [§ lookup](#284-273-components-llm-tts-slice-lookup) | `tests/test_narrative_ingress.py` (**1** golden + **4** live llm/tts + **3** lastAttempt + **3** voice/quarantine rows); golden `tests/fixtures/commentary_runtime/status_components_llm_tts.json`; related **268** |
| #273 / #284 components detectors/facts projection (HTTP + ingress subset) | events + server | `events/narrative_ingress.py` (`project_runtime_status` `components.facts`/`components.detectors`), `events/narrative_runtime.py` (`detector_bank=`, fact fields, `_ingest_fact_view_counts`, `_detector_disabled_snapshot`), `events/detector_bank.py` (`disabled_for_status`) — [§ lookup](#284-273-components-detectors-facts-slice-lookup) · [§ fact-health continuation](#273-fact-health-continuation-slice-lookup) | live counts feat `d13d6bd` (**3** rows); capacity health **+3** on `cursor/fact-health-273-cad3` ([§ fact-health](#273-fact-health-continuation-slice-lookup)); related **249** / **252** |
| #273 / #284 timeline session identity (HTTP + ingress subset) | events + server | `events/narrative_runtime.py` (`_session_identity_from_timeline`, `RuntimeStatus` session fields on APPLY_CONTEXT) + `events/narrative_ingress.py` (`_timeline_session_identity` in `project_runtime_status`) — [§ lookup](#284-273-timeline-session-identity-slice-lookup) | `tests/test_narrative_ingress.py` (**3** timeline session rows); goldens `status_timeline_session_null.json`, `status_identity_after_context.json`; related **237** |
| #273 assignments route removal (HTTP subset) | commentary/http | `commentary/http.py` (handler + route removed from `register_commentary_routes`), `commentary/assignments.py` (`render_assignments` kept for CLI) — [§ lookup](#273-assignments-route-removal-slice-lookup) | `tests/test_commentary_http.py` (**1** assignments-unregistered row); related **306** |
| #273 dashboard versioned-contracts (operator page slice 2) | web + commentary/http | `src/irswitch/web/commentary/index.html` — page fetch cutover to `GET /api/commentary/runtime`, `GET /api/commentary/runtime/decisions`, `POST /api/commentary/validate`, `POST /api/commentary/speak` only; no legacy `/api/commentary/status` or `/api/commentary/decisions` in HTML/JS — [§ lookup](#273-dashboard-versioned-contracts-slice-lookup) | `tests/test_commentary_http.py` (**2** page contract rows + **9** total); `API.md` `GET /commentary` bullets updated; related **306** |
| #284 NarrativeTtsBridge tts_effect (race-adjacent) | events + race + commentary TTS | `src/irswitch/events/narrative_tts_bridge.py` (`build_tts_effect`; not exported), `race/runtime.py` (`tts_effect=build_tts_effect(director.sink, locale=...)`) — [§ lookup](#284-narrative-tts-bridge-lookup) | `tests/test_narrative_tts_bridge.py` (**3**); related **268** |
| #284 NarrativeTapeBridge tape_effect (library; race wired `fc6e394`) | events + commentary tape | `src/irswitch/events/narrative_tape_bridge.py` (`build_tape_flush_effect`; not exported) — [§ lookup](#284-narrative-tape-bridge-lookup) · [§ cancel-on-disable / transition / config-boundary](#284-cancel-on-disable--transition--config-boundary-slice-2026-09-10) | `tests/test_narrative_runtime.py` (**3** shutdown tape-flush rows) + `tests/test_narrative_tape_bridge.py` (**4** incl. disable flush); related **325** |
| #284 NarrativeRealizationBridge realization_effect (race-adjacent) | events + race | `src/irswitch/events/narrative_realization_bridge.py` (`realize_authored_speech`, `realize_authored_text`, `template_speech`, `realize_qwen_text`, `warmup_qwen_component`, `resolve_authored_beat_id`, `draft_from_event`, `SpeechDraft.verify_frame`, `SpeechDraftCache`, `build_realization_effect(..., prefer_authored=True, allow_qwen=, qwen_service=, llm_component=)`; stashes via `narrative_verify_frame`; not exported), `events/narrative_runtime.py` (`_dispatch_plan` attaches `beatId`; `_verify_frame_fields` merges token + live stash), `race/runtime.py` (`_narrative_qwen_enabled=True`, `_adapt_batch_for_shadow_with_drafts`, `warmup_qwen_component(..., generation=1, timeout_ms=500)`, `realization_effect=build_realization_effect(..., allow_qwen=...)`) — [§ lookup](#284-narrative-realization-bridge-lookup) · [§ live verify-frame slice](#284-live-verify-frame-attachment-slice-2026-09-10) | `tests/test_narrative_realization_bridge.py` (**5**) + `tests/test_narrative_authored_realization.py` (**7**) + `tests/test_narrative_qwen_realization.py` (**6**) + `tests/test_narrative_qwen_warmup.py` (**4**); related **315** |
| #284 NarrativeDirectorBridge live StoryDirector seed (race-adjacent) | events + race | `src/irswitch/events/narrative_director_bridge.py` (`DirectorSnapshot`, `build_director_snapshot`, `candidate_from_event`, `planning_impulse_for_lane`; not exported), `events/narrative_runtime.py` (`_refresh_director_from_live`, `seed_director_for_test`) — [§ lookup](#284-narrative-director-bridge-lookup) | `tests/test_narrative_director_bridge.py` (**8**); related **237** |
| #284 shadow fanout cutover + actor run (race-adjacent) | events + race + commentary mailbox | `events/narrative_runtime.py` (empty-mailbox identity, utterance `text` on manual/realization commit, `_refresh_director_from_live`, `_dispatch_plan` `beatId` on realization token), `events/narrative_director_bridge.py`, `events/narrative_tts_bridge.py`, `events/narrative_realization_bridge.py` (authored-first `prefer_authored=True`, `warmup_qwen_component`, `_narrative_qwen_enabled=True`), `events/narrative_shadow_consumer.py` (`runtime=`, `publication_adapter=_adapt_batch_for_shadow_with_drafts`, `legacy_stream_handler=None`, `reduce_after_admit=False` in race), `events/narrative_shadow_adapter.py`, `events/narrative_runtime_http.py` (`set_narrative_runtime` / `get_narrative_runtime`), `race/runtime.py` (`_run_narrative_runtime_actor`, `_narrative_runtime_supervisor`, `_narrative_subscription_cutover`, live `StoryDirector`/`OpportunityQueue`/`EpisodeRegistry`/`FreshnessGate` composition) — [§ lookup](#284-shadow-fanout-cutover-lookup) · [§ full replace](#284-eventsubscription-full-replace-slice-2026-09-10) | `tests/test_narrative_fanout_cutover.py` (**8**); related **237** (reducer harness feat `1f509b8`; command journal feat `2a555df`; prior Qwen enable+warmup feat `ddc3b80`; full replace feat `44dab2f`) |
| #272 legacy↔v2 shadow harness (**CLOSED**; branch-only) | events | `src/irswitch/events/legacy_v2_shadow_compare.py` (`FAMILY_ROUTE`, adapters, `compare_*_decisions`, `observe_family_safely`, `REMOVAL_MANIFEST_ENTRIES`; private dev control — **not** CONFIG/API; **not** exported) — [§ #272 complete](#272-legacyv2-shadow-harness-complete-2026-09-11) | `tests/test_legacy_v2_shadow_compare.py` (**16**); feat `6cfce0c`; race **not** wired |

### #247 FeatureEngine lookup

- **Registry (`contracts/feature.py`):** `FeatureDefinition`, `FeatureRegistry`, `FeatureValue`, `FeatureFrame` (`feature-frame/2`); `FIRST_SLICE_FEATURE_ID`; `load_feature_registry()` reads packaged `freeze-registry.json` (21 frozen IDs; catalog `definition` strings are not evaluated); `validate_detector_feature_units()` cross-checks `detector-catalog.json` parameter units.
- **Engine (`events/feature_engine.py`):** `FeatureEngine`, `FeatureSample`, `FeatureStep`; per-correlation windows **32** / **64**; process-global monotonic `frameSequence`; duplicate or stale samples are audited no-ops.
- **Closed scope (#247):** first slice published `gap.relation.seconds.estimated_v1` only. #248 extended the same engine — see below; do not treat `est_time_v1` / `hybrid_v1` as silent replacements.
- **Exports / boundaries:** re-exported from `contracts/__init__.py`; **not** from `events/__init__.py`. Does not import NarrativeRuntime, DetectorBank, overlay tape or commentary; not wired into the live loop. Scope prose: [handover § #247](../../v2.0.0/implementation-handover.md).
- **Evidence:** first implementation SHA `62402838432dc8676be79b6c295b2e73513c6d6d`; lookup SHA `40ae7f63257cf70e94684a74c414c1e5f97cc129`; verifier GREEN (33 passed).

### #248 gap estimators lookup

- **Algorithms (`events/gap_estimators.py`):** `estimate_distance_v1`, `estimate_est_time_v1`, `choose_hybrid_v1`, `compute_trend`, helpers `forward_gap_fraction`, `wrap_ambiguous`, `wrap_aware_seconds`, `evidence()`. Catalog `definition` strings are never evaluated.
- **Feature IDs:** `gap.relation.seconds.estimated_v1`, `est_time_v1`, `hybrid_v1`; trend `gap.trend.coverage`, `gap.trend.slope`, `gap.trend.net_closing`. Hybrid emits only when both gap estimators agree within `HYBRID_MAX_DISAGREEMENT_S` (0.5 s); disagreement is unknown, never a silent substitution.
- **FeatureEngine integration (`events/feature_engine.py`):** each accepted sample runs all three gap estimators; trend is computed from per-window `estimated_v1` gap history. New `FeatureSample` fields: `closer_est_time_s`, `target_est_time_s`, `closer_lap`, `target_lap`, `in_world` (default `True`). Trend tunables on `FeatureEngine`: `sample_interval_s=0.25`, `bucket_s=1.0`, `trend_window_s=12.0`, `min_coverage=0.80`. Hard-invalid samples (`not_in_world`, pit, tow, teleport) evict the correlation window before trend.
- **Validity:** explicit unknown for wrap ambiguity, lap-down, pit/tow/teleport/`not_in_world`, target swap, missing lap reference / est time. S/F wrap (closer 0.98 / target 0.02) is valid. `est_time_v1` is omitted when neither est-time field is provided; it never replaces `estimated_v1`.
- **Evidence:** each `FeatureValue` includes its algorithm/feature ID in `evidenceRefs`; hybrid cites both parent estimator IDs.
- **Trend:** duration per bucket capped at `sample_interval_s`; a lone sample cannot fill a bucket. Slope/net-closing require three usable bucket medians; coverage is summed bucket duration / `trend_window_s` (capped at 1.0). Target swap clears usable trend history for the correlation.
- **Tests:** `tests/test_gap_estimators.py` (**13**); existing `tests/test_feature_engine.py` (**10**, first sample still only `estimated_v1`). First implementation SHA `4aa2e680ef76b6aa37ce993cbc37bef32e93db46`; docs checkpoint SHA `72067e31e66f3a2d39fc51cf47d7e5138ee3a500`.
- **Still out of scope:** live DetectorBank / NarrativeRuntime wiring; `gap.trend.confidence` / `gap.target_stable` remain registry-only.

### #249 predicate AST lookup

- **Compile (`contracts/predicate.py`):** `compile_detector_catalog` / `load_compiled_detector_catalog` turn packaged `detector-catalog.json` named atoms + frozen invariant strings into `all`/`any`/`not`/compare/`held_for` trees. `compile_predicate` also accepts structured nodes (`changed`, `changed_by`, `crossed`, `rising_edge`, `falling_edge`, `within`, `since`, `count`, `sequence`, `unknown`, `unusable`). Compile caps: `MAX_DEPTH=16`, `MAX_NODES=128`; evaluation cap `MAX_EVAL_STEPS=512`. Catalog `definition` / invariant prose is never executed (`eval`/`exec`/`compile` forbidden).
- **Atoms:** directional enter/clear/immediate/material IDs plus two-front atoms from `detector-catalog-freeze.md`. Unknown atom or invariant string fails catalog load. `unknownSatisfies` must be `false`. Undeclared feature/parameter or incompatible units fail compile.
- **Evaluate (`events/predicate_ast.py`):** `PredicateEvaluator` returns `PredicateResult` (`verdict` + reason tree; `satisfies` is false for unknown on enter/`held_for`). Missing/`quality=unknown` feature values are unknown; `feature_stale_or_unknown` is true on clear when the gap feature is missing or unusable.
- **Exports / boundaries:** compile/result DTOs re-exported from `contracts/__init__.py`; evaluator **not** exported from `events/__init__.py`. Does not import NarrativeRuntime, DetectorBank, overlay tape or commentary; not wired into the live loop.
- **Tests:** `tests/test_predicate_ast.py` (**14**). First implementation SHA `b24e3da0297b027a1d6b3399b2f8584fb70bbe4c`; docs checkpoint SHA `83a12eb3a0cc1e3f74c75d87d48a1fde9c22c924`; close docs SHA `4bdb0dd874d83d851b48ba77b1702789d9b75dc0`.
- **Still out of scope:** live DetectorBank wiring, NarrativeRuntime activation.

### #250 DetectorBank lookup

- **FSM (`events/detector_bank.py`):** `reduce_lifecycle` matches frozen `reduce_directional` goldens (`inactive|candidate|active|clearing`). `DetectorBank` keys instances by `(detectorId, detectorVersion, streamEpoch, occurrenceId, orderedCorrelationKey)`, evaluates compiled `enter_signal` / `clear` / `immediate` / `material_update` trees, and owns confirm/clear/update holds. Unknown never satisfies enter; unknown/stale clear starts the clear hold. Duplicate or older `frameSequence` is an audited no-op.
- **Emissions:** detector `STARTED`/`UPDATED`/`ENDED` only. Ahead maps to existing V4 `HUNTING`, behind to `HUNTED`. `endedEvent` stays null — no `HUNTING_ENDED`. Material revisions compare to the last emitted net-closing/band and are rate-limited by `update_min_interval_s`. Close expires `battle.closing` as a recorded fact predicate; FactLedger is not called.
- **Scope:** directional catalog detectors only. Band projection (`reduce_band`) is implemented in #253; two-front composite (`reduce_composite` / `BATTLE_FOR_POSITION`) is #255. `disable_for_run(..., required_capture_lost)` is the narrow capture-loss control; it does not import commentary.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import NarrativeRuntime, overlay tape or commentary; not wired into the live loop.
- **Tests:** `tests/test_detector_bank.py` (**19**), including the seven directional goldens. First implementation SHA `e41ffb42f5e83236a4db58194dd4c5903fbc0899`; docs checkpoint SHA `0a44978d2468f30bb343100c8b8731bd9850fb9b`.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #251 direct lap/sector edges lookup

- **Bank (`events/direct_edges.py`):** `DirectEdgeBank` / `DirectEdgeSample` / `DirectEdgeIdentity`. `sourceClass=direct` (null `detectorObservationId`). Identity is `(kind, streamEpoch, occurrenceId, heroId, lap[, sectorId])`. Duplicate/older `sampleSequence` is an audited no-op. Restart uses a new occurrence so the same lap number is a new identity; a same-occurrence lap reset cannot reuse a prior key.
- **Eligibility:** lap edges (`LAP_COMPLETE` → `timing.lap_completed` / `race.timing.lap`) require `overlay_mode` in `PRACTICE|QUALIFYING|RACE`. Sector edges (`SECTOR_SPLIT` / `SECTOR_BEST`) require `PRACTICE|QUALIFYING` only. `GENERIC`, disconnected, missing occurrence, missing sector metadata, or invalid sector ids emit nothing. `session_finished` / `player_finished` is a completed race, not a lap edge.
- **Current emitters:** `events/lap.py` and `events/sector_split.py` stay on master wiring. This slice characterizes them and does not live-replace them. DetectorBank thresholds are not reused (`tuning.policy=none`).
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import DetectorBank, NarrativeRuntime, overlay tape or commentary; not wired into the live loop.
- **Tests:** `tests/test_direct_edges.py` (**13**). First implementation SHA `5a61be3aae3b8c8b3bac91c1361f6f7c53e10278`; docs checkpoint SHA `f8eb07f`.
- **Still out of scope:** live EventManager wiring, lap/sector family migration (#275), NarrativeRuntime.

### #252 stream/session lifecycle edges lookup

- **Bank (`events/lifecycle_edges.py`):** `LifecycleTriggerBank` / `LifecycleSample` / `LifecycleCommand` / `LifecycleIdentity` / `LifecycleCandidate` / `LifecycleStep`. `sourceClass=lifecycle` (null `detectorObservationId`). Canonical kinds: `STREAM_STARTED`, `STREAM_ENDED`, `SESSION_STARTED`, `SESSION_ENDED`, `SESSION_RESTARTED`, `SESSION_CHECKERED`, `FINISH`. `STREAM_START` is rejected (`legacy_stream_start_rejected`), never aliased. `RESET` / `SESSION_REWOUND` are not narrative kinds.
- **Identity:** `(kind, streamEpoch[, occurrenceId][, heroId])`; `candidate_id` `lifecycle:{kind}:{streamEpoch}[:occurrence][:hero]`. Exact-once per confirmed transition; duplicate/stale `timelineRevision` is an audited no-op.
- **Distinct edges:** checkered, session end, and hero finish are separate. `SESSION_CHECKERED` / `FINISH` only for race occurrences. Same-step order: `SESSION_ENDED`, `SESSION_CHECKERED`, `FINISH`, `STREAM_ENDED`, `STREAM_STARTED`, `SESSION_STARTED`, `SESSION_RESTARTED`. Stream-end follows session invalidation; `invalidate_speech` on `STREAM_ENDED`.
- **Reason codes:** `attached_live` / `process_recovery` / `enabled_mid_stream` are `STREAM_STARTED` reason codes, not extra events. `broadcast_unknown` / `broadcast_resumed` without commands emit nothing. Previous/current occurrence+lineage attached on candidates.
- **Live paths unchanged:** live `STREAM_START` commentary path, `SessionEndTracker`, and V4 overlay wire stay on master wiring. Does not import StreamTimeline, DetectorBank, DirectEdgeBank, NarrativeRuntime, overlay tape or commentary.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Not wired into the live loop.
- **Tests:** `tests/test_lifecycle_edges.py` (**13**). First implementation SHA `c4688a40a43e40d47e2698114bcb06a245b97914`; docs checkpoint SHA `d3c1934c90e7f920059672c12e2eeb9a3c5193f6`.
- **Still out of scope:** live EventManager wiring, NarrativeRuntime (#284).

### #253 CLOSING temporal detector lookup

- **Band reducer (`events/closing.py`):** `reduce_band` matches frozen machine `bandBoundaries` goldens (`closing|approach|attack|overlap`). Hysteretic enter/exit thresholds from catalog defaults (`approach_enter_s` … `overlap_confirm_s`).
- **Product detector:** `ClosingDetector` / `ClosingTrace` / `ClosingCandidate` / `ClosingStep`. Uses `DetectorBank` for `battle_ahead_v1` FSM only; does not drive `battle_two_front_v1` or `reduce_composite` (#255). UNDER_PRESSURE / `battle_behind_v1` is #254.
- **V4 mapping:** `closing`→`HUNTING`, `approach`→`APPROACH`, `attack`→`ATTACK_RANGE`, `overlap`→`SIDE_BY_SIDE`. Close expires `battle.closing` plus band facts; no new V4 `*_ENDED`. One spike cannot activate (confirm hold). At most one latest band candidate per step. Decision trace exposes effective thresholds and evidence refs.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import NarrativeRuntime, overlay tape or commentary; not wired into the live loop.
- **Tests:** `tests/test_closing.py` (**19**), including eight `bandBoundaries` goldens. First implementation SHA `5362c3375ca40b80b75b9fc1ad13df1f3b80ca06`; docs checkpoint SHA `630bd19aa4400e38d10ef75b2b1b5f1228641854`.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #254 UNDER_PRESSURE temporal detector lookup

- **Band reducer:** reuses `reduce_band` from `events/closing.py` (matches frozen `bandBoundaries` goldens; no duplicate goldens in `tests/test_pressure.py`).
- **Product detector:** `PressureDetector` / `PressureTrace` / `PressureCandidate` / `PressureStep`. Uses `DetectorBank` for `battle_behind_v1` only (`detector_ids=("battle_behind_v1",)`); does not drive `battle_two_front_v1` or `reduce_composite` (#255).
- **V4 mapping:** `closing`→`HUNTED` / `battle.pressure_behind` / `race.battle.pressure`; inward bands `approach|attack|overlap`→`RIVAL_THREAT` / `battle.rival_threat` / `race.battle.pressure`. Facts: catalog `battle.closing` on the FSM; inward bands publish registered `battle.position_threat` (do not invent `battle.pressure_behind.band`, `UNDER_PRESSURE` V4 id / boolean / `*_ENDED`). Close expires `battle.closing` plus `battle.position_threat`; no new V4 end type. One spike cannot activate (confirm hold). At most one latest band candidate per step. Decision trace exposes effective thresholds and evidence refs.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import NarrativeRuntime, overlay tape or commentary; not wired into the live loop.
- **Tests:** `tests/test_pressure.py` (**14**); related regression `tests/test_pressure.py` + `tests/test_closing.py` + `tests/test_detector_bank.py` = **52** passed. First implementation SHA `13e01ef94481420e06be0859c76b7d0f427ae212`; docs checkpoint SHA `9f69d9110afdccdd39ae97863f9729c79009b0ad`.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #255 composite two-front battle detector lookup

- **Composite reducer (`events/two_front.py`):** `reduce_composite` matches frozen machine `compositeScenarios` goldens in `docs/v2.0.0/machine/detector-catalog-goldens.json`.
- **Product detector:** `TwoFrontDetector` / `TwoFrontTrace` / `TwoFrontCandidate` / `TwoFrontStep`. Uses compiled `battle_two_front_v1` predicates plus `reduce_lifecycle` from `events/detector_bank.py`; does **not** extend `DetectorBank` (bank stays directional-only; `detector_ids=("battle_two_front_v1",)` still emits nothing).
- **Correlation key:** `(streamEpoch, occurrenceId, frontRelationEpoch, rearRelationEpoch)` — target/epoch replacement force-closes the old instance under a new key; the old key is never mutated.
- **Open guards:** both parent relations active, same hero/occurrence, distinct targets, **and** both parent `battle.closing` truths supplied via `front_closing` / `rear_closing`. Composite never invents missing parent facts.
- **V4 mapping:** `BATTLE_FOR_POSITION` / `battle.two_front` / `race.battle.two_front` **once on confirmed entry only** (no UPDATED). Target/epoch replacement force-closes without a V4 end.
- **Features/facts:** publishes registered `battle.two_front_active` on STARTED; clears on ENDED. Catalog `factPredicate` is null — no two-front AtomicFact, no `*_ENDED`. One-side loss starts `two_front_clear_s`; restore of the same epochs cancels clearing without a new STARTED; remaining parent facts are not expired.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import NarrativeRuntime, overlay tape or commentary; not live-wired.
- **Tests:** `tests/test_two_front.py` (**18**), including six `compositeScenarios` goldens; related regression `tests/test_two_front.py` + `tests/test_closing.py` + `tests/test_pressure.py` + `tests/test_detector_bank.py` = **70** passed. First implementation SHA `ad9d092778e07982e3377fcc911a60de55b48990`; docs checkpoint SHA `5bb48f30f43e0d05ac257b7ee810f70bd6dbd5d3`.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #256 event-family coverage matrix lookup

- **Auditor (`src/irswitch/contracts/coverage_matrix.py`):** `audit_coverage_matrix` / `load_coverage_matrix` / `can_create_event_opportunity`. Re-exported from `contracts/__init__.py` as `irswitch.contracts.coverage_matrix`. Reads packaged `freeze-registry.json`, `beat-catalog.json`, `successor-graph.json`, `realization-pattern-cards.json`, `detector-catalog.json` and `coverage-matrix-replay-refs.json`. Catalog `definition` strings are never evaluated (`eval`/`exec`/`compile` forbidden).
- **Frozen proof:** 60 identifiers (52 speakable / 4 visual / 4 alias), 64 beats, 37 families, 6 policies, 36 channels, 256 EN cards, 50 successor edges, 11 stories, DAG SCC (28 nonterminal). Speakable rows resolve to beats; aliases and visual-only never create EventOpportunity. Replaced `STREAM_START` / `SESSION_INTRO_*` / `SESSION_WRAP` cannot be triggers. Stage/context/vehicle axes use normalized enums only.
- **Replay refs:** transition F01/F02/F03/F04/F22/F25; identity F17/F31/F43; expiry F08/F15/F24; counterfactual F09/F15/F33/F37. Pointers only — no NarrativeRuntime.
- **Review:** [fact-feature-registry.md](../../v2.0.0/fact-feature-registry.md) and [detector-catalog-freeze.md](../../v2.0.0/detector-catalog-freeze.md) match the packaged catalogs. `machine/` hashes were not rewritten. Behavior projection: [catalog-behavior.md](../../v2.0.0/catalog-behavior.md).
- **Exports / boundaries:** re-exported from `contracts/__init__.py`; **not** from `events/__init__.py`. Does not import NarrativeRuntime, overlay tape, commentary or events; not live-wired. Complements the StoryDefinition catalog loader (#257); does not load typed beats/stories itself.
- **Tests:** `tests/test_coverage_matrix.py` (**15**). First implementation SHA `b061ba2499a73d0a215ed2277ea6dd66a161211d`.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #257 StoryDefinition catalog loader lookup

- **Loader (`src/irswitch/contracts/catalog_loader.py`):** `load_narrative_catalog` / `apply_catalog_mutation` / `NarrativeCatalog` / `StoryDefinition` / `BeatDefinition` / `CatalogLoadResult` / `CatalogLoadFailure`. Re-exported from `contracts/__init__.py` as `irswitch.contracts.catalog_loader`. Reads packaged `freeze-registry.json`, `beat-catalog.json`, `successor-graph.json`, `detector-catalog.json`, `config-contract.json` plus schemas `beat-catalog.schema.json`, `successor-graph.schema.json`, `catalog-loader-contract.json` (byte-equal copies under `contracts/schemas/v2/`). Catalog `definition` strings are never evaluated (`eval`/`exec`/`compile` forbidden).
- **Fail-soft contract:** invalid catalog returns `outcome=commentary_disabled` + `CatalogLoadFailure` (`commentaryEnabled=false`, `mainLoopRaises=false`, `partialCatalogPublished=false`, `reason=catalog_invalid`, `runtimeStatus=disabled`). Never raises into the main loop.
- **Frozen load:** 64 beats, 11 stories, 50 edges, 37 families, 6 policies, 60 events, 5 lifecycle events, 3 detectors. Schema version `narrative-catalog/2`. Catalog hash = `canonical_sha256(beat_doc)`. Executes all 7 beat + 8 graph `x-irswitch-invariants` and all 12 `mandatoryChecks`.
- **Event routing:** `LAP_COMPLETE` → beat `timing.lap.completed`, stories `timing_attempt`+`single_result`, channel `race.timing.lap`. Aliases/visual (`BATTLE_LOST`, `BLE_LOST`) and legacy `STREAM_START` / `SESSION_INTRO_*` / `SESSION_WRAP` do not create routes. Same-beat authored fallback is forbidden (`same_beat_authored_fallback=False`). No sequence-graph v1 fallback (`sequence_graph_fallback=False`).
- **Detector IDs:** stay on the catalog (`battle_ahead_v1`, `battle_behind_v1`, `battle_two_front_v1`); beats have `detector_id=None`.
- **Review:** complements [#256 coverage matrix](#256-event-family-coverage-matrix-lookup). Behavior projection: [catalog-behavior.md](../../v2.0.0/catalog-behavior.md). #362 slice 2: six battle beats `authored`; `catalog_loader._expected_backend` + `build_beat_catalog.py` `BATTLE_AUTHORED_BEATS`; beat-catalog-dependent `machine/` digests retargeted.
- **Exports / boundaries:** re-exported from `contracts/__init__.py`; **not** from `events/__init__.py`. Does not import NarrativeRuntime, overlay tape, commentary or events; not live-wired.
- **Tests:** `tests/test_catalog_loader.py` (**29**: 6 packaged artifacts + 8 named + 15 invalid goldens). First implementation SHA `3fd54d21363d2bf971e6d60fdd1e841f5a1dc7eb`.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #258 lineage-aware EpisodeRegistry lookup

- **Registry (`events/episode_registry.py`):** `EpisodeRegistry`, `Episode`, `EpisodeIntent`, `EpisodeStep`, `EpisodeTransition`, `MaterialOrder`. Owns runtime episode instances independently of speech; opening/resolving works with empty `spokenBeatIds`. Schema `episode/2`. States: `candidate|active|suspended|resolved|invalidated`; dormant is absence.
- **Scope:** `stream|occurrence`. Stream-only `stream_lifecycle` (and optional stream `filler_single`) may omit occurrence/lineage; occurrence scope requires both (validated via `validate_occurrence_lineage`).
- **Semantic identity:** locates/updates one live instance (`material_revision`++). Distinct identities run concurrently. Exclusive group `battle` (`battle_ahead` / `battle_behind` / `battle_two_front`) with overlapping `correlationIds` suspends the other live instance (`target_changed`).
- **Reset:** `reset_occurrences` invalidates only episodes whose `occurrenceId` is in the affected set; other occurrences and stream-scoped episodes stay.
- **Transitions:** every transition carries `reason` + `source_refs`.
- **Capacity:** defaults `active_capacity=64`, `resolved_capacity=256` (match frozen public contract). Eviction order: stale/unpinned suspended (oldest), then candidate (oldest), then lowest `continuationPriority` active; ties `materialOrder` then `episodeId`. Terminal reason `capacity_evicted`. Pin kinds `reserved|building|committed|speaking`. If all current instances are pinned, new open returns `decision=episode_capacity_rejected` and does not create an episode (accepted facts/events stay recorded — registry never writes FactLedger). Resolved overflow drops oldest `(resolvedMonoMs, episodeId)` and latches `historyComplete=false`.
- **Definition IDs:** must be frozen StoryDefinition ids from #257 catalog (`load_narrative_catalog`).
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import narrative-actor, overlay tape or commentary; not live-wired. Complements #259 `EpisodeRetention`; does not implement NarrativeRuntime.
- **Tests:** `tests/test_episode_registry.py` (**13**). First implementation SHA `dc4ef4079d9cbcd2cb417ba7fb2cb4747d9e69f4`. Related regression: episode + catalog_loader + session_occurrence + fact_ledger **76** passed.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #259 resolved-episode retention lookup

- **Retention (`events/episode_retention.py`):** `EpisodeRetention`, `RetentionIntent`, `RetentionRecord`, `RetentionDecision`, `RetentionStep`. Schema `episode-retention/2`. Bounded resolved-outcome store; no prepared-speech queue, no BeatPlan / TtsUtterance storage.
- **Policy TTL/salience:** frozen catalog policy families — `critical` 45s/90, `result` 30s/78, `live_story` 10s/64, `transient` 6s/56, `context` 20s/46, `filler` 12s/24. `speakable_until_ms = resolvedMonoMs + ttlMs`; half-open validity `now < speakable_until`.
- **Self-contained families:** `critical` + `result` (pass/finish). Intermediate (`live_story`/`transient`) supersede same `(occurrenceId, definitionId, semanticIdentity)` and are `skipped` after speech complete (not narrated later).
- **`on_speech_complete`:** re-evaluates `expired_ttl` / `skipped` / remaining self-contained; selection order `(-salience, speakable_until_ms, episodeId)`. No prepared-speech queue.
- **Capacity:** default `resolved_capacity=256` (same frozen public contract as #258). Overflow drops oldest `(resolvedMonoMs, episodeId)`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import narrative-actor, overlay tape or commentary; not live-wired. No eval/exec/compile. #260 fillers are implemented separately; does not implement NarrativeRuntime.
- **Tests:** `tests/test_episode_retention.py` (**9**). First implementation SHA `af72b73ddc36281be3e8b7088189738409ede659`. Related regression: episode_retention + episode_registry + catalog_loader + session_occurrence + fact_ledger **85** passed.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #260 long-silence lifecycle lookup

- **Clock (`events/silence_clock.py`):** `SilenceClock`, `SilenceImpulse`, `ClockStep`, `evaluate_filler`, `FillerContext`, `FillerFact`, `FillerOpportunity`. Default interval `LONG_SILENCE_MS=33_000` (`commentary.director.long_silence_s=33.0`, already frozen). One current generation; fire at `now >= deadline`; stale generation is a no-op.
- **Arm / rearm:** after lifecycle candidates, or at speech terminal / audience resume, arm `g+1` at `now + interval` when the audience window is open and no playback is accepted. Playback accepted cancels without credit; terminal/resume re-arm. Building/committed and race events do not move the origin. Changing the interval does not move an already armed deadline.
- **Audience window:** `runtime status=ready|degraded`, `commentary_enabled=true`, `narrative_run_active=true`, OBS `active`. OBS unknown/inactive **pauses** (no elapsed credit); resume rearms a full interval. Disable / stream end / shutdown cancel without credit.
- **Elapsed:** one-shot `LONG_SILENCE_ELAPSED` `{generation, deadlineMonoMs}`; if no playback is accepted, rearm exactly `now + interval` (no shorter retry). Busy lane `building|committed|speaking|stopping` selects no filler and still rearms.
- **Filler guards:** pre-session (no SessionRef) admits only stream-scope `filler.lobby` with fresh stream `context.track_identity`. Phase fillers need fresh `vehicle.phase` plus exactly one fresh `W_filler_phase` companion; garage/lobby/on_track need matching `broadcast.context` plus exactly one fresh `W_filler_off_track` or `W_quiet_track` fact. Empty allowlist, forecast weather, and invented race predicates (`position.passed`) fail `source_guard`. A live race opportunity returns `no_candidate` (director may pick silence). Race candidates replace an uncommitted filler without moving the silence origin. Story id `filler_single`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import commentary or overlay; not live-wired. No EventOpportunity queue / utterance emit. Does not activate NarrativeRuntime.
- **Tests:** `tests/test_silence_clock.py` (**14**). First implementation SHA `754f21e7a4ec54d3cc61726f4bf8f70854a6de50`. Related regression: silence_clock + episode_retention + episode_registry + catalog_loader + session_occurrence + fact_ledger **99** passed.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #261 immutable BeatPlan lookup

- **Planner (`events/beat_plan.py`):** `BeatPlanner`, `BeatPlan`, `PlanIntent`, `PlanStep`, `BoundClaim`, `PromptOptions`, `FunnelLink`, `CandidateOrder`, `tight_prompt_options`. Schemas `beat-plan/2` + `prompt-options/2`. `BeatPlanner.plan(intent, lane=..., planning_cycle_id=...)` → `PlanStep(reason, plan, opportunity_consumed=False)`.
- **Reasons:** `planned` / `lane_busy` / `source_guard_failed` / `future_successor_forbidden` / `ledger_dump_forbidden` / `consecutive_cap` / `not_self_contained` / `deduped` / `planning_cycle_exhausted`. Busy lanes `building|committed|speaking|stopping` → no plan.
- **Dedup:** key `(beat_id, episode_id, episode_revision)` merges source refs. Same `planningCycleId`: ordinal `1|2` then `planning_cycle_exhausted`. `candidateOrder={reducerSequence,sourceOrdinal}` is the stable age/tie-break authority.
- **Expiry:** half-open `plannedMonoMs <= now < expiresMonoMs`. Null occurrence/lineage only for `stream.started` and stream-scope `filler.lobby`.
- **PromptOptions baseline:** `tight_prompt_options` — freedom `tight`, patternChoice `fixed`, optionalClaimLimit 0, maxSentences 1, temperature 0.15, topP 0.75; seed from `deterministic_planning_seed(PlanningSeedMaterial)`. First production catalog `promotedMaxFreedom=tight` — no widen documented.
- **Role map:** catalog `result`→`outcome`, `single`→`filler`. Self-contained after speech: closing / critical / catalog policy `critical|result`. Consecutive cap: min(public `GLOBAL_CONSECUTIVE_CAP=3`, story `max_consecutive_non_closing_beats`); closing/critical spared.
- **Guards:** ledger dump forbidden — `selected_fact_ids` must equal the claim-fact union (no extra ledger dump). Future successor plans forbidden (`future_beat_ids` nonempty → reject). Every selected claim has fact/evidence refs; empty `fact_ids` → `source_guard_failed`. G0 forbidden claim types attached on the plan. Language constant `en`.
- **Replay fixtures:** `tests/fixtures/beat_plan/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import `irswitch.commentary`, `irswitch.overlay`, or NarrativeRuntime; not live-wired. No eval/exec/compile. Does not consume the source opportunity; does not emit utterance. Does not implement RealizationBundle.
- **Tests:** `tests/test_beat_plan.py` (**14**). First implementation SHA `fef616aeb34fb35631c327438a99ad6b41c7170a`. Related regression: beat_plan + silence_clock + episode_retention + episode_registry + catalog_loader + session_occurrence + fact_ledger + contract_primitives **175** passed.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #263 exposure-store lookup

- **Store (`events/exposure_store.py`):** `ExposureStore`, `ExposureIntent`, `SpokenExposure`, `FatigueView`, `ChannelPressureView`, `CadenceAudit`, `ExposureStep`, `EmbeddingAdapter`, `half_life_decay`, `content_tokens`, `lexical_tail`, `jaccard`. Schema `exposure-view/2`. Decay `0.5 ** (age/half_life)` = `2^(-(t-spoken_at)/half_life)`; rejects `exp(-age/half_life)`. No `eval`/`exec`/`compile`/`math.exp`.
- **Record gate:** only `phase=speaking` + `source_kind=narrative`; planned/rejected/stale/building/committed/manual add no fatigue. Weight 1.0 at PLAYBACK_ACCEPTED / SPEAKING. Semantic half-life 90_000 ms; pattern 180_000 ms (F23 goldens from `docs/v2.0.0/machine/vertical-slice-fixtures.json`).
- **Channel pressure:** `6 * min(3, Σ decay)` on accepted exposures of that `tape_channel`. `event_penalty = policy.penalty_coefficient * channel_pressure`. `cadence_half_life = max(global_min_interval 4s, numeric profile cadence)`; null cadence uses TTL; filler uses `LONG_SILENCE_MS=33_000` not TTL.
- **Lexical:** EN-stopword Jaccard on content tokens; lexical-tail MVP = last 4 content tokens. Embedding adapter optional; `embedding_is_gate` always False. Family/role/filler histories are cadence/guard audit only (`cadence_audit`), not score terms.
- **Capacity:** default 128 (`commentary.director.decision_capacity`, already frozen); evict oldest `(acceptedMonoMs, utteranceId)`; stream reset clears.
- **Replay fixtures:** `tests/fixtures/exposure_store/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import commentary or overlay. **#284 live composition:** when `NarrativeRuntime(exposure_store=...)` is injected, `_record_exposure` on `PLAYBACK_ACCEPTED` (`committed→speaking`) is the **sole writer** (`phase=speaking`, `source_kind=narrative`); manual speak never records. Race shadow path constructs `ExposureStore()` and passes it into `NarrativeRuntime` (feat `c6ffbe3`). OpportunityQueue reads immutable `ChannelPressureView` one-way.
- **Tests:** `tests/test_exposure_store.py` (**13**). First implementation SHA `8b610e1848f7b8ac17e6844664bb72d47b8d8c4c`. Related regression: exposure_store + beat_plan + silence_clock + episode_retention + episode_registry + catalog_loader + session_occurrence + fact_ledger + contract_primitives **188** passed. #284 sole-writer rows in `tests/test_narrative_runtime.py` (**3**): `test_exposure_recorded_on_playback_accepted_as_sole_writer`, `test_manual_playback_does_not_record_exposure`, `test_exposure_store_absent_keeps_legacy_playback`.
- **Still out of scope:** V4 overlay tape; master cutover.

### #283 expiring event opportunities lookup

- **Queue (`events/opportunity_queue.py`):** `OpportunityQueue`, `EventOpportunity`, `OpportunityIntent`, `ArbitrationContext`, `ArbitrationDecision`, `SelectedCandidate`, `EpisodeBeatRef`, `OpportunityStep`, `ChannelCounters`. Schema `event-opportunity/2`. Immutable `EventOpportunity`: identity + snapshot TTL/priority/urgency/penalty, one `tape_channel`, `candidateOrder`, no text/prompt/BeatPlan.
- **TTL / validity:** half-open `createdMonoMs <= now < expiresMonoMs`. Capacity default **128** (`commentary.director.opportunity_capacity`, already frozen). Overflow evicts oldest pending by `candidateOrder`; fail-soft `queue_overflow` when no pending slot. `updates`/`resolves` supersede same episode+correlation at `<= materialRevision` (`superseded_revision`).
- **Consume / reserve:** consume only on `SPEECH_STARTED` (`consumed_playback_accepted`); `reject_attempt` releases reservation (failed beat ≠ consume). Terminal reasons: `consumed_playback_accepted` / `expired_ttl` / `superseded_revision` / `invalidated_*` / `evicted_capacity`.
- **Relations:** `opens|updates|resolves|conflicts|independent` → frozen director IDs (`opens_episode`, `updates_active_episode`, …). Routing uses `can_create_event_opportunity`; aliases/visual never admit.
- **Arbitration:** natural successors from last spoken beat + catalog edges; score `58 + 6` same-story + edge bonus + `6` material − `penaltyCoefficient * channel_pressure`. Event score: `basePriority − penaltyCoefficient * channel_pressure`. Switch: higher urgency always; equal/lower needs inclusive `switch_margin` **8**. No event/successor → `SILENCE` (`no_candidate`); filler only on silence impulse. Selection threshold **35**.
- **Cadence:** six policy profiles + scopes from [event-beat-disposition.md](../../v2.0.0/event-beat-disposition.md) (`semantic_revision`, `semantic`, `episode`, `tape_channel`, `silence_impulse`). Global min interval **4 s**. Expiry cancels reserved preaccept work; never starts a fallback impulse.
- **Counters:** per-`tape_channel` kick/queued/selected/consumed/expired/superseded/spoken/evicted. **Status projection (#273, feat `466c2f3`):** `tape_channel_status_counts()` maps to HTTP six-counter rows (`spoken→accepted`, `consumed→started`) via `project_by_tape_channel_status` (zero-row filter, sorted ids, cap **128**); pure `cohort_funnel_rates` for offline ratios (not on `StatusResponse`).
- **Replay fixtures:** `tests/fixtures/opportunity_queue/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Reads immutable `ChannelPressureView` from `ExposureStore` one-way (no import cycle). Does not import commentary, overlay, or NarrativeRuntime; not live-wired.
- **Tests:** `tests/test_opportunity_queue.py` (**15**). First implementation SHA `3d29a82691023d4e57d8a27982accc02e9d634ac`. Related regression: opportunity_queue + exposure_store + beat_plan + silence_clock + episode_retention + episode_registry + catalog_loader + session_occurrence + fact_ledger + contract_primitives **203** passed.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #262 StoryDirector eligibility lookup

- **Director (`events/story_director.py`):** `StoryDirector`, `DirectorCandidate`, `DirectorWorld`, `EligibilityGates`, `FatigueTerms`, `ScoreTerms`, `CandidateRecord`, `DirectorDecision`, `score_terms`, `effective_score`. Schema `director-decision/2` (internal decision; full tape prompt/speech/commit is later wiring).
- **Hard gates before score:** conjunction from spec §23.3 (`phase_allowed` … `audience_allowed`) plus `source_guard`, half-open snapshot window `createdMonoMs <= now < expiresMonoMs`, consecutive non-closing successor cap `min(3, story_consecutive_cap)`, and `(beat_id, episode_revision)` attempt suppression. Score cannot override an invalid fact or lineage.
- **Scores (§9.2):** named terms only — continuity +6, preferred +6 / closure edge +8, unspoken outcome +12, material 0/3/6/10, filler silence 12 (+ up to +8), semantic `8×min(3,F)`, pattern `5×min(2,F)`, lexical `8×Jaccard`, staleness `10×clamp(age/TTL,0,1)`, replacement `8+8×clamp(elapsed/timeout,0,1)` on building replace only. EventScore = Score − `penalty_coefficient × channel_pressure`. ContinuationScore uses `continuation_base` (live_story 58). EffectiveScore: event → EventScore; successor → ContinuationScore; else Score. No family/role/filler hidden terms. V4 `wire_priority` is stored and unused.
- **Select (§23.3 H-then-M):** `P` = best focused continuation (successor or event `updates`/`resolves`); `H` = higher urgency; `M` = urgency ≤ P and score ≥ P + inclusive `switch_margin=8`. Filler only when no story choice. Below `selection_threshold=35` → SILENCE (`below_threshold`). Stable tail `(candidateOrder, episodeId, beatId)`.
- **Building replace:** only `impulse=accepted_event` + `from_accepted_event` after `replacement_cost`; higher urgency or score ≥ incumbent + margin. Successor/filler/timer cannot replace (`incumbent_held`). Winning replace closes the old cycle as `replaced_precommit` and starts attempt 1 of a new cycle.
- **Planning cycle:** at most two distinct BeatPlans per impulse. Attempt 2 only after `note_failure` of a different beat. Second failure → `planning_cycle_exhausted` + SILENCE for that cycle only. Live #362: `begin_cycle()` resets `_exhausted` / attempt state when a new planning impulse opens (`NarrativeRuntime._begin_planning_cycle`, except `event_replacement`).
- **Frozen knobs (already public):** `selection_threshold=35`, `switch_margin=8`, `max_consecutive_story_beats=3`, `decision_capacity=128`, `long_silence_s=33`.
- **Replay fixtures:** `tests/fixtures/story_director/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Composes #283 snapshots and #263 `FatigueTerms`; does not reimplement queue admit/TTL. Does not import commentary or overlay packages; not live-wired. No eval/exec/compile/`math.exp`. Does not implement RealizationBundle.
- **Tests:** `tests/test_story_director.py` (**13** incl. #362 `begin_cycle`). First implementation SHA `0aca193e4ebef2aa3defdb79c638129549a00699`. Related regression: story_director + opportunity_queue + exposure_store + beat_plan + silence_clock + episode_retention + episode_registry + catalog_loader + session_occurrence + fact_ledger + contract_primitives **214** passed at close.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `0aca193`; docs checkpoint `fdd75df`; close `0b4d098`; feat CI [34340873454](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34340873454) green.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #264 speech-lane lookup

- **Lane (`events/speech_lane.py`):** `SpeechLane`, `SpeechIntent`, `TtsUtterance`, `TtsCallback`, `LaneStep`, `resolve_backend`. Schemas `tts-utterance/2` + `tts-callback/2`. States `idle|building|committed|speaking|stopping`. Busy `try_start` is `lane_busy` and never stores a prepared waiter (`pending_count=0`).
- **Admission:** narrative `idle→building` then explicit `commit` → `committed`. Manual skips building (`idle→committed`) and creates no opportunity/exposure. `auto` backend resolves once per generation in SAPI→eSpeak order; SuperTonic is explicit-only. Pending/failed/quarantined generation rejects new admission; in-flight utterances stay snapshotted.
- **Accept / consume:** `acknowledge` posts `PLAYBACK_ACCEPTED` mapped to public `SPEECH_STARTED` only at the frozen adapter boundary (SAPI async Speak stream / `waveOutWrite`, eSpeak owned spawn+probe, SuperTonic play-accepted). Synthesis/duck/worker entry do not consume. Consume `EventOpportunity` via `consume_speech_started` exactly once. Pre-accept `failed` releases; post-accept failure/interrupt keeps consumed.
- **Non-preempt:** race events on `committed|speaking` are `race_ignored`. Allowed cancel: stream/occurrence/run reset, commentary disable, truth invalidation, shutdown. Disable/reset cancel narrative only; shutdown cancels both; disable does not cancel manual.
- **Watchdogs:** `start_timeout_s=5` in committed; `stop_timeout_s=1` after cancel; playback uses `max_utterance_s=14`. Stop timeout quarantines that backend generation; restore only from `ready` health with a strictly newer generation.
- **Manual latch:** process-local `pending|actor_claimed|caller_abandoned`. Abandoned request cannot later speak. Timeout constant `MANUAL_LATCH_TIMEOUT_MS=1000`.
- **Replay fixtures:** `tests/fixtures/speech_lane/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Optional one-way `OpportunityQueue` for reserve/consume/release. Does not import commentary or overlay packages; not live-wired. No eval/exec/compile. No live SAPI/eSpeak/SuperTonic process. Does not implement RealizationBundle.
- **Tests:** `tests/test_speech_lane.py` (**14**). First implementation SHA `330fd45188b17aad7cd4e30856ac1b309ee509f1`. Related regression **228** passed.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change (TTS knobs already frozen); `machine/` hashes unchanged. First SHA `330fd45`; docs checkpoint `2a90b81`; close `9d40800`; pin `3b66f0f`; handover audit `30824ae`; feat CI [34342772096](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34342772096) green.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape.

### #265 freshness-commit lookup

- **Gate (`events/freshness_commit.py`):** `FreshnessGate`, `CommitToken`, `CommitWorld`, `BoundFactCopy`, `CommitStep`. Schema `commit-token/2`. Verdicts `current|freshness_stale|invalidated|not_reached`.
- **Token:** immutable snapshot of plan/episode/occurrence/lineage/target plus frozen selected-fact copies and optional reservation. Newer FactView revisions may pass when selected copies stay canonical-equal and current.
- **Fail closed:** old lineage / changed target / dead episode / critical conflict → `invalidated`. Missing, superseded, changed, expired facts, or invalid/expired/superseded reservation → `freshness_stale`. Wrong lane → `not_reached` (no suppress, no release).
- **Effects:** failure suppresses `(beat_id, episode_revision)` so the same revision cannot retry; optional `OpportunityQueue.reject_attempt` releases the reservation. `rebuilt_surfaces` is always false; newer G2 never rebuilds the 1.4-second surfaces.
- **Replay fixtures:** `tests/fixtures/freshness_commit/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Optional one-way queue release. Does not import commentary or overlay packages; not live-wired. No eval/exec/compile. Does not implement RealizationBundle or SemanticVerifier.
- **Tests:** `tests/test_freshness_commit.py` (**14**). First implementation SHA `63674e33638b59d7fb2db897b8be09b59a1cd794`. Related regression **242** passed.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `63674e3`; docs checkpoint `7bb4fce`; close `0029a5b`; pin `3ba61ea`; feat CI [34344295746](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34344295746) green.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape. #266 RealizationCatalog is implemented separately.

### #266 realization-catalog lookup

- **Catalog (`src/irswitch/contracts/realization_catalog.py`):** `load_realization_catalog`, `inventory_legacy_variants`, `migrate_legacy_graph`, `RealizationCatalog`, `PatternCard`, `MigrationClassifier`, `LegacyVariant`, `Classification`, `MigrationReport`. Schema `realization-catalog/2`. Re-exported from `contracts/__init__.py` as `irswitch.contracts.realization_catalog`.
- **Frozen cards:** composes `#256` `audit_coverage_matrix` and `#257` `load_narrative_catalog`. 64 beats, 37 families, **256** enabled EN `tight` cards (4 per beat). `pattern_count` and `beat_count` are separate reported fields and are never conflated. Catalog hash = `canonical_sha256` of packaged `realization-pattern-cards.json`. Each card annotates required claims, `forbiddenAddition`, and `globalForbiddenClaimTypes` from the beat catalog. Balanced/loose stay disabled.
- **Classifier:** reads raw sequence-graph JSON (no commentary package import). Inventories **2,128 EN** and **2,128 CS** variants with source provenance `legacy:{nodeId}:{locale}:{bucket}:{ordinal}`. Dispositions `audited_pattern|authored_line|style_fragment|reject|cs_excluded` are **proposed** (`accepted=False`) until `accept()` or an explicit accept-set. CS is `cs_excluded` and cannot enter v2 routing. Exact card-pattern text → `audited_pattern`; unsafe legacy (question, first person, emotion, multi-sentence) → `reject`. `v2_reachable` only for accepted EN `audited_pattern`/`authored_line` with mapped beats.
- **Fixture:** `tests/fixtures/realization_catalog/legacy_graph.json`.
- **Exports / boundaries:** re-exported from `contracts/__init__.py`; **not** from `events/__init__.py`. Does not import NarrativeRuntime, overlay, commentary, or events; not live-wired. No `eval`/`exec`/`compile`. The #267 authored pack consumes a frozen bundle; this catalog does not compile live surfaces.
- **Tests:** `tests/test_realization_catalog.py` (**13**). First implementation SHA `10e5b70cff8f8a2d738c30b0d40ebd79798d9b97`. Related regression **270** passed.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `10e5b70`; docs checkpoint `8df6da4`; index follow-up `6892ac6`; close `371f1ed`; pin `fd8a04b`; feat CI [34346027549](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34346027549) green.
- **Still out of scope:** live RealizationBundle compiler from current facts/roster, live EventManager/NarrativeRuntime wiring, V4 overlay tape. #267 authored pack is implemented separately.

### #267 authored-pack lookup

- **Pack (`src/irswitch/contracts/authored_pack.py`):** `load_authored_pack`, `authored_bundle`, `render_surface_forms`, `AuthoredPack`, `AuthoredLine`, `AuthoredRealizer`, `AuthoredStep`, `RealizationBundle`, `SurfaceLexicon`. Schema `authored-pack/2`. Bundle schema `realization-bundle/2`. Re-exported from `contracts/__init__.py` as `irswitch.contracts.authored_pack`.
- **Selection:** every beat whose catalog `realization.backend == "authored"` (**39** beats after #362 six battle flips) and that beat's four enabled EN tight cards (**156** lines). Does not re-derive the authored rule. `pack.beat_ids` order matches the narrative catalog.
- **Realizer:** consumes only a frozen `realization-bundle/2`. `authored_bundle(...)` is a pure constructor for tests/fixtures — it does not compile surfaces from a live ledger, roster or config. `used_live_view` / `used_roster` / `used_config` stay false. Authored mode is chosen before generation; `fallback=True` is `authored_fallback_forbidden`. Qwen backend is `authored_backend_required`. Timeout/cancel fail closed. Stale hash, leftover slots, non-en, missing subject/claim → `realization_input_invalid`. Unknown Qwen beat → `unknown_authored_beat`. Cause/color/prediction tokens → `forbidden_claim`. TTS `max_chars` → `realization_output_oversize`.
- **Surface lexicon:** `render_surface_forms` is the shared finite EN number/unit/ordinal/band helper. Spoken numbers come from the bundle lexicon, never live telemetry.
- **Anti-repeat:** among the four cards for the beat, unused first; requested `pattern_id` preferred when unused; if all spoken, reuse the requested card. Does not invent a fifth line.
- **Fixtures:** `tests/fixtures/authored_pack/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** re-exported from `contracts/__init__.py`; **not** from `events/__init__.py`. Does not import NarrativeRuntime, overlay or events; not live-wired. No `eval`/`exec`/`compile`. Does not implement the live RealizationBundle compiler from current facts/roster, Qwen transport (#269), or SemanticVerifier (#270). PromptOptions compilation is #268.
- **Tests:** `tests/test_authored_pack.py` (**11**). First implementation SHA `6886d83b7a4093156a3d80604f035f297d57faed`. Related regression **281** passed.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `6886d83`; docs checkpoint `815ef46`; docs-keeper audit `a31840f`; close `f326cb0`; pin `ef51557`; feat CI [34347147521](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34347147521) green.
- **Still out of scope:** live RealizationBundle compiler from current facts/roster, #270 SemanticVerifier, live EventManager/NarrativeRuntime wiring, V4 overlay tape (#269 Qwen transport is implemented separately).

### #268 prompt-compiler lookup

- **Compiler (`src/irswitch/events/prompt_compiler.py`):** `prompt_options_for`, `PromptCompiler.realize`, `PromptWorld`, `CompiledPrompt`, `PromptStep`. Reuses `#261` `PromptOptions` (`prompt-options/2`) from `events/beat_plan.py` — does not duplicate the type. Compiled prompt schema `compiled-prompt/2`. Lives in `events/` because contracts must not import `irswitch.events`. **Not** exported from `events/__init__.py`; **not** re-exported from `contracts/__init__.py`.
- **Closed tuples (`PROFILES`):** `tight` = `(tight, fixed, 0, false, 1, 0.15, 0.75)`; `balanced` = `(balanced, family_pool, 1, false, 1, 0.35, 0.85)`; `loose` = `(loose, family_pool, 2, true, 2, 0.55, 0.90)`. Fields are not freely combinable.
- **Clamp:** least permissive of `operator_max_profile` (`commentary.llm.max_profile`), BeatDefinition `maxFreedom`, family `promotedMaxFreedom`, family `preferredFreedom`. Further cap to **tight** when policy is `critical`, mapped role is `outcome|transition`, `history_complete=False`, or `min_selected_fact_confidence < 0.90`. Default `enabled_profiles={"tight"}` hard-disables balanced/loose for the first production slice. `widen_for_repetition` / `widen_for_failure` never widen (force tight). Family-pool with fewer than two enabled cards is `realization_input_invalid` (not silently converted to fixed).
- **Prompt text:** `realize()` compiles only the controlled-EN SurfaceLexicon and family grammar. Tight is one sentence. Contract `qwen-surface-en-tight/1` is legal only for tight. System text order: literal BASE block + `FAMILY GRAMMAR` + canonical family JSON + `PATTERN CARD` + one card + OUTPUT LIMITS. Family grammar is built from packaged `beat-catalog.json` `realizationFamilies` (does not load `docs/v2.0.0/machine/realization-contract.json`). userText is `canonical_json` of a frozen DATA projection. Hashes via `canonical_sha256`; `promptId` = `prompt:` + first 32 hex of promptHash. Byte limits: system 12288, user 20480, sum 32768 → `realization_input_invalid`.
- **Seed:** canonical JSON plus SHA-256 first-eight-byte big-endian via existing `deterministic_planning_seed`. Frozen F33 material `{streamEpoch:3, opportunityId:"opp:401", episodeId:"battle-ahead:3:17:22:4", episodeRevision:4, beatId:"battle.approach", cycleAttemptOrdinal:1}` → seed `16041955996680716084`.
- **Realize vs options:** `prompt_options_for` may return a wider closed tuple when overrides allow. `realize()` of the prompt text fails `profile_not_promoted` when realized freedom is not tight (no reviewed contract version for balanced/loose). Method is `realize`, not `compile` — product source must not contain the `compile(` substring (eval/exec/compile ban).
- **Flags:** `used_live_view` / `used_roster` / `used_config` always False. Timeout/cancel fail closed. Stale `expected_catalog_hash` → `realization_input_invalid`. Does not open a Qwen socket.
- **Fixtures:** `tests/fixtures/prompt_compiler/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** not exported from `events/__init__.py`; not re-exported from `contracts/__init__.py`. Does not import NarrativeRuntime, overlay, commentary, or `FactView`; not live-wired. No `eval`/`exec`/`compile`. Qwen transport is #269. Does not implement SemanticVerifier (#270).
- **Tests:** `tests/test_prompt_compiler.py` (**12**). First implementation SHA `a3bab698e2f2732afb6d96e69e1637f2d733bd04`. Related regression **293** passed.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `a3bab69`; docs checkpoint `f4a3cf2`; docs-keeper audit `ccaadbc`; close `633c745`; pin `60ad695`; feat CI [34349254777](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34349254777) green.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape (#270 SemanticVerifier is implemented separately).

### #269 qwen-transport lookup

- **Transport (`src/irswitch/events/qwen_transport.py`):** `load_transport_goldens()`, `build_realization_request`, `build_qwen_backend_request`, `parse_sse`, `warmup_request_body`, `latency_metrics`, `RealizerService.try_start` / `finish`, `LlmComponent.start_preflight` / `complete_preflight`, `AttemptReducer.reduce`, `StdlibTransport`, `FakeTransport`. Schemas `realization-request/2`, `realization-result/2`, `llm-attempt/2`. Lives in `events/` because the request embeds `#268` `compiled-prompt/2`. **Not** exported from `events/__init__.py`; **not** re-exported from `contracts/__init__.py`.
- **Request:** one BeatPlan → at most one RealizationRequest and one candidate. Authored `backendRequest={patternId,renderContractVersion}` with null prompt/component generation. Qwen requires CompiledPrompt, positive component generation, and exact OpenAI-compatible SSE body (`transport=openai_chat_completions_sse`, `n=1`, `stream=true`, `think=false`, `reasoning_effort=none`). `requestHash` is `canonical_sha256` of every preceding field. Frozen common-request hashes match `machine/qwen-transport-goldens.json` (file is read-only).
- **SSE:** HTTP 200 + `text/event-stream` only. Incremental `data:` JSON frames, then `data: [DONE]`. One choice index 0; visible `delta.content` only; `finish_reason=stop`. Bounds: visible 2048, frame 16384, stream 65536 → `realization_output_oversize`. Tool/function/multiple/malformed/trailing/length/empty → `realization_invalid_response`. No parser-mode fallback.
- **One worker:** `try_start` is nonblocking and never queues. An in-flight token makes the next admit `realization_transport`. Failed beats are discarded for the same `(beatId, episodeRevision)`; cancelled is cleanup only. Transport failure never starts an authored fallback.
- **Warm-up:** `commentary.llm.warmup` already frozen. Enabled preflight uses the fixed 10_000 ms body; HTTP 200 + nonempty choice content → `warmup_succeeded`. Disabled construction → `not_requested`. Failed warm-up → `component_unavailable` (Qwen ineligible, authored remains eligible). Stale generation completion is `stale_generation_noop`.
- **Latency:** `admissionMs` / `ttfbMs` / `ttftMs` / `generationMs` / `totalMs` / `reducerLagMs` / `planToResultMs` from same-process monotonic milestones. Deadline races (`result_first` / `deadline_first` / `reset_first` / `shutdown_first`) prove one terminal attempt without a live actor.
- **HTTP:** no proxies, no redirects, `Content-Type: application/json`, `Accept: text/event-stream`. Stdlib urllib only — no new dependency.
- **Fixtures:** `tests/fixtures/qwen_transport/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** not exported from `events/__init__.py`; not re-exported from `contracts/__init__.py`. Does not import overlay, commentary, or `FactView`; not live-wired. No `eval`/`exec`/`compile`. SemanticVerifier is #270.
- **Tests:** `tests/test_qwen_transport.py` (**13**). First implementation SHA `89f89beee8a73a3ee1cc857b83c57fa5121c2ba6`. Related regression **306** passed.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `89f89be`; docs checkpoint `e2f2eda`; docs-keeper audit `4c84ec4`; close `7eb5e3f`; pin `1ad9a6a`; feat CI [34351003627](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34351003627) green.
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape, live Qwen target-machine rerun (#271 offline eval corpus is implemented separately).

### #270 semantic-verifier lookup

- **Verifier (`src/irswitch/events/semantic_verifier.py`):** `load_verifier_contract()`, `load_verifier_corpus()`, `semantic_reasons`, `surface_form_allowed`, `SemanticVerifier.verify`. Schema `verification-result/2`. Reads frozen `machine/realization-contract.json` and `machine/realization-corpus.json` (read-only). **Not** exported from `events/__init__.py`; **not** re-exported from `contracts/__init__.py`.
- **Acceptance:** `Accept(x,C,f)` is ShapeEn ∧ empty unknown fragments ∧ required ⊆ parsed ⊆ family closure ∧ no forbidden predicates ∧ actors/surfaces/temporal match. Tight positives are the four frozen `{subjectSurface,requiredClaimSurface}` patterns. Corpus **222** cases (37 families × 6 axes) match `semantic_reasons` exactly.
- **Before parse:** thinking/reasoning/tool/multiple → `realization_invalid_response`; truncated/oversized → `realization_output_oversize`. Missing, unused or casefold-colliding actor aliases → `realization_input_invalid` (no live roster/config). Timeout / cancel / stale bundle / external failure fail closed with `repair_attempts=0`.
- **A/B vs B/A:** reversing bound aliases is `actor_reversed`; both directions cannot accept. Ambiguous lexicon never reaches semantic parsing and never repairs.
- **TTS:** technical TTS validation stays on #264 SpeechLane. This slice is semantic only. `used_live_view` / `used_roster` / `used_config` stay false. Embedding / second LLM are not a fact gate.
- **Fixtures:** `tests/fixtures/semantic_verifier/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** not exported from `events/__init__.py`; not re-exported from `contracts/__init__.py`. Does not import overlay, commentary, or `FactView`. No `eval`/`exec`/`compile`. Does not implement the latency corpus (#271). **Optional live composition (#284):** `NarrativeRuntime(..., semantic_verifier=SemanticVerifier())` on `REALIZATION_SUCCEEDED` after FreshnessGate, before TTS — accept → `semantic_verdict:accepted` + TTS (+ effect `verify_frame_attached_live` when frame came from live stash); reject → idle, no TTS (`realization_verify_rejected`, `semantic_verdict:rejected`); no verify frame → **reject** (fail-closed, #349): `realization_verify_rejected`, `semantic_verdict:rejected`, `semantic_reason:missing_verify_frame`, no TTS. Live authored/template frames: `narrative_realization_bridge.py` builds `VerifyFrame` via `realize_authored_speech` / `template_speech`; `stash_live_verify_frame` before `REALIZATION_SUCCEEDED`; `narrative_runtime.py` `_verify_frame_fields` merges token + live stash + payload (frozen `realization-result/2` payload stays verify-free). Side-stash module `narrative_verify_frame.py` (feat `a1ba998`). Race wires `semantic_verifier=SemanticVerifier()` alongside FreshnessGate + command journal (feat `447382c2aa4a667891539407049521c5a30d03c8`). Test seam `seed_semantic_frame_for_test(...)` still attaches frames on token for unit tests. Standalone library API remains not live-wired beyond this optional #284 path.
- **Tests:** `tests/test_semantic_verifier.py` (**12**). First implementation SHA `72d12f3ae1f4a4adbacae26497c0944ffbefe4eb`; docs checkpoint SHA `acb832f68c8dab8ccdbb2e76392871a4c060b909`; docs-keeper audit SHA `b08b9b7b79d53885007ade7bb3f7668b1d78f056`. Related regression **318** passed. Feat CI [34352429399](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34352429399) green. #284 live-wiring regression: `tests/test_narrative_runtime.py` accept/reject/skip-no-frame (**3**; feat `447382c2aa4a667891539407049521c5a30d03c8`).
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `72d12f3`; docs checkpoint `acb832f`; docs-keeper audit `b08b9b7`; close `a85e6ba`; pin `c8d4db0`; feat CI [34352429399](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34352429399) green. Close-gate: steward https://github.com/Buchtanen/ir-obs-switcher/issues/270#issuecomment-5602933368 ; docs-keeper https://github.com/Buchtanen/ir-obs-switcher/issues/270#issuecomment-5603036196
- **Still out of scope:** V4 overlay tape (#271 eval corpus is implemented separately). Live verify-frame attachment on authored/template paths **landed** feat `a1ba998` (Qwen/unframed utterances reject via `semantic_reason:missing_verify_frame` when verifier is attached (#349)). **#270 stays closed**; **#284 stays OPEN**.

### #271 eval-corpus lookup

- **Evaluator (`src/irswitch/events/eval_corpus.py`):** `load_eval_contract()`, `load_eval_corpus()`, `load_eval_model()`, `classify_verdict`, `profile_gate`, `token_usage`, `aggregate_latency`, `replay_config`, `attribute_attempt`, `CorpusEvaluator.evaluate`. Schema `evaluation-report/2` plus recorded `qwen-latency-report/2`. Reads frozen `machine/realization-contract.json` / `machine/realization-corpus.json` (read-only) and composes `#270` SemanticVerifier. **Not** exported from `events/__init__.py`; **not** re-exported from `contracts/__init__.py`.
- **Corpus:** 222 cases, 37 families, 6 axes. Release 185 (positive + actor/polarity + value/unit + temporal + forbidden); holdout 37 (`unknown_fragment`). Tight scores the frozen Accept(x,C,f) path; hard semantic is separated from style and ShapeEn.
- **Gates:** `tight` enables only when material false accepts are 0 on release and holdout. `balanced` / `loose` stay `holdout_not_promoted` even at zero false accepts.
- **Latency:** recorded samples only. Warm requires `warmup_succeeded`; cold requires `not_requested`; mixed residency returns no report. Missing milestones stay null. `retries=0`. Server token usage is all-or-none and never estimated.
- **Config replay:** starts from manifest `desiredHash` / `effectiveHash` / `configApplySequence`. Reduces `config_applied` in apply-sequence order. Gaps and `config_transition_lost` refuse deterministic claims. Redacted keys are non-regenerable.
- **Attribution:** each scored completion binds to exactly one `bundleHash` via `attribute_attempt`.
- **Fixtures:** `tests/fixtures/eval_corpus/{transition,counterfactual_identity,expiry}.json`.
- **Exports / boundaries:** not exported from `events/__init__.py`; not re-exported from `contracts/__init__.py`. Does not import overlay, commentary, or `FactView`; not live-wired. No `eval`/`exec`/`compile`. Does not activate NarrativeRuntime (#284). Default tests do not open a live Qwen socket.
- **Tests:** `tests/test_eval_corpus.py` (**12**). First implementation SHA `4d62fedaf8e319903345fcfbdfbdd92c06733ebe`. Related regression **330** passed. Feat CI [34363936037](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34363936037) green.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `catalog-behavior`, `event-beat-disposition`, `implementation-handover`, `jak-cist`); no public CONFIG/API/README change; `machine/` hashes unchanged. First SHA `4d62fed`; docs checkpoint `822878d`; docs-keeper audit `32bec50`; close `8a58d2b`; pin `921c94d`; feat CI [34363936037](https://github.com/Buchtanen/ir-obs-switcher/actions/runs/34363936037) green. Close-gate: steward https://github.com/Buchtanen/ir-obs-switcher/issues/271#issuecomment-5604113449 ; docs-keeper https://github.com/Buchtanen/ir-obs-switcher/issues/271#issuecomment-5604109818
- **Still out of scope:** live EventManager/NarrativeRuntime wiring, V4 overlay tape, target-machine live Qwen rerun.

### #284 AC checkbox audit (2026-09-10)

Conservative audit of issue [#284](https://github.com/Buchtanen/ir-obs-switcher/issues/284) acceptance checkboxes vs landed code on `cursor/narrative-runtime-284-matrix-cad3` (HEAD includes SemanticVerifier feat `447382c2aa4a667891539407049521c5a30d03c8` + owned tape flush feat `fed99d1d2095301c7771250a8e1097cade784439`). Diary: [issuecomment-5620687359](https://github.com/Buchtanen/ir-obs-switcher/issues/284#issuecomment-5620687359).

| Metric | Value |
| --- | --- |
| Before audit | **1/41** checked |
| After audit + planningCycle/streamEpoch slice | **27/41** checked (**24** flipped total: **21** audit + **3** slice) |
| After ExposureStore sole-writer slice | **28/41** checked (**25** flipped total) |
| After EventSubscription full-replace slice | **29/41** checked (**26** flipped total) |
| After replay-closure slice | **30/41** checked (**27** flipped total) |
| After actor-transition model-tests slice | **31/41** checked (**28** flipped total) |
| After health/API reason-code schema slice | **33/41** checked (**30** flipped total) |
| After fact-only wait / coalesce / callback-branches slice | **34/41** checked (**31** flipped total) |
| After live verify-frame attachment slice | **34/41** checked (**31** flipped total; slice landed, no formal AC checkbox) |
| After overflow linearization model-tests slice | **35/41** checked (**32** flipped total) |
| After cancel-on-disable / transition / config-boundary slice | **36/41** checked (**33** flipped total) |
| After ordering+races verification slice | **38/41** checked (**35** flipped total) |
| After AC5 actor command + transition matrices embed | **39/41** checked (**36** flipped total) |
| After upstream snapshot immutability slice | **40/41** checked (**37** flipped total) |
| After process TDD AC (human-accepted TDD-exception) | **41/41** checked (**38** flipped total) |
| Remaining AC | **0** unchecked — all **41/41** AC satisfied (process TDD via human-accepted TDD-exception) |
| Issue state | **OPEN** — pending non-AC close gate / human close; no master PR |

**LANDABLE_NOW (21 flipped this pass):** mailbox routing + total `reducer_sequence`; sync I/O-free reducer; ≤1 generation/speech lane; protected/coalesce matrix + recovery; upstream owner retention; no parallel result merge; priority never reorders truth; worker admit-only; fail-soft overflow/cancel/shutdown visibility; no prepared-speech queue; protected-overflow tests; v2 ownership/mailbox docs; atomic admit→reducer sequencing; 56/7/1 mailbox; recovery barrier + `history_complete=false`; pure FactView close/invalidate-only; fixed capacity (no public override); exact composite revision / non-coalescing `APPLY_CONTEXT_BATCH`; recovery jumps to newest projection; validity/speech watchdogs + component-health transitions.

**PARTIAL/OPEN clusters (AC complete; issue OPEN):**

1. ~~**EventSubscription full replace**~~ — **landed** (`44dab2f`): `_commentary_subscription=None`; `NarrativeShadowConsumer(..., legacy_stream_handler=None)` — no SessionReset/ConfigUpdate/batch mirror into `CommentaryConsumer`; sole stream ingress is shadow admit → `NarrativeMailbox`; `CommentaryConsumer` remains for TTS sink/status/filler with `idle_speech_enabled=False`.
2. **Owned effects race wiring** — Qwen/TTS/tape largely wired (library `tape_effect` / `build_tape_flush_effect`; race wired `fc6e394`).
3. **Bounded shutdown/tape flush** — library + race tape flush landed (`fc6e394`); deeper tape-run product wiring still open.
4. ~~**Sole writer — ExposureStore**~~ — **landed** (`c6ffbe3`): `NarrativeRuntime(exposure_store=)`; `_arm_pending_exposure` at realization commit; `_record_exposure` sole-writes on `PLAYBACK_ACCEPTED`; manual speak never records; race shadow composes `ExposureStore()`.
5. ~~**Replay closure**~~ — **landed** (`b86a336`): `command_from_dict` reconstructs `REALIZATION_SUCCEEDED`/`FAILED`; optional `runtime_factory` on capture/replay/journal for seeded `StoryDirector`; journal replay reproduces `director_selected` + committed lane when recorded realization is supplied.
6. ~~**Cancel-on-disable + transition + config boundary**~~ — **landed** (`d9089a1`): occurrence/stream transition cancels building + bumps silence/validity generations + cancels stale deadline tokens; explicit disable emits `building_cancelled_on_disable` + deadline/realization cancels + optional `effect:flush_tape`; `CONFIG_UPDATE` rearms deadlines without lane mutate, following transition cancels building; race tape wire for disable flush **landed** via `tests/test_narrative_tape_bridge.py::test_open_writer_flush_effect_closes_on_disable`.
7. **planningCycleId advancement** — **library evidence landed** (this slice); golden `raceTraces` model-tests **landed** (`fe70f2a`); live race tape wire still open.
8. ~~**Model tests**~~ — **landed** (`fe70f2a`): `tests/test_actor_transition_goldens.py` parametrizes frozen `docs/v2.0.0/machine/actor-transition-goldens.json` — **13** `raceTraces`, **10** `overflowScenarios`, **2** `orderingScenarios`, `pairCoverage`↔`transitionMatrix` sync (**85**), on-disk↔builder sync, plus **2** `NarrativeRuntime` race evidence rows (`result_before_deadline`, `shutdown_during_playback`).
9. ~~**Health/API schema**~~ — **landed** (`cffaab1`): freeze-registry actor/recovery reason codes on `RuntimeStatus.reason_codes`, `/health` `commentary.reason`, runtime `diagnostics.reasonCodes`; `HealthCommentarySummary.reason` closed enum widened in `api-contracts.schema.json`; capacity/timeout impact in `API.md` + `CONFIG.md` (fixed 64-cell mailbox; no public capacity INI; latch `ADMISSION_TIMEOUT_S=1.0`).
10. ~~**Fact-only wait**~~ — **landed** (`dd64047`): pure FactView `fact_only_wait` cancels building without replan; shared `contracts/coalesce_policy.py` (`COALESCE_FIELD_PATHS`); narrative vs manual TTS callback branches + silence pause/rearm; terminal director policy `replan_if_enabled|never`. ~~**Manual linearization-under-overflow model-test**~~ — **landed** (`f465bfd`): three `NarrativeRuntime` overflow evidence rows in `tests/test_actor_transition_goldens.py` (manual full partition, deadline admission skipped, quarantined cannot admit).
11. ~~**Process TDD AC**~~ — **flipped via human-accepted TDD-exception** (docs-only). **TDD-exception:** Add focused pytest/pytest-asyncio tests before behavior code. **Reason:** behavior already landed in prior slices; cannot honestly claim tests-first retrospectively. **Alternative verification:** existing `NarrativeRuntime` + actor-transition matrix/ordering/races/immutability pytest evidence. **Risk:** process dilution — scoped to this historical checkbox only.
12. ~~**Upstream snapshot immutability**~~ — **landed** (test `78a1aeb`): `partition_context_batches` / `APPLY_CONTEXT_BATCH` preserve frozen `StreamTimeline`/`FactView`; property accessors return fresh dicts; optional `detector_bank=` reads `disabled_for_status()` without `step()`; no `StreamTimeline`/`FeatureEngine` ownership on `NarrativeRuntime`.
13. ~~**Complete transition matrices doc**~~ — **landed** (docs `9b0c860`): `docs/v2.0.0/actor-transition-contract.md` embeds complete **17**-command inventory + **85** lane×command disposition rows from frozen machine.

**Next slices (priority order):** EventSubscription full replace **landed** (`44dab2f`); replay closure **landed** (`b86a336`); actor-transition model-tests **landed** (`fe70f2a`); health/API reason-code schema **landed** (`cffaab1`); fact-only wait / coalesce / callback branches **landed** (`dd64047`); live verify-frame attachment **landed** (`a1ba998`); overflow linearization model-tests **landed** (`f465bfd`); cancel-on-disable / transition / config-boundary **landed** (`d9089a1`); ordering+races verification **landed** (`5f4eb61`); AC5 matrix embed **landed** (`9b0c860` → `actor-transition-contract.md`); upstream snapshot immutability **landed** (test `78a1aeb`); process TDD AC **closed via human-accepted TDD-exception** (docs-only; AC **41/41**); next: (1) `planningCycleId` advancement **race tape wire** (library-only evidence landed; live race tape still open); (2) deeper bounded shutdown/tape-run product wiring + owned-effects race wiring remainder; (3) #273 master cutover (human kick); (4) issue close gate (human).

### #284 planningCycleId + streamEpoch slice (2026-09-10)

Library evidence for three WP50 ACs on `NarrativeRuntime`:

- **Event-driven `planningCycleId`:** `_begin_planning_cycle` / `_dispatch_plan(..., open_cycle_reason=)` with `MAX_PLANS_PER_CYCLE=2`. Cycle open reasons: `event_impulse` (first plan in cycle); same-cycle second plan while `plans_in_cycle == 1`; `event_after_exhausted` after 2-plan budget; `event_replacement` (accepted event while `building`) cancels `replaced_precommit` and opens a new cycle; silence uses `silence_impulse` / `silence_after_exhausted`. Manual speak never opens a cycle (`open_cycle_reason` omitted). Effects: `planning_cycle_opened:{reason}`, `planning_cycle_id:{n}`, `planning_cycle_exhausted` when budget spent.
- **Disable / re-enable `streamEpoch`:** `_apply_context_projection` transition effects: `narrative_run_closed` / `narrative_run_opened` / `stream_epoch_allocated:{n}` (re-enable when epoch advances); disable cancels building (`building_cancelled_on_disable`) and may `effect:flush_tape` when `tape_effect` is set.
- **Tests:** `tests/test_narrative_runtime.py` — replacement / manual-never-opens / disable-reenable rows (**137** total; was **134**). Race tape wire still missing.
- **SHA:** feat `d80a319`, docs `5d45c82`.
- **Issue:** checkboxes for planningCycleId, disable/re-enable streamEpoch, and event-replacement→new cycle flipped → **27/41** checked (**14** remain). **#284 stays OPEN**; no master PR.



### #284 race tape_effect wire (2026-09-10)

Race owns a live `NarrativeTapeWriter` and passes `tape_effect=build_tape_flush_effect(writer)` into `NarrativeRuntime` (`fc6e394`):

- `events/narrative_tape_bridge.py`: `default_narrative_tape_manifest`, `open_narrative_tape_writer`, `build_tape_flush_effect`
- `race/runtime.py`: writer under `{journal_dir}/narrative-tape`; start on actor loop; `_request_narrative_shutdown` admits `SHUTDOWN` on stop/cancel so owned flush runs before worker cancel (fail-soft if writer open fails)
- Tests: `tests/test_narrative_tape_bridge.py` (**3**); related runtime suite still **137**
- Issue AC: owned effects + bounded shutdown/tape flush → **27/41** checked (**14** remain). **#284 stays OPEN**; no master PR.

### #284 ExposureStore sole-writer slice (2026-09-10)

`NarrativeRuntime` is the sole writer into `ExposureStore` when composed (feat `c6ffbe3`):

- Constructor accepts optional `exposure_store: ExposureStore | None`; test helper `exposure_store_for_test()`.
- On narrative realization commit: `_arm_pending_exposure` snapshots catalog beat fields (`family`, `pattern`, `tape_channel`, `policy_id`, `beat_role`, semantic identity from episode when present).
- On `PLAYBACK_ACCEPTED` (`committed→speaking`): `_record_exposure` records with `phase=speaking`, `source_kind=narrative`, weight 1.0; effects `exposure_step:recorded`, `exposure_recorded`. Manual speak → `exposure_skipped_manual` (never records).
- Default `exposure_store` absent = legacy matrix unchanged (no exposure effects).
- Race shadow path (`race/runtime.py`): constructs `ExposureStore()` and passes into `NarrativeRuntime(..., exposure_store=exposure_store, ...)`.
- Tests: `tests/test_narrative_runtime.py` — `test_exposure_recorded_on_playback_accepted_as_sole_writer`, `test_manual_playback_does_not_record_exposure`, `test_exposure_store_absent_keeps_legacy_playback` (**140** total; was **137**).
- **SHA:** feat `c6ffbe3`.
- **Issue:** sole-writer AC checkbox flipped → **28/41** checked (**13** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` unchanged.**

### #284 EventSubscription full-replace slice (2026-09-10)

Race drops the commentary stream mirror under narrative cutover (feat `44dab2f`):

- `race/runtime.py`: `NarrativeShadowConsumer(..., legacy_stream_handler=None)` — removed `_mirror_lifecycle_without_speech`; SessionReset/ConfigUpdate/batches no longer mirror into `CommentaryConsumer`.
- Sole stream ingress: fanout → `_adapt_batch_for_shadow_with_drafts` → shadow admit → `NarrativeMailbox` → actor-owned `NarrativeRuntime.run()`.
- `CommentaryConsumer` remains for TTS sink/status/filler with `idle_speech_enabled=False` and `_commentary_subscription=None`.
- Tests: `tests/test_narrative_fanout_cutover.py` — new `test_shadow_without_legacy_handler_skips_session_reset_and_config` (**8** cutover rows; was **7**); related subset (fanout + tts + adapter + idle + shadow_consumer + runtime) **165** passed locally.
- **SHA:** feat `44dab2f`.
- **Issue:** EventSubscription full-replace AC checkbox flipped → **29/41** checked (**12** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` unchanged.**

### #284 replay-closure slice (2026-09-10)

Library closes #284 replay AC: journal replay reproduces director decisions and recorded realization outcomes (feat `b86a336`):

- **`events/narrative_reducer_replay.py`:** `command_from_dict` rebuilds `REALIZATION_SUCCEEDED` / `REALIZATION_FAILED` (recorded Qwen/authored completions) from journal NDJSON. `capture_reducer_trace`, `replay_reducer_trace`, `replay_command_journal`, and `read_commands_from_journal` accept optional `runtime_factory` to construct a pre-seeded `NarrativeRuntime` (e.g. `StoryDirector` + `seed_director_for_test`).
- **Evidence path:** event impulse → `director_selected` on first reduce step; supplied `REALIZATION_SUCCEEDED` → `committed` lane on replay without live Qwen I/O.
- **Race:** still appends journal only (`command_journal_path=`); full write/read/replay helpers stay library-side.
- **Tests:** `tests/test_narrative_reducer_replay.py` — `test_capture_replay_with_runtime_factory_preserves_director_and_qwen` (**5** total; was **4**); `tests/test_narrative_command_journal.py` — `test_journal_replay_reproduces_director_decisions_with_recorded_qwen` (**9** total; was **8**); combined replay/journal suite **14** passed (= prior **12** + **2**).
- **SHA:** feat `b86a336` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** replay-closure AC checkbox flipped → **30/41** checked (**11** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` unchanged.**

### #284 actor-transition model-tests slice (2026-09-10)

Pytest model-tests for frozen `docs/v2.0.0/machine/actor-transition-goldens.json` (feat `fe70f2a`):

- **`tests/test_actor_transition_goldens.py`:** loads `docs/v2.0.0/machine/build_actor_transition_model.py` under test (not packaged into `irswitch`). Parametrized **13** `raceTraces`, **10** `overflowScenarios`, **2** `orderingScenarios`; asserts `pairCoverage` ↔ `transitionMatrix` sync (**85** pairs); on-disk goldens/model ↔ builder sync. Plus **2** `NarrativeRuntime` library race evidence rows: `result_before_deadline`, `shutdown_during_playback`.
- **Matrix split:** `tests/test_narrative_runtime.py` still parametrizes all **85** lane×command disposition rows from `actor-transition-model.json`; goldens file adds trace/overflow/ordering coverage without rewriting `machine/` hashes.
- **Tests:** `tests/test_actor_transition_goldens.py` **29** passed; with `tests/test_narrative_runtime.py` **140** → **169** passed locally.
- **SHA:** test `fe70f2a` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** model-tests AC checkbox flipped → **31/41** checked (**10** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` unchanged.**

### #284 health/API reason-code schema slice (2026-09-10)

Complete freeze-registry actor/recovery reason codes on health/API projection (feat `cffaab1`):

- **`events/narrative_runtime.py`:** `_reason_codes()` projects closed health set for operator/API: `history_incomplete`, `mailbox_history_incomplete`, `mailbox_recovery`, `capture_unavailable`, `component_unavailable`, plus mailbox/admission codes `mailbox_overloaded`, `mailbox_evicted_update`, `deadline_admission_skipped`, `admission_timeout` (manual speak latch abandon sets `_admission_timeout_seen`).
- **`events/narrative_ingress.py`:** `project_runtime_status` surfaces `diagnostics.reasonCodes`; `project_commentary_health_component` maps first `reason_codes` entry to `/health` `commentary.reason` (never flips overall health alone).
- **Machine/API contract:** `docs/v2.0.0/machine/api-contracts.schema.json` → `HealthCommentarySummary.reason` closed enum includes mailbox/tape recovery codes; `build_api_contracts.py` sync updated.
- **Public docs:** `API.md` diagnostics + `/health` `commentary.reason` closed enums; `CONFIG.md` mailbox capacity (64 = 56+7+1, no public override) + latch/transport timeout impact note.
- **Tests:** `tests/test_narrative_runtime.py` — overflow coalesce asserts `reason_codes`; `test_status_reason_codes_include_deadline_admission_skipped` (**141** total; was **140**); `tests/test_narrative_ingress.py` — `test_project_commentary_health_reason_uses_actor_recovery_code` validates `/health` reason against schema enum (**45** total; was **44**); runtime+goldens **171** passed locally; related **306**.
- **SHA:** feat `cffaab1` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** health/API schema + capacity/timeout config-impact AC checkboxes flipped → **33/41** checked (**8** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` + `CONFIG.md` + `machine/api-contracts.schema.json` updated in feat commit** (branch inflight/handover synced here).

### #284 fact-only wait / coalesce / callback-branches slice (2026-09-10)

Library evidence for fact-only wait semantics, shared coalesce allowlist, and narrative/manual playback callback branches (feat `dd64047`):

- **`contracts/coalesce_policy.py` (NEW):** canonical `COALESCE_FIELD_PATHS` for health + deadline kinds (`LONG_SILENCE_ELAPSED`, `VALIDITY_DEADLINE_ELAPSED`, `REALIZATION_DEADLINE_ELAPSED`, `TAPE_HEALTH_CHANGED`, `COMPONENT_HEALTH_CHANGED`); `coalesce_key_for(kind, token=, payload=)`. Shared by `NarrativeCommand.coalesce_key` and `docs/v2.0.0/machine/build_actor_transition_model.py` (no drift).
- **`events/narrative_runtime.py` — pure FactView:** when `APPLY_CONTEXT_BATCH` has no `planning_impulse`, effects `director_skipped_pure_fact` + `fact_only_wait`; cancels building (`building_invalidated`) but **does not** open a planning cycle or dispatch a plan.
- **Playback + terminal callbacks:** `_begin_speech_projection` sets `_terminal_director_policy` — `replan_if_enabled` for narrative, `never` for manual; truth/lifecycle cancel forces `never`. `PLAYBACK_ACCEPTED` pauses silence (`silence_deadline_paused`); narrative vs manual accept effects diverge (`narrative_playback_accepted` / `manual_playback_accepted`). Terminal idle: `_rearm_silence_deadline`; narrative terminals may emit `director_reentry_eligible` + `narrative_callback_branch`; manual → `manual_callback_branch`; other → `callback_no_director`.
- **Tests:** `tests/test_coalesce_policy.py` (**3** — runtime paths match actor-transition model; `coalesce_key` uses shared policy). `tests/test_narrative_runtime.py` — `test_fact_only_wait_cancels_building_without_replan`, `test_narrative_callback_branch_rearms_silence_and_allows_director`, `test_manual_callback_branch_rearms_silence_without_director` (**144** total; was **141**). Runtime+goldens subset **221** passed locally (= **144** + **45** ingress + **29** actor_transition_goldens + **3** coalesce).
- **SHA:** feat `dd64047` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Issue:** fact-only wait AC checkbox flipped → **34/41** checked (**7** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (library reducer semantics; no HTTP/INI).


### #284 live verify-frame attachment slice (2026-09-10)

Library evidence for live #270 verify-frame attachment on authored/template realization paths (feat `a1ba998`):

- **`events/narrative_verify_frame.py` (NEW):** `VerifyFrame` dataclass (`family`, `subject_surface`, `required_claim_surface`, `actor_bindings`, `required_actors`; `as_payload()` → verify* keys). Side-stash keyed by `(requestId, requestOrdinal, dispatchGeneration)` via `stash_live_verify_frame` / `take_live_verify_frame`. Separate module to avoid import cycle through shadow consumer. **Not** exported from `events/__init__.py`. Cannot put verify* fields on frozen `realization-result/2` payload.
- **`events/narrative_realization_bridge.py`:** `realize_authored_speech` → `(text, VerifyFrame) | None`; `template_speech` → `(text, VerifyFrame)`; `SpeechDraft.verify_frame`; effect stashes frame via `stash_live_verify_frame` before returning `REALIZATION_SUCCEEDED`.
- **`events/narrative_runtime.py`:** `_verify_frame_fields` merges token + live stash + payload; `_verify_intent_from_realization` builds `VerifyIntent`; `_live_verify_frame_attached=False` in `__init__`; on stash-sourced frame → effect `verify_frame_attached_live` (accept or reject path). Qwen/unframed paths without frame → `semantic_verdict:rejected` + `semantic_reason:missing_verify_frame` (fail-closed, #349).
- **Tests:** `tests/test_narrative_runtime.py` — `test_live_authored_verify_frame_attached_and_accepted`, `test_live_template_verify_frame_attached_from_draft_cache` (**146** total; was **144**). `tests/test_narrative_realization_bridge.py` — `test_realize_authored_speech_includes_verify_frame`, `test_template_speech_is_verifiable` (**5** total; was **3**). Core subset **223** passed locally (= **146** + **45** ingress + **29** actor_transition_goldens + **3** coalesce); related **315**.
- **SHA:** feat `a1ba998` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Issue:** live verify-frame slice landed as priority work (no formal issue checkbox maps); issue AC stays **34/41** checked (**7** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (internal effects; no HTTP/INI).

### #284 overflow linearization model-tests slice (2026-09-10)

Library evidence for manual admission linearization, TTS quarantine, and deadline admission under ordinary mailbox overflow (test `f465bfd`):

- **`tests/test_actor_transition_goldens.py`:** helper `_fill_ordinary_partition` saturates `NarrativeMailbox.ORDINARY_CELLS` with distinct `LONG_SILENCE_ELAPSED` deadlines. Three **#284** `NarrativeRuntime` evidence rows (no `machine/` hash rewrite):
  - `test_narrative_runtime_manual_full_partition_linearization` — `try_manual_speak` under full ordinary partition → `mailbox_overloaded`; latch abandoned (`overflow:manual-linearize` not in `_manual_latches`); drain cannot produce later speech (maps overflow golden `manual_full_partition`).
  - `test_narrative_runtime_deadline_admission_skipped_under_overflow` — `VALIDITY_DEADLINE_ELAPSED` admit rejected with `deadline_admission_skipped`; depth stays full; `recovery_count == 0` (maps `deadline_admission_skipped`).
  - `test_narrative_runtime_quarantined_cannot_admit_under_overflow` — seed manual speak → speech stop-deadline → `tts_backend_quarantined`; quarantine blocks manual (`component_unavailable`); same-gen ready held (`tts_quarantine_held`); under saturated ordinary partition overflow rejects first (`mailbox_overloaded`, no latch) (maps invariant `quarantined_generation_cannot_admit`).
- **Matrix split unchanged:** `tests/test_narrative_runtime.py` still parametrizes all **85** lane×command rows; goldens file adds overflow library evidence without rewriting frozen JSON hashes.
- **Tests:** `tests/test_actor_transition_goldens.py` **32** passed (= prior **29** + **3** overflow rows); core subset **226** (= **146** + **45** + **32** + **3**); related **318**.
- **SHA:** test `f465bfd` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** model-test AC checkbox flipped → **35/41** checked (**6** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (tests-only).

### #284 ordering+races verification slice (2026-09-10)

Library evidence for frozen ordering scenarios and completion races against realization (test `5f4eb61`):

- **Ordering scenarios:** `same_time_external_before_callback` — external TTS callback processed before internal playback callback when both arrive same reduce step; `same_time_callback_before_reset` — internal playback callback wins over stream reset when both arrive same step.
- **Completion races:** frozen `raceTraces` `deadline_before_result` (realization deadline before `REALIZATION_SUCCEEDED`; stale result ignored) and `reset_before_result` (stream/occurrence reset cancels building before result); **library-only** `config_generation_then_completion` (newer `CONFIG_UPDATE` generation vs in-flight completion) and `validity_expiry_before_completion` (validity deadline before realization completes).
- **Matrix split unchanged:** `test_actor_transition_matrix_row` still parametrizes all **85** lane×command disposition rows; these six rows add library race evidence mapped to frozen `actor-transition-goldens.json` `orderingScenarios` + `raceTraces` without rewriting `machine/` hashes.
- **Tests:** `tests/test_narrative_runtime.py` — six rows above (**155** total; was **149**). Core subset **235** (= **155** + **45** + **32** + **3**); related **331**.
- **SHA:** test `5f4eb61` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** Verification ordering+races AC checkboxes flipped → **38/41** checked (**3** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (tests-only).

### #284 upstream snapshot immutability slice (2026-09-10)

Library pytest evidence that `NarrativeRuntime` receives immutable upstream snapshots without back-mutation or owning upstream engines (test `78a1aeb`):

- **Context batches:** `partition_context_batches` produces frozen `StreamTimeline`/`FactView` in coherent batches; caller mutation after partition cannot rewrite the admitted batch; after `APPLY_CONTEXT_BATCH` + reduce, property accessors return fresh dicts (mutating them cannot rewrite actor pointers).
- **DetectorBank read-only:** optional `NarrativeRuntime(detector_bank=...)` projects `DetectorBank.disabled_for_status()` sorted `{id, reason}` rows without ever calling `DetectorBank.step`; upstream `disable_for_run` remains independently mutable.
- **No upstream ownership:** `NarrativeRuntime.__init__` does not accept `stream_timeline` or `feature_engine`; `FeatureEngine`/`FeatureFrame` stay frozen upstream output.
- **Tests:** `tests/test_narrative_runtime.py` — `test_runtime_does_not_back_mutate_upstream_timeline_or_fact_snapshots`, `test_runtime_reads_detector_bank_status_without_stepping_or_owning_engines` (**157** total; was **155**). Core subset **237** (= **157** + **45** + **32** + **3**); related **333**.
- **SHA:** test `78a1aeb` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** upstream snapshot immutability AC checkbox flipped → **40/41** checked at that checkpoint (**1** remain: process TDD AC — later flipped via human-accepted TDD-exception). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (tests-only).

### #284 process TDD AC human-accepted TDD-exception (2026-09-10)

Docs-only record of human-accepted TDD-exception closing the final process AC checkbox (docs tip `777843d`):

- **TDD-exception:** Add focused pytest/pytest-asyncio tests before behavior code.
- **Reason:** behavior already landed in prior slices; cannot honestly claim tests-first retrospectively.
- **Alternative verification:** existing `NarrativeRuntime` + actor-transition matrix/ordering/races/immutability pytest evidence (core subset **237**; related **333**).
- **Risk:** process dilution — scoped to this historical checkbox only.
- **Issue:** process TDD AC checkbox flipped → **41/41** checked. At that checkpoint **#284 stayed OPEN** pending human close gate; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (docs-only).

### #272 legacy↔v2 shadow harness complete (2026-09-11)

Complete observational harness after #284 merge (feat `6cfce0c` on `cursor/legacy-v2-shadow-272-cad3`; prior first slice `f72eb8c`; partial docs `9a0eee0`):

- **Module:** `events/legacy_v2_shadow_compare.py` — private `FAMILY_ROUTE` (`lap` → `shadow`; unmigrated families → `legacy`); `adapt_race_state_to_v2` / `adapt_event_envelope_to_v2`; `compare_event_decisions`, `compare_episode_decisions`, `compare_director_decisions`; `observe_family_safely` fail-soft timeout/cancel/stale paths; `DivergenceRecord` per aspect; `ShadowCompareResult.speech_effects` always empty; optional `latency_ms` + `evidence`; `REMOVAL_MANIFEST_ENTRIES`.
- **Boundaries:** observation-only — never admits speech, never mutates mailbox/TTS, never owns `StreamTimeline`/`FactView`. **Not** exported from `events/__init__.py`. Must not survive final v2 cutover PR (`docs/v2.0.0/final-pr-exclusion-manifest.md` — explicit symbol list).
- **Tests:** `tests/test_legacy_v2_shadow_compare.py` **16** (adapters, all three compare aspects, fail-soft paths, stale state, removal manifest proof, no mailbox/TTS hooks).
- **SHA:** feat `6cfce0c` on branch `cursor/legacy-v2-shadow-272-cad3`; base integration `codex/commentary-story-flow-spec` @ `77452a9`; stack PR [#290](https://github.com/Buchtanen/ir-obs-switcher/pull/290) → base `codex/commentary-story-flow-spec`.
- **Issue:** [#272](https://github.com/Buchtanen/ir-obs-switcher/issues/272) **CLOSED** — AC **4/4**. Atomic **6/6**. **No master PR**. **Docs: `CONFIG.md` none (no keys); `API.md` none (not public); temporary harness listed in `final-pr-exclusion-manifest.md`.**

### #272 lap-family legacy↔v2 director shadow compare slice (2026-09-11 — historical)

First observational harness slice (feat `f72eb8c`; superseded by [complete harness](#272-legacyv2-shadow-harness-complete-2026-09-11)):

- **Module:** director-aspect compare only; **5** tests at first slice.
- **Issue:** was **OPEN** AC **2/4** at that checkpoint.

### #284 issue CLOSED (2026-09-11)

Human close gate satisfied; issue **CLOSED** with AC **41/41** final.

- **Stack PR:** [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) **merged** @ `77452a9` → `codex/commentary-story-flow-spec` (**not** master).
- **No master merge.**
- **Next work (v2 integration, not #284 / not #272):** merge stack PR [#290](https://github.com/Buchtanen/ir-obs-switcher/pull/290) when ready; `planningCycleId` race tape wire; deeper tape-run product wiring; #273 master cutover (human kick).
- **Lookup:** landed slices remain in [§ NarrativeRuntime lookup](#284-narrative-runtime-lookup) and related #284 sections below (historical audit trail).
- **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (docs-only close record).

### #284 AC5 actor command + transition matrices embed slice (2026-09-10)

Docs-only embed of frozen actor matrices into the branch contract (docs `9b0c860`):

- **Contract:** `docs/v2.0.0/actor-transition-contract.md` now mirrors the frozen **17**-command inventory table and all **85** lane×command disposition rows from `docs/v2.0.0/machine/actor-transition-model.json` (human-readable lookup; machine JSON remains authoritative for pytest sync).
- **Race wording:** `config_generation_then_completion` / `validity_expiry_before_completion` documented as **library-only** completion-race evidence (not frozen `raceTrace` IDs); aligns with [§ ordering+races verification](#284-orderingraces-verification-slice-2026-09-10).
- **Tests unchanged:** `test_actor_transition_matrix_row` still parametrizes all **85** rows; core subset **235**; related **331**.
- **SHA:** docs `9b0c860` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** AC5 transition-matrices doc checkbox flipped → **39/41** checked (**2** remain: upstream snapshot immutability + process TDD). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (branch contract + lookup only).

### #284 cancel-on-disable / transition / config-boundary slice (2026-09-10)

Library evidence for cancel stale deadlines/generation on occurrence/stream transitions, explicit disable with owned tape flush, and config-then-transition boundary (test `d9089a1`):

- **Occurrence/stream transition (`APPLY_CONTEXT_BATCH` with transition reasons while `narrativeRunActive` stays true):** cancels building → `idle`; effects `building_cancelled`, `effect:cancel_realization`, `effect:cancel_realization_deadline`, `effect:cancel_silence_deadline`, `effect:cancel_validity_deadline`, `effect:arm_silence_deadline`, `effect:arm_validity_deadline`; bumps `_silence_generation` / `_validity_generation` so stale `LONG_SILENCE_ELAPSED` / `VALIDITY_DEADLINE_ELAPSED` tokens are `ignored_stale_or_inapplicable` with effects `stale_silence_generation` / `stale_validity_generation`. Does **not** emit `narrative_run_closed` on non-disable transitions.
- **Explicit disable (`narrativeRunActive` false):** effects `narrative_run_closed`, `building_cancelled_on_disable`, `effect:cancel_realization`, `effect:cancel_silence_deadline`, `effect:cancel_validity_deadline`; when `tape_effect` set → `effect:flush_tape` (async via `apply_effects` / `wait_effects_idle`).
- **`CONFIG_UPDATE` boundary:** rearms silence/validity deadlines (`effect:cancel_silence_deadline`, `effect:arm_silence_deadline`, `effect:cancel_validity_deadline`, `effect:arm_validity_deadline`) **without** mutating speech lane or canceling building; following coherent timeline transition cancels building with `building_cancelled` + `effect:cancel_realization`.
- **Tests:** `tests/test_narrative_runtime.py` — `test_timeline_transition_cancels_building_and_stale_deadline_generations`, `test_disable_with_tape_effect_flushes_tape`, `test_config_then_timeline_transition_cancels_building` (**149** total; was **146**). `tests/test_narrative_tape_bridge.py` — `test_open_writer_flush_effect_closes_on_disable` (**4** total; was **3**). Core subset **229** (= **149** + **45** + **32** + **3**); related **325**.
- **SHA:** test `d9089a1` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Issue:** cancel-on-disable / transition AC checkbox flipped → **36/41** checked (**5** remain). **#284 stays OPEN**; no master PR. **Docs: `API.md` / `CONFIG.md` / `README.md` unchanged** (tests-only; internal reducer effects).

### #284 NarrativeRuntime lookup

- **Reducer (`events/narrative_runtime.py`):** `NarrativeRuntime`, `ReduceResult`, `RuntimeStatus`. Library-only single-owner actor reducer (#284). Owns mailbox dequeue order (`NarrativeMailbox` from `commentary/mailbox.py`), monotonic `reducer_sequence`, speech-lane bookkeeping (`idle|building|committed|speaking|stopping`), planning-cycle cap `MAX_PLANS_PER_CYCLE=2`, and runtime projection (`disabled|starting|ready|degraded|stopping|stopped`; current slice transitions `disabled→ready` via `enable()`). Commands reduce via frozen handlers for all 17 mailbox kinds in the actor matrix.
- **Matrix evidence:** `tests/test_narrative_runtime.py` parametrizes all **85** lane×command rows from `docs/v2.0.0/machine/actor-transition-model.json` (disposition + `possibleNextLanes`). `tests/test_actor_transition_goldens.py` (**32**) covers frozen `actor-transition-goldens.json` — **13** `raceTraces`, **10** `overflowScenarios`, **2** `orderingScenarios`, `pairCoverage`↔matrix sync (**85**), on-disk↔builder sync, plus **2** library race rows (`result_before_deadline`, `shutdown_during_playback`), **3** overflow library evidence rows (`manual_full_partition_linearization`, `deadline_admission_skipped_under_overflow`, `quarantined_cannot_admit_under_overflow` — test `f465bfd`), and **6** ordering/completion race library evidence rows (test `5f4eb61`): frozen `orderingScenarios` `same_time_external_before_callback`/`same_time_callback_before_reset`, frozen `raceTraces` `deadline_before_result`/`reset_before_result`, plus **library-only** `config_generation_then_completion`/`validity_expiry_before_completion`. Additional runtime tests cover duplicate TTS callback, config deadline rearm without lane mutate, effect dispatch intents, shutdown-while-building async races, and `MAILBOX_RECOVERY` status projection (`recovery_count`, loss range, safety-effect count, cancelled lane).
- **Speech / playback races:** `speaking` + duplicate `PLAYBACK_ACCEPTED` → `stopping` + `effect:cancel_tts` (never a second utterance). `committed` + `SPEECH_COMPLETED` / `SPEECH_INTERRUPTED` → `stopping` with utterance token retained for stop watchdog + `effect:cancel_tts`. Terminal callbacks clear token and reset lane to `idle`; `SPEECH_COMPLETED` marks `director_reentry_eligible`.
- **Owned effect intents + library executor:** reducer emits string intents — executed by `apply_effects` / `run()`: `effect:dispatch_realization`, `effect:dispatch_tts`, `effect:cancel_realization`, `effect:cancel_tts`, `effect:flush_tape`, `effect:cancel_tape`, `effect:cancel_silence_deadline`, `effect:arm_silence_deadline`, `effect:cancel_validity_deadline`, `effect:arm_validity_deadline`, `effect:arm_realization_deadline`, `effect:cancel_realization_deadline`, `effect:arm_speech_deadline`, `effect:cancel_speech_deadline`. At most one realization task, one TTS task, one tape flush task, and one timer each for silence/validity/realization/speech; injectable `realization_effect` / `tts_effect` / `tape_effect` workers and deadline timers may only `admit` commands (no direct actor-state mutate). Realization deadline arms with `effect:dispatch_realization`; cancels on cancel/success/fail/deadline. Speech deadline stages: `start` (TTS dispatch / manual / realization commit), `playback` (`PLAYBACK_ACCEPTED` committed→speaking), `stop` (entering stopping via cancel/deadline/duplicate accept/pre-accept terminal). Timers admit only `REALIZATION_DEADLINE_ELAPSED` / `SPEECH_DEADLINE_ELAPSED` with matching tokens (+ stage for speech). Helpers: `realization_task_active()`, `tts_task_active()`, `tape_task_active()`, `silence_deadline_task_active()`, `validity_deadline_task_active()`, `realization_deadline_task_active()`, `speech_deadline_task_active()`, `wait_effects_idle()` (includes tape task), `wait_deadline_timers_idle()` (workers vs timers). Cancel drops stale completions/generations. Injectable kwargs `realization_deadline_delay_s` / `speech_deadline_delay_s` (and silence/validity) default to 3600s; `shutdown_flush_timeout_s` defaults to **2.0** for bounded tape flush.
- **Tape flush composition (optional):** constructor accepts `tape_effect: EffectWorker | None` and `shutdown_flush_timeout_s: float = 2.0`. On `SHUTDOWN`, when `tape_effect` present → emits `effect:flush_tape` (plus existing cancel/deadline effects). `apply_effects`: `effect:flush_tape` starts owned `_tape_task` via `_run_tape_flush`; `effect:cancel_tape` cancels it. Flush timeout is fail-soft: tries `NarrativeCommand.tape_health(... status=degraded)`; if admit rejected (ingress closed by SHUTDOWN) sets local `_tape_status = "degraded"`. Bridge helper [§ NarrativeTapeBridge](#284-narrative-tape-bridge-lookup) wraps `NarrativeTapeWriter.aclose`. Race wires `tape_effect` + live `NarrativeTapeWriter` when narrative shadow is enabled (`fc6e394`). Default `tape_effect` absent = legacy matrix unchanged (no `effect:flush_tape` on shutdown).
- **Recovery diagnostics (library status):** `RuntimeStatus` projects `recovery_count`, `last_recovery_loss_first` / `last_recovery_loss_last`, `last_recovery_safety_effect_count`, and `last_recovery_cancelled_lane` after `MAILBOX_RECOVERY` reduce (loss range + absorbed safety effects + lane cancelled by the barrier).
- **Admission / health diagnostics (library status):** `RuntimeStatus` projects `last_admission_reason`, `mailbox_depth` / `mailbox_capacity`, `admission_diagnostics`, `mailbox_overflows`, and freeze-registry `reason_codes` (`history_incomplete`, `mailbox_history_incomplete`, `mailbox_recovery`, `capture_unavailable`, `component_unavailable`, `mailbox_overloaded`, `mailbox_evicted_update`, `deadline_admission_skipped`, `admission_timeout` — feat `cffaab1`). Coalesce / overflow / recovery admission reasons are visible on `GET /api/commentary/runtime` `diagnostics` and first entry may surface on `/health` `commentary.reason` via [§ golden-health identity](#284-273-golden-health-identity-slice-lookup) · [§ health/API reason-code schema](#284-healthapi-reason-code-schema-slice-2026-09-10).
- **#273 identity projection (library status):** `RuntimeStatus` + internal reducer state track `broadcast_epoch`, `stream_epoch`, `narrative_run_active`, `stream_active`, `stream_state`. Defaults before first context: `0` / `0` / `false` / `null` / `unknown`. Updated from planning `APPLY_CONTEXT_BATCH` timeline (`broadcastEpoch`, `streamEpoch`, `narrativeRunActive`, `obsState`→`streamState`/`streamActive`). `SHUTDOWN` clears `narrative_run_active` but **retains** `stream_epoch`.
- **#273 speech projection (library status):** `RuntimeStatus` tracks `speech_source_kind`, `speech_utterance_id`, `speech_beat_id`, `speech_opportunity_id`, `speech_backend`, `speech_backend_generation`, `speech_dispatched_at_mono_ms`, `speech_accepted_at_mono_ms`, `speech_last_terminal`. `_begin_speech_projection` on manual speak + realization commit; `PLAYBACK_ACCEPTED` sets `acceptedAtMonoMs`; `SPEECH_*` terminals + `SPEECH_DEADLINE_ELAPSED` (stopping) call `_retain_speech_terminal` — **`lastTerminal` survives idle return**. HTTP shape via [§ golden-health speech](#284-273-golden-health-speech-slice-lookup).
- **#273 decision ring (library status):** bounded deque `DECISION_CAPACITY=128`; every `_consult_director` appends via `build_runtime_decision_entry` (`selected` / `silence` / `replaced`). `NarrativeRuntime.decisions(limit)` returns newest-first rows for HTTP projection. HTTP mount via [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup).
- **Deadline generations:** `_silence_generation` / `_validity_generation` bump on timeline transition, recovery, shutdown, and `CONFIG_UPDATE`. Stale generation tokens are `ignored_stale_or_inapplicable`. **`CONFIG_UPDATE` rearms deadlines without mutating the speech lane** (per frozen actor-transition matrix); building/speech cancellation on config waits for the following coherent context batch.
- **Cancel paths:** timeline transition on `APPLY_CONTEXT_BATCH` cancels building (`building_cancelled`) + realization/deadline cancels + silence/validity generation bump (stale deadline tokens → `stale_silence_generation` / `stale_validity_generation`); explicit disable adds `narrative_run_closed` + `building_cancelled_on_disable` + optional `effect:flush_tape` (feat test `d9089a1`); `CONFIG_UPDATE` rearms deadlines without lane mutate — following transition cancels building; `VALIDITY_DEADLINE_ELAPSED` cancels building or committed speech; `MAILBOX_RECOVERY` sets `history_complete=false` and cancels in-flight work; `SHUTDOWN` enters `stopping`, bumps deadlines, cancels building/speech, async `run()` settles to `stopped`. Detail: [§ cancel-on-disable / transition / config-boundary](#284-cancel-on-disable--transition--config-boundary-slice-2026-09-10).
- **Director slice (library):** pure-fact context skips director (`director_skipped_pure_fact`) and waits (`fact_only_wait`; cancels building, no replan — feat `dd64047`); event impulse dispatches plan when lane idle and cycle cap allows; committed/speaking ignore truth updates without barge-in; stopping ignores new impulses.
- **Coalesce policy (library):** `contracts/coalesce_policy.py` owns closed health/deadline field paths shared with mailbox admission and actor-transition model builder; `APPLY_CONTEXT_BATCH` never coalesces (feat `dd64047`).
- **Playback/callback branches (library):** `_terminal_director_policy` — narrative `replan_if_enabled`, manual `never`, truth cancel `never`; `PLAYBACK_ACCEPTED` pauses silence; terminal idle re-arms silence; narrative terminals → `director_reentry_eligible` + `narrative_callback_branch`; manual → `manual_callback_branch` (feat `dd64047`). Detail: [§ fact-only wait / coalesce / callbacks](#284-fact-only-wait--coalesce--callback-branches-slice-2026-09-10).
- **Planning cycle (library):** `_begin_planning_cycle` / `_dispatch_plan(..., open_cycle_reason=)`; cap `MAX_PLANS_PER_CYCLE=2`; effects `planning_cycle_opened:{reason}`, `planning_cycle_id:{n}`, `planning_cycle_exhausted`; manual speak never opens a cycle. Detail: [§ planningCycleId + streamEpoch](#284-planningcycleid--streamepoch-slice-2026-09-10).
- **FreshnessGate composition (optional):** constructor accepts `freshness_gate: FreshnessGate | None` and `commit_world_provider: CommitWorldProvider | None`. On `REALIZATION_SUCCEEDED`, when gate present: evaluate `CommitToken`/`CommitWorld`; `current` → commit + `effect:dispatch_tts`; non-current → idle, no TTS, effects `realization_freshness_rejected`, `freshness_verdict:*`, `freshness_evidence:*`, cancel realization deadline; non-current also `reject_attempt` → `opportunity_attempt_released`. Default gate absent = legacy matrix path unchanged. Test helper `seed_commit_token_for_test`.
- **SemanticVerifier composition (optional, #270/#284):** constructor accepts `semantic_verifier: SemanticVerifier | None`. On `REALIZATION_SUCCEEDED`, after FreshnessGate (when present), before TTS: `_verify_frame_fields` merges token + live stash (`take_live_verify_frame`) + payload; when verifier present + complete frame → `SemanticVerifier.verify`; reject → idle, no TTS (`realization_verify_rejected`, `semantic_verdict:rejected`, `semantic_reason:*`, optional `verify_frame_attached_live` when stash-sourced); accept → `semantic_verdict:accepted` + TTS (+ `verify_frame_attached_live` when stash-sourced). When verifier present but **no** frame → **reject** (fail-closed, #349): `realization_verify_rejected`, `semantic_verdict:rejected`, `semantic_reason:missing_verify_frame`, no TTS. Live authored/template frames stashed by realization bridge (feat `a1ba998`). Test helper `seed_semantic_frame_for_test(...)` attaches frames on token for unit tests. Default verifier absent = legacy matrix path unchanged. Race wires `semantic_verifier=SemanticVerifier()` alongside FreshnessGate + command journal (feat `447382c2aa4a667891539407049521c5a30d03c8`). Detail: [§ live verify-frame attachment](#284-live-verify-frame-attachment-slice-2026-09-10).
- **OpportunityQueue composition (optional):** constructor accepts `opportunity_queue: OpportunityQueue | None`. Test helper `seed_opportunity_for_test(opportunity_id, beat_id, now_ms)`. On `_dispatch_plan`: when queue + bound `opportunity_id` present → `reserve` → effects `opportunity_reserved`, `opportunity_step:reserved`. On building cancel / realization fail / deadline / freshness reject / pre-accept `SPEECH_FAILED`: `reject_attempt` → `opportunity_attempt_released`, `opportunity_step:attempt_released`. On `PLAYBACK_ACCEPTED` (`committed→speaking`): `consume_speech_started` → `opportunity_consumed`, `opportunity_step:consumed`. Default queue absent = legacy matrix unchanged (no `opportunity_*` effects).
- **ExposureStore composition (optional, #263/#284):** constructor accepts `exposure_store: ExposureStore | None`. Test helper `exposure_store_for_test()`. On narrative realization commit: `_arm_pending_exposure` snapshots catalog beat fields. On `PLAYBACK_ACCEPTED` (`committed→speaking`): `_record_exposure` is the **sole writer** (`phase=speaking`, `source_kind=narrative`); effects `exposure_step:recorded`, `exposure_recorded`. Manual speak → `exposure_skipped_manual` (never records). Default store absent = legacy matrix unchanged (no `exposure_*` effects). Race shadow composes live `ExposureStore()` (feat `c6ffbe3`). Detail: [§ ExposureStore sole-writer](#284-exposurestore-sole-writer-slice-2026-09-10).
- **EpisodeRegistry composition (optional):** constructor accepts `episode_registry: EpisodeRegistry | None`. Test helpers `seed_episode_for_test(intent=..., beat_id=..., now_ms=...)` and `episode_id_for_test()`. On `_dispatch_plan` / plan dispatch: `open` then `activate` → effects `episode_opened`, `episode_activated`, `episode_step:opened`, `episode_step:activated`. On building cancel / realization fail / realization deadline / freshness reject / non-completed speech terminal / speech deadline stopped: `invalidate(..., reason="evidence_invalidated")` → `episode_invalidated`, `episode_step:evidence_invalidated`. On `PLAYBACK_ACCEPTED` (`committed→speaking`): `mark_spoken` → `episode_spoken`, `episode_step:spoken_beat`. On `SPEECH_COMPLETED` terminal idle: `resolve(..., reason="natural_exit")` → `episode_resolved`, `episode_step:natural_exit`. Keeps `_episode_beat_id` separate from opportunity `_active_beat_id`. Default registry absent = legacy matrix unchanged (no `episode_*` effects).
- **StoryDirector composition (optional):** constructor accepts `story_director: StoryDirector | None` (default `None` = legacy matrix unchanged). Test helpers `seed_director_for_test(world=..., candidates=...)` (sets `_director_manual_seed`; live refresh skipped) and `director_selected_beat_for_test()`. On planning `APPLY_CONTEXT_BATCH`: `_refresh_director_from_live` builds world+candidates from batch events/timeline/fact_view via [§ NarrativeDirectorBridge](#284-narrative-director-bridge-lookup) (`build_director_snapshot`, `planning_impulse_for_lane`; effect `director_live_seeded`) unless manual seed. On `_dispatch_plan`: when director + world seeded, `evaluate` → effects `director_evaluated`, `director_step:{reason}`; on speak+selected → `director_selected` then continue plan dispatch; on silence → `director_silenced` and **skip** plan dispatch (does not burn a plan slot). On building cancel / realization fail / realization deadline / freshness reject: `note_failure(beat_id, episode_revision)` → `director_failure_noted`. Two distinct failed beats exhaust the shared StoryDirector planning cycle (`planning_cycle_exhausted`). Pure-fact context skips director (`director_skipped_pure_fact`). Default director absent = legacy matrix unchanged (no `director_*` effects except `director_skipped_pure_fact`).
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Imports `commentary.mailbox` + `contracts.command` + optional `#265` `FreshnessGate` + optional `#270` `SemanticVerifier` + optional `#283` `OpportunityQueue` + optional `#258` `EpisodeRegistry` + optional `#262` `StoryDirector` — **not** `irswitch.commentary.consumer`, overlay, or live SpeechLane / RealizerService. Identity + speech projection fields are consumed by ingress projector + bounded `GET /health` commentary field ([§ golden-health identity](#284-273-golden-health-identity-slice-lookup) · [§ golden-health speech](#284-273-golden-health-speech-slice-lookup)); decision ring exposed via `GET /api/commentary/runtime/decisions` ([§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup)); not live-wired beyond shadow race path. No `eval`/`exec`/`compile`. Does not compose live EventSubscription / fanout beyond current cutover slice.
- **Tests:** `tests/test_narrative_runtime.py` (**157**: 85 matrix disposition rows + 69 focused, including effect-task ownership, silence/validity/realization/speech deadline timers, optional FreshnessGate commit path, optional SemanticVerifier accept/reject/skip-no-frame + live verify-frame attach paths (**2** rows feat `a1ba998`), optional OpportunityQueue reserve/release/consume path, optional EpisodeRegistry open/activate/invalidate/spoken/resolve path, optional StoryDirector evaluate/select/silence/failure/exhaustion path, optional ExposureStore sole-writer on playback accept + manual skip + absent-store legacy (**3** rows), owned tape flush on shutdown + timeout fail-soft + cancel in-flight flush (**3** rows) + disable flush (**1** row test `d9089a1`), cancel-on-transition + stale deadline generations + config-then-transition boundary (**2** rows test `d9089a1`), ordering/completion race evidence (**6** rows test `5f4eb61`), upstream snapshot immutability (**2** rows test `78a1aeb`), cancel-drop, overflow/coalesce diagnostics, freeze-registry reason codes incl. deadline-skip + admission_timeout (**2** rows feat `cffaab1`), recovery diagnostics, fact-only wait + narrative/manual callback branches (**3** rows feat `dd64047`)). `tests/test_coalesce_policy.py` (**3** feat `dd64047`). `tests/test_actor_transition_goldens.py` (**32**: goldens trace/overflow/ordering + **2** runtime race rows + **3** overflow library evidence rows test `f465bfd`). `tests/test_narrative_tape_bridge.py` (**4** incl. `test_open_writer_flush_effect_closes_on_disable`). Runtime+goldens **189** passed locally (= **157** + **32**); core subset **237** (= **157** + **45** + **32** + **3**); full related **333**. Matrix loaders read packaged `actor-transition-model.json` / `actor-transition-goldens.json`; `machine/` hashes were not rewritten.
- **Empty-mailbox identity:** constructor uses `mailbox if mailbox is not None else NarrativeMailbox()` so ingress + runtime can share one injected mailbox (empty mailbox is falsy via `__len__`; only `None` triggers replacement).
- **Utterance text on token:** manual speak and `REALIZATION_SUCCEEDED` commit attach `text` onto the utterance token so `tts_effect` can enqueue playback.
- **Evidence:** effect-executor + diagnostics SHA `5075c98`; silence/validity deadline-timer SHA `56555f2`; recovery-diagnostics SHA `3b83503`; realization/speech deadline-timer SHA `8d4e11d`; FreshnessGate composition SHA `08472ed`; OpportunityQueue composition SHA `b306deb`; EpisodeRegistry composition SHA `5d59554`; StoryDirector composition SHA `5fb8041`; NarrativeIngress shadow adapter SHA `13b744a`; NarrativeShadowConsumer SHA `eaa58c9`; NarrativeRuntime HTTP status mount SHA `f4d1725`; shadow fanout cutover reduce+status attach SHA `975d3e1`; enabled shadow cutover + live batch adapter SHA `16c0e66`; actor-run activation SHA `dfd5a8e`; EventSubscription cutover + legacy mirror SHA `95e6def`; NarrativeRuntime-owned tts_effect SHA `c0f324c`; live realization_effect + StoryDirector composition SHA `bc26d4c`; live StoryDirector world/candidate seed SHA `79a7966`; authored-pack live realization SHA `44b37f6`; idle-lane speech cutover SHA `1a5e651`; optional Qwen realization path SHA `edd0ad6`; Qwen enable+warmup SHA `ddc3b80`; library reducer-trace replay harness SHA `1f509b8`; command journal file→command SHA `2a555df`; golden-health identity slice SHA `9362084`; speech/language/components status slice SHA `93f9fb8`; golden-health decisions slice SHA `51dc1d1`; golden-health validate/speak slice SHA `65651bc`; ManualAdmissionLatch slice SHA `ca0f2f6`; status_ready slice SHA `03c34b2`; components llm/tts stub slice SHA `3670502`; live llm/tts residency projection SHA `60565ae`; timeline session identity null stub slice SHA `f58c992`; live timeline session identity slice SHA `ccd0697`; live catalog/config/episodes/byTapeChannel status projection SHA `bdb9633`; legacy validate/speak public-path cutover SHA `f2c1f1b`; live llm lastAttempt projection SHA `19887aa`; live detectors/facts status projection SHA `d13d6bd`; loop liveness slice SHA `c2e02d4`; loop supervisor heartbeats slice SHA `952cc1d`; live TTS voice/quarantine projection SHA `17a84eb`; command journal race append + replay fingerprint fix SHA `b0f7646`; optional #270 SemanticVerifier live-wiring SHA `447382c2aa4a667891539407049521c5a30d03c8`; owned tape flush effect SHA `fed99d1d2095301c7771250a8e1097cade784439`; planningCycleId/streamEpoch slice SHA `d80a319`; ExposureStore sole-writer slice SHA `c6ffbe3`; EventSubscription full-replace slice SHA `44dab2f`; replay-closure slice SHA `b86a336`; actor-transition model-tests SHA `fe70f2a`; health/API reason-code schema SHA `cffaab1`; live verify-frame attachment SHA `a1ba998` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`); local pytest **305** related passed (`141` runtime + `29` actor_transition_goldens + `45` ingress + `6` shadow + `16` http + `7` commentary_http + `7` cutover + `4` adapter + `3` tts_bridge + `3` realization_bridge + `8` director_bridge + `7` authored_realization + `4` idle_speech_cutover + `6` qwen_realization + `4` qwen_warmup + `5` reducer_replay + `9` command_journal); runtime+goldens **171**; ingress+http **43** (= prior **42** + **1** health reason row).
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/` (`README`, `implementation-handover`, `jak-cist`) + branch delta `domeny/server.md` / `domeny/events.md`; `API.md` updated for `GET /api/commentary/runtime` (feat `f4d1725`, speech example feat `93f9fb8`, status_ready stubs feat `03c34b2`; llm/tts component stubs feat `3670502`; live llm/tts residency projection feat `60565ae`; live tts voice/quarantine feat `17a84eb`; timeline session null stubs feat `f58c992`; live timeline session identity feat `ccd0697`; live catalog/config/episodes/byTapeChannel status projection feat `bdb9633`; loop.active feat `c2e02d4`; loop supervisor heartbeats feat `952cc1d`; llm lastAttempt feat `19887aa`; live detectors/facts feat `d13d6bd`) and `GET /health` `commentary` + runtime timeline identity (feat `9362084`); additive `GET /api/commentary/runtime/decisions` (feat `51dc1d1`); additive `POST /api/commentary/runtime/validate|speak` (feat `65651bc`); `ManualAdmissionLatch` + 503 `admission_timeout` on runtime speak (feat `ca0f2f6`); command journal race append documented in inflight/handover (feat `b0f7646`; no new HTTP); optional SemanticVerifier live-wiring documented (feat `447382c2aa4a667891539407049521c5a30d03c8`; no new HTTP/status projection); owned tape flush effect documented (feat `fed99d1d2095301c7771250a8e1097cade784439`; `API.md` unchanged — existing `components.tape.status` projection); health/API reason-code schema (feat `cffaab1` — `API.md` diagnostics + `/health` closed enums, `CONFIG.md` mailbox/timeout impact, `api-contracts.schema.json` `HealthCommentarySummary.reason`); no public README product change; `machine/` hashes updated only for reason-code enum sync in feat `cffaab1`.
- **AC audit (2026-09-10):** **41/41** checked (**40/41 → 41/41** after [process TDD AC human-accepted TDD-exception](#284-process-tdd-ac-human-accepted-tdd-exception-2026-09-10); prior audit + [planningCycleId/streamEpoch slice](#284-planningcycleid--streamepoch-slice-2026-09-10) + [ExposureStore sole-writer slice](#284-exposurestore-sole-writer-slice-2026-09-10) + [EventSubscription full-replace slice](#284-eventsubscription-full-replace-slice-2026-09-10) + [replay-closure slice](#284-replay-closure-slice-2026-09-10) + [actor-transition model-tests slice](#284-actor-transition-model-tests-slice-2026-09-10) + [health/API reason-code schema slice](#284-healthapi-reason-code-schema-slice-2026-09-10) + [fact-only wait / coalesce / callback-branches slice](#284-fact-only-wait--coalesce--callback-branches-slice-2026-09-10) + [live verify-frame attachment slice](#284-live-verify-frame-attachment-slice-2026-09-10) + [overflow linearization model-tests slice](#284-overflow-linearization-model-tests-slice-2026-09-10) + [cancel-on-disable / transition / config-boundary slice](#284-cancel-on-disable--transition--config-boundary-slice-2026-09-10) + [ordering+races verification slice](#284-orderingraces-verification-slice-2026-09-10) + [AC5 matrix embed slice](#284-ac5-actor-command--transition-matrices-embed-slice-2026-09-10) + [upstream snapshot immutability slice](#284-upstream-snapshot-immutability-slice-2026-09-10)) — see [§ AC checkbox audit](#284-ac-checkbox-audit-2026-09-10).
- **Still out of scope (v2 integration — #284 CLOSED):** full #273 remainder (master cutover only — human kick); V4 overlay tape; `planningCycleId` race tape wire and deeper tape-run product wiring + owned-effects race wiring remainder. All **41/41** #284 AC satisfied; issue **CLOSED**. Stack PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → `codex/commentary-story-flow-spec`; **no master merge**. Upstream snapshot immutability **landed** test `78a1aeb`. Complete transition matrices doc **landed** docs `9b0c860` → [`actor-transition-contract.md`](../../v2.0.0/actor-transition-contract.md). Overflow linearization model-tests **landed** test `f465bfd`. Live verify-frame attachment **landed** feat `a1ba998`. Fact-only wait / coalesce / callback branches **landed** feat `dd64047`. Health/API reason-code schema **landed** feat `cffaab1`. Model-tests **landed** test `fe70f2a`. ExposureStore sole-writer **landed** feat `c6ffbe3`. EventSubscription full replace **landed** feat `44dab2f`. Replay closure **landed** feat `b86a336`. Loop supervisor heartbeats landed feat `952cc1d`. Thin identity + speech/language/components + bounded decisions ring + validate/speak thin slice + ManualAdmissionLatch thin slice + status_ready stub slice + live catalog/config/episodes/byTapeChannel status projection + components llm/tts (stubs feat `3670502` + live residency feat `60565ae` + lastAttempt feat `19887aa`) + live detectors/facts status projection (feat `d13d6bd`) + timeline session identity (null stubs + live APPLY_CONTEXT wiring) + legacy validate/speak public-path cutover landed (feat `f2c1f1b`) + bounded `/health` commentary landed ([§ golden-health identity](#284-273-golden-health-identity-slice-lookup) · [§ golden-health speech](#284-273-golden-health-speech-slice-lookup) · [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup) · [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup) · [§ ManualAdmissionLatch](#284-273-manual-admission-latch-slice-lookup) · [§ status_ready](#284-273-status-ready-slice-lookup) · [§ components llm/tts](#284-273-components-llm-tts-slice-lookup) · [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup) · [§ timeline session identity](#284-273-timeline-session-identity-slice-lookup)). Still deferred (v2 integration): master cutover only (human kick). Loop supervisor heartbeats landed feat `952cc1d`. **#284 CLOSED**. Enabled shadow path runs parallel fanout → `_adapt_batch_for_shadow_with_drafts` (draft cache) → ingress → mailbox → actor-owned `NarrativeRuntime.run()` with `_refresh_director_from_live` → `_consult_director` (`director_live_seeded`), `realization_effect=build_realization_effect(cache, prefer_authored=True, allow_qwen=...)` (authored-first via #267 `AuthoredPack`; optional #269 Qwen when `LlmComponent.qwen_ready`; humanized templates fallback for unmapped beats; `_dispatch_plan` attaches `beatId`), `tts_effect=build_tts_effect(...)`, live `StoryDirector`/`OpportunityQueue`/`EpisodeRegistry`/`FreshnessGate`/`ExposureStore` composition (`reduce_after_admit=False` in race; ExposureStore sole-writer feat `c6ffbe3`); Qwen enable+warmup landed (`ddc3b80`: `_narrative_qwen_enabled=True`, `warmup_qwen_component(..., generation=1, timeout_ms=500)` soft-fail closed; authored/template when not ready); EventSubscription cutover (`95e6def`) sets `_commentary_subscription=None`; full replace (`44dab2f`) sets `legacy_stream_handler=None` (no lifecycle/batch mirror into `CommentaryConsumer`) — see [§ NarrativeDirectorBridge](#284-narrative-director-bridge-lookup) · [§ NarrativeRealizationBridge](#284-narrative-realization-bridge-lookup) · [§ optional Qwen realization](#284-optional-qwen-realization-lookup) · [§ NarrativeTtsBridge](#284-narrative-tts-bridge-lookup) · [§ CommentaryConsumer EventSubscription cutover](#284-commentary-subscription-cutover-lookup) · [§ NarrativeShadowAdapter](#284-narrative-shadow-adapter-lookup) · [§ NarrativeIngress shadow](#284-narrative-ingress-shadow-lookup) · [§ NarrativeShadowConsumer](#284-narrative-shadow-consumer-lookup) · [§ shadow fanout cutover](#284-shadow-fanout-cutover-lookup). HTTP mount is [§ NarrativeRuntime HTTP](#284-narrative-runtime-http-lookup).

### #284 NarrativeIngress shadow lookup

- **Adapter (`events/narrative_ingress.py`):** `NarrativeIngress`, `IngressAdmission`, `project_runtime_status`, `project_commentary_health_component`. Shadow fanout→mailbox ingress for #284. `admit_context_publication(...)` partitions one accepted publication into timeline / fact_view / events via `partition_context_batches`, builds `APPLY_CONTEXT_BATCH` commands, and admits them into an injected or owned `NarrativeMailbox`, preserving `(fanout_stream_sequence, source_ordinal)` external order. Event batches split at **64** per partition rule. Empty-mailbox falsy guard: `mailbox if mailbox is not None else NarrativeMailbox()` (empty mailbox is falsy via `__len__`; only `None` triggers replacement).
- **Status projector:** `project_runtime_status(RuntimeStatus)` emits a `commentary-runtime/2` **subset** — status, fixní `language=en`, full `speech` shape, bounded `components.{llm,tts,tape,detectors,facts}` (llm/tts via `_llm_component_projection` / `_tts_component_projection` — stubs without attached component; live llm residency/generation/model + ledger `configGeneration` + `lastAttempt` after admitted Qwen when `LlmComponent` attached (residency feat `60565ae`; lastAttempt feat `19887aa`); tape defaults `disabled`; live facts `viewRevision`/`active`/`historicalSummaries`/`historyComplete` + detectors sorted `disabled` `{id, reason}` when bank injected — feat `d13d6bd`; disabled-library zeros feat `03c34b2`), live #273 blocks `catalog`/`config`/`episodes`/`byTapeChannel` ([§ status_ready](#284-273-status-ready-slice-lookup); live wiring feat `bdb9633`), `queues.mailbox` + `queues.opportunities`, `timeline` identity + session identity all-or-none null-or-live via `_timeline_session_identity` ([§ timeline session identity](#284-273-timeline-session-identity-slice-lookup)), recovery block, and admission diagnostics. HTTP mount at `GET /api/commentary/runtime` via [§ NarrativeRuntime HTTP](#284-narrative-runtime-http-lookup). Bounded `GET /health` `commentary: {status, reason}` via `project_commentary_health_component` + `get_narrative_runtime()` ([§ golden-health identity](#284-273-golden-health-identity-slice-lookup)); never flips overall health alone. Full #273 remainder (master cutover only — human kick) remains deferred — loop supervisor heartbeats landed feat `952cc1d`; public validate/speak cutover landed (`f2c1f1b`); llm `lastAttempt` landed feat `19887aa`; live detectors/facts landed feat `d13d6bd` — thin slices: [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup) · [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup) · [§ ManualAdmissionLatch](#284-273-manual-admission-latch-slice-lookup) · [§ status_ready](#284-273-status-ready-slice-lookup) · [§ components llm/tts](#284-273-components-llm-tts-slice-lookup) · [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup) · [§ golden-health speech](#284-273-golden-health-speech-slice-lookup).
- **Exports / boundaries:** **not** exported from `events/__init__.py`. `project_commentary_health_component` is the only ingress helper consumed by `server/api.py` `GET /health`. `race.runtime` constructs ingress when `_narrative_shadow_enabled=True` (enabled by human kick in feat `16c0e66`; actor run feat `dfd5a8e`). Does **not** replace live `CommentaryConsumer` EventSubscription. Actor-owned drain is via `NarrativeRuntime.run()` in [§ shadow fanout cutover](#284-shadow-fanout-cutover-lookup).
- **Tests:** `tests/test_narrative_ingress.py` (**45** = prior **44** + **1** health reason-code row feat `cffaab1`). Related regression with runtime **141** + actor_transition_goldens **29** + ingress **45** + shadow **6** + http **16** + cutover **8** + commentary_http **8** + adapter **4** + tts_bridge **3** + realization_bridge **3** + director_bridge **8** + authored_realization **7** + idle_speech_cutover **4** + qwen_realization **6** + qwen_warmup **4** + reducer_replay **5** + command_journal **9** = **306** passed locally; runtime+goldens **171**; ingress+http **43** (= prior **42** + **1** health reason row). Shadow adapter first SHA `13b744a`; identity slice feat `9362084`; speech/language/components slice feat `93f9fb8`; decisions slice feat `51dc1d1`; validate/speak slice feat `65651bc`; ManualAdmissionLatch slice feat `ca0f2f6`; status_ready stub slice feat `03c34b2`; live catalog/config/episodes/byTapeChannel projection feat `bdb9633`; components llm/tts stub slice feat `3670502`; live llm/tts residency projection feat `60565ae`; llm lastAttempt projection feat `19887aa`; live TTS voice/quarantine projection feat `17a84eb`; command journal race append feat `b0f7646`; live detectors/facts projection feat `d13d6bd`; loop supervisor heartbeats feat `952cc1d`; timeline session null stubs feat `f58c992`; live timeline session identity feat `ccd0697`; replay-closure slice feat `b86a336`; actor-transition model-tests test `fe70f2a` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289)).
- **Still out of scope (issue OPEN):** master cutover. Shadow consumer wiring is [§ NarrativeShadowConsumer](#284-narrative-shadow-consumer-lookup); realization bridge is [§ NarrativeRealizationBridge](#284-narrative-realization-bridge-lookup); TTS bridge is [§ NarrativeTtsBridge](#284-narrative-tts-bridge-lookup); EventSubscription cutover is [§ CommentaryConsumer EventSubscription cutover](#284-commentary-subscription-cutover-lookup); fanout→actor path is [§ shadow fanout cutover](#284-shadow-fanout-cutover-lookup).

### #284 NarrativeShadowConsumer lookup

- **Consumer (`events/narrative_shadow_consumer.py`):** `NarrativeShadowConsumer`, `AdaptedPublication`, `ShadowAdmission`. Optional default-off peer beside `CommentaryConsumer` (#284). Drains an `EventSubscription`, adapts `FrozenAcceptedEventBatch` via injectable `publication_adapter`, and admits through owned or injected `NarrativeIngress` into `NarrativeMailbox`. Optional `runtime=` + `reduce_after_admit=True` (default): after admit drains via `NarrativeRuntime.reduce_next()` until empty (effect `shadow_reduced`). When the live actor owns drain (`NarrativeRuntime.run()`), race wiring sets `reduce_after_admit=False` — consumer admits only. Optional `legacy_stream_handler`: mirrors each `StreamItem` **before** admit (effect `shadow_legacy_mirrored`; `mirrored` counter) — **race cutover sets `None`** (feat `44dab2f`; no SessionReset/ConfigUpdate/batch mirror into `CommentaryConsumer`). Does **not** mount HTTP health. Skips `SessionReset` / `ConfigUpdate` at consumer level when handler absent (`shadow_non_batch`); missing adapter → `shadow_adapter_missing`.
- **Race wiring (`race/runtime.py`):** shadow path enabled — `_narrative_shadow_enabled = True` (human kick, feat `16c0e66`; actor run feat `dfd5a8e`; EventSubscription cutover feat `95e6def`; full replace feat `44dab2f`; tts_effect feat `c0f324c`; realization_effect + StoryDirector composition feat `bc26d4c`; authored-pack live realization feat `44b37f6`). Subscribes fanout `"narrative_shadow"` (capacity **64**), shared `NarrativeMailbox`, `SpeechDraftCache`, `NarrativeRuntime(mailbox=..., realization_effect=build_realization_effect(cache, prefer_authored=True), tts_effect=build_tts_effect(director.sink, locale=...), story_director=StoryDirector(), opportunity_queue=OpportunityQueue(), episode_registry=EpisodeRegistry(), freshness_gate=FreshnessGate(opportunity_queue), semantic_verifier=SemanticVerifier(), exposure_store=ExposureStore())`, `runtime.enable()`, `set_narrative_runtime(runtime)`, `NarrativeShadowConsumer(..., runtime=runtime, publication_adapter=_adapt_batch_for_shadow_with_drafts, reduce_after_admit=False, legacy_stream_handler=None)`, shadow `WorkerSupervisor`, plus `WorkerSupervisor("narrative_runtime", _run_narrative_runtime_actor)` for actor-owned drain; spawns on live+replay; `_drain_consumer_queues` waits for shadow subscription depth **and** `narrative_runtime.status().mailbox_depth == 0` (tolerates None commentary subscription). No INI key in this slice.
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Not wired into `commentary.consumer` or server health. Actor `NarrativeRuntime.run()` is started by race supervisor (feat `dfd5a8e`), not by the shadow consumer. Speech via `realization_effect` + `tts_effect` (feat `bc26d4c` / `c0f324c`); `CommentaryConsumer` TTS sink/status/filler only (`idle_speech_enabled=False`, feat `1a5e651`).
- **Tests:** `tests/test_narrative_shadow_consumer.py` (**6**). Related subset **165** passed locally (fanout + tts + adapter + idle + shadow_consumer + runtime). First implementation SHA `eaa58c9`; fanout cutover extend `975d3e1`; enabled adapter wiring `16c0e66`; actor run `dfd5a8e`; lifecycle mirror `95e6def` (superseded by full replace `44dab2f`); tts_effect mirror swap `c0f324c`; realization_effect composition `bc26d4c` on branch `cursor/narrative-runtime-284-matrix-cad3`. black/ruff/mypy clean on touched files.
- **Still out of scope (issue OPEN):** full #273 golden health; master cutover (loop.active liveness landed feat `c2e02d4`), INI/product config for the shadow flag. EventSubscription cutover is [§ CommentaryConsumer EventSubscription cutover](#284-commentary-subscription-cutover-lookup); realization bridge is [§ NarrativeRealizationBridge](#284-narrative-realization-bridge-lookup); TTS bridge is [§ NarrativeTtsBridge](#284-narrative-tts-bridge-lookup); live batch adapter is [§ NarrativeShadowAdapter](#284-narrative-shadow-adapter-lookup); fanout→actor wiring is [§ shadow fanout cutover](#284-shadow-fanout-cutover-lookup).

### #284 NarrativeShadowAdapter lookup

- **Adapter (`events/narrative_shadow_adapter.py`):** `adapt_batch_for_shadow`. Observation-only `FrozenAcceptedEventBatch` → `AdaptedPublication` for #284 shadow fanout cutover. Builds synthetic timeline/fact_view identities so shadow ingress can admit+reduce from live batches without FeatureEngine/FactView owners. Skips batches with no commentary-audience events or failed adaptations (fail-soft, never raises into consumer loop). **Not** exported from `events/__init__.py`; not authoritative fact ownership.
- **Race wiring:** `race.runtime` passes `publication_adapter=_adapt_batch_for_shadow_with_drafts` to `NarrativeShadowConsumer` when `_narrative_shadow_enabled=True` (feat `bc26d4c` wraps `adapt_batch_for_shadow` + `SpeechDraftCache.observe_publication`). Parallel path: fanout → draft-caching adapter → ingress → mailbox → actor-owned `NarrativeRuntime.run()` with `realization_effect` + `tts_effect` + live library composition (`reduce_after_admit=False`); EventSubscription cutover (`95e6def`) removes commentary fanout subscription; full replace (`44dab2f`) sets `legacy_stream_handler=None` (no commentary mirror).
- **Tests:** `tests/test_narrative_shadow_adapter.py` (**4**). Related regression **225** passed locally. First implementation SHA `16c0e66`; actor run wiring `dfd5a8e`; subscription cutover `95e6def`; tts_effect wiring `c0f324c`; draft-cache wrapper `bc26d4c` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover.

### #284 NarrativeRuntime HTTP status mount lookup

- **HTTP mount (`events/narrative_runtime_http.py`):** `register_narrative_runtime_routes`, `handle_commentary_runtime_status`, `handle_commentary_runtime_decisions`, `handle_commentary_runtime_validate`, `handle_commentary_runtime_speak`, `attach_narrative_runtime`, `set_narrative_runtime`, `get_narrative_runtime`, `APP_NARRATIVE_RUNTIME`. `GET /api/commentary/runtime` projects `project_runtime_status(status)` as `commentary-runtime/2` subset. Additive `GET /api/commentary/runtime/decisions?limit=` projects `project_runtime_decisions(runtime.decisions(limit), ...)` — legacy `GET /api/commentary/decisions` unchanged ([§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup)). Public `POST /api/commentary/validate|speak` and runtime aliases share `handle_commentary_runtime_validate|speak` (offline validate + `try_manual_speak`; legacy CSRF/sequence-graph handlers removed; feat `f2c1f1b`) ([§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup)). `GET /api/commentary/assignments` is **not** registered — generic server 404 ([§ assignments route removal](#273-assignments-route-removal-slice-lookup)). Registered from `commentary/http.py` `register_commentary_routes` (additive to legacy `GET /api/commentary/status`). Provider resolution: `APP_NARRATIVE_RUNTIME` app key first, then process-level `get_narrative_runtime()` (race shadow cutover path). When neither is set, status/decisions handlers project a **disabled** library snapshot; validate stays offline; speak returns `component_unavailable` / 503. HTTP attach alone does not start the actor loop; race supervisor starts `run()` (feat `dfd5a8e`).
- **Exports / boundaries:** **not** exported from `events/__init__.py`. Does not import `commentary.consumer`, overlay, or live EventSubscription. Does not replace legacy `GET /api/commentary/status` (public validate/speak cut over at feat `f2c1f1b`). Does not activate live CommentaryConsumer cutover.
- **Tests:** `tests/test_narrative_runtime_http.py` (**16** = prior **14** + **2** public-path cutover parity rows) + `tests/test_commentary_http.py` (**9** = **7** cutover + **1** assignments-unregistered + **2** operator-page contract rows). Related regression **306** passed locally. First implementation SHA `f4d1725`; process attach extend `975d3e1`; shadow enabled `16c0e66`; actor run `dfd5a8e`; subscription cutover `95e6def`; realization_effect composition `bc26d4c`; decisions mount feat `51dc1d1`; validate/speak mount feat `65651bc`; ManualAdmissionLatch feat `ca0f2f6`; status_ready stubs feat `03c34b2`; components llm/tts stubs feat `3670502`; timeline session null stubs feat `f58c992`; live timeline session identity feat `ccd0697` on branch `cursor/narrative-runtime-284-matrix-cad3`. `API.md` table + dedicated sections updated in feat `f4d1725` / `51dc1d1` / `65651bc` / `ca0f2f6` / `03c34b2` / `3670502` / `f58c992` / `ccd0697`.
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop supervisor heartbeats landed feat `952cc1d`. Timeline identity + timeline session identity (null-or-live) + speech/language/components + bounded decisions ring + validate/speak thin slice + status_ready stub slice + components llm/tts (stubs + live residency feat `60565ae` + lastAttempt feat `19887aa`) + live detectors/facts (feat `d13d6bd`) + bounded `/health` commentary are [§ golden-health identity](#284-273-golden-health-identity-slice-lookup) · [§ timeline session identity](#284-273-timeline-session-identity-slice-lookup) · [§ golden-health speech](#284-273-golden-health-speech-slice-lookup) · [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup) · [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup) · [§ status_ready](#284-273-status-ready-slice-lookup) · [§ components llm/tts](#284-273-components-llm-tts-slice-lookup) · [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup). **#284 stays OPEN**.

### #284 #273 golden-health identity slice lookup

- **Reducer identity (`events/narrative_runtime.py`):** `RuntimeStatus` exposes `broadcast_epoch`, `stream_epoch`, `narrative_run_active`, `stream_active`, `stream_state`. Defaults before first admitted context: `0` / `0` / `false` / `null` / `unknown`. Planning `APPLY_CONTEXT_BATCH` applies timeline keys (`broadcastEpoch`, `streamEpoch`, `narrativeRunActive`, `obsState` or `streamState` + optional `streamActive`). `SHUTDOWN` sets `narrative_run_active=false`; **`stream_epoch` is retained**.
- **Ingress projector (`events/narrative_ingress.py`):** `project_runtime_status` maps identity onto `timeline.*` plus existing speech/queues/recovery/diagnostics. `project_commentary_health_component(status=None)` → `{status, reason}` for `GET /health` (disabled library default when `status` omitted). **Not** exported from `events/__init__.py`; health wiring is `server/api.py` only.
- **HTTP (`server/api.py` + `API.md`):** top-level `commentary: {status, reason}` on `GET /health` via `get_narrative_runtime()` when attached; otherwise disabled snapshot. Does **not** fail overall `/health` when commentary is disabled/degraded. Operator detail: `GET /api/commentary/runtime` (full timeline identity subset).
- **Goldens:** `tests/fixtures/commentary_runtime/status_identity_disabled.json` (disabled defaults + null session fields); `status_identity_after_context.json` — post-context timeline shape incl. live session identity (feat `ccd0697`; see [§ timeline session identity](#284-273-timeline-session-identity-slice-lookup)).
- **Tests:** `tests/test_narrative_ingress.py` identity rows (**3** new) + `tests/test_api.py` `/health` commentary assertion; related suite **198** (= prior **195** + **3**). Feat SHA `9362084` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** full #273 golden health schema; integrated loop service liveness; master cutover. **#284 stays OPEN** — no master PR.

### #284 #273 golden-health speech slice lookup

- **Reducer speech projection (`events/narrative_runtime.py`):** `RuntimeStatus` exposes `speech_source_kind`, `speech_utterance_id`, `speech_beat_id`, `speech_opportunity_id`, `speech_backend`, `speech_backend_generation`, `speech_dispatched_at_mono_ms`, `speech_accepted_at_mono_ms`, `speech_last_terminal`. `_begin_speech_projection` on manual speak (`source_kind=manual`) and realization commit (`source_kind=narrative`, `beatId` from `_realization`); `_clear_active_speech_projection` clears active fields but not `lastTerminal`. `PLAYBACK_ACCEPTED` (`committed`→`speaking`) sets `speech_accepted_at_mono_ms`. `SPEECH_COMPLETED` / `SPEECH_INTERRUPTED` / `SPEECH_FAILED` and `SPEECH_DEADLINE_ELAPSED` (from `stopping`) call `_retain_speech_terminal` — **`lastTerminal` survives lane return to `idle`**. Lane `state` in HTTP maps from actor lane bookkeeping (`idle|building|committed|speaking|stopping`).
- **Ingress projector (`events/narrative_ingress.py`):** `project_runtime_status` emits fixní `language: "en"`, full `speech` object, and bounded `components.{llm,tts,tape}` from `RuntimeStatus.component_health` / `tape_status` (llm/tts schema-complete stubs — see [§ components llm/tts](#284-273-components-llm-tts-slice-lookup); tape default `disabled`, zero drops). **Not** exported from `events/__init__.py`.
- **HTTP (`API.md` + `GET /api/commentary/runtime`):** example payload includes `language`, idle `speech` shape, and `components`; `/health` `commentary` remains bounded `{status, reason}` only ([§ golden-health identity](#284-273-golden-health-identity-slice-lookup)).
- **Golden:** `tests/fixtures/commentary_runtime/status_speech_idle.json` — disabled defaults for `language`, idle `speech`, bounded `components`.
- **Tests:** `tests/test_narrative_ingress.py` speech rows (**3**): expanded subset assertions, manual→playback→terminal `lastTerminal` retention, golden idle lock. Related suite **201** (= prior **198** + **3**). Feat SHA `93f9fb8` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover (loop.active liveness landed feat `c2e02d4`). Decisions thin slice is [§ golden-health decisions](#284-273-golden-health-decisions-slice-lookup); validate/speak thin slice is [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup); status_ready stub slice is [§ status_ready](#284-273-status-ready-slice-lookup); live detectors/facts is [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup). **#284 stays OPEN** — no master PR.

### #284 #273 golden-health decisions slice lookup

- **Projection helpers (`events/narrative_decision_projection.py`):** `build_runtime_decision_entry`, `project_runtime_decisions`. Pure library helpers for `commentary-runtime/2` decision rows (`selected` / `silence` / `replaced`). Maps `DirectorDecision` + candidates into HTTP row shape incl. `runnerUp`, `threshold`, `candidateOrder`. **Not** exported from `events/__init__.py`.
- **Reducer decision ring (`events/narrative_runtime.py`):** bounded deque `DECISION_CAPACITY=128`; every `_consult_director` appends via `build_runtime_decision_entry`. `NarrativeRuntime.decisions(limit)` returns newest-first rows (clamp 1–100 via projection; default 20).
- **HTTP (`events/narrative_runtime_http.py` + `API.md`):** additive `GET /api/commentary/runtime/decisions?limit=` — provider resolution matches status mount (`APP_NARRATIVE_RUNTIME` then `get_narrative_runtime()`). No provider → `{schemaVersion: commentary-runtime/2, runtime: false, decisions: []}`. Legacy `GET /api/commentary/decisions` (CommentaryDirector speak/skip log) unchanged. Does **not** start the actor loop.
- **Golden:** `tests/fixtures/commentary_runtime/decisions_selected.json` — locked selected row shape.
- **Tests:** `tests/test_narrative_ingress.py` decision rows (**3**) + `tests/test_narrative_runtime_http.py` decisions rows (**3**). Related suite **207** (= prior **200** + **6**). Feat SHA `51dc1d1` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop liveness + supervisor heartbeats landed (feat `c2e02d4` / `952cc1d`). Validate/speak thin slice landed — [§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup); status_ready stub slice landed — [§ status_ready](#284-273-status-ready-slice-lookup); live detectors/facts landed — [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup). **#284 stays OPEN** — no master PR.

### #284 #273 golden-health validate/speak slice lookup

- **Validate projection (`events/narrative_validate_projection.py`):** `project_validate_response` — offline `ValidateRequest`→`ValidateResponse` (`commentary-runtime/2`). Exact top-level keys only (`schemaVersion`/`text`/`beatId`/`evaluationAtMonoMs`/`actorBindings`/`factBindings`). `factBindings` parsed via `AtomicFact.from_dict` + FactRegistry (incomplete/unknown fields, unregistered predicates → `ContractViolation`/400). Alias hit order drives claim verdicts (`supported` / `unsupported` / `ambiguous`); issues incl. `actor_reversed`, `required_missing`, `unknown_entity`. Syntactically valid requests always return a body; `valid=false` when any issue has severity `error`. Does **not** read live runtime, roster, or Qwen. **Not** exported from `events/__init__.py`. AtomicFact reuse — [§ validate AtomicFact/registry](#273-validate-atomicfact-registry-slice-lookup).
- **Manual speak (`events/narrative_runtime.py`):** `ManualSpeakOutcome`, `NarrativeRuntime.try_manual_speak(text, *, request_id, now_ms)` — initial sync admit + reduce one `MANUAL_SPEAK_REQUEST` (superseded for actor path by [§ ManualAdmissionLatch](#284-273-manual-admission-latch-slice-lookup); do not call concurrently with `run()`).
- **HTTP (`events/narrative_runtime_http.py` + `commentary/http.py` + `API.md`):** public `POST /api/commentary/validate|speak` and runtime aliases share `handle_commentary_runtime_validate|speak` — offline validate (**200** even when `valid=false`; **400** malformed) + `try_manual_speak` speak (**202** / **409** / **422** / **503** incl. `admission_timeout`). Legacy CSRF + sequence-graph handlers removed; commentary test page posts `commentary-runtime/2` speak body (feat `f2c1f1b`).
- **Goldens:** `tests/fixtures/commentary_runtime/validate_request.json`, `validate_supported.json`, `validate_rejected.json`, `speak_request.json`, `speak_accepted.json`.
- **Tests:** `tests/test_narrative_ingress.py` validate rows (**7** = prior **3** thin-slice + **4** AtomicFact/registry on `cursor/validate-atomicfact-registry-273-cad3` — [§ validate AtomicFact/registry](#273-validate-atomicfact-registry-slice-lookup)) + `tests/test_narrative_runtime_http.py` validate/speak/cutover rows (**9** incl. **2** body/admittedState on `cursor/manual-speak-body-273-cad3`) + `tests/test_commentary_http.py` (**9** incl. **2** operator-page contract rows). Related suite **237** (= prior **228** + **9**). Thin slice feat SHA `65651bc`; public-path cutover feat SHA `f2c1f1b` on branch `cursor/narrative-runtime-284-matrix-cad3`. Speak body freeze — [§ manual speak body](#273-manual-speak-body-slice-lookup) (FF-merged feat `23d4546`). Operator-page fetch cutover is [§ dashboard versioned-contracts](#273-dashboard-versioned-contracts-slice-lookup) (slice 2; branch-only).
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop liveness + supervisor heartbeats landed (feat `c2e02d4` / `952cc1d`). Status_ready stub slice is [§ status_ready](#284-273-status-ready-slice-lookup); live detectors/facts is [§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup). **#284 stays OPEN** — no master PR. **#273 remainder still open.**

### #273 assignments route removal slice lookup

- **HTTP (`commentary/http.py` + `API.md`):** `GET /api/commentary/assignments` handler and route registration removed (#273 slice 1). Unregistered path returns the server's generic **404** — not `commentary-runtime/2` JSON and not a `gone` compatibility tombstone. Module docstring records the contract; `API.md` table row removed with explicit note under the commentary routes table.
- **Offline CLI (`commentary/assignments.py`):** `render_assignments()` **kept** — still exported from `commentary/__init__.py` for CLI/docs/content-db workflows; no HTTP mount.
- **Freeze authority:** [public-contracts § Removed endpoint](../../v2.0.0/public-contracts.md) already declares the route unregistered; this slice implements branch behavior to match.
- **Tests:** `tests/test_commentary_http.py` `test_assignments_route_unregistered_generic_404` (**1**) — route absent from router resources; GET returns generic 404 without tombstone body (`schemaVersion` / `gone` absent).
- **Branch-only on `codex/commentary-story-flow-spec`; no master PR.** **#273 remainder still open** (master cutover only — human kick). **#284 CLOSED.**

### #273 dashboard versioned-contracts slice lookup

- **Operator page (`web/commentary/index.html` + `GET /commentary`):** `#273` slice 2 — dashboard JavaScript fetches **only** versioned `commentary-runtime/2` public paths. Runtime status panel uses `GET /api/commentary/runtime` (summarized in-page; not legacy graph/settings from `GET /api/commentary/status`). Decision ring (“Proč ticho”) uses `GET /api/commentary/runtime/decisions?limit=20` (not legacy `GET /api/commentary/decisions`). Validate button posts `POST /api/commentary/validate` with frozen sample bindings. Server speak posts `POST /api/commentary/speak` with `{schemaVersion, language: "en", text}` + `X-Requested-With: irswitch`. Browser Web Speech remains local-only (CS option does not hit server speak).
- **Explicit removals from page HTML/JS:** no fetch to `/api/commentary/status`, `/api/commentary/decisions`, or `/api/commentary/assignments`. Legacy endpoints **stay registered** for other consumers and regression tests (`tests/test_commentary_http.py` still probes legacy status/decisions directly).
- **Authority:** [public-contracts § Removed endpoint](../../v2.0.0/public-contracts.md) — page consumes only v2 public endpoints; [API.md](../../../API.md) `GET /commentary` bullets updated for slice 2; branch delta [server.md](../domeny/server.md) § operator page.
- **Tests:** `tests/test_commentary_http.py` — `test_commentary_page_exposes_decision_panel` (**1**) asserts runtime paths present and legacy status/decisions absent from HTML; `test_commentary_page_uses_versioned_contracts_only` (**1**) locks required/banned path substrings. Suite total **9** passed locally on branch. **Not shipped on `master`.**
- **Still out of scope (issue OPEN):** master cutover only (human kick). HTTP handler cutover landed feat `f2c1f1b` ([§ golden-health validate/speak](#284-273-golden-health-validatespeak-slice-lookup)); assignments removal is [§ assignments route removal](#273-assignments-route-removal-slice-lookup). **#273 remainder still open.**


### #273 error/request golden freeze slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Fixtures | `tests/fixtures/commentary_runtime/error_*.json` (+ existing status/decisions/validate/speak request+response goldens) |
| Lock tests | `tests/test_commentary_runtime_goldens.py` (inventory + machine `api-goldens.json` parity + HTTP speak error body locks) |
| Machine source | `docs/v2.0.0/machine/api-goldens.json` `valid.error_*` |
| Scope | Branch-only; freezes public error bodies before further handler edits |



### #273 health commentary summary freeze slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Projector | `events/narrative_ingress.py` → `project_commentary_health_component` → `{status, reason}` only |
| HTTP | `GET /health` `commentary` field in `server/api.py` — never flips overall status alone |
| Goldens | `tests/fixtures/commentary_runtime/health_commentary_{disabled,ready,ready_history_incomplete,degraded}.json` |
| Lock tests | `tests/test_commentary_runtime_goldens.py` (machine `health_ready` parity + projector) + `tests/test_api.py` HTTP isolation |
| Scope | Branch-only freeze of bounded summary + failure semantics |



### #273 recorder/model/timeline/detector health projection freeze slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Projector | `project_runtime_status` components `llm` (model), `tape` (recorder), `detectors` + `timeline` |
| Capture-loss | `components.tape.status=unavailable` + `reason=capture_unavailable` |
| Disabled detectors | `components.detectors.disabled[]` sorted by `id`, reasons from freeze registry |
| Goldens | `status_health_projections_library.json`, `status_component_tape_capture_unavailable.json`, `status_component_detectors_disabled.json` |
| Tests | `tests/test_narrative_ingress.py` (#273 projection rows) |
| Scope | Branch-only; no master cutover |


### #273 tape drop/size/purpose-channel counters slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Writer | `commentary/tape_queue.py` cumulative `drop_counter_snapshot()`; `commentary/tape_writer.py` `runtime_status_snapshot()` (`size`, `drops`, `dropsByPriority`, `purposeCounts`, relative `path`) |
| Runtime | `NarrativeRuntime(..., tape_writer=)` → `RuntimeStatus` tape counter fields |
| Projector | `events/narrative_ingress.py` → `_tape_component_projection` on `components.tape` |
| Schema | `docs/v2.0.0/machine/api-contracts.schema.json` tape `{size, purposeCounts}` |
| Goldens | `status_component_tape_counters.json`; existing tape goldens extended with zero stubs |
| Tests | `tests/test_narrative_ingress.py` (+2 rows), `tests/test_narrative_tape_queue.py` cumulative drop row |
| Scope | Branch-only; atomic task **done** @ integration `606ac8f` (feat `aed3d1b` + import fix); per-`tape_channel` status projection bounds **landed** @ integration tip `b01f7a6` (feat `466c2f3`, docs `25c7204`, style `b01f7a6`; PR [#291](https://github.com/Buchtanen/ir-obs-switcher/pull/291) **MERGED**) — [§ byTapeChannel funnel bounds](#273-bytapechannel-funnel-bounds-slice-lookup) |


### #273 byTapeChannel funnel bounds slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Queue | `events/opportunity_queue.py` — `project_by_tape_channel_status` (omit all-zero rows, sort channel id, cap **128**); `tape_channel_status_counts()` maps internal `ChannelCounters` (`spoken→accepted`, `consumed→started`) then projects; pure `cohort_funnel_rates(counters)` for tooling (not HTTP JSON) |
| Ingress | `events/narrative_ingress.py` — `_by_tape_channel_projection` delegates to shared `project_by_tape_channel_status` |
| Cohort rates | `kickToAccepted`, `acceptedToQueued` (speakable accepted only), `selectedToStarted`; N/A → `null` not `0.0` |
| Goldens | `tests/fixtures/commentary_runtime/status_by_tape_channel.json`; added to `tests/test_commentary_runtime_goldens.py` `REQUIRED_FIXTURES` |
| Tests | `tests/test_narrative_ingress.py` (**3** rows: `test_project_runtime_status_by_tape_channel_follows_opportunity_counters`, `test_by_tape_channel_projection_filters_zeros_sorts_and_caps`, `test_cohort_funnel_rates_omit_non_applicable_stages`) |
| Evidence | feat SHA `466c2f3`; docs `25c7204`; style/integration tip `b01f7a6`; PR [#291](https://github.com/Buchtanen/ir-obs-switcher/pull/291) **MERGED** into `codex/commentary-story-flow-spec`; **no master PR** |
| Scope | Branch-only; atomic task **done** @ integration tip `b01f7a6` (feat `466c2f3`, docs `25c7204`, style `b01f7a6`; PR [#291](https://github.com/Buchtanen/ir-obs-switcher/pull/291) **MERGED**) |



### #273 decisions/queue-age slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Decisions | `events/narrative_decision_projection.py` — `build_terminal_decision_entry`; `source` distinguishes `event_opportunity` vs `story_successor`; `terminalReason` on expired TTL rows |
| Runtime | `events/narrative_runtime.py` — records `story_successor` director decisions; emits `expired_ttl` terminal decisions into bounded ring on opportunity expiry |
| Queue | `events/opportunity_queue.py` — aggregates live `expired`/`evicted` per channel; `OpportunityQueue.live_depth()` for status |
| Ingress | `events/narrative_ingress.py` — `_opportunities_projection` surfaces live `queues.opportunities` depth/expired/evicted/capacity |
| Goldens | `tests/fixtures/commentary_runtime/decisions_story_successor.json`, `decisions_expired_ttl.json`, `status_opportunities_queue.json`; added to `tests/test_commentary_runtime_goldens.py` `REQUIRED_FIXTURES` |
| Tests | `tests/test_narrative_ingress.py` (**3** rows: `test_project_runtime_decisions_story_successor_golden`, `test_build_terminal_decision_entry_expired_ttl_golden`, `test_project_runtime_status_opportunities_queue_follows_live_counts`) |
| Evidence | feat SHA `75e128d`; PR [#292](https://github.com/Buchtanen/ir-obs-switcher/pull/292) **MERGED** into `codex/commentary-story-flow-spec`; **no master PR** |
| Scope | Branch-only; atomic task **done** @ integration tip `75e128d`; **#273 remainder still open** (~~**Expose fixed EN, catalog hash, desired/effective config hashes, apply sequence and pending boundaries**~~ **DONE** @ `b751d70`; master cutover only — human kick) |


### #284 #273 ManualAdmissionLatch slice lookup

- **Latch (`events/narrative_manual_latch.py`):** `ManualAdmissionLatch` — one-shot rendezvous only (`pending | actor_claimed | caller_abandoned`); `ADMISSION_TIMEOUT_S=1.0`. Not a speech waiter, prepared-text queue, actor input, or replayed DTO. **Not** exported from `events/__init__.py`.
- **Runtime wiring (`events/narrative_runtime.py`):** `try_manual_speak` allocates latch per `requestId`, nonblocking-admits `MANUAL_SPEAK_REQUEST`, awaits resolution (default 1s; kwargs `timeout_s`, `reduce_inline`). When actor loop idle, sync inline reduce; when running, `_on_manual` claims latch before lane mutate and resolves `accepted` / `speech_busy` / `component_unavailable`. On timeout caller abandons latch → `admission_timeout`; abandoned latch stays registered so later reduce cannot speak (`ignored_stale_or_inapplicable` / `manual_abandoned`).
- **HTTP (`events/narrative_runtime_http.py` + `API.md`):** maps `ManualSpeakOutcome.admission_timeout` → **503** `admission_timeout`.
- **Golden:** `tests/fixtures/commentary_runtime/error_admission_timeout.json`.
- **Tests:** `tests/test_narrative_runtime.py` latch rows (**3**) + `tests/test_narrative_runtime_http.py` admission-timeout map row (**1**). Related suite **219** (= prior **215** + **4**). Feat SHA `ca0f2f6` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop liveness + supervisor heartbeats landed (feat `c2e02d4` / `952cc1d`). **#284 stays OPEN** — no master PR. **#273 remainder still open.**

### #284 #273 status_ready slice lookup

- **Ingress projector (`events/narrative_ingress.py`):** `project_runtime_status` emits `catalog`/`config`/`episodes`/`byTapeChannel` on `GET /api/commentary/runtime`. `catalog` — packaged `narrative-catalog/2` hash via `_packaged_catalog_projection` (`load_narrative_catalog().require_catalog().catalog_hash` with lru_cache fail-soft; const `eventIdentifierCount: 60`, `beatCount: 64`). `config` — live CONFIG_UPDATE ledger via `_config_projection` from `RuntimeStatus.config_ledger` (`desiredGeneration`, `desiredHash`, `effectiveHash`, `applySequence`, `pendingChanges`); invalid/cleared → `_unloaded_config_projection` (unloaded zeros). `episodes` — live counts via `_episodes_projection` from `RuntimeStatus.episode_counts` (injected `EpisodeRegistry.status_counts()` when composed); no registry → `_empty_episodes_projection`. `byTapeChannel` — live per-channel counters via `_by_tape_channel_projection` → shared `project_by_tape_channel_status` from `RuntimeStatus.by_tape_channel` (`OpportunityQueue.tape_channel_status_counts()` when composed: six keys per row; omit all-zero channels; sort by id; cap **128** — feat `466c2f3`); no queue/counters → `{}`. Cohort funnel rates are **not** status JSON — see `cohort_funnel_rates` in `events/opportunity_queue.py` ([§ byTapeChannel funnel bounds](#273-bytapechannel-funnel-bounds-slice-lookup)). `queues.opportunities` (depth 0, capacity `OPPORTUNITY_CAPACITY=128`, expired/evicted 0). `components.detectors` / `components.facts` disabled-library zeros in stub slice feat `03c34b2`; live FactView counts + detector `disabled` list landed separately feat `d13d6bd` ([§ components detectors/facts](#284-273-components-detectors-facts-slice-lookup)). **Not** exported from `events/__init__.py`.
- **Runtime inputs (`events/narrative_runtime.py`):** `RuntimeStatus` carries `config_ledger`, `episode_counts`, `by_tape_channel`; populated from cached CONFIG_UPDATE ledger, `_episode_counts_snapshot()`, `_by_tape_channel_snapshot()` when `EpisodeRegistry` / `OpportunityQueue` injected.
- **HTTP (`API.md` + `GET /api/commentary/runtime`):** disabled library snapshot uses fallbacks (unloaded config, empty episodes, `{}` byTapeChannel, detectors/facts zeros); attached runtime with injected registry/queue projects live catalog/config/episodes/byTapeChannel values; attached runtime after APPLY_CONTEXT projects live facts; optional `DetectorBank` projects live `detectors.disabled`. Full `StatusResponse` recovery/diagnostics additive extras remain deferred; llm `lastAttempt` landed feat `19887aa`; live detectors/facts landed feat `d13d6bd`.
- **Golden:** `tests/fixtures/commentary_runtime/status_ready_library.json` — locks disabled/unloaded subset (partial golden; not full status payload; stub slice feat `03c34b2`).
- **Tests:** `tests/test_narrative_ingress.py` status_ready golden row (**1**) + live wiring rows (**3**: config ledger, episode counts, byTapeChannel counters) + subset asserts in `test_project_runtime_status_emits_commentary_runtime_subset`. Related suite **228** (= prior **225** + **3**). Stub slice feat SHA `03c34b2`; live wiring feat SHA `bdb9633` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`). Ingress+http **40** (= prior **37** + **3**).
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop liveness + supervisor heartbeats landed (feat `c2e02d4` / `952cc1d`; live llm/tts residency projection landed feat `60565ae`; llm `lastAttempt` landed feat `19887aa`; live detectors/facts landed feat `d13d6bd`). **#284 stays OPEN** — no master PR. **#273 remainder still open.**

### #284 #273 components llm/tts slice lookup

- **Runtime status (`events/narrative_runtime.py`):** optional `NarrativeRuntime(llm_component=...)`; race passes warmed `LlmComponent` after `warmup_qwen_component`. `RuntimeStatus` adds `llm_attached`, `llm_generation`, `llm_model`, `llm_residency_evidence`, `llm_reason`, `llm_last_attempt`; `status()` syncs `component_health["llm"]` from component and copies `LlmComponent.last_attempt` when present. `LlmComponent.model` set by `warmup_qwen_component`.
- **Transport (`events/qwen_transport.py`):** `record_qwen_last_attempt` / `build_last_attempt` persist latest admitted Qwen attempt on `LlmComponent.last_attempt` via `RealizerService.try_start`/`finish` (warmup/authored ignored; feat `19887aa`).
- **Ingress projector (`events/narrative_ingress.py`):** `_llm_component_projection(status)` and `_tts_component_projection(status, ...)` in `project_runtime_status`. **Without attached component** (feat `3670502`): stub defaults — llm `generation=0`, `model="unconfigured"`, `residencyEvidence="not_requested"`, `lastAttempt=null`; tts speech-lane `backend`/`backendGeneration`; both `configGeneration` from CONFIG_UPDATE ledger `desiredGeneration` when present (else `0`). **With attached warmed component** (feat `60565ae`): live llm `generation=applied_generation`, `model` from component, `residencyEvidence` only `warmup_succeeded`|`not_requested` (failed warmup → `not_requested`, `status=unavailable`, `reason=component_unavailable`); tts unchanged speech-lane projection; **`lastAttempt`** `null` until first admitted Qwen completes, then `{requestId, outcome, ttfbMs, ttftMs, totalMs, reducerLagMs, terminalReason}` (`realization_timeout` → outcome `timed_out`; feat `19887aa`). **Live tts `voice` + `quarantinedGeneration`** (feat `17a84eb`): `_tts_voice_from_ledger` reads CONFIG_UPDATE ledger `effectiveValues`/`desiredValues` (`voice`, `commentary.tts.voice`); `quarantinedGeneration` mirrors `RuntimeStatus.speech_quarantined_generation` after speech stop-deadline timeout; cleared only when `COMPONENT_HEALTH_CHANGED` `tts` `ready` with `generation > quarantinedGeneration`. **Not** exported from `events/__init__.py`.
- **HTTP (`API.md` + `GET /api/commentary/runtime`):** disabled/unattached snapshot uses stub shapes; race-attached runtime projects live llm residency when warmup succeeded; `/health` `commentary` remains bounded `{status, reason}` only ([§ golden-health identity](#284-273-golden-health-identity-slice-lookup)).
- **Goldens:** `tests/fixtures/commentary_runtime/status_components_llm_tts.json` (llm/tts subset lock without attached component; feat `3670502`); `status_speech_idle.json` llm/tts shapes updated in same feat.
- **Tests:** `tests/test_narrative_ingress.py` llm/tts golden row (**1**) + live warmup (**1**) + failed warmup (**1**) + ledger `configGeneration` (**1**) + race wiring (**1**) + lastAttempt success/failed/timeout (**3**) + voice/quarantine (**3**). Related suite **268** (= prior **265** + **3** planningCycle/streamEpoch rows). Stub feat SHA `3670502`; live residency feat SHA `60565ae`; lastAttempt feat SHA `19887aa`; live voice/quarantine feat SHA `17a84eb` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289)).
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop supervisor heartbeats landed feat `952cc1d`. **#284 stays OPEN** — no master PR. **#273 remainder still open.**

### #284 #273 components detectors/facts slice lookup

- **Runtime status (`events/narrative_runtime.py`):** optional `NarrativeRuntime(detector_bank=...)`; `RuntimeStatus` adds `fact_view_revision`, `fact_active_count`, `fact_historical_summary_count`, `fact_capacity_evicted`, `fact_capacity_exhausted`, `detector_disabled`. Planning `APPLY_CONTEXT_BATCH` calls `_apply_context_projection` → `_ingest_fact_view_counts(fact_view)` (`viewRevision`, `len(facts[])`, `len(compactedSummaryRefs[])`, optional `historyComplete`). `_detector_disabled_snapshot()` reads `DetectorBank.disabled_for_status()` when bank injected.
- **DetectorBank (`events/detector_bank.py`):** `disabled_for_status()` returns sorted bounded `{id, reason}` rows (max **128**) from `disable_for_run` reasons stored in `_disabled_reasons` (default reason `required_capture_lost` when absent).
- **Ingress projector (`events/narrative_ingress.py`):** `components.facts` projects live counts plus capacity health: `status`/`reason` (`ready`/`null` | `degraded`/`fact_capacity_evicted` | `unavailable`/`fact_capacity_exhausted`); projected `historyComplete` is `history_complete and not fact_capacity_evicted`; `components.detectors` keeps `status=ready`, `reason=null`, projects `disabled` from `status.detector_disabled`. Without bank → `disabled: []`. Disabled library snapshot keeps zeros/true until first context (feat `03c34b2` golden unchanged). Capacity health detail: [§ fact-health continuation](#273-fact-health-continuation-slice-lookup). **Not** exported from `events/__init__.py`.
- **HTTP (`API.md` + `GET /api/commentary/runtime`):** disabled/uncontextualized snapshot uses stub zeros; after valid APPLY_CONTEXT + reduce, facts reflect live FactView counts and capacity health; with injected bank, `detectors.disabled` mirrors `disable_for_run` rows. `/health` `commentary` unchanged — fact capacity reasons are on `components.facts` only, not top-level `/health`.
- **Tests:** `tests/test_narrative_ingress.py` facts live after context (**1**) + detectors from bank (**1**) + empty without bank (**1**) — feat `d13d6bd`. Capacity health **+3** rows on branch `cursor/fact-health-273-cad3` ([§ fact-health](#273-fact-health-continuation-slice-lookup)). Related suite **249** (= prior **246** + **3** counts); **252** with fact-health (+ **3**).
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop supervisor heartbeats landed feat `952cc1d`. **#284 CLOSED**. **#273 remainder still open** (fact-health landed on feature branch; integration merge pending).

### #273 fact-health continuation slice lookup

- **Runtime status (`events/narrative_runtime.py`):** `RuntimeStatus` adds `fact_capacity_evicted`, `fact_capacity_exhausted`. `_ingest_fact_view_counts`: FactView `historyComplete=false` latches eviction and keeps `history_complete=false` for the run; publishable FactView (`facts[]` list) clears exhaustion only. **`note_fact_capacity(*diagnostics)`** — upstream FactLedger hook; FactView cannot carry diagnostics (frozen field set). `"fact_capacity_exhausted"` also latches eviction. **`narrative_run_opened`** (timeline transition) clears both latches and resets `history_complete=true` before ingesting that batch's FactView.
- **Ingress projector (`events/narrative_ingress.py`):** `project_runtime_status` maps latches to `components.facts.status`/`reason` and forces `historyComplete=false` while eviction latched.
- **Recovery semantics (frozen `public-contracts.md`):** eviction latched → `degraded`/`fact_capacity_evicted`; exhaustion latched → `unavailable`/`fact_capacity_exhausted`; publishable view clears exhaustion → `unavailable`→`degraded`; latches survive run close; **`ready`/`null`** only after new narrative run open with lossless FactView (`historyComplete=true`). **Not** exported from `events/__init__.py`.
- **HTTP (`API.md` + `GET /api/commentary/runtime`):** `components.facts` exposes health; top-level `/health` `commentary` unchanged.
- **Tests:** `tests/test_narrative_ingress.py` — `test_project_runtime_status_facts_degraded_after_capacity_eviction`, `test_project_runtime_status_facts_unavailable_while_capacity_exhausted`, `test_project_runtime_status_facts_ready_only_on_new_lossless_run` (**3**). Related suite **252** (= prior **249** + **3**). Branch `cursor/fact-health-273-cad3` → base `codex/commentary-story-flow-spec`; feat SHA **pending commit**.
- **Docs impact:** `API.md`, `docs/dokumentace/domeny/events.md`, `docs/dokumentace/domeny/server.md`, this file, `docs/v2.0.0/implementation-handover.md`. `CONFIG.md` / `README.md` unchanged (no INI/CLI delta).

### #273 manual speak body slice lookup

- **HTTP parser (`events/narrative_runtime_http.py`):** `_SPEAK_BODY_KEYS = {schemaVersion, text, language}`. `_parse_manual_speak_body` rejects any other top-level keys (**400** `invalid_request`), wrong `schemaVersion` or non-`en` `language` (**400** `invalid_request`), and invalid `text` — must be normalized Unicode (no collapsed whitespace), length 1–400, no control characters (**422** `validation_failed`). Does **not** accept legacy overrides (`force`, backend/voice keys, etc.).
- **Speak handler:** `handle_commentary_runtime_speak` → `NarrativeRuntime.try_manual_speak` after body parse. On **202**, response keys are exactly `{schemaVersion, accepted, requestId, admittedState}` with `admittedState` const **`committed`** after atomic dispatch (lane `committed`). Public `POST /api/commentary/speak` and `/api/commentary/runtime/speak` share this handler (cutover feat `f2c1f1b`). Operator page already posts `{schemaVersion, language: "en", text}` — [§ dashboard versioned-contracts](#273-dashboard-versioned-contracts-slice-lookup).
- **Authority:** `API.md` `POST /api/commentary/runtime/speak` request/response table; golden `tests/fixtures/commentary_runtime/speak_request.json` (three keys only) and `speak_accepted.json` (`admittedState: committed`).
- **Tests:** `tests/test_narrative_runtime_http.py` — `test_runtime_speak_rejects_unknown_body_fields` (**400** + lane stays idle), `test_runtime_speak_accepted_admitted_state_is_committed` (**202** shape + `admittedState` + lane `committed`). Suite **18** http rows locally. Branch `cursor/manual-speak-body-273-cad3` → base `codex/commentary-story-flow-spec`; feat SHA **pending commit**; **not** on integration tip yet.
- **Docs impact:** `API.md` (already updated on branch), `docs/dokumentace/domeny/events.md`, `docs/dokumentace/domeny/server.md`, this file, `docs/v2.0.0/implementation-handover.md`. `CONFIG.md` / `README.md` unchanged (no INI/CLI delta).


### #273 validate AtomicFact/registry slice lookup

- **Validate projection (`events/narrative_validate_projection.py`):** `_parse_fact_bindings` now calls `AtomicFact.from_dict` (exact `atomic-fact/2` field set + FactRegistry predicate/attribute/scalar checks). Incomplete rows, unknown fields, and unregistered predicates raise `ContractViolation` → HTTP **400**. `project_validate_response` also freezes exact top-level ValidateRequest keys (`schemaVersion`/`text`/`beatId`/`evaluationAtMonoMs`/`actorBindings`/`factBindings`); unknown/missing keys → **400**. Semantic claim checks still run only after bindings parse.
- **Versioned write bodies:** validate + speak both require `schemaVersion: commentary-runtime/2` with exact key sets (speak freeze already landed — [§ manual speak body](#273-manual-speak-body-slice-lookup)).
- **Authority:** `API.md` `POST /api/commentary/runtime/validate`; golden `tests/fixtures/commentary_runtime/validate_request.json` (full AtomicFact row); design-freeze checkbox on #273.
- **Tests:** `tests/test_narrative_ingress.py` — incomplete AtomicFact, unknown fact field, unregistered predicate, unknown request field (**4**). Existing supported/reversed/malformed goldens still pass (**7** validate rows total). Branch `cursor/validate-atomicfact-registry-273-cad3` → base `codex/commentary-story-flow-spec`; feat SHA `abcbebc`; docs `55875c7`.
- **Docs impact:** `API.md`, `docs/dokumentace/domeny/events.md`, `docs/dokumentace/domeny/server.md`, this file, `docs/v2.0.0/implementation-handover.md`. `CONFIG.md` / `README.md` unchanged (no INI/CLI delta).



### #273 public-contracts status goldens slice lookup

- **Fixtures (`tests/fixtures/commentary_runtime/`):** exact machine rows `status_ready.json` and `status_unknown_invalid_plan.json` (from `docs/v2.0.0/machine/api-goldens.json`); fragment `status_component_facts_evicted.json` for bounded `components.facts.reason=fact_capacity_evicted`.
- **Pins:** null session identity + invalid `sessionPlan` + top-level `reason=obs_state_unknown`; episode `retainedCurrentCapacity`/`resolvedCapacity`; facts capacity eviction reason registry ID.
- **Tests:** `tests/test_commentary_runtime_goldens.py` — REQUIRED_FIXTURES + machine parity for the two StatusResponse rows; `tests/test_narrative_ingress.py` — facts eviction projection loads the fragment golden.
- **Authority:** `docs/v2.0.0/public-contracts.md` StatusResponse examples + `machine/api-goldens.json` `valid[id=status_ready|status_unknown_invalid_plan]`.
- **Branch:** `cursor/public-contracts-goldens-273-cad3` → base `codex/commentary-story-flow-spec`; feat SHA `7e65cf1`.
- **Docs impact:** this file, `docs/dokumentace/domeny/events.md`, `docs/v2.0.0/implementation-handover.md`. `API.md` / `CONFIG.md` unchanged (fixtures only; HTTP shapes already documented).



### #273 transport error HTTP goldens slice lookup

- **Tests (`tests/test_commentary_runtime_goldens.py`):** HTTP exact-body goldens for `error_invalid_json` (validate non-JSON → 400), `error_invalid_request` (validate non-object JSON → 400), `error_validation_failed` (speak empty text → 422). Fixtures already existed; no handler edits.
- **Prior:** speak runtime errors (`mailbox_overloaded` / `admission_timeout` / `speech_busy` / `component_unavailable`) + `/health` commentary HTTP goldens already wired.
- **Still fixture-only (no handler emission):** `error_forbidden`, `error_not_found`.
- **Branch:** `cursor/error-http-goldens-273-cad3` → base `codex/commentary-story-flow-spec`; feat SHA `f19330e`.
- **Docs impact:** this file, `docs/dokumentace/domeny/server.md` (one-line), handover. `API.md` / `CONFIG.md` unchanged (error codes already documented).









### #273 final docs/config close-out slice lookup

- **Operator docs:** `API.md` `GET /commentary` cadence bullet; `domeny/server.md` page table row; `domeny/events.md` byTapeChannel operator visibility; `COMMENTARY_ENGINE.md` observability section.
- **Config:** `CONFIG.md` `[commentary.tape]` already documents INFO/WARN independence; `config/config.example.ini` adds the same non-coupling comment above `[commentary.tape]`.
- **Branch:** `cursor/final-docs-273-cad3`; feat SHA `f613064`.
- **Docs impact:** this file, API/CONFIG/example/COMMENTARY_ENGINE/domeny, handover. Code unchanged.

### #274 race-outcome closeout lookup

- **Modules:** family map + verifier pairs + `legacy_v2_shadow_compare` + `race_outcome_activation_evidence.py`.
- **Evidence:** self-contained creatable policies; per-family verifier counts + shadow latency; fail-soft observation; legacy disposition for `OVERTAKEN` / `BATTLE_OVERTAKE`.
- **Docs:** `race-outcome-migration.md` closeout; `COMMENTARY_ENGINE.md` notes private harness (not graph_runtime); CONFIG/API unchanged.
- **Tests:** `tests/test_race_outcome_activation_evidence.py` (**3**) plus prior family/verifier/shadow suites.
- **Branch:** `cursor/race-outcome-closeout-274-cad3`.

### #275 timing-family map slice 1 lookup

- **Module:** `src/irswitch/contracts/timing_family_map.py` — closed inventory for `LAP_COMPLETE`, `SECTOR_SPLIT`, `SECTOR_BEST`.
- **Helpers:** `timing_family_rows()`, `migration_status_by_wire_id()`, `lap_complete_is_not_race_finish()`, `row_for_wire_id()`, `rows_by_migration_status()`.
- **Status:** all `migration_status=legacy`; no `FAMILY_ROUTE` flip; no machine hash rewrite; no live `v2` speech.
- **AC:** completed lap stays distinct from race finish (`lap_sf` / `timing.lap.completed` ≠ `session.finish` / `FINISH`).
- **Tests:** `tests/test_timing_family_map.py`.
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/timing-family-map-275-cad3` (FF'd).

### #275 timing-family map slice 2 lookup

- **Module:** `src/irswitch/contracts/timing_family_map.py` — extends inventory with `PERSONAL_BEST`, `GAIN_FOUND`, `TIME_LOST`.
- **Helpers:** prior Slice 1 helpers + `gain_and_loss_polarities_are_distinct()`.
- **Status:** all six wires `migration_status=legacy`; no `FAMILY_ROUTE` flip; no machine hash rewrite; no live `v2` speech.
- **AC locks:** lap ≠ race finish; gain ≠ loss polarities under `pace_delta`.
- **Tests:** `tests/test_timing_family_map.py` (**11**).
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/timing-pb-gain-lost-275-cad3`.







### #275 timing-family map slice 3 lookup

- **Module:** `src/irswitch/contracts/timing_family_map.py` — adds `HOT_LAP`, `PROJECTED_LAP`, `INVALID_LAP` (keeps Slice 1–2 wires).
- **Helpers:** prior helpers + `invalid_lap_scope_is_explicit()`; `INVALID_LAP_SESSION_MODES={PRACTICE,QUALIFYING}`.
- **Status:** all nine wires `migration_status=legacy`; no `FAMILY_ROUTE` flip; no machine hash rewrite; no live `v2` speech.
- **AC locks:** lap ≠ race finish; gain ≠ loss; invalid-lap scope explicit (not RACE).
- **Tests:** `tests/test_timing_family_map.py` (**14**).
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/timing-quali-invalid-275-cad3`.


### #275 timing-family map slice 4 lookup

- **Module:** `src/irswitch/contracts/timing_family_map.py` — adds `SESSION_INTRO_PRACTICE` / `SESSION_INTRO_QUALIFY` / `SESSION_INTRO_RACE` / `QUALI_RECAP`.
- **Helpers:** `session_stage_order_is_monotonic()`, `inherited_facts_use_active_lineage_only()`; `SESSION_STAGE_ORDER`; `SESSION_RECAP_WIRE_IDS`.
- **Status:** all 13 wires `migration_status=legacy`; no `FAMILY_ROUTE` flip; no machine hash rewrite; no live `v2` speech.
- **AC locks:** prior locks + inherited facts require active lineage only.
- **Tests:** `tests/test_timing_family_map.py` (**13**).
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/timing-session-recaps-275-cad3`.


### #275 timing-family map slice 5 lookup

- **Module:** `src/irswitch/contracts/timing_family_map.py` — curates `en_pattern_ids` / `en_claim_surfaces` / `en_forbidden_tokens` / `tts_slot_formats` for all 13 wires.
- **Helper:** `en_patterns_and_tts_slots_are_curated()`.
- **Status:** all wires still `migration_status=legacy`; no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech.
- **Tests:** `tests/test_timing_family_map.py` (**17**).
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/timing-en-patterns-275-cad3`.

### #275 timing-family map slice 6 lookup

- **Module:** `src/irswitch/contracts/timing_family_replay_cases.py` (+ map) — closed restart/rewind replay cases for all 13 timing wires.
- **Helper:** `restart_rewind_replay_cases_are_complete()`; `cases_for_wire_id()`.
- **Status:** all wires still `migration_status=legacy`; no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech.
- **Legacy disposition:** entire timing inventory remains legacy pending activation/fail-soft evidence.
- **Tests:** `tests/test_timing_family_replay_cases.py` + `tests/test_timing_family_map.py` (**24** combined).
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/timing-replay-cases-275-cad3`.


### #275 timing-family map slice 7 lookup

- **Module:** `src/irswitch/contracts/timing_family_closeout_evidence.py` — per-wire coverage, replay counts, route/latency, fail-soft.
- **Helper:** `timing_family_closeout_evidence_is_complete()`; `remaining_legacy_disposition()`.
- **Status:** all wires still `migration_status=legacy`; no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech.
- **Tests:** `tests/test_timing_family_closeout_evidence.py` (+ map/replay; **28** combined).
- **Docs:** [timing-family-migration.md](../../v2.0.0/timing-family-migration.md); CONFIG/API/COMMENTARY_ENGINE still deferred until activation.
- **Branch:** `cursor/timing-closeout-evidence-275-cad3`.


### #275 timing-family map slice 8 lookup

- **Modules:** `events/legacy_v2_shadow_compare.py` (`FAMILY_ROUTE["timing"]=shadow`) + `contracts/timing_family_map.py` (`migration_status=shadow`).
- **Routing:** timing inventory wires map to `lap` / `timing` / `session` before incident/unknown traps.
- **Status:** observational shadow only; no live `v2` speech; no CONFIG/API keys.
- **Docs:** COMMENTARY_ENGINE.md Wave G / #275 section; CONFIG.md/API.md unchanged.
- **Tests:** timing map + closeout + shadow compare routing (**focused suite**).
- **Branch:** `cursor/timing-shadow-activate-275-cad3`.


### #276 ops-family map slice 1 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` — closed pit cycle inventory (`PIT_ENTRY`…`PIT_OUTCOME`).
- **Helpers:** `ops_family_rows()`, `row_for_wire_id()`, `rows_by_migration_status()`, `migration_status_by_wire_id()`, `pit_cycle_phase_order_is_monotonic()`, `pit_cycle_stories_have_explicit_terminals()`.
- **Status:** all pit wires `migration_status=legacy`; no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech.
- **Tests:** `tests/test_ops_family_map.py` (pit rows; full suite **16** after slice 5).
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/ops-family-map-276-cad3`.


### #276 ops-family map slice 2 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` — incident/aftermath/recovery inventory (`INCIDENT`, `INCIDENT_AFTERMATH`, `BACK_UNDER_WAY`) appended to pit wires in `OPS_WIRE_IDS`.
- **Phase order:** `event → aftermath → recovery` (`INCIDENT_CYCLE_PHASE_ORDER`).
- **Terminals:** only `BACK_UNDER_WAY` carries `terminal_reasons`; `INCIDENT` and `INCIDENT_AFTERMATH` are non-terminal openers/updates.
- **Branch beats:** `INCIDENT` primary `incident.off_track`; registry branch `incident.off_track`, `incident.unclassified` (`INCIDENT_BRANCH_BEAT_IDS`, `INCIDENT_PRIMARY_BEAT_ID`).
- **Emitters:** `IncidentEmitter` (`irswitch.events.incident`) for `INCIDENT`; `IncidentAftermathFsm` (`irswitch.race.aftermath`) for aftermath/recovery.
- **Adapters:** `incident_race_event_to_envelope` (`irswitch.events.adapters.exception_extra`) for `INCIDENT`; FSM direct for `INCIDENT_AFTERMATH` / `BACK_UNDER_WAY`.
- **Helpers:** `incident_cycle_phase_order_is_monotonic()`, `incident_stories_have_explicit_terminals()`, `incident_branch_beats_are_documented()`.
- **Status:** all incident wires `migration_status=legacy`; no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech.
- **Tests:** `tests/test_ops_family_map.py` (**12** after slice 2; full suite **16** after slice 5).
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/ops-incident-inventory-276-cad3`.


### #276 ops-family map slice 3 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` — `SESSION_FLAG` inventory appended to pit + incident wires in `OPS_WIRE_IDS` (**10** after slice 3; **13** after slice 4).
- **Wire:** `SESSION_FLAG` (`migration_status=legacy`, scope `flag_control`).
- **Branch beats:** primary `session.flag.yellow`; registry branch `session.flag.yellow`, `session.flag.green`, `session.checkered` (`SESSION_FLAG_BRANCH_BEAT_IDS`, `SESSION_FLAG_PRIMARY_BEAT_ID`).
- **Policy / tape / family:** `critical` / 45s; tape `race.control.flag`; realization family `session.flag`.
- **Emitter / adapter:** `irswitch.race.flags:SessionFlagFsm` (FSM direct).
- **Notes lock:** checkered branch ≠ hero finish / session wrap; unknown flag evidence not invented as yellow/green/checkered; start lights ignored.
- **Helper:** `session_flag_branch_beats_are_documented()`.
- **Status:** no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech; CONFIG/API unchanged.
- **Follow-on:** Slice 4 inventories `SESSION_CHECKERED` / `FINISH` / `SESSION_WRAP` as separate wires (flag checkered *branch* stays here).
- **Tests:** `tests/test_ops_family_map.py` (**13** after slice 3; full suite **16** after slice 5).
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/ops-flag-inventory-276-cad3`.


### #276 ops-family map slice 4 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` — checkered / hero finish / session wrap inventory appended in `OPS_CLOSEOUT_WIRE_IDS` (`OPS_WIRE_IDS` **13** = 6 pit + 3 incident + 1 flag + 3 closeout).
- **Wires (observational `shadow`):**
  - `SESSION_CHECKERED` — beat `session.checkered`; family `session.flag`; scope `session_checkered`; tape `race.control.flag`; policy critical/45s; emitter `irswitch.events.lifecycle_edges:LifecycleTriggerBank`.
  - `FINISH` — beat `session.hero_finish`; family `session.finish`; scope `hero_finish`; tape `race.session.finish`; critical/45s; same LifecycleTriggerBank.
  - `SESSION_WRAP` — beats `session.wrap.practice|qualifying|race` (primary practice); family `session.wrap`; scope `session_wrap`; tape `session.lifecycle`; result/30s; emitter `irswitch.race.narrative:StreamNarrativeFsm`.
- **Helpers:** `session_wrap_branch_beats_are_documented()`, `closeout_stories_are_separated()`.
- **Separation AC:** distinct scopes + families; `FINISH` tape ≠ checkered; wrap tape ≠ `FINISH`; notes cross-reference; `SESSION_FLAG` still owns flag checkered *branch* separately from `SESSION_CHECKERED` wire.
- **Status:** no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech; CONFIG/API unchanged.
- **Follow-on:** Slice 5 locks unknown/tow/teleport outcome taxonomy on the same 13 wires.
- **Tests:** `tests/test_ops_family_map.py` (**15** after slice 4; full suite **16** after slice 5).
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/ops-finish-separation-276-cad3`.


### #276 ops-family map slice 5 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` — unknown / tow / teleport outcome contract on existing ops inventory (no new freeze wires; `OPS_WIRE_IDS` still **13**).
- **Taxonomy constants:**
  - `OPS_UNKNOWN_OUTCOME_REASON_IDS` — `unknown_delta_explicit`, `unknown_exit_explicit`, `unknown_motion_explicit`, `unknown_flag_explicit`, `unknown_checkered_explicit`, `unknown_finish_explicit`, `unknown_wrap_explicit`.
  - `OPS_TOW_OUTCOME_REASON_IDS` — `hero_towing`, `tow_keeps_stalled`, `tow_blocks_recovery`.
  - `OPS_TELEPORT_OUTCOME_REASON_IDS` — `hero_teleport`, `esc_teleport`, `teleport_invalidates_motion`.
- **Locks:** every ops wire invalidates on `hero_teleport`; every terminal wire includes an `unknown_*_explicit` reason (`PIT_EXIT` now includes `unknown_exit_explicit`); `INCIDENT_AFTERMATH` / `BACK_UNDER_WAY` encode tow (+ recovery teleport) invalidation; notes forbid invention.
- **Helper:** `unknown_tow_teleport_outcomes_are_defined()`.
- **Status:** all wires still `migration_status=legacy`; no machine hash rewrite; no `FAMILY_ROUTE` flip; no live `v2` speech; CONFIG/API unchanged.
- **Deferred still:** EN patterns + adversarial tests; shadow activation.
- **Tests:** `tests/test_ops_family_map.py` (**16** total).
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/ops-unknown-tow-teleport-276-cad3`.



### #276 ops-family map slice 6 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` — curated EN pattern ids / claim surfaces / forbidden tokens / TTS slots on all 13 ops wires (still `legacy`; no new freeze wires).
- **Helper:** `en_patterns_and_tts_slots_are_curated()` (+ closeout/pit/flag/incident adversarial locks).
- **Tests:** `tests/test_ops_family_map.py` (**22** total).
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged.
- **Branch:** `cursor/ops-en-patterns-276-cad3`.



### #276 ops-family map slice 7 lookup

- **Module:** `src/irswitch/contracts/ops_family_map.py` + `ops_family_activation_evidence.py` — observational shadow for all 13 ops wires.
- **Route:** `FAMILY_ROUTE["pit"]` / `["incident"]` → `shadow` (session already shadow).
- **Helper:** `ops_family_activation_evidence_is_complete()`.
- **Tests:** `tests/test_ops_family_map.py` + `tests/test_ops_family_activation_evidence.py`.
- **Docs:** [ops-family-migration.md](../../v2.0.0/ops-family-migration.md); CONFIG/API unchanged; COMMENTARY_ENGINE notes observational harness.
- **Branch:** `cursor/ops-shadow-activation-276-cad3`.


### #273 INFO/WARN + channel cadence slice lookup

- **Dashboard (`src/irswitch/web/commentary/index.html`):** `summarizeByTapeChannel` renders `byTapeChannel` kick/accepted/queued/selected/started/expired; optional `components.tape` drops/size.
- **INFO/WARN lock:** `CONFIG.md` `[commentary.tape]` states tape volume ≠ `app.log_level`; `tests/test_narrative_tape_writer.py` caplog asserts no INFO/WARN from tape modules under full submit load.
- **Tests:** `test_commentary_page_surfaces_by_tape_channel_cadence`; tape writer quietness.
- **Branch:** `cursor/info-warn-cadence-273-cad3`; feat SHA `7e65cf1`.
- **Docs impact:** this file, `API.md`, `CONFIG.md`, handover. No handler changes.

### #273 bounds/preflight HTTP verification slice lookup

- **HTTP matrix (`tests/test_narrative_runtime_http.py`):** oversized Content-Length + non-JSON Content-Type → `invalid_request`; speak text>400 / non-string → `validation_failed`; bad schemaVersion / non-en language / validate unknown field → `invalid_request`; decisions `?limit` clamps; GET status tape `capture_unavailable`; mixed pending boundaries (value-free); LLM preflight pending=`starting` and failed=`unavailable`+`component_unavailable`.
- **No handler behavior change** — exercises existing transport + projection seams through public mount.
- **Branch:** `cursor/bounds-preflight-verify-273-cad3`; feat SHA `e6ee7b8`.
- **Docs impact:** this file, handover. API.md/CONFIG unchanged (behavior already contracted).

### #273 golden coverage close-out slice lookup

- **Write transport (`events/narrative_runtime_http.py`):** loopback peer + `X-Requested-With: irswitch` → `forbidden`/403; non-JSON content-type / body >64KiB → `invalid_request`/400 before parse.
- **HTTP goldens:** `error_forbidden` (missing CSRF); `validate_rejected` exact body; `speak_accepted` with normalized `requestId`; `error_not_found` reserved (machine parity only — assignments stays generic 404).
- **Tests:** CSRF headers on write posts; `tests/test_commentary_runtime_goldens.py` (+4 rows).
- **Branch:** `cursor/golden-coverage-273-cad3`; feat SHA `dc0db7b`.
- **Docs impact:** this file, `API.md` (transport + not_found note), handover. CONFIG unchanged.


### #284 #273 timeline session identity slice lookup

- **Reducer (`events/narrative_runtime.py`):** `RuntimeStatus` carries `session_plan`, `session_ref`, `occurrence_id`, `lineage_id`, `stage` (all nullable). On planning `APPLY_CONTEXT_BATCH`, `_session_identity_from_timeline(timeline)` extracts identity from the context timeline. **All-or-none:** incomplete/invalid set → all nulls (also clears previously live values). `sessionPlan` built from timeline `sessionPlan` object when valid, else from `sessionPlanRevision` + stages through current stage (`practice`|`qualifying`|`race`). **Not** exported from `events/__init__.py`.
- **Ingress projector (`events/narrative_ingress.py`):** `_timeline_session_identity(status)` in `project_runtime_status` projects live values or all-or-none null stubs. Satisfies `session_identity_all_or_none`. **Not** exported from `events/__init__.py`.
- **HTTP (`API.md` + `GET /api/commentary/runtime`):** idle/disabled/incomplete context → null session fields; after valid APPLY_CONTEXT → live session identity on `timeline`. `/health` `commentary` remains bounded `{status, reason}` only ([§ golden-health identity](#284-273-golden-health-identity-slice-lookup)). `schemaVersion` remains `commentary-runtime/2`; additive under existing route — no new HTTP paths.
- **Goldens:** `tests/fixtures/commentary_runtime/status_timeline_session_null.json` (idle null subset; feat `f58c992`); `status_identity_disabled.json` (disabled nulls); `status_identity_after_context.json` (live identity after APPLY_CONTEXT; feat `ccd0697`).
- **Tests:** `tests/test_narrative_ingress.py` timeline session rows (**3** = null golden + live-after-context golden + all-or-none clear). Ingress+http **37** (= prior **34** + **3**). Related suite **225** (= prior **222** + **3**). Null stub feat SHA `f58c992`; live wiring feat SHA `ccd0697` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289) → base `codex/commentary-story-flow-spec`).
- **Still out of scope (issue OPEN):** master cutover only (human kick). Loop supervisor heartbeats landed feat `952cc1d`. **#284 stays OPEN** — no master PR. **#273 remainder still open.**

### #284 NarrativeTtsBridge lookup

- **Bridge (`events/narrative_tts_bridge.py`):** `build_tts_effect(sink, locale=...) → EffectWorker`. NarrativeRuntime-owned TTS effect (#284). Enqueues `CommentaryUtterance` onto the process `ProcessTtsSink` (or `speak_text` when sink absent); returns `PLAYBACK_ACCEPTED` then `SPEECH_COMPLETED` (`sapi` backend in callback payload). **Not** exported from `events/__init__.py`.
- **Race wiring (`race/runtime.py`):** `NarrativeRuntime(mailbox=..., tts_effect=build_tts_effect(self.commentary_consumer.director.sink, locale=...))` (feat `c0f324c`). Speech ownership moved off CommentaryConsumer; CommentaryConsumer supervisor remains with `idle_speech_enabled=False` under cutover (feat `1a5e651`). Shadow `legacy_stream_handler=None` under cutover (feat `44dab2f`) — no stream mirror into `CommentaryConsumer`.
- **Runtime token text (`events/narrative_runtime.py`):** manual speak and `REALIZATION_SUCCEEDED` commit attach `text` on the utterance token for bridge playback.
- **Tests:** `tests/test_narrative_tts_bridge.py` (**3**). Related regression **268** passed locally. First implementation SHA `c0f324c` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover.

### #284 NarrativeTapeBridge lookup

- **Bridge (`events/narrative_tape_bridge.py`):** `build_tape_flush_effect(writer: NarrativeTapeWriter) → EffectWorker`. Wraps `commentary.tape_writer.NarrativeTapeWriter.aclose` as an owned cancellable shutdown flush (#284). Fail-soft on writer exceptions (timeout path reports degraded health separately via runtime). **Not** exported from `events/__init__.py`.
- **Runtime wiring (`events/narrative_runtime.py`):** `NarrativeRuntime(..., tape_effect=, shutdown_flush_timeout_s=2.0)`; `SHUTDOWN` emits `effect:flush_tape` when `tape_effect` present; `apply_effects` starts owned `_tape_task` via `_run_tape_flush`; `effect:cancel_tape` cancels; flush timeout fail-soft — tries `NarrativeCommand.tape_health(... status=degraded)`; if admit rejected (ingress closed by SHUTDOWN) sets local `_tape_status = "degraded"`; `wait_effects_idle` includes tape task; `tape_task_active()` helper (feat `fed99d1d2095301c7771250a8e1097cade784439`).
- **Race wiring:** wired feat `fc6e394` — live `NarrativeTapeWriter` under journal dir when narrative shadow enabled; stop/cancel admits `SHUTDOWN` for owned flush. Record-submit from detectors still deferred.
- **Tests:** `tests/test_narrative_runtime.py` tape-flush rows (**3**: shutdown flush runs; timeout fail-soft; cancel drops in-flight flush). Related regression **265** (= prior **262** + **3**) passed locally. First implementation SHA `fed99d1d2095301c7771250a8e1097cade784439` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover; live detector→NarrativeTapeWriter record submit path. **#284 stays OPEN** — no master PR.

### #284 NarrativeRealizationBridge lookup

- **Bridge (`events/narrative_realization_bridge.py`):** `SpeechDraftCache`, `SpeechDraft` (`source`: `authored|qwen|template|fallback`; optional `verify_frame: VerifyFrame`), `resolve_authored_beat_id`, `realize_authored_speech` → `(text, VerifyFrame) | None`, `realize_authored_text`, `template_speech` → `(text, VerifyFrame)`, `realize_qwen_text`, `warmup_qwen_component`, `draft_from_event`, `build_realization_effect(cache, prefer_authored=True, allow_qwen=False, qwen_service=None, llm_component=None) → EffectWorker`. Stashes verify frame via `narrative_verify_frame.stash_live_verify_frame` before `REALIZATION_SUCCEEDED` when authored/template path produced a frame. Resolution order: authored (#267 `AuthoredPack`) → optional #269 Qwen (when `allow_qwen` and `LlmComponent.qwen_ready`) → shadow draft / event-kind template fallback. Transport failure does **not** invent authored fallback inside Qwen; bridge may still template after miss. Observes shadow `AdaptedPublication` events → speakable drafts; returns `REALIZATION_SUCCEEDED` with text/hashes (verify-free payload) for `tts_effect` commit. **Not** exported from `events/__init__.py`.
- **Runtime wiring (`events/narrative_runtime.py`):** `_dispatch_plan` attaches `beatId` on the realization token from director/opportunity/episode selection (feat `44b37f6`).
- **Race wiring (`race/runtime.py`):** `_speech_draft_cache = SpeechDraftCache()`; `_adapt_batch_for_shadow_with_drafts` wraps `adapt_batch_for_shadow` + `cache.observe_publication`; `_narrative_qwen_enabled=True` (feat `ddc3b80`; optional hook feat `edd0ad6`); constructs `RealizerService(StdlibTransport())` + `LlmComponent`, calls `warmup_qwen_component(..., generation=1, timeout_ms=500)` (soft-fail closed #269 preflight; missing Ollama leaves component not-ready); `NarrativeRuntime(..., realization_effect=build_realization_effect(cache, prefer_authored=True, allow_qwen=self._narrative_qwen_enabled, qwen_service=..., llm_component=...), ...)` (feat `44b37f6` authored-first; optional Qwen feat `edd0ad6`; enable+warmup feat `ddc3b80`; prior template-only path feat `bc26d4c`). Live path: shadow adapt → draft cache → context admit → plan (`beatId`) → authored → optional Qwen (when `qwen_ready`) → template `realization_effect` → `tts_effect`. No INI key.
- **Tests:** `tests/test_narrative_realization_bridge.py` (**5** incl. verify-frame unit rows feat `a1ba998`) + `tests/test_narrative_authored_realization.py` (**7**) + `tests/test_narrative_qwen_realization.py` (**6**, `FakeTransport`) + `tests/test_narrative_qwen_warmup.py` (**4**, `FakeTransport` unit; race uses live `StdlibTransport` soft-fail). Related regression **315** passed locally. Template-only SHA `bc26d4c`; authored-pack live realization SHA `44b37f6`; optional Qwen path SHA `edd0ad6`; Qwen enable+warmup SHA `ddc3b80`; live verify-frame attachment SHA `a1ba998` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** full #273 golden health; integrated loop liveness; master cutover. Optional Qwen hook + enable+warmup detail is [§ optional Qwen realization](#284-optional-qwen-realization-lookup).

### #284 optional Qwen realization lookup

- **Bridge hook (`events/narrative_realization_bridge.py`):** `realize_qwen_text(...)` attempts one #269 `RealizerService.try_start` / `finish` cycle when `LlmComponent.qwen_ready`; never falls back to authored inside transport. `warmup_qwen_component(component, transport, *, generation=1, model=..., endpoint=..., timeout_ms=500) -> bool` runs #269 preflight warmup (soft-fail closed; not exported from `events/__init__.py`). `build_realization_effect(..., allow_qwen=, qwen_service=, llm_component=)` gates the Qwen slot between authored and draft/template fallback.
- **Race wiring (`race/runtime.py`):** `_narrative_qwen_enabled=True` (feat `ddc3b80`; prior default-off hook feat `edd0ad6`). Constructs `RealizerService(StdlibTransport())` + `LlmComponent()`, calls `warmup_qwen_component(..., generation=1, timeout_ms=500)` at startup — missing Ollama fails closed (`component_unavailable`); authored/template realization still works when not ready; passes `allow_qwen=self._narrative_qwen_enabled` into `build_realization_effect`. No INI key in this slice.
- **Exports / boundaries:** **not** exported from `events/__init__.py` (`warmup_qwen_component`, `realize_qwen_text`, `build_realization_effect` live in bridge module only). Uses #269 `RealizerService`, `LlmComponent`, `StdlibTransport` / `FakeTransport`.
- **Tests:** `tests/test_narrative_qwen_realization.py` (**6**, `FakeTransport`) + `tests/test_narrative_qwen_warmup.py` (**4**, `FakeTransport` unit; race uses live `StdlibTransport` soft-fail). Related regression **198** (= prior **190** + `tests/test_narrative_command_journal.py` **5**) passed locally. Optional hook SHA `edd0ad6`; enable+warmup SHA `ddc3b80` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** full #273 golden health schema; integrated loop service liveness; master cutover.


### #284 reducer replay lookup

- **Harness (`events/narrative_reducer_replay.py`):** `COMMAND_JOURNAL_SCHEMA`, `ReducerTrace`, `ReducerTraceStep`, `command_from_dict(payload)` (rebuilds `APPLY_CONTEXT_BATCH`, deadline tokens, `REALIZATION_SUCCEEDED` / `REALIZATION_FAILED`, `SHUTDOWN`), `append_command_journal_row(path, reducer_sequence=, command=)`, `write_command_journal(path, trace)`, `read_commands_from_journal(path, *, runtime_factory=)`, `replay_command_journal(path, *, mailbox_factory=, runtime_factory=)`, `capture_reducer_trace(commands, *, runtime_factory=)`, `replay_reducer_trace(trace, *, runtime_factory=)`, `traces_equivalent(a, b)` (ignores volatile mono clocks via `_STATUS_FINGERPRINT_VOLATILE`: `loop_last_reduce_mono_ms`, `speech_dispatched_at_mono_ms`, `speech_accepted_at_mono_ms`), `ReducerTrace.to_tape_rows()`. Optional `runtime_factory` builds a pre-seeded `NarrativeRuntime` (e.g. `StoryDirector` + `seed_director_for_test`) so journal replay reproduces `director_selected` and committed lane when a recorded realization command is supplied. Deterministic admit+drain fingerprint for #284 AC "Replay of recorded reducer_sequence reproduces state and decisions". Command journal NDJSON (`narrative-command-journal/1`) reconstructs `NarrativeCommand` tuples from file for harness replay. **Not** exported from `events/__init__.py`.
- **Live race wiring (`events/narrative_runtime.py` + `race/runtime.py`):** optional `NarrativeRuntime(command_journal_path=)`; `_append_command_journal` on each `reduce_next` (fail-soft; journal errors never fail reduce). Race passes `journal_dir / "narrative-command-journal.ndjson"` where `journal_dir` is overlay tape directory, else `recordings_dir`, else `recordings` (feat `b0f7646`). Full write/read/replay helpers stay library-side.
- **Tests:** `tests/test_narrative_reducer_replay.py` (**5**) + `tests/test_narrative_command_journal.py` (**9**); combined **14** passed (= prior **12** + **2** replay-closure rows). Related regression **306** passed locally. Reducer-trace harness SHA `1f509b8`; command journal file→command SHA `2a555df`; volatile fingerprint + race append SHA `b0f7646`; replay-closure SHA `b86a336`; actor-transition model-tests SHA `fe70f2a`; health/API reason-code schema SHA `cffaab1`; live verify-frame attachment SHA `a1ba998` on branch `cursor/narrative-runtime-284-matrix-cad3` (PR [#289](https://github.com/Buchtanen/ir-obs-switcher/pull/289)). Detail: [§ replay closure](#284-replay-closure-slice-2026-09-10) · [§ actor-transition model-tests](#284-actor-transition-model-tests-slice-2026-09-10) · [§ health/API reason-code schema](#284-healthapi-reason-code-schema-slice-2026-09-10).
- **Still out of scope (issue OPEN):** full #273 golden health; integrated loop liveness; master cutover; deeper tape-run multi-file product wiring beyond live command journal append.

### #284 NarrativeDirectorBridge lookup

- **Bridge (`events/narrative_director_bridge.py`):** `DirectorSnapshot`, `build_director_snapshot`, `candidate_from_event`, `planning_impulse_for_lane`. Builds deterministic `DirectorWorld` + `DirectorCandidate` tuple from an `APPLY_CONTEXT_BATCH` so `NarrativeRuntime._consult_director` calls `StoryDirector.evaluate` instead of skipping when `_director_world` is unset. Maps each `NarrativeEvent` to an `event_opportunity` candidate (urgency/policy from phase/delivery, gates from fact_ids/confidence, `CandidateOrder` from reducer sequence or `source_order`). Idle lane impulse=`event`; building lane impulse=`accepted_event` (replacement path with optional incumbent score/urgency). **Not** exported from `events/__init__.py`.
- **Runtime wiring (`events/narrative_runtime.py`):** on planning `APPLY_CONTEXT_BATCH`, `_refresh_director_from_live` calls `build_director_snapshot` unless `_director_manual_seed` (set by test helper `seed_director_for_test`). Effect `director_live_seeded` on refresh; `_consult_director` then runs `evaluate` and may `director_silence` plan dispatch.
- **Tests:** `tests/test_narrative_director_bridge.py` (**8**). Related regression **225** passed locally. First implementation SHA `79a7966` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover.

### #284 shadow fanout cutover lookup

- **Cutover path (#284):** fanout `EventSubscription` → `_adapt_batch_for_shadow_with_drafts` (draft cache) → `NarrativeShadowConsumer` (`legacy_stream_handler=None`, admit only, `reduce_after_admit=False` in race; feat `44dab2f`) → `NarrativeIngress.admit_context_publication` → shared `NarrativeMailbox` → actor-owned `NarrativeRuntime.run()` with `_refresh_director_from_live` → `_consult_director` (`director_live_seeded`) → `_dispatch_plan` (attaches `beatId` on realization token) → authored-first `realization_effect=build_realization_effect(cache, prefer_authored=True, allow_qwen=...)` → `tts_effect=build_tts_effect(...)`, live `StoryDirector`/`OpportunityQueue`/`EpisodeRegistry`/`FreshnessGate` composition via `WorkerSupervisor("narrative_runtime", _run_narrative_runtime_actor)`. EventSubscription cutover (`95e6def`): commentary has no fanout subscription; speech via `realization_effect` → `tts_effect` (authored-pack feat `44b37f6`; prior template path `bc26d4c` / tts `c0f324c`; director seed `79a7966`). Qwen enabled with soft-fail warmup (`_narrative_qwen_enabled=True`; `warmup_qwen_component(..., generation=1, timeout_ms=500)` feat `ddc3b80`; optional hook feat `edd0ad6`; authored/template when not ready).
- **Live batch adapter (`events/narrative_shadow_adapter.py`):** `adapt_batch_for_shadow` — observation-only synthetic timeline/fact_view from `FrozenAcceptedEventBatch`; see [§ NarrativeShadowAdapter](#284-narrative-shadow-adapter-lookup).
- **Runtime identity fix (`events/narrative_runtime.py`):** `mailbox if mailbox is not None else NarrativeMailbox()` — empty injected mailbox stays shared with ingress (prior `mailbox or NarrativeMailbox()` wrongly replaced falsy empty mailbox).
- **Shadow consumer (`events/narrative_shadow_consumer.py`):** `runtime=` + injectable `publication_adapter`; default `reduce_after_admit=True` drains via `reduce_next()` after each accepted publication (effect `shadow_reduced`); race sets `reduce_after_admit=False` when actor owns drain.
- **Actor supervisor (`race/runtime.py`):** `_run_narrative_runtime_actor` re-enables if `stopped|disabled|stopping`, then `await runtime.run()`; spawned in live + N12 replay loops alongside shadow consumer supervisor.
- **Process status attach (`events/narrative_runtime_http.py`):** `set_narrative_runtime` / `get_narrative_runtime` feed `GET /api/commentary/runtime` when `APP_NARRATIVE_RUNTIME` is absent.
- **Race wiring (`race/runtime.py`):** `_narrative_shadow_enabled=True` (human kick, feat `16c0e66`; actor run feat `dfd5a8e`; EventSubscription cutover feat `95e6def`; tts_effect feat `c0f324c`; realization_effect composition feat `bc26d4c`; director seed feat `79a7966`; authored-pack live realization feat `44b37f6`): one shared mailbox, `SpeechDraftCache`, `NarrativeRuntime(mailbox=..., realization_effect=build_realization_effect(cache, prefer_authored=True), tts_effect=build_tts_effect(...), story_director=StoryDirector(), opportunity_queue=..., episode_registry=..., freshness_gate=..., semantic_verifier=SemanticVerifier(), exposure_store=ExposureStore())`, `runtime.enable()`, `set_narrative_runtime(runtime)`, `_narrative_subscription_cutover=True` → `_commentary_subscription=None`, `NarrativeShadowConsumer(..., runtime=runtime, publication_adapter=_adapt_batch_for_shadow_with_drafts, reduce_after_admit=False, legacy_stream_handler=None)`, dual supervisors; `_drain_consumer_queues` waits for shadow subscription depth and `mailbox_depth == 0` (tolerates None commentary subscription). No INI key.
- **Tests:** `tests/test_narrative_fanout_cutover.py` (**8**: empty-mailbox identity, shadow reduce without `run()`, admit-only without runtime, HTTP process attach, race actor-run wiring guard, async actor-drain with `reduce_after_admit=False`, subscription cutover wiring, `test_shadow_without_legacy_handler_skips_session_reset_and_config`) + `tests/test_narrative_shadow_adapter.py` (**4**) + `tests/test_narrative_tts_bridge.py` (**3**) + `tests/test_narrative_realization_bridge.py` (**3**) + `tests/test_narrative_director_bridge.py` (**8**) + `tests/test_narrative_authored_realization.py` (**7**) + `tests/test_commentary_idle_speech_cutover.py` (**4**) + `tests/test_narrative_qwen_realization.py` (**6**) + `tests/test_narrative_qwen_warmup.py` (**4**). Related regression **225** passed locally. Reduce+status attach SHA `975d3e1`; enabled adapter wiring SHA `16c0e66`; actor-run activation SHA `dfd5a8e`; EventSubscription cutover SHA `95e6def`; tts_effect SHA `c0f324c`; realization_effect composition SHA `bc26d4c`; director seed SHA `79a7966`; authored-pack live realization SHA `44b37f6`; idle-lane speech cutover SHA `1a5e651`; optional Qwen realization path SHA `edd0ad6`; Qwen enable+warmup SHA `ddc3b80` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** full #273 golden health; integrated loop liveness; master cutover, INI/product config for the shadow flag.

### #284 CommentaryConsumer EventSubscription cutover lookup

- **Race cutover (`race/runtime.py`):** `_narrative_subscription_cutover = True` (human kick, feat `95e6def`). When cutover: `_commentary_subscription = None` — commentary no longer subscribes to fanout `"commentary"`. `CommentaryConsumer(..., idle_speech_enabled=False)` (feat `1a5e651`) + `WorkerSupervisor("commentary_consumer", ...)` still spawned for TTS sink/status/filler only. `_drain_consumer_queues` tolerates None commentary subscription (skips commentary queue depth wait). Fanout cutover test asserts `idle_speech_enabled=False`.
- **Full replace (`race/runtime.py` + `events/narrative_shadow_consumer.py`, feat `44dab2f`):** `NarrativeShadowConsumer(..., legacy_stream_handler=None)` — removed `_mirror_lifecycle_without_speech`. SessionReset/ConfigUpdate/batches no longer mirror into `CommentaryConsumer`; sole stream ingress is shadow admit → `NarrativeMailbox`. Optional `legacy_stream_handler` still supported for tests (`test_shadow_legacy_stream_handler_mirrors_before_admit`).
- **CommentaryConsumer idle path (`commentary/consumer.py`):** `subscription` may be `None`. `idle_speech_enabled: bool = True` (feat `1a5e651`): when False, `run()` skips `_idle_tick` and `_idle_tick` returns before `director.tick`/filler. Run loop idle-only when no subscription (`asyncio.wait_for` timeout path). `latest_context` property returns subscription context or mirrored fallback when handler was used.
- **Exports / boundaries:** hard-coded flags only — no INI/product config. Speech ownership on `NarrativeRuntime.tts_effect` (feat `c0f324c`); `CommentaryConsumer` TTS sink/status/filler only under cutover (`idle_speech_enabled=False`, `_commentary_subscription=None`).
- **Tests:** `tests/test_narrative_fanout_cutover.py` (**8** includes `test_race_shadow_cutover_wires_actor_run_and_subscription_cutover`, `test_shadow_without_legacy_handler_skips_session_reset_and_config`, `test_shadow_legacy_stream_handler_mirrors_before_admit`); `tests/test_commentary_idle_speech_cutover.py` (**4**); related subset **165** passed locally. Subscription cutover SHA `95e6def`; full replace SHA `44dab2f`; idle-lane speech cutover SHA `1a5e651`; tts_effect SHA `c0f324c`; realization_effect composition SHA `bc26d4c` on branch `cursor/narrative-runtime-284-matrix-cad3`. See also [§ full replace](#284-eventsubscription-full-replace-slice-2026-09-10) · [§ idle-lane speech cutover](#284-commentary-idle-speech-cutover-lookup).
- **Still out of scope (issue OPEN):** master cutover.


### #284 CommentaryConsumer idle-lane speech cutover lookup

- **Consumer flag (`commentary/consumer.py`):** `idle_speech_enabled: bool = True` (default preserves legacy idle/filler behavior). When False: `run()` skips `_idle_tick`; `_idle_tick` returns before `director.tick`/filler.
- **Race wiring (`race/runtime.py`):** under narrative cutover constructs `CommentaryConsumer(..., idle_speech_enabled=False)` (feat `1a5e651`; comment notes idle speech disabled). Supervisor still spawned for TTS sink/status/filler only (no stream mirror after feat `44dab2f`).
- **Tests:** `tests/test_commentary_idle_speech_cutover.py` (**4**). Fanout cutover asserts `idle_speech_enabled=False`. Related regression **225** passed locally. First implementation SHA `1a5e651` on branch `cursor/narrative-runtime-284-matrix-cad3`.
- **Still out of scope (issue OPEN):** master cutover. EventSubscription cutover is [§ CommentaryConsumer EventSubscription cutover](#284-commentary-subscription-cutover-lookup); shadow consumer is [§ NarrativeShadowConsumer](#284-narrative-shadow-consumer-lookup).

Live DetectorBank / DirectEdgeBank / LifecycleTriggerBank / ClosingDetector / PressureDetector / TwoFrontDetector / SilenceClock / BeatPlanner / SpeechLane / RealizationCatalog / AuthoredRealizer / PromptCompiler / RealizerService / CorpusEvaluator remain **library-only** until #284 live-wiring AC closes and later issues land. **#263 ExposureStore** is live-composed on the #284 race path for recording (`exposure_store=ExposureStore()`; `NarrativeRuntime._record_exposure` sole-writes on `PLAYBACK_ACCEPTED`; feat `c6ffbe3`). **#283 OpportunityQueue**, **#262 StoryDirector**, **#265 FreshnessGate**, and **#270 SemanticVerifier** are live-composed on the race path; standalone library APIs otherwise unchanged.

## Index drift note

[docs/dokumentace/README.md](../README.md) mirrors the master lookup table. Rows that link to `domeny/*.md`, `architektura.md`, `stav.md`, or `mapa-souboru.md` **404 on this branch**. For v2 narrative modules, use this page and `docs/v2.0.0/` instead of grepping `src/` or inventing shipped domain pages.

### #284 loop liveness slice lookup

- **Feat `c2e02d4`:** `RuntimeStatus.loop_active` mirrors `NarrativeRuntime.run()` ownership (`_run_active`); `project_runtime_status` emits additive `loop.active`. Library `enable()` without `run()` stays `false`.
- **Feat `952cc1d`:** `RuntimeStatus.loop_last_reduce_mono_ms` / `loop_reduce_count` advance on each `reduce_next()`; `loop_supervisors` from `attach_supervisor_heartbeat(name, provider)` (`WorkerSupervisor.status_snapshot` shape: `{running, restarts, lastError}`). Race attaches `narrativeRuntime` + `narrativeShadow` in `race/runtime.py`. `project_runtime_status` emits `loop.{active, lastReduceMonoMs, reduceCount, supervisors}`; library without attach → `supervisors: {}`.
- **Tests:** `tests/test_narrative_ingress.py` inactive + async active rows + loop heartbeat after reduce + attached supervisors + race-source wiring guard; HTTP disabled subset asserts full idle `loop` shape (`active=false`, `reduceCount=0`, `lastReduceMonoMs=null`, `supervisors={}`). Related **268** (= prior **265** + **3** planningCycle/streamEpoch rows across runtime slice).
- **Still out of scope:** master cutover only (human kick). **#284 stays OPEN** — no master PR. **#273 remainder still open.**



### #273 fixed-EN/config-pending-boundaries slice lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Ingress | `events/narrative_ingress.py` — `_pending_changes_projection` value-free `{key,boundary,desiredGeneration}`, sort by key, cap **128**, fail-closed unload |
| Status | fixed `language=en`; packaged `catalog.hash`; live `desiredHash`/`effectiveHash`/`applySequence` |
| Goldens | `tests/fixtures/commentary_runtime/status_config_pending_boundaries.json`; `REQUIRED_FIXTURES` |
| Evidence | feat SHA `b751d70`; prior mypy tip `d0f3863`; n12 shadow-cutover test fix `4a5c57b`; tip `b751d70`; PR [#294](https://github.com/Buchtanen/ir-obs-switcher/pull/294) **FF-merged**; **no master PR** |
| Scope | Branch-only; atomic task **done**; #273 main atomic list complete — remaining open AC/design-freeze items only |



### #273 status-identity verify lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Evidence tip | `86b5b0f` (no new feat SHA — verify-only) |
| Timeline | `broadcastEpoch`, retained `streamEpoch`, required `narrativeRunActive`; OBS `streamActive` independent |
| Mailbox | fixed capacity in status; no public INI capacity key (`CONFIG.md`) |
| Goldens | `status_identity_disabled.json`, `status_identity_after_context.json` |
| Tests | 162 related passed (`identity`/`streamActive`/`mailbox_capacity`/`broadcastEpoch`/`narrative_run` filter) |
| Checkboxes | Status identity addition **all three flipped** |
| Scope | Branch-only verify; **no master PR** |



### #273 TTS quarantine + tape drop health lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| Runtime | `speech_quarantine_reason` + pending start/stop timeout induction on speech deadline |
| Ingress | `components.tts.reason` + force unavailable while quarantined; tape drops → `degraded`/`tape_queue_drop` |
| Goldens | `status_component_tts_quarantine_timeout.json`; tape counters golden updated |
| Evidence | feat `13ab3d5`; tip `13ab3d5`; PR [#295](https://github.com/Buchtanen/ir-obs-switcher/pull/295) FF-merged; **no master PR** |
| Checkbox | Public-liveness TTS/tape health **flipped** |



### #273 session-plan continuation verify lookup

| | |
| --- | --- |
| Issue | [#273](https://github.com/Buchtanen/ir-obs-switcher/issues/273) |
| SessionPlan | timeline identity goldens + live APPLY_CONTEXT projection |
| Components | llm/tts generations + reasons; TTS quarantine; tape dropsByPriority |
| Public enums | `status_stopped.json`; `error_mailbox_overloaded.json`; `error_admission_timeout.json` |
| Decisions/validate | `candidateOrder`; `actorBindings` / `evaluationAtMonoMs` |
| Evidence | tip `7d5ca50` (stopped golden); prior TTS/tape feat `13ab3d5`; **no master PR** |
| Checkboxes | Public/session-plan continuation **all three flipped** |

### #277 context-family map slice 6 lookup

- **Module:** `src/irswitch/contracts/context_family_map.py` — prior inventory + EN-only pattern curation.
- **EN contract:** audited language `en`; legacy disposition `reject_unreviewed_not_migrate`; **17** beats / **68** enabled pattern cards.
- **Forced filler:** removed — `generic_forced_filler_is_removed()` + silence path.
- **Helpers:** `context_en_content_is_curated()`, `generic_forced_filler_is_removed()`.
- **Tests:** `tests/test_context_family_map.py` (**18**).
- **Docs:** [context-family-migration.md](../../v2.0.0/context-family-migration.md); CONFIG/API/COMMENTARY_ENGINE unchanged.
- **Branch:** `cursor/context-en-curation-277-cad3`.
- **Guardrails:** no machine hash rewrite; no `FAMILY_ROUTE` flip; no live v2 speech.


### #277 context-family map slice 7 lookup

- **Issue:** [#277](https://github.com/Buchtanen/ir-obs-switcher/issues/277) **CLOSED** — Slice 7 inventory shadow on integration tip.
- **Module:** `src/irswitch/contracts/context_family_map.py` + `context_family_activation_evidence.py` — inventory `migration_status=shadow` for all 10 wires; readiness + evidence helpers; **`FAMILY_ROUTE` unchanged** (`bio` stays `legacy`; no weather/filler/context key).
- **Wires:** same 10 as Slice 6 + impulse `LONG_SILENCE_ELAPSED` (not a freeze wire).
- **Helpers:** `context_family_shadow_readiness_is_complete()`, `context_family_activation_evidence()`, `context_family_activation_evidence_is_complete()`, `remaining_legacy_disposition()`.
- **Tests:** `tests/test_context_family_map.py` + `tests/test_context_family_activation_evidence.py` (**21**).
- **Docs:** [context-family-migration.md](../../v2.0.0/context-family-migration.md); **CONFIG.md / API.md unchanged**; COMMENTARY_ENGINE observational note only.
- **Branch:** `cursor/context-shadow-activation-277-cad3` (merged to tip).
- **Out of scope:** live v2 speech, `FAMILY_ROUTE` flip, frozen `machine/*` hash rewrite.

### #278 vertical-slice fixtures slice 1 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 1 offline machine-fixture pytest consumer (**open**; issue remains open until live §24.9 slices land).
- **Machine freeze:** `docs/v2.0.0/machine/vertical-slice-fixtures.json` (**44** scenarios F01–F44, **248** expectations, **14** boundary calculations), `vertical-slice-mutations.json` (**16** fail-closed mutations), builder `docs/v2.0.0/machine/build_vertical_slice_fixtures.py`.
- **Prose spec:** [vertical-slice-fixtures.md](../../v2.0.0/vertical-slice-fixtures.md).
- **Acceptance status:** [vertical-slice-acceptance.md](../../v2.0.0/vertical-slice-acceptance.md).
- **Pytest consumer:** [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) (**5**) — re-runs builder `validate_all` / canonical equality; gap inventory **6/44** named unit-test touchpoints, **38** unwired for later runtime slices.
- **Branch:** `cursor/vertical-slice-fixtures-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice expiry runtime slice 2 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 2 offline expiry runtime drivers for **F08** (speaking critical / no prepared queue), **F15** (fact-only invalidation), **F24** (half-open TTL + mailbox skip) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 2](../../v2.0.0/vertical-slice-acceptance.md#slice-2--f08f15f24-expiry-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_expiry_runtime.py`](../../../tests/test_vertical_slice_expiry_runtime.py) (**6**) — re-runs frozen machine projection for F08/F15/F24 plus `OpportunityQueue` + `NarrativeRuntime` drivers; gap inventory **9/44** wired (**35** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 1 prerequisite:** [§ slice 1 lookup](#278-vertical-slice-fixtures-slice-1-lookup) on `cursor/vertical-slice-fixtures-278-cad3`.
- **Branch:** `cursor/vertical-slice-expiry-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice transition runtime slice 3 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 3 offline transition runtime drivers for **F02** (canonical P0>Q0>R0 inheritance), **F03** (Race→Qualifying rewind), **F04** (confirmed same-session restart) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 3](../../v2.0.0/vertical-slice-acceptance.md#slice-3--f02f03f04-transition-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_transition_runtime.py`](../../../tests/test_vertical_slice_transition_runtime.py) (**6**) — re-runs frozen machine projection for F02/F03/F04 plus `StreamTimeline` + `FactLedger` + `SpeechLane` + `FreshnessGate` drivers; gap inventory **12/44** wired (**32** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 2 prerequisite:** [§ slice 2 lookup](#278-vertical-slice-expiry-runtime-slice-2-lookup) on `cursor/vertical-slice-expiry-278-cad3`.
- **Branch:** `cursor/vertical-slice-transition-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice scoring runtime slice 4 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 4 offline director scoring drivers for **F05** (first pursuit / controlled open score), **F06** (related continuation preference), **F07** (inclusive switch margin) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 4](../../v2.0.0/vertical-slice-acceptance.md#slice-4--f05f06f07-director-scoring-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_scoring_runtime.py`](../../../tests/test_vertical_slice_scoring_runtime.py) (**7**) — re-runs frozen machine projection for F05/F06/F07 plus `StoryDirector` scoring/switch drivers; gap inventory **15/44** wired (**29** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 3 prerequisite:** [§ slice 3 lookup](#278-vertical-slice-transition-runtime-slice-3-lookup) on `cursor/vertical-slice-transition-278-cad3`.
- **Branch:** `cursor/vertical-slice-scoring-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice silence runtime slice 5 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 5 offline stream + silence drivers for **F01** (stream before session), **F10** (long-silence filler threshold), **F17** (lobby stream-scope filler) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 5](../../v2.0.0/vertical-slice-acceptance.md#slice-5--f01f10f17-stream--silence-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_silence_runtime.py`](../../../tests/test_vertical_slice_silence_runtime.py) (**6**) — re-runs frozen machine projection for F01/F10/F17 plus `StreamTimeline` + `SilenceClock` + `StoryDirector` + `evaluate_filler` drivers; gap inventory **18/44** wired (**26** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 4 prerequisite:** [§ slice 4 lookup](#278-vertical-slice-scoring-runtime-slice-4-lookup) on `cursor/vertical-slice-scoring-278-cad3`.
- **Branch:** `cursor/vertical-slice-silence-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice policy runtime slice 6 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 6 offline director policy drivers for **F23** (fatigue / order / story cap one formula), **F37** (switch policy vs urgency sort / filler) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 6](../../v2.0.0/vertical-slice-acceptance.md#slice-6--f23f37-director-policy-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_policy_runtime.py`](../../../tests/test_vertical_slice_policy_runtime.py) (**4**) — re-runs frozen machine projection for F23/F37 plus `ExposureStore` half-life + `StoryDirector` order/cap/switch drivers; gap inventory **20/44** wired (**24** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 5 prerequisite:** [§ slice 5 lookup](#278-vertical-slice-silence-runtime-slice-5-lookup) on `cursor/vertical-slice-silence-278-cad3`.
- **Branch:** `cursor/vertical-slice-policy-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice partition silence runtime slice 7 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 7 offline partition + silence-origin drivers for **F21** (lossless 64/64/2 context partition), **F42** (one silence origin across opening/busy/inactive) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 7](../../v2.0.0/vertical-slice-acceptance.md#slice-7--f21f42-partition--silence-origin-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_partition_silence_runtime.py`](../../../tests/test_vertical_slice_partition_silence_runtime.py) (**4**) — re-runs frozen machine projection for F21/F42 plus `partition_context_batches` + `SilenceClock` drivers; gap inventory **22/44** wired (**22** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 6 prerequisite:** [§ slice 6 lookup](#278-vertical-slice-policy-runtime-slice-6-lookup) on `cursor/vertical-slice-policy-278-cad3`.
- **Branch:** `cursor/vertical-slice-partition-silence-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice qwen runtime slice 8 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 8 offline Qwen hard-fail drivers for **F09** (invalid Qwen output / distinct cycle attempt), **F11** (cold Qwen hard-ineligible) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 8](../../v2.0.0/vertical-slice-acceptance.md#slice-8--f09f11-qwen-hard-fail-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_qwen_runtime.py`](../../../tests/test_vertical_slice_qwen_runtime.py) (**4**) — re-runs frozen machine projection for F09/F11 plus `SemanticVerifier` + `OpportunityQueue` + `StoryDirector` + `LlmComponent` drivers; gap inventory **24/44** wired (**20** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 7 prerequisite:** [§ slice 7 lookup](#278-vertical-slice-partition-silence-runtime-slice-7-lookup) on `cursor/vertical-slice-partition-silence-278-cad3`.
- **Branch:** `cursor/vertical-slice-qwen-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice context prompt runtime slice 12 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 12 offline context-cut + prompt-freedom drivers for **F18** (coherent fact/event cut), **F33** (deterministic prompt-freedom clamp) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 12](../../v2.0.0/vertical-slice-acceptance.md#slice-12--f18f33-context-cut--prompt-freedom-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_context_prompt_runtime.py`](../../../tests/test_vertical_slice_context_prompt_runtime.py) (**4**) — re-runs frozen machine projection for F18/F33 plus `ApplyContextBatch` / `NarrativeRuntime` / `PromptCompiler` drivers; gap inventory **32/44** wired (**12** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 11 prerequisite:** [§ slice 11 lookup](#278-vertical-slice-facts-freshness-runtime-slice-11-lookup) on `cursor/vertical-slice-facts-freshness-278-cad3`.
- **Branch:** `cursor/vertical-slice-context-prompt-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice playback replace runtime slice 13 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 13 offline playback-race + planning-replace drivers for **F14** (playback acknowledgement races reset), **F35** (real new event replaces into a new planning cycle) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 13](../../v2.0.0/vertical-slice-acceptance.md#slice-13--f14f35-playback-race--planning-replace-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_playback_replace_runtime.py`](../../../tests/test_vertical_slice_playback_replace_runtime.py) (**4**) — re-runs frozen machine projection for F14/F35 plus `NarrativeRuntime` playback/reset + event-replacement drivers; gap inventory **34/44** wired (**10** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 12 prerequisite:** [§ slice 12 lookup](#278-vertical-slice-context-prompt-runtime-slice-12-lookup) on `cursor/vertical-slice-context-prompt-278-cad3`.
- **Branch:** `cursor/vertical-slice-playback-replace-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice feature-order runtime slice 14 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 14 offline feature-order + bucket-coverage drivers for **F28** (upstream FeatureEngine owns frame order and OLS coverage) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 14](../../v2.0.0/vertical-slice-acceptance.md#slice-14--f28-feature-order--bucket-coverage-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_feature_order_runtime.py`](../../../tests/test_vertical_slice_feature_order_runtime.py) (**2**) — re-runs frozen machine projection for F28 plus `FeatureEngine` order/coverage drivers; gap inventory **35/44** wired (**9** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 13 prerequisite:** [§ slice 13 lookup](#278-vertical-slice-playback-replace-runtime-slice-13-lookup) on `cursor/vertical-slice-playback-replace-278-cad3`.
- **Branch:** `cursor/vertical-slice-feature-order-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice disable reenable runtime slice 15 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 15 offline disable/re-enable-within-broadcast drivers for **F16** (close run 3, trailer flush, manual independence, allocate run 4, incomplete history, no state leak) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 15](../../v2.0.0/vertical-slice-acceptance.md#slice-15--f16-disablere-enable-within-broadcast-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_disable_reenable_runtime.py`](../../../tests/test_vertical_slice_disable_reenable_runtime.py) (**2**) — re-runs frozen machine projection for F16 plus `NarrativeRuntime` disable/re-enable drivers; gap inventory **36/44** wired (**8** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 14 prerequisite:** [§ slice 14 lookup](#278-vertical-slice-feature-order-runtime-slice-14-lookup) on `cursor/vertical-slice-feature-order-278-cad3`.
- **Branch:** `cursor/vertical-slice-disable-config-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice TTS timeout runtime slice 16 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 16 offline unresponsive-TTS lane-watchdog drivers for **F26** (start/playback/stop timeouts cannot strand or overlap the lane) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 16](../../v2.0.0/vertical-slice-acceptance.md#slice-16--f26-unresponsive-tts-lane-watchdog-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_tts_timeout_runtime.py`](../../../tests/test_vertical_slice_tts_timeout_runtime.py) (**2**) — re-runs frozen machine projection for F26 plus `NarrativeRuntime` speech-deadline drivers; gap inventory **37/44** wired (**7** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 15 prerequisite:** [§ slice 15 lookup](#278-vertical-slice-disable-reenable-runtime-slice-15-lookup) on `cursor/vertical-slice-disable-config-278-cad3`.
- **Branch:** `cursor/vertical-slice-tts-timeout-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice TTS auto runtime slice 17 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 17 offline TTS auto-resolution drivers for **F30** (auto never retries an utterance) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 17](../../v2.0.0/vertical-slice-acceptance.md#slice-17--f30-tts-auto-resolution-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_tts_auto_runtime.py`](../../../tests/test_vertical_slice_tts_auto_runtime.py) (**2**) — re-runs frozen machine projection for F30 plus `SpeechLane` auto-backend drivers; gap inventory **38/44** wired (**6** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 16 prerequisite:** [§ slice 16 lookup](#278-vertical-slice-tts-timeout-runtime-slice-16-lookup) on `cursor/vertical-slice-tts-timeout-278-cad3`.
- **Branch:** `cursor/vertical-slice-tts-auto-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice TTS protocol runtime slice 18 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 18 offline TTS request/callback protocol drivers for **F39** (one-shot ordered request/callback protocol) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 18](../../v2.0.0/vertical-slice-acceptance.md#slice-18--f39-tts-requestcallback-protocol-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_tts_protocol_runtime.py`](../../../tests/test_vertical_slice_tts_protocol_runtime.py) (**2**) — re-runs frozen machine projection for F39 plus `SpeechLane` protocol drivers; gap inventory **39/44** wired (**5** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 17 prerequisite:** [§ slice 17 lookup](#278-vertical-slice-tts-auto-runtime-slice-17-lookup) on `cursor/vertical-slice-tts-auto-278-cad3`.
- **Branch:** `cursor/vertical-slice-tts-protocol-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice TTS boundaries runtime slice 19 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 19 offline TTS software-boundary drivers for **F41** (every backend acknowledges one auditable software boundary) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 19](../../v2.0.0/vertical-slice-acceptance.md#slice-19--f41-tts-software-boundary-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_tts_boundaries_runtime.py`](../../../tests/test_vertical_slice_tts_boundaries_runtime.py) (**2**) — re-runs frozen machine projection for F41 plus `SpeechLane` boundary drivers; gap inventory **40/44** wired (**4** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 18 prerequisite:** [§ slice 18 lookup](#278-vertical-slice-tts-protocol-runtime-slice-18-lookup) on `cursor/vertical-slice-tts-protocol-278-cad3`.
- **Branch:** `cursor/vertical-slice-tts-boundaries-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice tape funnel runtime slice 20 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 20 offline tape-channel funnel drivers for **F43** (identity-preserving funnel with valid denominators) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 20](../../v2.0.0/vertical-slice-acceptance.md#slice-20--f43-tape-channel-funnel-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_tape_funnel_runtime.py`](../../../tests/test_vertical_slice_tape_funnel_runtime.py) (**2**) — re-runs frozen machine projection for F43 plus `OpportunityQueue` funnel drivers; gap inventory **41/44** wired (**3** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 19 prerequisite:** [§ slice 19 lookup](#278-vertical-slice-tts-boundaries-runtime-slice-19-lookup) on `cursor/vertical-slice-tts-boundaries-278-cad3`.
- **Branch:** `cursor/vertical-slice-tape-funnel-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice Qwen authority runtime slice 21 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 21 offline Qwen authority drivers for **F40** (request, streaming result and deadline have one authority) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 21](../../v2.0.0/vertical-slice-acceptance.md#slice-21--f40-qwen-requeststreamdeadline-authority-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_qwen_authority_runtime.py`](../../../tests/test_vertical_slice_qwen_authority_runtime.py) (**2**) — re-runs frozen machine projection for F40 plus RealizerService / mailbox / latency drivers; gap inventory **42/44** wired (**2** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 20 prerequisite:** [§ slice 20 lookup](#278-vertical-slice-tape-funnel-runtime-slice-20-lookup) on `cursor/vertical-slice-tape-funnel-278-cad3`.
- **Branch:** `cursor/vertical-slice-qwen-authority-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice config boundary runtime slice 22 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 22 offline mixed-boundary config drivers for **F36** (mixed-boundary config is explicit and replayable) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 22](../../v2.0.0/vertical-slice-acceptance.md#slice-22--f36-mixed-boundary-config-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_config_boundary_runtime.py`](../../../tests/test_vertical_slice_config_boundary_runtime.py) (**2**) — re-runs frozen machine projection for F36 plus ConfigLedger / BeatPlanner / tape loss / CommentaryConfigCoordinator drivers; gap inventory **43/44** wired (**1** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 21 prerequisite:** [§ slice 21 lookup](#278-vertical-slice-qwen-authority-runtime-slice-21-lookup) on `cursor/vertical-slice-qwen-authority-278-cad3`.
- **Branch:** `cursor/vertical-slice-config-boundary-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #278 vertical-slice recovery barrier runtime slice 23 lookup

- **Issue:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) — Slice 23 offline refreshed recovery-barrier drivers for **F19** (refreshed recovery barrier jumps over stale queued context) (**open**; issue remains open until live §24.9 slices land).
- **Acceptance status:** [vertical-slice-acceptance.md § Slice 23](../../v2.0.0/vertical-slice-acceptance.md#slice-23--f19-refreshed-recovery-barrier-runtime-drivers).
- **Pytest consumer:** [`tests/test_vertical_slice_recovery_barrier_runtime.py`](../../../tests/test_vertical_slice_recovery_barrier_runtime.py) (**2**) — re-runs frozen machine projection for F19 plus NarrativeMailbox / NarrativeRuntime recovery-refresh drivers; gap inventory **44/44** wired (**0** unwired) via [`tests/test_vertical_slice_fixtures.py`](../../../tests/test_vertical_slice_fixtures.py) `WIRED_UNIT_COVERAGE`.
- **Slice 22 prerequisite:** [§ slice 22 lookup](#278-vertical-slice-config-boundary-runtime-slice-22-lookup) on `cursor/vertical-slice-config-boundary-278-cad3`.
- **Branch:** `cursor/vertical-slice-recovery-barrier-278-cad3`.
- **Docs impact:** branch-only `inflight/` + `docs/v2.0.0/vertical-slice-acceptance.md` + `docs/dokumentace/`; **`CONFIG.md` / `API.md` unchanged**; **no** frozen `machine/*` hash rewrite; **does not** claim live Windows/iRSDK/OBS/Ollama/TTS §24.9 GO.

### #349 live-path kill-switch slice 1 lookup

- **Issue:** [#349](https://github.com/Buchtanen/ir-obs-switcher/issues/349) — Slice 1 live-path kill-switch: `commentary.enabled` gates narrative shadow/Qwen composition (**landed** on tip; Slices 3–5 + §24.9 still pending).
- **Related:** [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278) offline **44/44** complete; live Windows gates blocked on #349 composition safety. Parent [#234](https://github.com/Buchtanen/ir-obs-switcher/issues/234).
- **Tests:** [`tests/test_live_path_kill_switch.py`](../../../tests/test_live_path_kill_switch.py).
- **Branch:** `cursor/live-path-kill-switch-349-cad3` (FF'd).

### #349 live-path mailbox cutover slice 2 lookup

- **Issue:** [#349](https://github.com/Buchtanen/ir-obs-switcher/issues/349) — Slice 2 mailbox cutover: admit stream `ConfigUpdate`/`SessionReset` into `NarrativeMailbox`; shadow revisions follow `stream_sequence` so post-recovery context is not permanently stale (**open** PR; Slices 3–5 + §24.9 still pending).
- **Code:** `events/narrative_shadow_consumer.py` (`_admit_config_update`, `_admit_session_reset`), `events/narrative_shadow_adapter.py` (`adapt_session_reset_for_shadow`, stream-following revisions).
- **Tests:** [`tests/test_live_path_mailbox_cutover.py`](../../../tests/test_live_path_mailbox_cutover.py).
- **Branch:** `cursor/live-path-mailbox-349-cad3`.

### #349 live-path TTS protocol slice 3 lookup

- **Issue:** [#349](https://github.com/Buchtanen/ir-obs-switcher/issues/349) — Slice 3 real TTS protocol bridge: accept-at-enqueue, real terminal callbacks, backend identity from `detect_backend` (incl. `null`) (**open** PR; Slices 4–5 + §24.9 still pending).
- **Code:** `events/narrative_tts_bridge.py` (`build_tts_effect` async generator), `events/narrative_runtime.py` (`_run_worker` async-gen admit; retain `speech_backend`), `contracts/command.py` + `events/narrative_ingress.py` allow `null` backend.
- **Tests:** [`tests/test_live_path_tts_protocol.py`](../../../tests/test_live_path_tts_protocol.py).
- **Branch:** `cursor/live-path-tts-protocol-349-cad3`.



### #349 live-path Qwen fail-closed slice 4 lookup

- **Issue:** [#349](https://github.com/Buchtanen/ir-obs-switcher/issues/349) — Slice 4 originally fail-closed Qwen miss (no template) and unframed Qwen. **#362 slice 2** restored authored/template fallback + Qwen verify-frame stash. Reducer still rejects TTS when `SemanticVerifier` is attached and no #270 frame is present.
- **Related:** [#362](https://github.com/Buchtanen/ir-obs-switcher/issues/362), [#278](https://github.com/Buchtanen/ir-obs-switcher/issues/278). Parent [#234](https://github.com/Buchtanen/ir-obs-switcher/issues/234).
- **Code:** `events/narrative_realization_bridge.py` (`build_realization_effect(..., allow_qwen=, qwen_timeout_ms=)` — Qwen miss → authored cache / template; Qwen hit stashes `VerifyFrame`), `events/narrative_runtime.py` (missing frame → `realization_verify_rejected`), `events/story_director.py` (`begin_cycle()` resets `_exhausted` on a new planning impulse).
- **Tests:** [`tests/test_live_path_qwen_failclosed.py`](../../../tests/test_live_path_qwen_failclosed.py); `tests/test_narrative_qwen_realization.py`; `tests/test_story_director.py::test_begin_cycle_clears_exhaustion_for_next_impulse`.

### #362 live Qwen timeout / director reset / battle authored lookup

- **Issue:** [#362](https://github.com/Buchtanen/ir-obs-switcher/issues/362) — slice 2: INI realize deadline + longer first call; `StoryDirector.begin_cycle()` on new planning impulse (not session-kill after 2 fails); Qwen miss → authored/template + VerifyFrame; Qwen success stashes VerifyFrame; six live battle beats flipped `qwen_compiled` → `authored` (`battle.pursuit|approach|attack_range|pressure_behind|rival_threat|two_front`).
- **Code:** `events/narrative_realization_bridge.py` (`qwen_deadline_ms`, `verify_frame_from_realized_text`, `realize_qwen_text(..., deadline_ms=)`), `events/story_director.py` (`begin_cycle`), `events/narrative_runtime.py` (`_begin_planning_cycle` calls `begin_cycle` except `event_replacement`), `race/runtime.py` (`qwen_timeout_ms=commentary_llm_timeout_ms(...)`), `src/irswitch/contracts/schemas/v2/beat-catalog.json` + machine copy + `docs/v2.0.0/machine/build_beat_catalog.py` (`BATTLE_AUTHORED_BEATS`).
- **Authored pack:** 39 beats / 156 lines (was 33 / 132).
- **Tests:** `tests/test_narrative_qwen_realization.py`, `tests/test_live_path_qwen_failclosed.py`, `tests/test_story_director.py`, `tests/test_authored_pack.py`, `tests/test_catalog_loader.py`, `tests/test_narrative_authored_realization.py`.
- **No master PR** (v2 issue-set).
