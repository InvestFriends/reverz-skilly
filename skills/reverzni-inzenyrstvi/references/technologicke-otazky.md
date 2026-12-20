# Technologické otázky

Standardně se odpovídá jen na **14 hlavních (★)**. Všech 50 (`otazky.py … --vsechny`) má smysl, když se aplikace bude přepisovat, povyšovat nebo vypínat. Stejné znění u každé aplikace dovoluje srovnání.

- Odpovídej věcně a konkrétně jednou nebo dvěma větami: „Tomcat 8.5.34, jedna instance na serveru app07“.
- Jistota je **ověřeno**, **odvozeno**, **neznámé**, nebo **netýká se**, bez dalších slov. Upřesnění („ověřeno jen pro produkci“) patří do odpovědi; jiný text ve sloupci kontrolní skript odmítne. U prvních dvou patří do posledního sloupce důkaz, u neznámých zůstává, koho se ptát.
- Na otázky o provozu je odpověď ze serveru cennější než z kódu. Když se liší, zapiš obě.

Nejdůležitější navíc: pro vypnutí T-23, T-24 a T-44, pro přepis T-16, T-19, T-30, T-31, T-47 a T-50, pro povýšení verzí T-07 až T-09, T-48 a T-50.

## Běh a platforma

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-01 ★ | Jaký jazyk a běhové prostředí aplikace používá a v jaké verzi? | `komponenty.md`; na serveru `java -version`, `php -v`, registr .NET | správce serveru |
| T-02 ★ | Jaký webový nebo aplikační server používá a v jaké verzi? | popisy serverů (`weblogic.xml`, `web.config`, `context.xml`), Dockerfile, `komponenty.md` | správce serveru |
| T-03 ★ | Na kolika serverech a na jakém operačním systému je provozována a jaká má prostředí (vývojové, testovací, produkční)? | nastavení pro prostředí, `replicas`, skripty nasazení; skutečnost zná jen provoz | správce serveru |
| T-04 | Je vázána na konkrétní server pevnými cestami, registry, COM, ovladači, IP adresami nebo certifikáty? | pevné cesty a adresy v kódu, `CreateObject`, `DllImport`, `Registry` | vývojář nebo dodavatel |
| T-05 | Které součásti je nutné nainstalovat pro zprovoznění na novém serveru? | README, instalační postup, Dockerfile, instalátor; porovnej s tím, co kód opravdu používá | vývojář nebo dodavatel |

## Rámce a knihovny

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-06 ★ | Na jakých rámcích je postavena a v jakých verzích? | `komponenty.md`, oddíl Na čem aplikace stojí | vývojář nebo dodavatel |
| T-07 | Které knihovny jsou bez podpory nebo obsahují známé zranitelnosti? | `komponenty.py --podpora`; upozornění Dependabotu na GitHubu, pokud jsou zapnutá | bezpečnost |
| T-08 | Které knihovny jsou vlastní nebo upravené a ke kterým chybí zdrojový kód? | soubory jar a dll v repozitáři bez verze a bez výrobce, tabulka Verze v repozitáři není | vývojář nebo dodavatel |
| T-09 | Jaké komerční komponenty a licence vyžaduje a jsou licence přenositelné? | poznámka o licenci v `komponenty.md`, soubory `.lic`, `licenses.licx` | vlastník aplikace |

## Sestavení a nasazení

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-10 ★ | Je aplikaci možné v současnosti sestavit, jakým nástrojem a z jakých zdrojů závislostí? | sestavovací soubory, adresy firemních repozitářů, odkazy na soubory mimo repozitář | vývojář nebo dodavatel |
| T-11 | Kdo a jak provádí nasazení, jak dlouho trvá a vyžaduje odstávku? | Jenkinsfile, pipeline, `.pubxml`, skripty deploy | správce serveru |
| T-12 | Odpovídá kód v repozitáři verzi v provozu? | značky verzí a větve; porovnat datum a velikost nasazených souborů nebo verzi ve stránce | správce serveru |
| T-13 | Čím se liší konfigurace jednotlivých prostředí a kde je uložena? | soubory pro prostředí, proměnné prostředí, JNDI, nastavení mimo repozitář | správce serveru |
| T-14 | Jakým způsobem se obnoví předchozí verze po neúspěšném nasazení? | skripty nasazení, změny databáze bez cesty zpět | správce serveru |

## Data

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-15 ★ | Jakou databázi a verzi používá a které další systémy k ní přistupují? | připojení v nastavení, `komponenty.md`; ostatní aplikace zná jen databáze (`databaze.md`) | správce databáze |
| T-16 | Jakým způsobem přistupuje k datům (mapování, ruční dotazy, procedury) a kolik logiky je v databázi? | `otisk.md`, oddíl Data; procedury a triggery v repozitáři i mimo něj | správce databáze |
| T-17 ★ | Jaký je objem dat, tempo růstu a pravidla archivace? | úlohy na promazávání; velikosti řekne jen databáze | správce databáze |
| T-18 | Jakým způsobem se mění struktura databáze: migrace, ruční skripty, nebo přímý zásah v provozu? | Flyway, Liquibase, `Migrations/`, číslované skripty | správce databáze |
| T-19 | V jakém kódování a řazení jsou data uložena a jak se ukládá čas, měna a desetinná čísla? | kolace, `charset`, typy sloupců s penězi, časová pásma; viz `pravidla.md` | správce databáze |
| T-20 | Jaké soubory a úložiště mimo databázi používá a kdo zajišťuje jejich zálohování? | sdílené složky, nahrávané přílohy, exporty | správce serveru |

## Napojení

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-21 ★ | S jakými systémy si vyměňuje data, jakým způsobem a která strana komunikaci zahajuje? | `otisk.md`, oddíl Napojení na okolí; karta aplikace, oddíl Integrace | vlastník aplikace |
| T-22 | Jak se zachová při nedostupnosti protistrany (časové limity, opakování, fronta)? | nastavení časových limitů, obsluha chyb kolem volání | vývojář nebo dodavatel |
| T-23 | Kdo využívá rozhraní aplikace a jaký dopad by měla jejich změna? | služby v `vstupni-body.csv`; přístupové logy, ostatní repozitáře | vlastník aplikace |
| T-24 | Je součástí dávkového řetězce a jaké má časové závislosti? | plánovače, cron, JCL, databázové úlohy | správce serveru |

## Přihlášení a oprávnění

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-25 ★ | Jak probíhá přihlášení uživatele: vlastní hesla, doména, nebo jednotné přihlášení? | `web.xml`, `web.config`, knihovny pro LDAP a SAML, tabulka uživatelů | vlastník aplikace |
| T-26 | Kde jsou definována oprávnění: v kódu, v databázi, nebo v doméně? | kontroly rolí v kódu, tabulky oprávnění | vlastník aplikace |
| T-27 | Pod jakým účtem je provozována a jaká má práva k databázi a okolním systémům? | připojení do databáze, `impersonate`, účet služby; práva zná jen správce | správce serveru |

## Architektura

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-28 ★ | Z jakých samostatně nasaditelných komponent se skládá a kde jsou umístěny? | `moduly.md`, oddíl Co se sestavuje a nasazuje | vývojář nebo dodavatel |
| T-29 | Jak je kód členěn, jsou dodržovány vrstvy a kde existují kruhové závislosti? | `moduly.md`, oddíly Závislosti a Na co se podívat | vývojář nebo dodavatel |
| T-30 | Kde uchovává stav (relace, statické proměnné, soubory) a lze ji provozovat ve více instancích? | nastavení relace, statické kolekce, zápisy na místní disk | vývojář nebo dodavatel |
| T-31 | Jak jsou řešeny transakce a souběžná úprava týchž dat více uživateli? | hranice transakcí, úroveň izolace, zámky, sloupec s verzí | vývojář nebo dodavatel |
| T-32 | Které části lze oddělit a nahradit samostatně? | moduly s málo vazbami, sdílené tabulky, kruhy v `moduly.md` | vývojář nebo dodavatel |

## Výkon a dostupnost

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-33 ★ | Jaký je počet uživatelů a požadavků a kdy nastává špička? | v kódu nanejvýš velikost poolů; skutečnost je v přístupových logách | vlastník aplikace |
| T-34 | Jaká je přípustná doba výpadku, jak probíhá zálohování a kdy byla naposledy ověřena obnova? | zálohovací skripty; smlouva o provozu | vlastník aplikace |
| T-35 | Která místa omezují výkon: dotazy, dávky, zámky, nebo čekání na jiné systémy? | zvednuté časové limity, nápovědy v dotazech, `sleep` | správce databáze |
| T-36 | Která data se ukládají do mezipaměti a jak se obnovují? | nastavení mezipaměti, vlastní statické mapy | vývojář nebo dodavatel |

## Provoz

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-37 | Které události se zaznamenávají, kam, na jak dlouho a kdo záznamy vyhodnocuje? | nastavení logování, cesty k souborům | správce serveru |
| T-38 | Jak se zjišťuje nefunkčnost aplikace a kdo je informován? | kontrolní adresy, e-maily o chybách, stránky pro chyby | správce serveru |
| T-39 | Které pravidelné úkony se provádějí ručně (restarty, opravy dat, roční přechod)? | skripty na opravy, poznámky v README a v commitech | správce serveru |
| T-40 ★ | Kdo aplikaci provozuje, kdo ji dokáže upravit a kde je dokumentace? | autoři v historii, README, wiki | vlastník aplikace |

## Bezpečnost a osobní údaje

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-41 | Kde jsou uložena hesla, klíče a certifikáty a kdy končí jejich platnost? | `otisk.md`, oddíl Přihlašovací údaje; hodnoty nikam neopisuj | bezpečnost |
| T-42 | Je komunikace šifrována, jakou verzí TLS a je vždy ověřován certifikát? | nastavení protokolu, vypnuté ověřování, adresy `http://` | bezpečnost |
| T-43 ★ | Jaké osobní nebo jinak citlivé údaje zpracovává a po jakou dobu je uchovává? | názvy sloupců a polí; data samotná neopisuj | vlastník aplikace |
| T-44 | Je dohledatelné, kdo a kdy provedl změnu údajů? | historizační tabulky, triggery, sloupce s autorem změny | vlastník aplikace |

## Klient a uživatelské rozhraní

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-45 | Jaké vybavení vyžaduje na straně uživatele: prohlížeč, doplňky, instalaci, tiskárny, čtečky? | ActiveX, applety, Flash, ClickOnce, tisk z prohlížeče | vlastník aplikace |
| T-46 | Je funkční v současných prohlížečích, nebo pouze v režimu Internet Exploreru? | `X-UA-Compatible`, `showModalDialog`, `document.all`, VBScript | vlastník aplikace |
| T-47 | Jaké jazykové verze, tiskové sestavy a exporty poskytuje? | překlady, sestavy ve `vstupni-body.csv`, generování PDF a Excelu | vlastník aplikace |

## Vývoj a budoucnost

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-48 | Existují automatické testy, co pokrývají a jsou úspěšné? | složky s testy, `moduly.md`; jestli procházejí, zjistí jen sestavení v odděleném prostředí | vývojář nebo dodavatel |
| T-49 ★ | Které použité technologie již nemají podporu a jaké riziko z toho plyne? | `komponenty.py --podpora`, u zbytku stránky výrobce | bezpečnost |
| T-50 | Co brání přechodu na novou platformu: technologie bez náhrady, odstraněné funkce? | stopy k téhle otázce; příručka k technologii | vývojář nebo dodavatel |
