# Director 5.5 · co má po souboji slyšet divák

**Stav k 19. 12. 2026** · Podklad k [otevřenému PR #390](https://github.com/Buchtanen/ir-obs-switcher/pull/390), revize [4a1e848](https://github.com/Buchtanen/ir-obs-switcher/commit/4a1e848e800eaf606e2fd56b9512d251ed690096). 5.5 je návrh. Tento commit mění jen dokumentaci.

**Director má porovnat novinku s připravovanou větou dřív, než ji zruší. Po doznění má znovu zvážit výsledek souboje.** Ze 28 cílených scénářů mělo správné pořadí témat 12 u původní verze a všech 28 u prototypu.

V ukázce divák slyší, že Buchtanen jede vedle Kellera. Během řeči časomíra potvrdí postup z P7 na P6. Hned po doznění má režie ohlásit stále platnou P6. Když mezitím přijde oprava na P7, hláška o P6 odpadá. Samotná změna pořadí nedokazuje předjetí na trati.

## Co má převzít další agent

- **Na SIM PC** ověřit silnější model na [stejných vstupech jako Qwen](#zkouska-modelu). Test je oddělený od vysílání. Nové měření vzdáleného modelu zatím chybí.
- **Při implementaci** začít [regresní zkouškou zachování rozpracované řeči](#prvni-zmena). Potom přidat návrat k výsledku. Změnu role LLM, hlasu, grafiky a kamer odložit.
- **Před zapnutím v přenosu** doložit [celý závod včetně zvuku](#zavod). Laboratorní úspěch sám k nasazení nestačí.

## Jedna historie závodu, dva nezávislé výstupy

Z návrhu 5.4 zůstává společná paměť závodu. Režie sleduje dění i během řeči a při vypnutí jednoho výstupu. Grafika a komentář si zvlášť pamatují, co se skutečně zobrazilo, co začalo hrát a co doznělo. Ověřit všechny čtyři kombinace zapnutí. Po opětovném zapnutí zahodit staré nabídky. Zachovat schválený vzhled overlaye. Sysinfo ponechat jako samostatně vypínatelný přehled pro obsluhu.

| Co sleduje režie | Pravidlo návrhu |
|---|---|
| Celé pole | Rozlišit pořadí ve třídě a fyzické sousedy na trati. Udržovat přehled o jezdci, obou nejbližších soupeřích, čele třídy, skupinách a návratech z boxů. Chybějící rozdíl je neznámý. |
| Vývoj souboje | V rámci relace, fáze a třídy sledovat dvojici stabilních identit vozů a konkrétní střet. Výměna rolí zachová příběh. Nový soupeř má vlastní trend. Blízkost sama nepotvrzuje dotahování ani jízdu vedle sebe. |
| Změna pro diváka | Nový vzorek stejné skutečnosti nevytváří další téma. Potvrzený výsledek, obrat trendu nebo změna soupeře může otevřít pokračování. Závodní pozici v tréninku potlačit. |
| Souběh témat | Dát přednost dojezdu do cíle a relevantním vlajkám či incidentům, pak potvrzenému výsledku, živému souboji a běžnému kolu. Přehled po tichu smí použít jen čerstvou informaci. Bez změny lze mlčet. |

Rozšíření přehledu pole patří do další etapy. Nejdřív ověřit vztahy vozů souběžným výpočtem bez výstupu. Při chybějících datech o třídě, průjezdu cílem, překrytí nebo boxech omezit tvrzení na to, co měření dokládá.

<a name="prvni-zmena"></a>

## 1. Porovnat před zrušením

V [příjmu událostí](../../src/irswitch/events/narrative_runtime.py) už existuje ochrana pro `HUNTING` se stejnou dvojicí. U `HUNTED` může druhý signál zrušit první přípravu. Zrušení se zapíše jako chyba a nový pokus o stejnou věc pak může skončit jako `attempt_suppressed`. Samotné rozšíření podmínky o další název události neřeší výměnu soupeře ani opravy výsledků.

1. Přenést přes [adaptér](../../src/irswitch/events/narrative_shadow_adapter.py) skutečnou fázi relace, zdroj, publikum, původní čas a identitu publikace. Dnešní syntetické `stage=race` nedokládá závod. Sjednotit výběr přes [části po 64 událostech](../../src/irswitch/events/narrative.py). Chybějící data pozastaví závislá tvrzení. Vypnutí a odvolání platí okamžitě.
2. Nejprve aktualizovat fakta a zpracovat odvolání. Do [výběru pro hlas](../../src/irswitch/events/narrative_director_bridge.py) pustit jen způsobilé události s platným [M2](../../src/irswitch/events/commentary_microplan.py), tedy podkladem s ověřenými fakty pro řeč. `EXIT` a `CANCEL` uzavírají příslušný děj. Nesmějí vyhrát hlasovou prioritu bez M2.
3. [StoryDirector](../../src/irswitch/events/story_director.py) porovná novinku s platnou přípravou ve stavu `building`. Při ponechání zachovat ID požadavku, rezervaci, otisk podkladu a původní lhůtu. Při změně soupeře či zneplatnění podkladu zrušit závislou práci právě jednou a odmítnout její pozdní odpověď.
4. Sjednotit cyklus plánování v režii a runtime. Zachovat limit dvou pokusů. Evidovat zvlášť výměnu tématu, vypnutí, odvolání faktu a skutečnou chybu přípravy. Pokus vázat na konkrétní střet, revizi a otisk.

**První test** rozšíří [F35](../../tests/test_vertical_slice_playback_replace_runtime.py). Po `HUNTED` vložit stejného soupeře pod novým klíčem detektoru a běžné `LAP_COMPLETE`. Ověřit původní požadavek i rezervaci, stejnou lhůtu, žádné zrušení a žádnou novou chybu. Potom změnit soupeře a ověřit jedinou výměnu. Samotná kontrola čísla cyklu nestačí.

## 2. Po doznění vybrat platný výsledek

Při obsazeném hlasu držet nejvýše jeden aktuální odkaz na výsledek každého otevřeného děje. Uchovat jeho vazbu na běh, aktéry a role, korelaci, revizi, původní M2 a dobu platnosti i po další publikaci. M2 v této revizi platí pět sekund od zdrojové události. Opakované potvrzení stejného výsledku neprodlouží lhůtu.

Po platném `SPEECH_COMPLETED` automatické řeči zařadit jeden návrat do stejné sériové fronty. Pouhé označení `director_reentry_eligible` v #390 v testu žádnou další přípravu nespustilo. Před novou volbou započítat dříve přijaté opravy a vypnutí, ověřit token, generaci, aktuální fakt a čas zbývající **v okamžiku výběru**. Ruční řeč, přerušení, chyba, restart ani duplicitní callback samy nespustí starou hlášku.

| Zkouška | Očekávané chování |
|---|---|
| 02 / 03 | Další potvrzení útoku Moriho zachová práci. Keller místo Moriho vyžaduje nový podklad. |
| 07 / 09 | Konec jiného souboje nepřebije útok zezadu. Konec stejného střetu odvolá závislou přípravu. |
| 13 | P6 potvrzena v 1,20 s, hlas končí ve 3,20 s, platnost do 6,20 s. Bez další události se P6 dostane na řadu právě jednou. Odvolaná nebo pozdní P6 se nepřehraje. |
| 22 / 28 | Po vypnutí nezačne další příprava. U dávky 65 událostí připomínka na konci nevytlačí živý souboj. |

`PLAYBACK_ACCEPTED` zachová svou roli v [paměti modelu](../../src/irswitch/events/commentary_model.py). Pro režii vést samostatnou evidenci dokončení podle tokenu přehrávače. To, co slyšel divák, ověřit v nahrávce OBS.

## Co ověřil experiment 5.5

| 28 řízených případů nad stejným vstupem | PR #390 | Laboratorní návrh |
|---|---:|---:|
| Očekávané pořadí dokončených témat včetně ticha | 12 / 28 | 28 / 28 |
| Zahájené přípravy | 32 | 32 |
| Zrušené přípravy | 9 | 5 |
| Zahájení bez M2 | 2 | 0 |
| Zahájení po vypršení platnosti M2 | 1 | 0 |

Sada cílila na známé problémy a sloužila i k návrhu pravidel. Původní `NarrativeRuntime` a experimentální `TrialRuntime` používaly řízený čas, vypnuté síťové generování a `NullTtsSink`. Dalších šest asynchronních běhů ověřilo platnou, staženou a pozdní P6 v obou větvích. Ve 24 časových zkouškách návrhu při rezervě 300 ms výsledek neprošel, při 301 ms ještě ano. **300 ms je pouze součet testovacích 250 + 50 ms.** Pro provoz změřit přípravu, frontu hlasu a dobu do vyslovení klíčového údaje.

Prototyp zkoušel návrat při prázdné frontě. V produkci je třeba ověřit i souběh více zdrojů. Výsledek 28 / 28 neodhaduje úspěšnost v živém závodě.

<a name="zkouska-modelu"></a>

## Samostatný úkol pro SIM PC · silnější model

Ověřit, jestli `openai/gpt-oss-120b` při stejném zadání lépe drží role jezdců, směr změny, čísla a příčinu. Ponechat aktuální službu, OBS, TTS i produkční konfiguraci beze změny. Kvalitu vět hodnotit odděleně od volby tématu.

1. V lokální kopii ověřit `pwd`, `git status --short --branch`, `git rev-parse HEAD` a [deník #389](https://github.com/Buchtanen/ir-obs-switcher/issues/389). Porovnání vztáhnout k revizi [4a1e848](https://github.com/Buchtanen/ir-obs-switcher/commit/4a1e848e800eaf606e2fd56b9512d251ed690096). U běžící služby ověřit skutečnou verzi zvlášť. Pro kontrolu M2 využít [stávající testy](../../tests/test_remote_grounded_context.py).
2. Využít [vzdálený profil PR](remote-commentary-microplan.md) a jeho `api_key_env` (výchozí `IRSWITCH_LLM_API_KEY`). Ověřit jen dostupnost hodnoty v procesu, který test spouští. Bez ní vynechat síťová volání. Klíč patří pouze do autorizační hlavičky pro schválený endpoint. Neukládat klíč, hlavičky ani konfiguraci do výsledků.
3. Mimo živé vysílání posílat po jednom požadavku. Převzít [parametry klienta](../../src/irswitch/events/commentary_model.py) včetně 192 tokenů, `temperature=0.3`, `top_p=1`, `reasoning_effort=none`, `stream=false` a `n=1`. Pro srovnání s posledním nastavením počítat s limitem 3 s. Zahřátí evidovat zvlášť. Neúspěšné pokusy započítat.
4. Vyhodnotit A a E odděleně podle níže uvedených podkladů. V každé variantě porovnat modely na témže zadání. A používá M2 a strukturovaný výstup. E mění dostupná fakta i důraz a žádá prostou větu. Rozdíl A proti E nelze připsat jen modelu. Výstup E neposílat do hlasu.

**Referenční měření na RTX A1000** · Qwen3 4B Instruct 2507 Q4_K_M, šest situací po třech pokusech. „Bez úprav“ vychází z ruční kontroly vět po původním filtru. U A se použily vybrané volné kontroly. Různost počítá přesně odlišné texty použitelné bez úprav.

| Varianta | Prošlo filtrem | Bez úprav | Různé bez úprav | Medián | Maximum |
|---|---:|---:|---:|---:|---:|
| A · M2 | 9/18 | 9/18 | 2 | 1 122,5 ms | 1 799 ms |
| E · řízený důraz | 16/18 | 12/18 | 11 | 337 ms | 473 ms |

**Co odevzdat z testu** · Počet použitelných vět, počet různých použitelných textů, záměny jezdců, směru, jednotek a domyšlené příčiny. Oddělit platné `skip`, odmítnutí filtrem, chyby formátu a timeouty. Dodat medián a p95 doby celého volání po zahřátí, počet změřených odpovědí a příklady chyb. Při 18 odpovědích připadne p95 metodou nearest rank na maximum. Nesrovnávat různé filtry jako stejnou metriku. Latenci modelu vykázat zvlášť od prodlevy hlasu.

<details>
<summary>Syntetické vstupy pro lokálního agenta · 18 pokusů A, 18 pokusů E a 3 kontroly obratu trendu</summary>

První šestice tvoří hlavní srovnání. Každý požadavek je samostatný. Pole `id` slouží pouze k vyhodnocení. Výstup předchozího pokusu do dalšího nevkládat.

- **A** · Systémová zpráva je konstanta `M2_SYSTEM` z [původního mikroplánu](../../src/irswitch/events/commentary_microplan.py). Uživatelská zpráva je `json.dumps(case["A"], ensure_ascii=False, separators=(",", ":"))`. Zachovat pořadí klíčů i syntetické časy. Pro každý případ s neprázdným A spustit třikrát. Časy patří do modelové situace a nelze je porovnávat s hodinami SIM PC.
- **E** · Systémová zpráva je `system_E`. Uživatelská zpráva je `case["confirmed"] + "\n" + focus`, jednou pro každý ze tří prvků `focus`. Poslední trojici `reversal` vyhodnotit samostatně.
- **Kontrolní dvojice** · A dostává pro `overtake` i `pit` pouze stejný posun P7 → P6. V E je předjetí doložené jen v `overtake`. V `pit` jsou doloženy dvě nezávislé skutečnosti. V `both` stahuje ztrátu Mori. V `incident` jsou čtyři body, počet incidentů neznáme.

```json
{
  "system_E": "You are on air in English for a GT4 TV audience. Turn the timing desk's update into ONE vivid, natural spoken sentence, at most 16 words. Use the specified focus. State only what is confirmed, keep the direction and units exact. Don't add causes, moves, motives, distances or durations. No labels, quotes, jargon from the brief, or explanation. Write numbers as words. Just the line.",
  "cases": [
    {
      "id": "duel",
      "A": {
        "speech_decision": "speak",
        "now_ms": 112250,
        "valid_until_ms": 117000,
        "event_type": "HUNTING",
        "featured_driver": "Buchtanen",
        "facts": [
          {
            "id": "local:h1:claim:0",
            "claim": "Buchtanen is closing on Keller.",
            "fields": {}
          },
          {
            "id": "local:h1:claim:1",
            "claim": "The gap from Buchtanen to Keller ahead is 0.28 seconds.",
            "fields": {
              "gap_seconds": 0.28
            }
          },
          {
            "id": "local:h1:context:gap-change",
            "claim": "Since the last spoken update, the gap from Buchtanen to Keller decreased by 0.560 seconds.",
            "fields": {
              "gap_reduction_seconds": 0.56
            }
          }
        ],
        "recent_commentary": [
          {
            "age_seconds": 12.0,
            "text": "Buchtanen is closing on Keller, with a gap of 0.84 seconds.",
            "actors": [
              "Buchtanen",
              "Keller"
            ]
          }
        ]
      },
      "confirmed": "Confirmed: Buchtanen chasing Keller | deficit cut by two thirds in twelve seconds | still behind",
      "focus": [
        "Focus: Proportion of the deficit wiped out. Start with the proportion.",
        "Focus: Time window first, then the scale of the gain.",
        "Focus: Chasing driver first. Emphasise how much of the deficit has gone."
      ]
    },
    {
      "id": "both",
      "A": {
        "speech_decision": "speak",
        "now_ms": 112250,
        "valid_until_ms": 117000,
        "event_type": "HUNTED",
        "featured_driver": "Buchtanen",
        "facts": [
          {
            "id": "local:r:claim:0",
            "claim": "Buchtanen is under pressure from Mori.",
            "fields": {}
          }
        ],
        "recent_commentary": [
          {
            "age_seconds": 12.0,
            "text": "Buchtanen is closing on Keller, with a gap of 0.84 seconds.",
            "actors": [
              "Buchtanen",
              "Keller"
            ]
          }
        ]
      },
      "confirmed": "Confirmed: Order front to back: Keller, Buchtanen, Mori | all three within a second | Mori's gain on Buchtanen: eight tenths",
      "focus": [
        "Focus: The group as a whole. Lead with the car count. Omit the gain.",
        "Focus: The threat from behind. Name the challenger first. Omit the group size.",
        "Focus: Lead with the size of the gain from behind. Omit the group size."
      ]
    },
    {
      "id": "overtake",
      "A": {
        "speech_decision": "speak",
        "now_ms": 112250,
        "valid_until_ms": 117000,
        "event_type": "POSITION_GAINED",
        "featured_driver": "Buchtanen",
        "facts": [
          {
            "id": "local:g:claim:0",
            "claim": "Buchtanen moves from P7 to P6.",
            "fields": {
              "old_position": 7,
              "new_position": 6
            }
          }
        ],
        "recent_commentary": []
      },
      "confirmed": "Confirmed: Confirmed pass on track | Buchtanen overtook Keller for sixth",
      "focus": [
        "Focus: Burst of excitement. Lead with the new place.",
        "Focus: Direct live call, name the passer first.",
        "Focus: What changed for Keller? Name him first, include the place he lost."
      ]
    },
    {
      "id": "pit",
      "A": {
        "speech_decision": "speak",
        "now_ms": 112250,
        "valid_until_ms": 117000,
        "event_type": "POSITION_GAINED",
        "featured_driver": "Buchtanen",
        "facts": [
          {
            "id": "local:g:claim:0",
            "claim": "Buchtanen moves from P7 to P6.",
            "fields": {
              "old_position": 7,
              "new_position": 6
            }
          }
        ],
        "recent_commentary": []
      },
      "confirmed": "Confirmed: Keller on pit road | Buchtanen now sixth | two independent observations",
      "focus": [
        "Focus: Where Keller is, then the order. No causal link.",
        "Focus: New placing first, then Keller's location. No causal link.",
        "Focus: Just the running position. Leave out Keller."
      ]
    },
    {
      "id": "target",
      "A": {
        "speech_decision": "speak",
        "now_ms": 112250,
        "valid_until_ms": 117000,
        "event_type": "LAP_COMPLETE",
        "featured_driver": "Buchtanen",
        "facts": [
          {
            "id": "local:lap:claim:0",
            "claim": "Buchtanen completes a lap in 1:13.940.",
            "fields": {
              "lap_time": "1:13.940"
            }
          },
          {
            "id": "local:lap:claim:1",
            "claim": "That lap is 0.092 seconds quicker than Buchtanen's previous best lap.",
            "fields": {
              "delta_to_best_seconds": 0.092
            }
          }
        ],
        "recent_commentary": []
      },
      "confirmed": "Confirmed: Practice | Buchtanen quicker than his one fourteen target by six hundredths of a second",
      "focus": [
        "Focus: Lead with the margin under his target.",
        "Focus: Start with the practice target. Include the margin.",
        "Focus: Lead with the driver's name and say by how much he beat his target."
      ]
    },
    {
      "id": "incident",
      "A": {
        "speech_decision": "speak",
        "now_ms": 112250,
        "valid_until_ms": 117000,
        "event_type": "INCIDENT",
        "featured_driver": "Buchtanen",
        "facts": [
          {
            "id": "local:i:claim:0",
            "claim": "Buchtanen has gained 1 incident points, bringing the total to 4.",
            "fields": {
              "incident_points_added": 1,
              "incident_points_total": 4
            }
          }
        ],
        "recent_commentary": []
      },
      "confirmed": "Confirmed: Buchtanen | one incident point added | total now four incident points",
      "focus": [
        "Focus: Updated points tally only, driver first.",
        "Focus: What was added, then the new total.",
        "Focus: Begin with the new points total. No need to state the increase."
      ]
    },
    {
      "id": "reversal",
      "A": null,
      "confirmed": "Confirmed: Keller ahead of Buchtanen | gap was shrinking, now widening | increase of two tenths of a second",
      "focus": [
        "Focus: Who is pulling away now? Lead with his name and mention the increase.",
        "Focus: Lead with the margin gained by the car in front.",
        "Focus: Focus on the change of trend. No numbers. Keller still in front."
      ]
    }
  ]
}
```

</details>

<a name="zavod"></a>

## Před nasazením · jeden souvislý závod

Nejprve porovnat obě režie na stejném vstupu. Nová režie má jen zapisovat rozhodnutí, mít vlastní historii a nesmí ovládat OBS, volat LLM, TTS ani spotřebovávat živé rezervace. Tato souběžná režie je návrh. Existující `commentary.llm.mode=shadow` zkouší pouze model.

- Na testovací jízdě v #390 ověřit [zápis stopy](../../CONFIG.md) přes `[commentary.tape]` a `enabled = true`. Výchozí cesta je `recordings/commentary/commentary-trace-*.ndjson`. V [GET /api/commentary/runtime](../../API.md) zkontrolovat `loop.supervisors.commentary_trace`, zejména `path`, `drops`, `error` a `complete`. Při mezerách ve stopě nelze z chybějícího řádku vyvodit ticho.
- V nahrávce OBS časově označit dokončený souboj, stažený výsledek a úsek bez nových informací. Spárovat fakta, rozhodnutí a dokončení podle příslušných ID. Poslechem ověřit okamžik klíčového údaje. Surové stopy a nahrávky ponechat mimo veřejný Git.
- Porovnat pokrytí včas dostupných výsledků, počet zbytečně zrušených příprav a opakování významu. Vyžadovat alespoň stejné pokrytí, méně zbytečných zrušení a žádné záměny soupeře, vymyšlené předjetí, zastaralé zahájení, dvojí návrat či porušení vypnutí. Při regresi ponechat původní režii, zahodit stav zkoušené verze a nepřehrávat její staré návrhy.
