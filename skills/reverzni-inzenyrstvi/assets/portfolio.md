<!-- Poznámky v těchto značkách jsou návod, do hotového přehledu nepatří. -->
# Portfolio stávajících aplikací: stav a doporučení

<!-- Shrnutí čte vedení, nejvýš 150 slov, bez technických výrazů. -->

| Manažerské shrnutí | |
|---|---|
| **Rozsah** | {M} aplikací v {N} repozitářích, stav k {datum} |
| **Celkový stav** | |
| **Hlavní rizika** | {nejvýš tři} |
| **Doporučený postup** | |
| **Potřebná rozhodnutí** | {co a kdo} |
| **Omezení** | Využívání a důležitost aplikací nelze zjistit z kódu, doplňují je vlastníci. |

## 1. Souhrn doporučení

| Doporučení | Aplikací | Které |
|---|---|---|
| Vyřadit | | |
| Zachovat | | |
| Aktualizovat | | |
| Přepracovat | | |
| Nahradit standardním řešením | | |
| Sloučit | | |

Podmínky, které je nutné ověřit před rozhodnutím, jsou uvedeny u jednotlivých aplikací.

## 2. Přehled aplikací

<!-- Řadit podle důležitosti, kterou řekl uživatel. Když ji nikdo neřekl, podle rizika. -->

| Aplikace | Účel | Technologie | Poslední věcná změna | Vlastník | Důležitost | Doporučení | Podmínka k ověření | Karta |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | [karta]({odkaz}) |

## 3. Technologie a verze

<!-- Z komponenty-prehled.md: jen to, na čem stojí víc aplikací nebo co už nemá podporu. Cíl překladu bez podpory je podezření, ne zjištění. Úplné srovnání je v komponenty-prehled.csv a technologie-prehled.csv. -->

| Technologie | Verze | Podpora | Aplikací | Které | Navržené opatření |
|---|---|---|---|---|---|
| | | | | | |

Nezodpovězených technologických otázek: {N}, nejvíce přísluší roli {správce databáze}. Dotazník podle odpovědných osob: `dotaznik.csv`.

## 4. Vazby mezi aplikacemi

```mermaid
flowchart LR
  a[Aplikace A] -- zapisuje objednávky --> db[(Společná databáze)]
  b[Aplikace B] -- čte --> db
```

<!-- Společné databáze, volané služby, předávané soubory. Pod diagram: které aplikace se nedají řešit samostatně. -->

## 5. Hlavní rizika

| Riziko | Dotčené aplikace | Doklad | Navržené opatření a termín |
|---|---|---|---|
| | | | |

## 6. Duplicitní a odvozené aplikace

| Skupina | Repozitáře | Rozdíly | Doporučení |
|---|---|---|---|
| | | | |

## 7. Harmonogram

1. {co hned: hesla v repozitářích, aplikace bez zdroje, skutečně nepoužívané}
2. {co vyžaduje úplnou kartu}
3. {co lze odložit}

## 8. Otevřené otázky

| Otázka | Kdo může odpovědět | Význam pro rozhodnutí |
|---|---|---|
| | | |
