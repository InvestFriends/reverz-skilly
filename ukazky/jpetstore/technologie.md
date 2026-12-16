# Technologický profil: mybatis/jpetstore-6

| Identifikace dokumentu | |
|---|---|
| **Analyzovaná verze** | [`54e74db4b1a1`](https://github.com/mybatis/jpetstore-6/commit/54e74db4b1a1e1bd277242f585cd4e4808147ea0) |
| **Stav k** | 16. 12. 2026 |

> Ukázka výstupu na veřejné výukové aplikaci. Bezpečnostní nálezy jsou pouze zmíněny.

Jistota je **ověřeno**, **odvozeno**, **neznámé** nebo **netýká se**. U prvních dvou patří do posledního sloupce doklad, u neznámých zůstává, kdo může odpovědět.

## Běh a platforma

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-01 ★ | Jaký jazyk a běhové prostředí aplikace používá a v jaké verzi? | Java, překlad pro verzi 8; kontejner používá Javu 25 | ověřeno | [`pom.xml:62`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L62), [`Dockerfile:17`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17) |
| T-02 ★ | Jaký webový nebo aplikační server používá a v jaké verzi? | Tomcat 9.0.120. Sestavení podporuje také GlassFish, Jetty, Liberty, Payara, Resin, TomEE a WildFly; všech osm serverů se ověřuje při každé změně | ověřeno | [`pom.xml:331-337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L337), [`support.yaml:33`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/support.yaml#L33) |
| T-03 ★ | Na kolika serverech a na jakém operačním systému je provozována a jaká má prostředí (vývojové, testovací, produkční)? | Trvalý provoz neexistuje. Připravené spuštění předpokládá jednu instanci | ověřeno | [`docker-compose.yaml:19-26`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/docker-compose.yaml#L19-L26) |
| T-04 | Je vázána na konkrétní server pevnými cestami, registry, COM, ovladači, IP adresami nebo certifikáty? | Aplikace není. Sestavení obsahuje pevnou cestu k Javě 8 na disku D:, pouze v profilu pro GlassFish | ověřeno | [`pom.xml:367`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L367) |
| T-05 | Které součásti je nutné nainstalovat pro zprovoznění na novém serveru? | Java a přístup k internetu, ostatní součásti stáhne sestavení; alternativně pouze Docker | ověřeno | [`README.md:29-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L29-L40), [`README.md:63-71`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L63-L71) |

## Rámce a knihovny

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-06 ★ | Na jakých rámcích je postavena a v jakých verzích? | Spring MVC 5.3.39, MyBatis 3.5.19 a mybatis-spring 2.1.2 | ověřeno | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76), [`pom.xml:106-114`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L106-L114) |
| T-07 | Které knihovny jsou bez podpory nebo obsahují známé zranitelnosti? |  | neznámé | bezpečnost; známé zranitelnosti nebyly ověřovány, podpora viz T-49 |
| T-08 | Které knihovny jsou vlastní nebo upravené a ke kterým chybí zdrojový kód? | Žádné. Všechny knihovny se stahují, v repozitáři nejsou uloženy | ověřeno | viz komponenty.md ze skriptu |
| T-09 | Jaké komerční komponenty a licence vyžaduje a jsou licence přenositelné? | Výchozí sestavení neobsahuje komerční součásti. WebSphere Liberty je pouze volitelný profil | ověřeno | [`pom.xml:331-334`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L334), [`pom.xml:422`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L422) |

## Sestavení a nasazení

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-10 ★ | Je aplikaci možné v současnosti sestavit, jakým nástrojem a z jakých zdrojů závislostí? | Sestavuje se příkazem `./mvnw clean package`, závislosti pocházejí z veřejného repozitáře Mavenu. Sestavení nebylo v rámci analýzy provedeno | odvozeno | [`README.md:29-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L29-L34) |
| T-11 | Kdo a jak provádí nasazení, jak dlouho trvá a vyžaduje odstávku? | Ručně: balíček war na aplikační server, nebo obraz Dockeru. Automatické nasazení v repozitáři není | ověřeno | [`README.md:36-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L36-L40), [`Dockerfile:17-21`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17-L21) |
| T-12 | Odpovídá kód v repozitáři verzi v provozu? | Veřejná ukázka bez produkčního provozu | netýká se | rozebraná větev `master` |
| T-13 | Čím se liší konfigurace jednotlivých prostředí a kde je uložena? | Konfigurace podle prostředí neexistuje, profily se liší pouze aplikačním serverem | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-14 | Jakým způsobem se obnoví předchozí verze po neúspěšném nasazení? | Aplikace není nasazena | netýká se | předchozí verze jsou ve značkách v gitu |

## Data

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-15 ★ | Jakou databázi a verzi používá a které další systémy k ní přistupují? | HSQLDB 2.7.4 v paměti aplikace, jiné systémy k ní přístup nemají | ověřeno | [`pom.xml:73`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L73), [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-16 | Jakým způsobem přistupuje k datům (mapování, ruční dotazy, procedury) a kolik logiky je v databázi? | Ruční SQL v sedmi souborech MyBatis. Procedury, triggery ani jiná logika v databázi nejsou | ověřeno | [`applicationContext.xml:47-54`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L47-L54), [`jpetstore-hsqldb-schema.sql:17-154`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L17-L154) |
| T-17 ★ | Jaký je objem dat, tempo růstu a pravidla archivace? | Necelých sto řádků ze skriptu, které se při každém restartu obnoví. Mazání ani archivace neexistuje | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-18 | Jakým způsobem se mění struktura databáze: migrace, ruční skripty, nebo přímý zásah v provozu? | Struktura se při každém startu zakládá znovu ze skriptu | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-19 | V jakém kódování a řazení jsou data uložena a jak se ukládá čas, měna a desetinná čísla? | Částky jsou desetinná čísla na dvě místa, v kódu BigDecimal. Datum objednávky obsahuje v kódu i čas, do databáze se ukládá pouze den. Stránka uvádí dvě různá kódování | ověřeno | [`jpetstore-hsqldb-schema.sql:70`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L70), [`jpetstore-hsqldb-schema.sql:84`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L84), [`Order.java:40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L40), [`Order.java:68`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L68), [`IncludeTop.jsp:18-30`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18-L30) |
| T-20 | Jaké soubory a úložiště mimo databázi používá a kdo zajišťuje jejich zálohování? | Soubory mimo databázi nevyužívá | netýká se | viz moduly.md ze skriptu |

## Napojení

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-21 ★ | S jakými systémy si vyměňuje data, jakým způsobem a která strana komunikaci zahajuje? | S žádnými. Nevolá služby, fronty ani jiné databáze | ověřeno | viz karta aplikace, přečteny všechny vstupní body |
| T-22 | Jak se zachová při nedostupnosti protistrany (časové limity, opakování, fronta)? | Aplikace nemá protistranu | netýká se | viz T-21 |
| T-23 | Kdo využívá rozhraní aplikace a jaký dopad by měla jejich změna? | Rozhraní pro jiné systémy neposkytuje, pouze stránky pro uživatele | ověřeno | viz karta aplikace, vstupní body |
| T-24 | Je součástí dávkového řetězce a jaké má časové závislosti? | Pravidelné úlohy neobsahuje | netýká se | viz karta aplikace, vstupní body |

## Přihlášení a oprávnění

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-25 ★ | Jak probíhá přihlášení uživatele: vlastní hesla, doména, nebo jednotné přihlášení? | Jménem a heslem proti vlastní tabulce uživatelů, bez domény a jednotného přihlášení. Nálezy jsou v samostatném dokumentu | ověřeno | [`AccountController.java:88-99`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L88-L99) |
| T-26 | Kde jsou definována oprávnění: v kódu, v databázi, nebo v doméně? | V kódu kontrolerů; rozlišuje se pouze přihlášený a nepřihlášený uživatel | ověřeno | [`OrderController.java:104-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L104-L108), [`OrderController.java:225-235`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L225-L235) |
| T-27 | Pod jakým účtem je provozována a jaká má práva k databázi a okolním systémům? | Databáze v paměti účet nevyžaduje; účet procesu určuje server | ověřeno | [`applicationContext.xml:31`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31) |

## Architektura

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-28 ★ | Z jakých samostatně nasaditelných komponent se skládá a kde jsou umístěny? | Jedna webová aplikace (war) s vestavěnou databází | ověřeno | [`pom.xml:33`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L33), viz architektura.md |
| T-29 | Jak je kód členěn, jsou dodržovány vrstvy a kde existují kruhové závislosti? | Tři vrstvy, které jsou dodržovány. Kruhové závislosti neexistují | ověřeno | [`OrderController.java:22-60`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L22-L60), viz architektura.md |
| T-30 | Kde uchovává stav (relace, statické proměnné, soubory) a lze ji provozovat ve více instancích? | Účet, košík a rozpracovaná objednávka v relaci, data v paměti. Provoz ve více instancích není možný | ověřeno | [`AccountController.java:98`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L98), [`CartController.java:61`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L61), [`OrderController.java:112`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L112) |
| T-31 | Jak jsou řešeny transakce a souběžná úprava týchž dat více uživateli? | Transakce na úrovni služeb. Souběžné změny se nekontrolují, dvě objednávky ve stejný okamžik mohou získat stejné číslo | odvozeno | [`OrderService.java:73-91`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L73-L91), [`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144) |
| T-32 | Které části lze oddělit a nahradit samostatně? | Mappery s databází a služby; kontrolery jsou svázány s relací | odvozeno | viz architektura.md, [`OrderService.java:59-64`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L59-L64) |

## Výkon a dostupnost

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-33 ★ | Jaký je počet uživatelů a požadavků a kdy nastává špička? |  | neznámé | nikdo, veřejná ukázka bez provozu |
| T-34 | Jaká je přípustná doba výpadku, jak probíhá zálohování a kdy byla naposledy ověřena obnova? | Data se nezálohují, při restartu zanikají | netýká se | viz T-15 |
| T-35 | Která místa omezují výkon: dotazy, dávky, zámky, nebo čekání na jiné systémy? |  | neznámé | aplikace nebyla spuštěna |
| T-36 | Která data se ukládají do mezipaměti a jak se obnovují? | Výsledky dotazů, samostatně pro každý mapper v paměti instance. Obnovují se zápisem přes tentýž mapper | ověřeno | [`ItemMapper.xml:24`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ItemMapper.xml#L24), [`OrderMapper.xml:24`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L24) |

## Provoz

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-37 | Které události se zaznamenávají, kam, na jak dlouho a kdo záznamy vyhodnocuje? | Vlastní kód události nezaznamenává, knihovny zapisují na chybový výstup | ověřeno | [`pom.xml:178-182`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L178-L182) |
| T-38 | Jak se zjišťuje nefunkčnost aplikace a kdo je informován? | Kontrolní adresa ani vlastní chybová stránka neexistuje | ověřeno | [`web.xml:24-52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/web.xml#L24-L52) |
| T-39 | Které pravidelné úkony se provádějí ručně (restarty, opravy dat, roční přechod)? | Aplikace není v provozu | netýká se | viz T-12 |
| T-40 ★ | Kdo aplikaci provozuje, kdo ji dokáže upravit a kde je dokumentace? | Správu zajišťují autoři MyBatis, nejčastějším a posledním přispěvatelem je Jeremy Landis. Dokumentace je v README | ověřeno | [`README.md:12`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L12), viz otisk.md ze skriptu |

## Bezpečnost a osobní údaje

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-41 | Kde jsou uložena hesla, klíče a certifikáty a kdy končí jejich platnost? | Konfigurace hesla neobsahuje, databáze v paměti je nevyžaduje | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-42 | Je komunikace šifrována, jakou verzí TLS a je vždy ověřován certifikát? | Aplikace šifrování nevynucuje, závisí na nastavení serveru | ověřeno | [`web.xml:24-52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/web.xml#L24-L52) |
| T-43 ★ | Jaké osobní nebo jinak citlivé údaje zpracovává a po jakou dobu je uchovává? | Jméno, adresa, e-mail, telefon a platební údaje objednávky; uchovávají se do restartu | ověřeno | [`jpetstore-hsqldb-schema.sql:36-50`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L36-L50), [`jpetstore-hsqldb-schema.sql:67-94`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L67-L94) |
| T-44 | Je dohledatelné, kdo a kdy provedl změnu údajů? | Není. Tabulky neobsahují autora ani čas změny a historie se nevede | ověřeno | [`jpetstore-hsqldb-schema.sql:36-50`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L36-L50), [`jpetstore-hsqldb-schema.sql:67-94`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L67-L94) |

## Klient a uživatelské rozhraní

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-45 | Jaké vybavení vyžaduje na straně uživatele: prohlížeč, doplňky, instalaci, tiskárny, čtečky? | Pouze prohlížeč | odvozeno | [`IncludeTop.jsp:18-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18-L40) |
| T-46 | Je funkční v současných prohlížečích, nebo pouze v režimu Internet Exploreru? | Předpokládá se plná funkčnost, stránky nepoužívají JavaScript. Prakticky neověřeno | odvozeno | [`IncludeTop.jsp:18-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18-L40) |
| T-47 | Jaké jazykové verze, tiskové sestavy a exporty poskytuje? | Pouze angličtina s texty přímo ve stránkách. Volba jazyka v profilu se nevyužívá, sestavy ani exporty neexistují | ověřeno | [`AccountController.java:52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L52), [`IncludeTop.jsp:74-84`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L74-L84) |

## Vývoj a budoucnost

| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |
|---|---|---|---|---|
| T-48 | Existují automatické testy, co pokrývají a jsou úspěšné? | Ano, 20 souborů; spouštějí se při každé změně na Javě 21, 25 a 26. Aktuální výsledek nebyl ověřen | ověřeno | [`ci.yaml:19-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/ci.yaml#L19-L34) |
| T-49 ★ | Které použité technologie již nemají podporu a jaké riziko z toho plyne? | Spring 5.3 je od 31. 8. 2024 bez bezplatné podpory ([zdroj](https://endoflife.date/spring-framework)). Tomcat 9.0 ji má do 31. 3. 2027 ([zdroj](https://endoflife.date/tomcat)) | ověřeno | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76), [`pom.xml:337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L337) |
| T-50 | Co brání přechodu na novou platformu: technologie bez náhrady, odstraněné funkce? | Balíky `javax.servlet` ve čtyřech souborech; Spring 6 a Tomcat 10 vyžadují názvy `jakarta` | ověřeno | [`StaxFactoryInitializationListener.java:18`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/configuration/StaxFactoryInitializationListener.java#L18), [`AccountController.java:22`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L22) |
