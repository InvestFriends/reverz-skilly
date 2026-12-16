<!-- Poznámky v těchto značkách jsou návod, do hotového přehledu nepatří. -->
# Staré aplikace: přehled a návrhy

Stav k {datum} · {N} repozitářů, z toho {M} aplikací · podklad: `inventura.csv`

## Stručně

<!-- Pro vedení, 5 vět: kolik aplikací, v jakém jsou stavu, kde je největší riziko, co se dá rovnou zavřít, co vyžaduje rozhodnutí. -->

| Návrh | Aplikací | Které |
|---|---|---|
| Vypnout | | |
| Nechat být | | |
| Povýšit | | |
| Přepsat | | |
| Nahradit hotovým | | |
| Sloučit | | |

Návrhy vycházejí z kódu. Jestli se aplikace používá a jak je důležitá, z kódu poznat nejde; u každého návrhu je uvedeno, co ověřit předtím, než se rozhodne.

## Přehled aplikací

<!-- Řadit podle důležitosti, kterou řekl uživatel. Když ji nikdo neřekl, podle rizika. -->

| Aplikace | K čemu je | Technologie | Poslední věcná změna | Vlastník | Důležitost | Návrh | Co ověřit | Rozbor |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | [vizitka]({odkaz}) |

## Technologie a verze

<!-- Z komponenty-prehled.md: jen to, na čem stojí víc aplikací nebo co už nemá podporu. Cíl překladu bez podpory je podezření, ne zjištění. Úplné srovnání je v komponenty-prehled.csv a technologie-prehled.csv. -->

| Technologie | Verze | Podpora | Aplikací | Které | Co s tím |
|---|---|---|---|---|---|
| | | | | | |

Nezodpovězených technologických otázek: {N}, nejvíc čeká na {správce databáze}. Dotazníky podle lidí: `dotaznik.csv`.

## Jak spolu aplikace souvisejí

```mermaid
flowchart LR
  a[Aplikace A] -- zapisuje objednávky --> db[(Společná databáze)]
  b[Aplikace B] -- čte --> db
```

<!-- Společné databáze, volané služby, předávané soubory. Pod diagram: které aplikace se nedají řešit samostatně. -->

## Největší rizika

| Riziko | Týká se | Důkaz | Co s tím a do kdy |
|---|---|---|---|
| | | | |

## Kopie a odnože

| Skupina | Repozitáře | Čím se liší | Návrh |
|---|---|---|---|
| | | | |

## Navržené pořadí

1. {co hned: hesla v repozitářích, aplikace bez zdroje, skutečně nepoužívané}
2. {co potřebuje pasport}
3. {co počká}

## Co nevíme

| Otázka | Koho se ptát | Co na tom závisí |
|---|---|---|
| | | |
