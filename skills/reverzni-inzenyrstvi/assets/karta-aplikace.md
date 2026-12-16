<!-- Poznámky v těchto značkách jsou návod, do hotového dokumentu nepatří. Zkrácená karta končí oddílem 1. Oddíly, které pro aplikaci nemají smysl, vynech a zbylé přečísluj. -->
# Karta aplikace: {Název aplikace}

<!-- Shrnutí čte vedení: celé věty, žádné názvy tříd ani zkratky bez vysvětlení, dohromady nejvýš 150 slov. -->

| Manažerské shrnutí | |
|---|---|
| **Účel** | {co aplikace zajišťuje a pro koho, jedna až dvě věty} |
| **Doporučení** | **{Vyřadit / Zachovat / Aktualizovat / Přepracovat / Nahradit standardním řešením / Sloučit}.** {Odůvodnění jednou větou.} |
| **Hlavní rizika** | {nejvýš tři, podle závažnosti, s dopadem na provoz nebo peníze} |
| **Dopad výpadku** | {co by přestalo fungovat a koho by se to dotklo; co není ověřeno, označit} |
| **Potřebná rozhodnutí** | {nejvýš tři otevřené otázky s odkazem O-xx a s tím, kdo má rozhodnout} |
| **Spolehlivost analýzy** | {X} z {Y} vstupních bodů přečteno. {Co analýza nepokrývá.} |

| Identifikace dokumentu | |
|---|---|
| **Repozitář a verze** | [{FIRMA/APLIKACE}]({adresa}), větev `{větev}`, commit `{prvních 10 znaků sha}` z {datum} |
| **Vlastník aplikace** | {jméno nebo útvar; když není znám: „neurčen“} |
| **Datum analýzy** | {datum} |
| **Stav dokumentu** | {Návrh / Ověřeno vlastníkem}, {rozsah: zkrácená karta / úplná karta} |
| **Klasifikace** | {podle pravidel firmy; když nejsou známa: „Interní, k potvrzení“} |

## 1. Funkční rozsah

<!-- Z pohledu uživatele, 4 až 10 oblastí. Ne seznam tříd. -->

| Oblast | Podporované činnosti | Vstupní body |
|---|---|---|
| | | |

## 2. Architektura

<!-- Nejvýš deset uzlů. Pod diagram pár vět: části a jejich umístění, vrstvy, neobvyklosti, co lze oddělit. Když existuje architektura.md, stačí obrázek, závěr a odkaz. -->

```mermaid
flowchart LR
  uzivatel([Uživatel]) --> web[Webová aplikace]
  web --> db[(Databáze)]
```

## 3. Technologický základ

<!-- Jen to, co rozhoduje: prostředí, server, databáze, rámce a komponenty bez podpory. Ostatní je v komponenty.csv a technologie.md. -->

| Komponenta | Verze | Konec podpory | Poznámka | Doklad |
|---|---|---|---|---|
| | | {datum a zdroj} | {cíl překladu / ověřeno na serveru / používá se ve více verzích} | |

## 4. Data

<!-- Hlavní entity a vztahy. U stavových sloupců životní cyklus jako stateDiagram-v2. U důležitých tabulek kdo čte a kdo zapisuje. -->

## 5. Integrace

| # | Směr | Protistrana | Způsob | Předávaná data | Četnost | Chování při výpadku | Doklad |
|---|---|---|---|---|---|---|---|
| N-01 | | | | | | | |

## 6. Obchodní pravidla

<!-- Seskup podle oblasti. Nad 30 pravidel je přesuň do pravidla.md a zde nech deset nejdůležitějších. -->

### P-01 {Pravidlo jednou větou} [{ověřeno / odvozeno / neznámé}]
{Dvě srozumitelné věty.}
- Doklad: [`{Soubor:řádky}`]({trvalý odkaz})
- Příklad: {vymyšlené údaje → výsledek}

### Chování k posouzení

<!-- Chování, které může být chybou. Popiš, co kód dělá, ne co by měl. Každá položka má otázku. -->

## 7. Role a oprávnění

| Role | Oprávnění | Místo kontroly |
|---|---|---|
| | | |

## 8. Provoz a nasazení

<!-- Sestavení a nasazení, pravidelné úlohy a jejich časy, prostředí a umístění jejich nastavení, postup při výpadku, pokud je zjistitelný. -->

## 9. Rizika

<!-- Bezpečnostní nálezy zde mají jen oblast a závažnost, podrobnosti patří do bezpecnost.md. -->

| # | Závažnost | Riziko | Doklad | Navržené opatření |
|---|---|---|---|---|
| R-01 | {vysoká / střední / nízká} | | | |

## 10. Chybějící podklady

<!-- Definice databáze, plánovač, nastavení serveru, knihovny bez zdroje, podmoduly. U každé položky kdo ji může dodat. -->

## 11. Otevřené otázky

<!-- Seřazené podle významu. -->

| # | Otázka a dosavadní zjištění | Návrh řešení | Rozhoduje |
|---|---|---|---|
| O-01 | | | |

## Příloha A: Slovník pojmů

| Označení v kódu | Význam |
|---|---|
| | |

## Příloha B: Metodika a rozsah analýzy

<!-- Co bylo přečteno, co jen zběžně a co vůbec, použité podklady, neověřená tvrzení. Čísla ze skriptu over_dukazy.py. -->
