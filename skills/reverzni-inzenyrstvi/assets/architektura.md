<!-- Poznámky v těchto značkách jsou návod, do hotového dokumentu nepatří. Pohledy, které nemají smysl, vynech. -->
# Architektura: {Název aplikace}

Repozitář [{FIRMA/APLIKACE}]({adresa}) · verze `{větev}` @ `{prvních 10 znaků sha}` · {datum} · doplňuje [pasport](pasport.md)

## Stručně

<!-- 3 až 5 vět: z jakých částí se skládá, na čem stojí, kde je těžiště logiky, co je na stavbě neobvyklé a co brání změnám. -->

## Okolí

```mermaid
flowchart LR
  uzivatel([Uživatel]) --> app[Aplikace]
  app --> jina[Jiný systém]
```

<!-- Kdo ji používá a s čím mluví. Podrobnosti o napojeních jsou v pasportu, tady jen obrázek a věta, co z něj plyne. -->

## Části a nasazení

| Část | Co dělá | Technologie a verze | Kde běží | Jistota | Důkaz |
|---|---|---|---|---|---|
| | | | {server, nebo neznámé} | {ověřeno / odvozeno / neznámé} | |

## Moduly

```mermaid
flowchart TD
  web[web] --> sluzby[služby]
  sluzby --> data[data]
```

| Modul | Za co odpovídá | Na čem závisí | Jde oddělit? | Důkaz |
|---|---|---|---|---|
| | | | {ano / ne a proč} | |

<!-- Pod tabulku: kruhové závislosti a nejslabší vazba, místa, kde se obchází vrstvy, společné tabulky. -->

## Jak proběhne {nejdůležitější operace}

```mermaid
sequenceDiagram
  participant U as Uživatel
  participant W as Web
  participant D as Databáze
  U->>W: odešle
  W->>D: zapíše
```

<!-- Kde začíná a končí transakce, co se stane při chybě uprostřed. -->

## Průřezové věci

| Oblast | Jak to je | Co se změní na nové platformě | Jistota | Důkaz |
|---|---|---|---|---|
| Přihlášení a oprávnění | | | | |
| Stav a relace | | | | |
| Transakce a souběžná práce | | | | |
| Chování při výpadku okolí | | | | |
| Logování a dohled | | | | |
| Mezipaměť | | | | |
| Nastavení a prostředí | | | | |
| Kódování, čas a čísla | | | | |

## Rozhodnutí, která jsou v kódu vidět

<!-- Co je rozhodnuto a jak se to projevuje. Důvod jen, když je doložený (commit, dokument), jinak „důvod neznámý“. -->

| Rozhodnutí | Kde je vidět | Důvod | Důsledek |
|---|---|---|---|
| | | | |

## Co brání změnám

| Překážka | Co způsobuje | Důkaz | Nejlevnější první krok |
|---|---|---|---|
| | | | |
