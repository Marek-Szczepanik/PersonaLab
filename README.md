# PersonaLab

Webová aplikace pro porovnávání odpovědí AI osobností napříč jazykovými modely spuštěnými lokálně přes **Ollamu**. Uživatel položí jednu otázku a aplikace ji předá každé kombinaci vybrané osobnosti a modelu. Odpovědi se zobrazují průběžně v matici, kde řádky představují osobnosti a sloupce modely.

Jedná se o týmový školní projekt. Osobnosti jsou uložené v JSON souborech a jejich podklady v lokální vektorové databázi, aplikace nepotřebuje databázový server ani cloudovou službu.

## Cíle projektu

- Porovnat, jak se liší odpovědi na stejnou otázku:
  - mezi osobnostmi se stejným modelem,
  - mezi modely se stejnou osobností.
- Umožnit snadné přidávání vlastních osobností a lokálních modelů bez úprav kódu.
- Podložit odpovědi osobností vlastními dokumenty pomocí RAG.
- Automaticky vyhodnotit odpovědi z hlediska dodržení pravidel, vztahu k podkladům a rychlosti modelů.

## Jak aplikace funguje

1. Frontend posílá každou kombinaci osobnosti a modelu jako samostatný požadavek, nejdřív všechny osobnosti s prvním modelem, pak s dalším. Díky tomu lze každou buňku samostatně přeskočit.
2. Backend vyhledá v indexu nejrelevantnější úryvky podkladů dané osobnosti. Výsledek vyhledávání se pro stejnou otázku a osobnost použije znovu, takže všechny modely v řádku dostanou stejné podklady.
3. Prompt se skládá ze system promptu osobnosti, pravidel pro práci s podklady a limitu počtu vět. Podklady jsou ve zprávě uživatele v bloku `<podklady>`, odděleně od otázky.
4. Model v Ollamě generuje odpověď přes LangChain a text se průběžně posílá do prohlížeče. Přemýšlení se u modelů, které ho podporují, vypíná kvůli rychlosti.
5. Hotová odpověď se automaticky zanalyzuje a výsledek buňky se uloží do **data/results/**.

Backend poskytuje tyto endpointy:

| Endpoint | Popis |
|---|---|
| `GET /api/health` | dostupnost backendu, Ollamy a e-INFRA CZ |
| `GET /api/models` | modely z Ollamy a nastavené modely e-INFRA včetně údajů o výrobci |
| `GET /api/personas`, `POST /api/personas` | seznam osobností a vytvoření nové |
| `POST /api/compare` | generování odpovědí, proud NDJSON se stavy, podklady, textem, měřením a analýzou |
| `GET /api/results/summary` | souhrn analýzy, s parametrem `run_id` jen za jedno porovnání |
| `GET /api/results/{run_id}` | stažení výsledků porovnání jako JSONL |

## Instalace

Je potřeba mít nainstalovaný Git, Python 3.14, Node.js 24 a [Ollamu](https://ollama.com/download). Pro Python závislosti doporučuji použít virtuální prostředí **.venv**, aby byly oddělené od ostatních projektů a systémové instalace Pythonu. Instalace se provádí jen jednou.

```bash
# naklonování repozitáře
git clone https://github.com/Marek-Szczepanik/PersonaLab.git
cd PersonaLab

# vytvoření a aktivace virtuálního prostředí
# Windows (PowerShell):
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
python3 -m venv .venv
source .venv/bin/activate

# instalace Python závislostí včetně samotného projektu
python -m pip install -r requirements.txt

# instalace frontendových závislostí
cd src/client
npm ci
cd ../..

# stažení doporučených modelů včetně embedding modelu (Ollama musí běžet)
python -m api.pull_models

# vytvoření indexu podkladů, první indexace může trvat několik minut
python -m api.rag
```

Pokud PowerShell odmítne spustit **Activate.ps1** kvůli zásadám spouštění skriptů, povolte skripty jen pro aktuální terminál a aktivaci zopakujte:

```bash
# Windows (PowerShell):
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

## Použití projektu

Ollama, backend a frontend se spouštějí v tomto pořadí, každý ve vlastním terminálu otevřeném v kořeni repozitáře.

- Spusťte Ollamu:
  ```bash
  # ve Windows obvykle běží na pozadí, pak tento krok přeskočte
  ollama serve
  ```
- Spusťte backend:
  ```bash
  # Windows (PowerShell):
  .\.venv\Scripts\Activate.ps1
  # Linux/macOS:
  source .venv/bin/activate

  python -m uvicorn api.main:app --reload
  ```
- Spusťte frontend:
  ```bash
  cd src/client
  npm run dev
  ```
- Otevřete [localhost:5173](http://localhost:5173).
- Kontrolky vpravo nahoře ukazují stav **Backendu**, **Ollamy** a **e-INFRA**. Zelená znamená v pořádku, červená chybu a šedá nenastavenou e-INFRA, podrobnosti se zobrazí po najetí myší. Stav se obnovuje každou minutu.
- Pomocí **+** vyberte osobnosti a modely, štítky odeberete tlačítkem **×**. Po načtení jsou vybrané všechny modely, seřazené podle velikosti od nejmenšího. Napište otázku, nebo ji vyberte v nabídce **Ukázková otázka**, a klikněte na **Odeslat**. Ukázkové otázky jsou v **src/client/src/constants/sampleQuestions.ts**.
- Každá buňka matice zobrazuje stav **Čeká**, **Přemýšlí**, **Hotovo**, **Chyba**, **Přeskočeno** nebo **Zastaveno**. Text odpovědi se vypisuje průběžně.
- **Přeskočit** přeruší aktuální buňku a pokračuje další, **Zastavit** ukončí celé porovnání. Už získaný text zůstane zobrazený.
- U každé odpovědi je uveden počet podkladů a kliknutím se zobrazí názvy souborů, ze kterých model vycházel. Odpovědi bez podkladů jsou označené **Bez podkladů**.
- U odpovědi je uvedena celková doba a rychlost generování, podrobnosti se zobrazí po najetí myší.
- Pod hotovou odpovědí je výsledek automatické analýzy, tlačítko **Souhrn** nad maticí zobrazí přehled podle modelů a osobností (viz **Automatická analýza**).
- Výsledky se průběžně ukládají a tlačítkem **Stáhnout výsledky** nad maticí je stáhnete (viz **Výsledky porovnání**).
- Aplikaci ukončíte pomocí `Ctrl+C` v terminálech backendu a frontendu.

## Přidání osobnosti

- V aplikaci klikněte na **+** u osobností a zvolte **Vytvořit novou osobnost**. Vyplňte název, popis a system prompt, který určuje chování osobnosti. Konfigurace se uloží do složky **data/personas/** a existující soubory se nikdy nepřepisují.
- Osobnost lze přidat také ručně, například souborem **data/personas/badatel.json**:
  ```json
  {
    "id": "badatel",
    "name": "Zvídavý badatel",
    "description": "Hledá důkazy a souvislosti",
    "system_prompt": "Odpovídej česky a stručně. Posuzuj otázky pomocí důkazů a jasně přiznávej nejistotu."
  }
  ```
- Název souboru musí odpovídat `id`. Používejte malá písmena bez diakritiky, číslice a pomlčky. Po ručním přidání stačí obnovit stránku, restart backendu není potřeba.

## Přidání modelu

- Doporučené modely jsou v **data/recommended_models.txt**. Všichni v týmu tak porovnávají stejné modely a k jejich názvům sedí údaje v **data/models.json**. Chybějící modely stáhnete jedním příkazem, už stažené se přeskočí:
  ```bash
  # spouštějte z kořene projektu s aktivovaným virtuálním prostředím, Ollama musí běžet
  python -m api.pull_models
  ```
- Na počítači bez výkonné GPU poběží rozumně rychle hlavně `gemma4:e4b`, ostatní modely můžete ze souboru vynechat.
- `gemma4` vyžaduje Ollamu verze 0.20.0 nebo novější.
- Další modely se stahují přes Ollamu, názvy najdete v [knihovně modelů Ollamy](https://ollama.com/library) nebo na Hugging Face ve tvaru `hf.co/autor/repozitar:kvantizace`:
  ```bash
  ollama pull llama3.1:8b
  ```
- Po stažení obnovte stránku a model vyberte přes **+** u modelů. Stahování modelů přímo v aplikaci není implementované.
- V záhlaví matice se u modelu zobrazuje vlajka země výrobce, výrobce, datum vydání a velikost. Velikost poskytuje Ollama, ostatní údaje se doplňují ručně do **data/models.json**. Země se zapisuje dvoupísmenným kódem ISO 3166-1.
- Klíčem je přesný název z `ollama list`, nebo jen rodina modelu bez části za dvojtečkou. Záznam pro rodinu platí pro všechny její velikosti a kvantizace, přesný název má přednost. Datum vydání u rodiny uvádějte jen tehdy, když platí pro všechny varianty:
  ```json
  {
    "qwen3.5": { "company": "Alibaba", "country": "CN" },
    "qwen3.5:9b": { "company": "Alibaba", "country": "CN", "released": "2026-03-02" }
  }
  ```

## Modely z e-INFRA CZ

Kdo nemá výkonnou GPU, může porovnávat i velké modely běžící v národní infrastruktuře e-INFRA CZ. Potřebný je účet MetaCentra nebo e-INFRA CZ.

- Přihlaste se na [chat.ai.e-infra.cz](https://chat.ai.e-infra.cz) a v **Nastavení → Profil → API klíče** vygenerujte API klíč.
- Zkopírujte **.env.example** na **.env** v kořeni projektu a doplňte klíč:
  ```bash
  PERSONALAB_EINFRA_API_KEY=sk-...
  ```
- Po restartu backendu se modely e-INFRA objeví v nabídce **+** u modelů s předponou `einfra:` a v záhlaví matice jsou označené **e-INFRA**. Pokud není k dispozici žádný lokální model, předvyberou se modely e-INFRA.
- Nabízené modely určuje `PERSONALAB_EINFRA_MODELS` v **.env**, názvy oddělené čárkou. Dostupné názvy vypíše:
  ```bash
  curl -H "Authorization: Bearer <klíč>" https://llm.ai.e-infra.cz/v1/models
  ```
  Používejte konkrétní názvy modelů, ne obecné aliasy jako `mini` nebo `agentic`, které provozovatel může přesměrovat na jiný model.
- Každý člen týmu používá vlastní klíč, sdílení klíčů podmínky e-INFRA zakazují. Na jeden účet lze poslat nejvýše 4 souběžné požadavky.
- Modely e-INFRA jsou výrazně větší než lokální modely a jejich rychlost ovlivňuje i síť a vytížení serverů. Při srovnávání s lokálními modely s tím počítejte.
- Embedding model pro podklady dál běží lokálně v Ollamě. Model **bge-m3** zvládne i počítač bez GPU, jen pomaleji.

## Podklady osobností

- Podklady se ukládají jako soubory **.md** nebo **.txt** v kódování UTF-8 do složky pojmenované podle `id` osobnosti:
  ```text
  data/documents/
  ├── kant/
  │   └── Kant_Kritika_praktickeho_rozumu.md
  ├── dalajlama/
  │   └── The_purpose_of_life_is_to_be_happy.md
  └── babis/
      └── 2022-09-01_36-schuze_cast-004.md
  ```
- Soubory lze libovolně nahradit nebo doplnit dalšími bez úprav kódu.
- Soubory **.md** se dělí podle nadpisů a každý úryvek začíná cestou nadpisů, ze které pochází.
- Po každém přidání, změně nebo odstranění dokumentu spusťte indexaci znovu:
  ```bash
  # spouštějte z kořene projektu s aktivovaným virtuálním prostředím
  python -m api.rag
  ```
- Indexace rozdělí dokumenty na úryvky, vytvoří jejich embeddings v Ollamě a uloží je do lokální vektorové databáze Chroma ve složce **data/rag_index/**. Zpracují se jen nové a změněné soubory, úryvky smazaných souborů se odstraní, takže index neobsahuje duplicity.
- Při změně embedding modelu nebo dělení na úryvky se index sestaví celý znovu. Celé sestavení lze vynutit i ručně:
  ```bash
  python -m api.rag --rebuild
  ```
- Složka **data/rag_index/** se do Gitu neukládá. Pokud se index poškodí, smažte ji při vypnutém backendu a spusťte indexaci znovu.
- Indexaci lze spustit i za běhu backendu, nový index začne používat bez restartu. Během samotné indexace může vyhledávání krátce hlásit chybu.
- Výchozí embedding model je **bge-m3**. Jiný model nastavíte v souboru **.env** (viz **Nastavení**), stáhnete ho a spustíte indexaci znovu.
- Název použitého modelu se ukládá do indexu, aby vyhledávání vždy používalo stejný model jako indexace.
- Před každou odpovědí se v indexu vyhledají nejrelevantnější úryvky dané osobnosti a předají se modelu spolu s otázkou. Všechny modely v jednom řádku matice dostanou stejné podklady.
- Osobnost bez dokumentů odpovídá jen podle svého system promptu a odpověď je označená **Bez podkladů**. Pokud dokumenty existují, ale index chybí nebo nejde použít, zobrazí se u odpovědi chyba s návodem. Pokud se dokumenty od poslední indexace změnily, zobrazí se upozornění.

## Výsledky porovnání

- Každé porovnání se ukládá do samostatného souboru **data/results/<datum>_<čas>_<id>.jsonl**. Každý řádek je jeden JSON objekt s výsledkem jedné buňky a zapíše se hned, jak buňka skončí.
- Řádek obsahuje otázku, personu, model, stav (`done`, `error`, nebo `interrupted` při přeskočení či zastavení), odpověď, případnou chybu, názvy souborů i texty úryvků předaných modelu, měření času a tokenů, použité nastavení RAG a u hotových odpovědí i automatickou analýzu.
- Složka **data/results/** se do Gitu neukládá.
- Soubory lze načíst například knihovnou pandas, která není součástí závislostí projektu:
  ```python
  import pandas as pd
  results = pd.read_json("data/results/2026-12-20_15-30-00_abc123.jsonl", lines=True)
  ```

## Automatická analýza

- Každá hotová odpověď se po vygenerování automaticky zkontroluje. Výsledek se zobrazí pod odpovědí a uloží se do výsledků.
- Kontroly pravidel jsou jednoduché heuristiky bez použití modelu:
  - **Věty** – počet vět a jestli odpověď nepřekračuje limit `PERSONALAB_MAX_ANSWER_SENTENCES`.
  - **Cizí písmo** – písmena jiného než latinského písma, například azbuka nebo čínské znaky.
  - **Markdown** – nadpisy, odrážky, tučné písmo, kód nebo tabulky.
  - **Zmiňuje podklady** – odkazy na podklady, úryvky, číslované zdroje nebo soubory, které pravidla zakazují.
  - **Mluví ve 3. osobě** – persona zmiňuje své příjmení, například „Kant tvrdí…“ nebo „podle Kanta…“. Představení v 1. osobě jako „Jsem Immanuel Kant“ nebo „Jako Kant…“ se nepočítá. Jiný pravopis jména (například „Dalai Lama“) kontrola nepozná.
- Pro osobnosti s podklady se navíc počítají embeddings odpovědi embedding modelem indexu:
  - **Podklady** – nejvyšší kosinová podobnost odpovědi s úryvky předanými modelu (0 až 1). Vyšší hodnota znamená, že odpověď více vychází z podkladů.
  - **Persona** – kolik z 10 nejbližších úryvků celého indexu patří dané osobnosti. Ukazuje, jestli odpověď obsahově odpovídá své osobnosti. Hodnotu ovlivňuje i počet podkladů jednotlivých osobností.
- Tlačítko **Souhrn** nad maticí zobrazí přehled za aktuální porovnání nebo za všechny uložené výsledky:
  - grafy podle modelů: rychlost generování, čas do prvního tokenu, podobnost s podklady, shoda persony a podíl odpovědí s porušeným pravidlem,
  - tabulky podle modelů a osobností se všemi průměry a podíly, nenulová porušení pravidel jsou zvýrazněná.
- Čas do prvního tokenu v souhrnu nezahrnuje načtení modelu do paměti, které jinak zatíží vždy první osobnost ve sloupci. Chyby a přerušené odpovědi se do souhrnu nepočítají.

## Nastavení

- Výchozí nastavení je v **src/api/config.py**. Každou hodnotu lze přepsat souborem **.env** v kořeni projektu, který se do Gitu neukládá:
  ```bash
  # .env
  PERSONALAB_EMBED_MODEL=bge-m3
  PERSONALAB_CHUNK_SIZE=800
  PERSONALAB_CHUNK_OVERLAP=100
  PERSONALAB_TOP_K=4
  PERSONALAB_MAX_ANSWER_SENTENCES=5
  PERSONALAB_EINFRA_API_KEY=sk-...
  ```
- Vzor s popisem je v souboru **.env.example**.
- Dostupné proměnné odpovídají polím třídy `Settings` s předponou `PERSONALAB_`, například `PERSONALAB_DOCUMENTS_DIR` pro složku s podklady. Relativní cesty se berou vůči kořeni projektu.
- V **config.py** je jen nastavení, které má smysl měnit přes **.env**. Technické konstanty, jako jsou časové limity nebo velikosti dávek, jsou na začátku modulu, který je používá.
- `PERSONALAB_MAX_ANSWER_SENTENCES` určuje, kolika větami nejvýše má model odpovídat. Jde o pokyn v promptu, menší modely ho mohou mírně překročit.
- Po změně embedding modelu nebo dělení na úryvky spusťte indexaci znovu. Po úpravě **.env** restartujte backend.

## Struktura projektu

- **src/api/** – backend FastAPI:
  - **routers/** – endpointy
  - **schemas/** – datové třídy požadavků, výsledků a analýzy
  - **repositories/** – práce se soubory osobností, údajů o modelech a výsledků
  - **rag/** – soubory podkladů (**sources.py**), databáze Chroma (**store.py**), indexace (**indexing/**) a vyhledávání se sestavením promptu (**retrieval/**)
  - **generation/** – poskytovatelé modelů Ollama a e-INFRA CZ (**providers.py**), generování odpovědí (**comparison.py**) a měření času a tokenů
  - **analysis/** – automatická analýza odpovědí a souhrn výsledků
- **src/client/** – webové rozhraní v Reactu
- **data/personas/** – JSON konfigurace osobností
- **data/models.json** – výrobci, jejich země a data vydání modelů
- **data/recommended_models.txt** – doporučené modely pro tým
- **data/documents/** – textové podklady osobností
- **data/rag_index/** – vygenerovaný index podkladů, vzniká po indexaci
- **data/results/** – uložené výsledky porovnání
- **requirements.txt** – Python závislosti
- **pyproject.toml** – registrace složky src, aby šly příkazy spouštět z kořene projektu

## Použité technologie

- Python 3.14
- Node.js 24
- React 19.3 + TypeScript 6.0 – webové rozhraní
- react-markdown 10 – vykreslení odpovědí ve formátu Markdown
- flag-icons 7.8 – vlajky zemí výrobců modelů
- Vite 8.3 – vývojový server a build frontendu
- ESLint 10 – kontrola kódu frontendu
- FastAPI 0.162 + Uvicorn 0.54 – backend a streamování odpovědí
- Pydantic 2.14 + Pydantic Settings 2.16 – validace požadavků, konfigurací osobností a nastavení aplikace
- Ollama 0.6 – lokální běh a volání jazykových modelů
- LangChain Core 1.7 + LangChain Ollama 1.1 + LangChain Text Splitters 1.1 – šablony promptů, generování, dělení dokumentů a embeddings
- LangChain OpenAI 1.7 – generování přes API e-INFRA CZ kompatibilní s OpenAI
- Chroma 1.5 + LangChain Chroma 1.2 – lokální vektorová databáze podkladů
