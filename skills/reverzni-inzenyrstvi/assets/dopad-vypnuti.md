<!-- Poznámky v těchto značkách jsou návod, do hotového dokumentu nepatří. -->
# Dopadová analýza ukončení provozu: {Název aplikace}

<!-- Nikdy nepiš „aplikaci nikdo nepoužívá“, jen „v prohledaném kódu nebyla nalezena závislost“. -->

| Manažerské shrnutí | |
|---|---|
| **Závěr** | {Ukončení je možné / možné za podmínek / nelze doporučit.} |
| **Prokazatelně dotčení** | |
| **Neověřené závislosti** | |
| **Podmínky ukončení** | |
| **Rozsah analýzy** | {N} repozitářů včetně {A} archivovaných, větve {které}, stav k {datum} |

## 1. Zjištěné závislosti

| Závislý subjekt | Využívaná služba | Doklad | Jistota | Podmínka před ukončením |
|---|---|---|---|---|
| | | | {ověřeno / odvozeno} | |

## 2. Závislosti, které nelze ověřit z kódu

| Možný uživatel | Způsob ověření | Odpovědná role |
|---|---|---|
| koncoví uživatelé | přístupové logy za posledních 13 měsíců, aby se zachytila i roční uzávěrka | správce serveru |
| makra a sestavy napojené na databázi | přehled spojení do databáze podle účtu a programu | správce databáze |
| jiné systémy a partneři | pravidla firewallu, logy webového serveru | síťový tým |
| plánované úlohy | výpis z plánovače | provoz |

## 3. Nakládání s daty

<!-- Co se musí uchovat, jak dlouho a podle čeho. Kdo se na ně bude po vypnutí ptát a jak se k nim dostane. -->

## 4. Postup ukončení

1. Ověřit tabulku výše a doplnit, co se zjistí.
2. Oznámit termín uživatelům a vlastníkům napojených systémů.
3. Zkušební odpojení na {dohodnutou dobu}: aplikaci znepřístupnit, ale nemazat. Evidovat hlášené dopady. Vybrat období, kdy se používá, ne prázdniny.
4. Záloha databáze, konfigurace a instalace. Vyzkoušet, že se dá obnovit.
5. Vypnutí, zrušení přístupů, účtů, certifikátů a naplánovaných úloh.
6. Repozitář archivovat, nemazat.

Obnovení provozu: {v jaké lhůtě a kdo odpovídá}.
