<!-- Poznámky v těchto značkách jsou návod, do hotového pasportu nepatří. Vizitka = jen první strana, po „Co aplikace umí“. -->
# {Název aplikace}

Repozitář [{FIRMA/APLIKACE}]({adresa}) · verze `{větev}` @ `{prvních 10 znaků sha}` z {datum} · rozbor z {datum} · hloubka: {vizitka / pasport}

## Stručně

<!-- 3 až 5 vět pro člověka, který rozhoduje a nečte kód. Co aplikace dělá a pro koho. Na čem stojí. Co by se stalo, kdyby zítra přestala běžet. Co s ní doporučuješ a proč. -->

| | |
|---|---|
| **Návrh** | {Vypnout / Nechat být / Povýšit / Přepsat / Nahradit hotovým / Sloučit}: {jednou větou proč} |
| **Kdo ji používá** | {role podle kódu; skutečné používání ověřit u vlastníka} |
| **Technologie** | {jazyk, rámec, server, databáze s verzemi; co už nemá podporu a podle jakého zdroje} |
| **Data** | {databáze, hlavní entity, zhruba kolik tabulek} |
| **Napojená na** | {protistrany jmény} |
| **Poslední věcná změna** | {datum a čeho se týkala} |
| **Spolehlivost rozboru** | přečteno {X} z {Y} vstupních bodů; {co rozbor nepokrývá} |

**Co rozhodne nejvíc:** {nejvýš tři otázky z konce dokumentu}

## Co aplikace umí

<!-- Z pohledu uživatele, seskupené do 4 až 10 oblastí. Ne seznam tříd. -->

| Oblast | Co v ní jde dělat | Vstupní body |
|---|---|---|
| | | |

## Jak je postavená

<!-- Nejvýš deset uzlů. Pod diagram pár vět: části a kde běží, vrstvy, jak spolu mluví, co je na stavbě neobvyklé, co jde oddělit. Když existuje architektura.md, nech tu jen obrázek, závěr a odkaz. -->

```mermaid
flowchart LR
  uzivatel([Uživatel]) --> web[Webová aplikace]
  web --> db[(Databáze)]
```

## Na čem stojí

<!-- Jen to, co rozhoduje: prostředí, server, databáze, rámce a věci bez podpory. Úplný seznam je v komponenty.csv, ostatní technologické odpovědi v technologie.md. -->

| Komponenta | Verze | Podpora | Poznámka | Důkaz |
|---|---|---|---|---|
| | | {do kdy, podle čeho} | {cíl překladu / ověřeno na serveru / stejná věc ve víc verzích} | |

## Data

<!-- Hlavní entity a vztahy. U stavových sloupců životní cyklus jako stateDiagram-v2. U důležitých tabulek kdo čte a kdo zapisuje. -->

## Napojení na okolí

| # | Směr | Protistrana | Jak | Co se předává | Kdy | Když selže | Důkaz |
|---|---|---|---|---|---|---|---|
| N-01 | | | | | | | |

## Obchodní pravidla

<!-- Seskup podle oblasti. Nad 30 pravidel je přesuň do pravidla.md a tady nech deset nejdůležitějších. -->

### P-01 {Pravidlo jednou větou} [{ověřeno / odvozeno / neznámé}]
{Dvě věty lidskou řečí.}
- Kde: [`{Soubor:řádky}`]({trvalý odkaz})
- Příklad: {vymyšlené údaje → výsledek}

### Chování, které vypadá jako chyba

<!-- Popiš, co kód dělá, ne co by měl. Každá položka má otázku. -->

## Role a oprávnění

| Role | Co smí | Kde se to kontroluje |
|---|---|---|
| | | |

## Provoz

<!-- Jak se sestavuje a nasazuje. Co běží pravidelně a kdy. Prostředí a kde je jejich nastavení. Co dělat, když to spadne, pokud se to dá zjistit. -->

## Rizika

<!-- Bezpečnostní díry tu mají jen oblast a závažnost, podrobnosti patří do bezpecnost.md. -->

| # | Závažnost | Riziko | Důkaz | Co s tím |
|---|---|---|---|---|
| R-01 | {vysoká / střední / nízká} | | | |

## Co v repozitáři chybí

<!-- Definice databáze, plánovač, nastavení serveru, knihovny bez zdroje, podmoduly. U každé položky kdo ji může dodat. -->

## Otázky

<!-- Seřazené podle toho, kolik na nich záleží. -->

| # | Otázka a co o ní víme | Návrh | Koho se ptát |
|---|---|---|---|
| O-01 | | | |

## Slovníček

| V kódu | Znamená |
|---|---|
| | |

## Jak rozbor vznikl

<!-- Co bylo přečteno, co jen zběžně a co vůbec. Které nástroje a podklady. Co z popsaného není ověřené. Čísla ze skriptu over_dukazy.py. -->
