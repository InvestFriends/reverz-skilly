# Obchodní pravidla: kde jsou, jak je zapsat a co při přepisu změní výsledek

Obsah: [Co je pravidlo](#co-je-pravidlo) · [Jak je hledat](#jak-je-hledat) · [Kde se schovávají](#kde-se-schovávají) · [Jak je zapsat](#jak-je-zapsat) · [Stejný vzorec, jiný výsledek](#stejný-vzorec-jiný-výsledek) · [Otázky na lidi](#otázky-na-lidi)

## Co je pravidlo

Pravidlo je rozhodnutí firmy, které by platilo, i kdyby aplikace neexistovala: kdo má nárok na slevu, do kdy se smí reklamovat, jak se počítá provize. Že se heslo ukládá jako hash nebo že seznam stránkuje po dvaceti, je technické řešení; to patří do popisu stavby, ne mezi pravidla.

Zkouška: zeptal by se na to člověk z byznysu? Když ano, je to pravidlo.

## Jak je hledat

Čtení odshora dolů je pomalé a pravidla v něm splývají s obsluhou. Rychlejší je jít po stopách:

1. **Od výstupů zpátky.** Vezmi fakturu, sestavu nebo export a ke každému číslu dohledej, odkud se vzalo.
2. **Po chybových hláškách.** Každá hláška pro uživatele („Částka překračuje denní limit“) je pravidlo napsané lidskou řečí. Vypiš soubory s texty (`.resx`, `messages*.properties`, tabulky hlášek) a ke každé hlášce najdi podmínku, která ji spustí.
3. **Po stavech.** Najdi stavový sloupec a všechna místa, kde se mění. Kdo, kdy a za jaké podmínky ho smí změnit, jsou pravidla.
4. **Po penězích, datech a právech.** Kde se násobí, zaokrouhluje, porovnává datum nebo ověřuje role.
5. **Po konstantách.** Číslo v podmínce je limit, sazba nebo kód. U každého zjisti význam, nebo přiznej, že ho neznáš.
6. **Po výjimkách.** Podmínka na konkrétní ID, IČO, pobočku nebo datum (`if (zakaznikId == 4711)`) je skoro vždy dohoda, o které už nikdo neví.
7. **Po číselnících.** Tabulky typů, sazeb a platností jsou pravidla uložená v datech. V kódu najdeš jen to, jak se používají.

## Kde se schovávají

| Vrstva | Typická místa |
|---|---|
| Obrazovka | validace ve formuláři a v JavaScriptu, zamčená a skrytá pole, výchozí hodnoty, obsah rozbalovacích seznamů |
| Aplikace | služby, obsluha událostí tlačítek, filtry a interceptory, aspekty, konvertory |
| Dotazy | `WHERE` s konstantami, `CASE` a `DECODE`, vnější spojení, která tiše vynechají řádky |
| Databáze | triggery, procedury, omezení `CHECK`, výchozí hodnoty, počítané sloupce, pohledy |
| Dávky | pořadí kroků, filtry a součty v třídicích krocích, co se stane při opakovaném spuštění |
| Nastavení | limity, sazby, přepínače funkcí, seznamy příjemců, rozdíly mezi prostředími |
| Sestavy | vzorce v Crystal Reports, SSRS nebo JasperReports, podmíněné formátování |
| Mimo kód | makra v Excelu, pravidla v poště, ruční krok v papírovém postupu |

Když stejné pravidlo najdeš na dvou místech, porovnej je. Ve starých aplikacích se liší často (formulář pustí 10 000, procedura odmítne nad 5 000) a platí to, které se provede poslední.

## Jak je zapsat

Jedno pravidlo, jedno rozhodnutí. Nadpis musí dávat smysl i bez čtení zbytku.

| Špatně | Proč | Dobře |
|---|---|---|
| „Systém validuje částku.“ | neříká jak | „Převod nad 100 000 Kč musí schválit druhý uživatel s rolí VEDOUCÍ.“ |
| „Metoda `calcFee()` vrací `amt * 0.015`, když `typ == 2`.“ | je to kód, ne pravidlo | „Poplatek za expresní převod je 1,5 % z částky.“ |
| „Pravděpodobně se kontroluje limit.“ | odhad bez dokladu | štítek „neznámé“ a otázka |

Nezapomeň na to, co se ztrácí nejčastěji:

- **Hranice**: „nad 5 let“, nebo „od 5 let včetně“? Opiš přesně to, co dělá `>` a `>=`.
- **Odkdy**: od podpisu, účinnosti, první platby? Podle kterého data a v jakém časovém pásmu?
- **Pořadí**: sleva se počítá před DPH, nebo po ní? Když platí dvě slevy, sčítají se, nebo vyhraje vyšší?
- **Prázdná hodnota**: co se stane, když údaj chybí? Často nic, a to je taky pravidlo.
- **Zaokrouhlení**: kdy, na kolik míst a jakým způsobem.

Příklad vždy s vymyšlenými údaji a s konkrétním výsledkem. Je z něj rovnou testovací případ pro novou aplikaci.

Tři věci hlídá kontrolní skript a je levnější je dodržet hned:

- **Štítek jistoty** je přesně `[ověřeno]`, `[odvozeno]`, nebo `[neznámé]`. Upřesnění („ověřeno jen pro tuzemské doklady“) patří do textu pravidla.
- **Jedno číslo, jedno pravidlo.** Pravidlo se definuje jednou, nadpisem `### P-07 …`. Jinde se na ně odkazuje (`[P-07](pravidla.md)`), neopisuje se.
- **Chování k posouzení** je řádek tabulky s číslem `K-01`, popisem toho, co kód dělá, odkazem na kód a otázkou. Bez dokladu ho nikdo neposoudí.

## Stejný vzorec, jiný výsledek

Tyhle rozdíly způsobí, že správně přepsaný vzorec vrátí jiné číslo. Když na ně narazíš v místě, kde se počítají peníze nebo lhůty, napiš k pravidlu, jak se chová stará aplikace.

**Zaokrouhlení poloviny (2,5 na celé číslo)**

| Kde | Výsledek | Způsob |
|---|---|---|
| SQL Server `ROUND`, Excel `ROUND`, PHP `round`, COBOL `ROUNDED`, Oracle `ROUND` (typ `NUMBER`) | 3 | od nuly, tedy −2,5 → −3 |
| .NET `Math.Round`, VB6 a VBA `Round` a `CInt`, Python 3 `round`, Java `DecimalFormat` | 2 | k sudé číslici, 3,5 → 4 |
| Java a JavaScript `Math.round` | 3 | nahoru, tedy −2,5 → −2 |
| COBOL bez `ROUNDED`, převod na `int` v Javě a C# | 2 | uříznutí |

Ve VB6 navíc `Round` a `Format` zaokrouhlují každý jinak a Excel se liší od vlastního VBA.

**Čísla a dělení**

- `7 / 2` je v Javě, C# a SQL Serveru 3, ve VB a Oracle 3,5. Python 2 vrací 3, Python 3 vrací 3,5.
- Peníze v typu `float` nebo `double` mají drobné chyby (0,1 + 0,2 není přesně 0,3). Stará aplikace s nimi ale žije a nová se od ní o haléř odchýlí; rozhodnout musí člověk.
- VB6 `Currency` drží přesně čtyři desetinná místa, COBOL jen tolik, kolik má pole, a zbytek zahodí bez varování.

**Datum a čas**

- `DATEDIFF(year, …)` v SQL Serveru počítá překročené hranice roku, ne celé roky: od 31. 12. do 1. 1. je to 1.
- Java `SimpleDateFormat` bez `setLenient(false)` vezme 31. 2. a udělá z něj začátek března.
- Dvoumístné roky mají v každém systému jiný zlom mezi 19xx a 20xx.
- Přičtení měsíce ke 31. lednu dává jinde 28. 2. a jinde 3. 3.

**Text a prázdné hodnoty**

- V Oracle je prázdný řetězec totéž co `NULL`, jinde ne.
- SQL Server ignoruje při porovnání mezery na konci a obvykle i velikost písmen, Java a C# ne.
- České řazení (`ch` za `h`), EBCDIC (písmena před číslicemi) a ASCII řadí stejný seznam pokaždé jinak.

**Spolknuté chyby**

`On Error Resume Next`, `WHEN OTHERS THEN NULL` a prázdný `catch` znamenají, že skutečné chování při chybě je „pokračuj dál s tím, co v proměnné zrovna je“. Napiš to k pravidlu, přepis to jinak neúmyslně změní.

## Otázky na lidi

Otázka má být taková, aby na ni šlo odpovědět jednou větou bez otevírání kódu:

> **O-03** Sleva za věrnost se počítá od data podpisu ([kód](…)), příručka na straně 12 ale mluví o účinnosti smlouvy. Platí podpis? Navrhuju zachovat podpis, protože tak aplikace účtuje od roku 2011. *(zeptat se: obchod)*

Tedy: co jsi našel, oba doklady, tvůj návrh a koho se ptát. Seřaď je podle toho, kolik na nich záleží, ne podle pořadí v kódu.
