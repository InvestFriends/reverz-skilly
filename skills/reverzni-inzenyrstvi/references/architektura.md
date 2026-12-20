# Architektura z kódu

U staré aplikace se architektura nečte z dokumentace, ta bývá ztracená nebo popisuje původní záměr. Odvozuje se z toho, co je v kódu a v nastavení. Cílem není hezký obrázek, ale odpověď na tři otázky: z čeho se aplikace skládá, co na čem závisí a co se dá měnit samostatně.

Výstup patří do `reverz/APLIKACE/architektura.md` podle šablony `<skill>/assets/architektura.md`. U malé aplikace stačí oddíl Architektura v kartě aplikace a samostatný soubor nedělej.

## Postup

1. **Přečti `moduly.md`.** Dělá ho `otisk.py`, samostatně `architektura.py`. Jsou v něm nasaditelné části, moduly, diagram závislostí, kruhy, nejpoužívanější soubory a u COBOLu tabulka, kdo který program spouští a volá.
2. **Oprav dělení.** Skript dělí podle projektů a složek. Když je kód v jedné hromadě, rozděl ho podle předpon jmen, oblastí funkcí nebo tabulek a napiš, podle čeho. Jemnost se mění přes `--modulu 25`. Kde leží vedle sebe desítky projektů, nechá skript samostatně ty největší a zbytek spojí do modulu „kořen“; podívej se, co v něm je. Migrační skripty databáze tvoří vlastní moduly bez vazeb: nejsou částí aplikace, jen historií změn.
3. **Ověř vrstvy na jednom průchodu.** Vezmi typický zápis (uložení objednávky) a projdi ho od obrazovky po databázi. Odpovídá tomu, co kreslí diagram? U starých aplikací často ne: obrazovka volá proceduru rovnou a „servisní vrstva“ jen přeposílá.
4. **Doplň vazby, které nejsou v importech** (tabulka níže). Právě ty rozhodují, co se rozbije.
5. **Nakresli pohledy**, které mají pro aplikaci smysl, a každý do deseti uzlů. Pod obrázek patří věta, co z něj plyne.
6. **Pojmenuj rozhodnutí a dluhy.** Proč je to postavené takhle, se z kódu pozná zřídka. Piš, co vidíš, a důvod označ jako odvozený nebo neznámý.

## Vazby, které v importech nejsou

| Vazba | Kde ji hledat |
|---|---|
| dva moduly sdílejí tabulku | `otisk.md`, tabulky podle čtení a zápisu; kdo zapisuje a kdo jen čte |
| logika v databázi | triggery a procedury, které se spustí samy |
| volání podle jména | `Class.forName`, `getBean`, `CreateObject`, `call_user_func`, jména programů v proměnných |
| zapojení v nastavení | Spring XML, Struts, `web.xml`, `web.config`, číselník tříd v databázi |
| předání přes soubor nebo frontu | jeden modul zapisuje do složky, druhý ji hlídá |
| stav v relaci | jedna stránka uloží objekt do relace, pět dalších ho čeká |
| pořadí dávek | plánovač, JCL, závislost na tom, že noční úloha skončí dřív než ranní |
| společné statické proměnné | funguje v jedné instanci, ve dvou už ne |

## Pohledy

| Pohled | Odpovídá na | Odkud ho vzít |
|---|---|---|
| **Okolí** | kdo aplikaci používá a s čím mluví | napojení z otisku, role, vstupní body |
| **Části a nasazení** | co se instaluje kam, jakou technologií a v jaké verzi | `moduly.md`, `komponenty.md`, Dockerfile, skripty nasazení; skutečnost potvrdí správce |
| **Moduly** | co na čem závisí a co jde oddělit | `moduly.md` po opravě dělení |
| **Průchod** | co se stane při jedné důležité operaci, kde začíná a končí transakce | čtení kódu od vstupního bodu k datům, `sequenceDiagram` |
| **Data** | které moduly které tabulky vlastní | tabulky podle čtení a zápisu |

Víc než jeden až dva průchody nekresli. Vyber ten, na kterém stojí peníze, a ten, který je nejsložitější.

## Průřezové věci

Na tyhle věci se při přepisu zapomíná, protože nejsou v žádném modulu. Ke každé patří, jak to je, kde to je a co by se změnilo na nové platformě. Odpovídají na ně i technologické otázky v závorce.

- přihlášení a oprávnění (T-25, T-26)
- stav a relace (T-30)
- transakce a souběžná práce (T-31)
- časové limity a chování při výpadku okolí (T-22)
- logování a dohled (T-37, T-38)
- mezipaměť (T-36)
- nastavení a prostředí (T-13)
- kódování, čas a čísla (T-19)

## Co u starých aplikací čekat

| Stavba | Jak se pozná | Co to znamená |
|---|---|---|
| Dvě vrstvy: okno a databáze | Delphi, VB6, PowerBuilder, Access; dotazy přímo v událostech tlačítek | pravidla jsou v oknech, před přepisem se musí vytáhnout |
| Logika v databázi | malé aplikace, obří balíky PL/SQL nebo T-SQL | aplikace je jen tenký klient, architektura je v databázi |
| Stránka dělá všechno | Classic ASP, PHP bez rámce, JSP se skriptlety | modul je stránka; hledej společné vkládané soubory |
| Vrstvy na papíře | `service` i `dao` existují, ale jen přeposílají | počet vrstev nic neříká, podívej se, kde se rozhoduje |
| Společná databáze místo služeb | víc aplikací zapisuje do stejných tabulek | nejde je měnit ani vypnout po jedné |
| Dávky jako páteř | JCL, cron, noční úlohy; online část jen sbírá vstupy | pořadí a časy jsou součást architektury |
| Dvě generace vedle sebe | dva rámce, dva způsoby přístupu k datům, složka `new` nebo `v2` | zastavený přepis; zjisti, která polovina platí |

Kruhové závislosti mezi moduly znamenají, že se tyhle části dají měnit jen společně. Uveď, která vazba je nejslabší, tedy kde by se kruh přerušil nejlevněji.

## Čemu nevěřit

- Diagram z importů ukazuje, co se *překládá* společně, ne co se *volá* často ani co je důležité.
- Vrstva v `moduly.md` je odhad podle jména a obsahu. `UserManager` může být obrazovka.
- „Nikdo na ně neodkazuje“ není mrtvý kód, dokud neprověříš tabulku vazeb výše.
- Počet instancí, servery a síť z repozitáře nepoznáš. Když to není v nasazovacích skriptech, patří to do otázek.
