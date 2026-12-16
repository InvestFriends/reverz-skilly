<!-- Poznámky v těchto značkách jsou návod, do hotového dokumentu nepatří. Pohledy, které nemají smysl, vynech. -->
# Architektura: {Název aplikace}

| Shrnutí | |
|---|---|
| **Stavba** | {části, vrstvy a těžiště logiky} |
| **Hlavní omezení** | {co brání změnám nebo provozu ve více instancích} |
| **Doporučený první krok** | |
| **Repozitář a verze** | [{FIRMA/APLIKACE}]({adresa}), commit `{prvních 10 znaků sha}`, {datum}; doplňuje [kartu aplikace](karta-aplikace.md) |

## 1. Okolí systému

```mermaid
flowchart LR
  uzivatel([Uživatel]) --> app[Aplikace]
  app --> jina[Jiný systém]
```

<!-- Uživatelé a napojené systémy. Podrobnosti jsou v kartě aplikace, zde jen obrázek a závěr. -->

## 2. Komponenty a nasazení

| Komponenta | Účel | Technologie a verze | Umístění | Jistota | Doklad |
|---|---|---|---|---|---|
| | | | {server, nebo neznámé} | {ověřeno / odvozeno / neznámé} | |

## 3. Moduly

```mermaid
flowchart TD
  web[web] --> sluzby[služby]
  sluzby --> data[data]
```

| Modul | Odpovědnost | Závislosti | Oddělitelnost | Doklad |
|---|---|---|---|---|
| | | | {ano / ne a proč} | |

<!-- Pod tabulku: kruhové závislosti a nejslabší vazba, místa, kde se obchází vrstvy, společné tabulky. -->

## 4. Průběh operace: {nejdůležitější operace}

```mermaid
sequenceDiagram
  participant U as Uživatel
  participant W as Web
  participant D as Databáze
  U->>W: odešle
  W->>D: zapíše
```

<!-- Kde začíná a končí transakce, co se stane při chybě uprostřed. -->

## 5. Průřezové oblasti

| Oblast | Současný stav | Dopad přechodu na novou platformu | Jistota | Doklad |
|---|---|---|---|---|
| Přihlášení a oprávnění | | | | |
| Stav a relace | | | | |
| Transakce a souběžná práce | | | | |
| Chování při výpadku okolí | | | | |
| Logování a dohled | | | | |
| Mezipaměť | | | | |
| Nastavení a prostředí | | | | |
| Kódování, čas a čísla | | | | |

## 6. Architektonická rozhodnutí

<!-- Co je rozhodnuto a jak se to projevuje. Důvod jen, když je doložený (commit, dokument), jinak „důvod neznámý“. -->

| Rozhodnutí | Doklad | Důvod | Důsledek |
|---|---|---|---|
| | | | |

## 7. Překážky změn

| Překážka | Dopad | Doklad | Doporučený první krok |
|---|---|---|---|
| | | | |
