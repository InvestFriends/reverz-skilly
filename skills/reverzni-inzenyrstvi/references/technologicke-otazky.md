# Technologické otázky

Padesát otázek, stejných pro každou aplikaci. Díky tomu jdou aplikace porovnat a na první pohled je vidět, co o které nevíme. Odpovědi patří do `reverz/APLIKACE/technologie.md`.

## Jak na ně odpovídat

1. `otazky.py` připraví prázdný `technologie.md` a k němu `technologie-stopy.md`: ke každé otázce místa v kódu, kde odpověď nejspíš leží. Jsou to vodítka podle vzorů v textu. Než stopu použiješ, otevři ji.
2. Odpověď piš jednou nebo dvěma větami, konkrétně: „Tomcat 8.5.34, jedna instance na serveru app07“, ne „běží na aplikačním serveru“.
3. Každá odpověď má štítek jistoty jako pravidla: **ověřeno** (máš místo v kódu nebo výpis ze serveru), **odvozeno** (usuzuješ), **neznámé** (z repozitáře to nejde), **netýká se** (u aplikace to nemá smysl, napiš proč).
4. U ověřených a odvozených patří do posledního sloupce odkaz na místo. U neznámých nech, koho se zeptat. Z neznámých odpovědí pak `otazky.py --souhrn` složí dotazník, ve kterém má každý člověk otázky ke všem aplikacím najednou.
5. Repozitář říká, jak aplikace běžet *měla*. Na otázky o provozu (server, verze databáze, účty, zálohy) je odpověď ze serveru cennější než z kódu. Když se liší, zapiš obě.

Hvězdička ★ značí otázky pro vizitku a pro inventuru, kde na všechny není čas. Pro vypnutí aplikace jsou nejdůležitější T-21, T-23, T-24, T-43 a T-44, pro přepis T-16, T-19, T-30, T-31, T-47 a T-50, pro povýšení verzí T-06 až T-10, T-48 a T-50.

Poslední sloupec říká, koho se ptát, když to repozitář neprozradí.

## Běh a platforma

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-01 ★ | Na čem aplikace běží: jazyk, běhové prostředí a jeho verze? | `komponenty.md`; na serveru `java -version`, `php -v`, registr .NET | správce serveru |
| T-02 ★ | Jaký webový nebo aplikační server a v jaké verzi? | popisy serverů (`weblogic.xml`, `web.config`, `context.xml`), Dockerfile, `komponenty.md` | správce serveru |
| T-03 ★ | Na kolika serverech běží, na jakém operačním systému a jaká má prostředí (vývoj, test, ostré)? | nastavení pro prostředí, `replicas`, skripty nasazení; skutečnost zná jen provoz | správce serveru |
| T-04 | Je vázaná na konkrétní stroj: pevné cesty, registry, COM, ovladače, IP adresy, certifikáty? | pevné cesty a adresy v kódu, `CreateObject`, `DllImport`, `Registry` | vývojář nebo dodavatel |
| T-05 | Co všechno se musí nainstalovat, aby šla rozběhnout na čistém stroji? | README, instalační postup, Dockerfile, instalátor; porovnej s tím, co kód opravdu používá | vývojář nebo dodavatel |

## Rámce a knihovny

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-06 ★ | Na jakých rámcích stojí a v jakých verzích? | `komponenty.md`, oddíl Na čem aplikace stojí | vývojář nebo dodavatel |
| T-07 | Které knihovny jsou bez podpory nebo mají známé bezpečnostní chyby? | `komponenty.py --podpora`; upozornění Dependabotu na GitHubu, pokud jsou zapnutá | bezpečnost |
| T-08 | Které knihovny jsou vlastní nebo upravené a ke kterým chybí zdrojový kód? | soubory jar a dll v repozitáři bez verze a bez výrobce, tabulka Verze v repozitáři není | vývojář nebo dodavatel |
| T-09 | Jaké komerční součásti a licence potřebuje a jdou přenést na nový server? | poznámka o licenci v `komponenty.md`, soubory `.lic`, `licenses.licx` | vlastník aplikace |

## Sestavení a nasazení

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-10 ★ | Jde dnes sestavit? Čím, odkud se berou závislosti a co k tomu chybí? | sestavovací soubory, adresy firemních repozitářů, odkazy na soubory mimo repozitář | vývojář nebo dodavatel |
| T-11 | Kdo a jak ji nasazuje, jak dlouho to trvá a je k tomu potřeba odstávka? | Jenkinsfile, pipeline, `.pubxml`, skripty deploy | správce serveru |
| T-12 | Odpovídá kód v repozitáři tomu, co běží v provozu? | značky verzí a větve; porovnat datum a velikost nasazených souborů nebo verzi ve stránce | správce serveru |
| T-13 | Čím se liší nastavení mezi prostředími a kde leží? | soubory pro prostředí, proměnné prostředí, JNDI, nastavení mimo repozitář | správce serveru |
| T-14 | Jak se vrátí předchozí verze, když se nasazení nepovede? | skripty nasazení, změny databáze bez cesty zpět | správce serveru |

## Data

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-15 ★ | Jaká databáze, jaká verze a kdo další do ní přistupuje? | připojení v nastavení, `komponenty.md`; ostatní aplikace zná jen databáze (`databaze.md`) | správce databáze |
| T-16 | Jak přistupuje k datům (mapování, ruční dotazy, procedury) a kolik logiky je v databázi? | `otisk.md`, oddíl Data; procedury a triggery v repozitáři i mimo něj | správce databáze |
| T-17 ★ | Jak velká jsou data, jak rychle rostou a co se archivuje nebo maže? | úlohy na promazávání; velikosti řekne jen databáze | správce databáze |
| T-18 | Jak se mění struktura databáze: migrace, ruční skripty, nebo přímo v provozu? | Flyway, Liquibase, `Migrations/`, číslované skripty | správce databáze |
| T-19 | V jakém kódování a řazení jsou data, jak se ukládá čas, měna a desetinná čísla? | kolace, `charset`, typy sloupců s penězi, časová pásma; viz `pravidla.md` | správce databáze |
| T-20 | Jaké soubory a úložiště mimo databázi používá a kdo je zálohuje? | sdílené složky, nahrávané přílohy, exporty | správce serveru |

## Napojení

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-21 ★ | S čím si vyměňuje data, jakým způsobem, kdo koho volá a kdo je na druhé straně? | `otisk.md`, oddíl Napojení na okolí; pasport, oddíl Napojení | vlastník aplikace |
| T-22 | Co se stane, když druhá strana neodpovídá: časové limity, opakování, fronta? | nastavení časových limitů, obsluha chyb kolem volání | vývojář nebo dodavatel |
| T-23 | Kdo používá její rozhraní a co by rozbila změna? | služby v `vstupni-body.csv`; přístupové logy, ostatní repozitáře | vlastník aplikace |
| T-24 | Je součástí dávkového řetězce: pořadí, časy, na co čeká a kdo čeká na ni? | plánovače, cron, JCL, databázové úlohy | správce serveru |

## Přihlášení a oprávnění

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-25 ★ | Jak se uživatel přihlašuje: vlastní hesla, doména, jednotné přihlášení? | `web.xml`, `web.config`, knihovny pro LDAP a SAML, tabulka uživatelů | vlastník aplikace |
| T-26 | Kde je určené, kdo co smí: v kódu, v databázi, nebo v doméně? | kontroly rolí v kódu, tabulky oprávnění | vlastník aplikace |
| T-27 | Pod jakým účtem aplikace běží a jaká práva má do databáze a okolí? | připojení do databáze, `impersonate`, účet služby; práva zná jen správce | správce serveru |

## Architektura

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-28 ★ | Z jakých samostatně nasaditelných částí se skládá a kde která běží? | `moduly.md`, oddíl Co se sestavuje a nasazuje | vývojář nebo dodavatel |
| T-29 | Jak je kód rozdělený, drží se vrstvy a kde jsou kruhové závislosti? | `moduly.md`, oddíly Závislosti a Na co se podívat | vývojář nebo dodavatel |
| T-30 | Kde drží stav (relace, statické proměnné, soubory) a může běžet ve víc instancích? | nastavení relace, statické kolekce, zápisy na místní disk | vývojář nebo dodavatel |
| T-31 | Jak řeší transakce a co se stane, když dva lidé upraví totéž najednou? | hranice transakcí, úroveň izolace, zámky, sloupec s verzí | vývojář nebo dodavatel |
| T-32 | Které části jdou oddělit a nahradit samostatně? | moduly s málo vazbami, sdílené tabulky, kruhy v `moduly.md` | vývojář nebo dodavatel |

## Výkon a dostupnost

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-33 ★ | Kolik má uživatelů a požadavků a kdy je špička? | v kódu nanejvýš velikost poolů; skutečnost je v přístupových logách | vlastník aplikace |
| T-34 | Jaký výpadek je přijatelný, jak se zálohuje a kdy se naposledy zkoušela obnova? | zálohovací skripty; smlouva o provozu | vlastník aplikace |
| T-35 | Co je pomalé: dotazy, dávky, zámky, čekání na jiné systémy? | zvednuté časové limity, nápovědy v dotazech, `sleep` | správce databáze |
| T-36 | Co si drží v mezipaměti a jak se to obnovuje? | nastavení mezipaměti, vlastní statické mapy | vývojář nebo dodavatel |

## Provoz

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-37 | Co, kam a jak dlouho se loguje a dívá se na to někdo? | nastavení logování, cesty k souborům | správce serveru |
| T-38 | Jak se pozná, že nefunguje, a kdo se to dozví první? | kontrolní adresy, e-maily o chybách, stránky pro chyby | správce serveru |
| T-39 | Co se dělá pravidelně ručně: restarty, opravy dat, přechod na nový rok? | skripty na opravy, poznámky v README a v commitech | správce serveru |
| T-40 ★ | Kdo ji provozuje, kdo ji umí změnit a kde je dokumentace? | autoři v historii, README, wiki | vlastník aplikace |

## Bezpečnost a osobní údaje

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-41 | Kde jsou hesla, klíče a certifikáty a kdy vyprší? | `otisk.md`, oddíl Přihlašovací údaje; hodnoty nikam neopisuj | bezpečnost |
| T-42 | Je provoz šifrovaný, jakou verzí TLS, a neobchází se někde kontrola certifikátu? | nastavení protokolu, vypnuté ověřování, adresy `http://` | bezpečnost |
| T-43 ★ | Jaké osobní nebo jinak citlivé údaje zpracovává a jak dlouho je drží? | názvy sloupců a polí; data samotná neopisuj | vlastník aplikace |
| T-44 | Je dohledatelné, kdo co kdy změnil? | historizační tabulky, triggery, sloupce s autorem změny | vlastník aplikace |

## Klient a uživatelské rozhraní

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-45 | Co potřebuje uživatel na počítači: prohlížeč, doplňky, instalaci, tiskárny, čtečky? | ActiveX, applety, Flash, ClickOnce, tisk z prohlížeče | vlastník aplikace |
| T-46 | Funguje v dnešních prohlížečích, nebo jen v režimu Internet Exploreru? | `X-UA-Compatible`, `showModalDialog`, `document.all`, VBScript | vlastník aplikace |
| T-47 | Jaké má jazyky, tiskové sestavy a exporty? | překlady, sestavy ve `vstupni-body.csv`, generování PDF a Excelu | vlastník aplikace |

## Vývoj a budoucnost

| ID | Otázka | Kde hledat | Koho se ptát |
|---|---|---|---|
| T-48 | Jsou automatické testy, co pokrývají a procházejí? | složky s testy, `moduly.md`; jestli procházejí, zjistí jen sestavení v odděleném prostředí | vývojář nebo dodavatel |
| T-49 ★ | Co z technologií už nemá podporu a co z toho hrozí? | `komponenty.py --podpora`, u zbytku stránky výrobce | bezpečnost |
| T-50 | Co brání přechodu na novou platformu: věci bez náhrady a odstraněné funkce? | stopy k téhle otázce; příručka k technologii | vývojář nebo dodavatel |
