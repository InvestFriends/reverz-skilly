<!-- Poznámky v těchto značkách jsou návod, do hotového dokumentu nepatří. -->
# {Název aplikace}: co se stane, když ji vypneme

Rozbor z {datum} · prohledáno {N} repozitářů včetně {A} archivovaných, větve: {které}

## Stručně

<!-- 3 věty: kdo je prokazatelně zasažený, co je nejisté, jestli se dá vypnout a za jakých podmínek. Nikdy nepiš „nikdo ji nepoužívá“, jen „v kódu jsme nenašli“. -->

## Kdo na ní stojí

| Kdo | Co z ní potřebuje | Důkaz | Jistota | Co musí být hotové před vypnutím |
|---|---|---|---|---|
| | | | {ověřeno / odvozeno} | |

## Co z kódu poznat nejde

| Možný uživatel | Kde to ověřit | Kdo to umí |
|---|---|---|
| lidé | přístupové logy za posledních 13 měsíců, aby se zachytila i roční uzávěrka | správce serveru |
| makra a sestavy napojené na databázi | přehled spojení do databáze podle účtu a programu | správce databáze |
| jiné systémy a partneři | pravidla firewallu, logy webového serveru | síťový tým |
| plánované úlohy | výpis z plánovače | provoz |

## Co s daty

<!-- Co se musí uchovat, jak dlouho a podle čeho. Kdo se na ně bude po vypnutí ptát a jak se k nim dostane. -->

## Postup

1. Ověřit tabulku výše a doplnit, co se zjistí.
2. Oznámit termín lidem a vlastníkům napojených systémů.
3. Zkušební odpojení na {dohodnutou dobu}: aplikaci znepřístupnit, ale nemazat. Sledovat, kdo se ozve. Vybrat období, kdy se používá, ne prázdniny.
4. Záloha databáze, konfigurace a instalace. Vyzkoušet, že se dá obnovit.
5. Vypnutí, zrušení přístupů, účtů, certifikátů a naplánovaných úloh.
6. Repozitář archivovat, nemazat.

Návrat zpátky: {jak rychle a kdo}.
