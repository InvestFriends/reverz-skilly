# Technologie: mybatis/jpetstore-6

| | |
|---|---|
| Rozebraná verze | [`54e74db4b1a1`](https://github.com/mybatis/jpetstore-6/commit/54e74db4b1a1e1bd277242f585cd4e4808147ea0) |
| Stav k | 16. 12. 2026 |

> Ukázka výstupu skillu na veřejné výukové aplikaci. Bezpečnostní nálezy jsou jen zmíněné.

Stejné otázky má každá aplikace, aby šly porovnat. Jistota je **ověřeno**, **odvozeno**, **neznámé** nebo **netýká se**. U prvních dvou patří do posledního sloupce odkaz na místo, u neznámých zůstává, koho se ptát. Hvězdička ★ značí otázky do vizitky.

## Běh a platforma

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-01 ★ | Na čem aplikace běží: jazyk, běhové prostředí a jeho verze? | Java, překládá se pro verzi 8; v kontejneru běží na Javě 25 | ověřeno | [`pom.xml:62`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L62), [`Dockerfile:17`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17) |
| T-02 ★ | Jaký webový nebo aplikační server a v jaké verzi? | Tomcat 9.0.120; sestavení umí i GlassFish, Jetty, Liberty, Payara, Resin, TomEE a WildFly a všech osm se zkouší při každé změně | ověřeno | [`pom.xml:331-337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L337), [`support.yaml:33`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/support.yaml#L33) |
| T-03 ★ | Na kolika serverech běží, na jakém operačním systému a jaká má prostředí (vývoj, test, ostré)? | Trvalý provoz nemá. Připravené spuštění počítá s jednou instancí | ověřeno | [`docker-compose.yaml:19-26`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/docker-compose.yaml#L19-L26) |
| T-04 | Je vázaná na konkrétní stroj: pevné cesty, registry, COM, ovladače, IP adresy, certifikáty? | Aplikace ne. V sestavení je pevná cesta k Javě 8 na disku D:, ale jen v profilu pro GlassFish | ověřeno | [`pom.xml:367`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L367) |
| T-05 | Co všechno se musí nainstalovat, aby šla rozběhnout na čistém stroji? | Stačí Java a internet, zbytek si stáhne sestavení; nebo jen Docker | ověřeno | [`README.md:29-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L29-L40), [`README.md:63-71`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L63-L71) |

## Rámce a knihovny

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-06 ★ | Na jakých rámcích stojí a v jakých verzích? | Spring MVC 5.3.39, MyBatis 3.5.19 a mybatis-spring 2.1.2 | ověřeno | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76), [`pom.xml:106-114`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L106-L114) |
| T-07 | Které knihovny jsou bez podpory nebo mají známé bezpečnostní chyby? |  | neznámé | bezpečnost; podpora je v T-49, známé chyby se neprověřovaly |
| T-08 | Které knihovny jsou vlastní nebo upravené a ke kterým chybí zdrojový kód? | Žádné. Všechny knihovny se stahují, v repozitáři žádná uložená není | ověřeno | viz komponenty.md ze skriptu |
| T-09 | Jaké komerční součásti a licence potřebuje a jdou přenést na nový server? | Nic komerčního ve výchozím sestavení. WebSphere Liberty je jen jeden z volitelných profilů | ověřeno | [`pom.xml:331-334`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L334), [`pom.xml:422`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L422) |

## Sestavení a nasazení

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-10 ★ | Jde dnes sestavit? Čím, odkud se berou závislosti a co k tomu chybí? | Sestavuje se příkazem `./mvnw clean package`, závislosti jsou z veřejného repozitáře Mavenu. Při rozboru se nesestavovalo | odvozeno | [`README.md:29-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L29-L34) |
| T-11 | Kdo a jak ji nasazuje, jak dlouho to trvá a je k tomu potřeba odstávka? | Ručně: war na aplikační server, nebo obraz Dockeru. Automatické nasazení aplikace v repozitáři není | ověřeno | [`README.md:36-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L36-L40), [`Dockerfile:17-21`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17-L21) |
| T-12 | Odpovídá kód v repozitáři tomu, co běží v provozu? | Veřejná ukázka, žádný ostrý provoz nemá | netýká se | rozebraná větev `master` |
| T-13 | Čím se liší nastavení mezi prostředími a kde leží? | Nastavení podle prostředí nemá, profily se liší jen aplikačním serverem | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-14 | Jak se vrátí předchozí verze, když se nasazení nepovede? | Není nasazená, není se kam vracet | netýká se | předchozí verze jsou ve značkách v gitu |

## Data

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-15 ★ | Jaká databáze, jaká verze a kdo další do ní přistupuje? | HSQLDB 2.7.4 v paměti uvnitř aplikace, nikdo jiný do ní nemůže | ověřeno | [`pom.xml:73`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L73), [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-16 | Jak přistupuje k datům (mapování, ruční dotazy, procedury) a kolik logiky je v databázi? | Ruční SQL v sedmi souborech MyBatis. Procedury ani triggery nemá, v databázi žádná logika není | ověřeno | [`applicationContext.xml:47-54`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L47-L54), [`jpetstore-hsqldb-schema.sql:17-154`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L17-L154) |
| T-17 ★ | Jak velká jsou data, jak rychle rostou a co se archivuje nebo maže? | Necelých sto řádků ze skriptu, po restartu vždycky znovu stejných. Nic se nemaže ani nearchivuje | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-18 | Jak se mění struktura databáze: migrace, ruční skripty, nebo přímo v provozu? | Nijak, struktura se při každém startu založí znovu ze skriptu | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-19 | V jakém kódování a řazení jsou data, jak se ukládá čas, měna a desetinná čísla? | Částky jsou desetinná čísla na dvě místa, v kódu BigDecimal. Datum objednávky má v kódu i čas, do databáze se ukládá jen den. Stránka hlásí dvě různá kódování | ověřeno | [`jpetstore-hsqldb-schema.sql:70`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L70), [`jpetstore-hsqldb-schema.sql:84`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L84), [`Order.java:40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L40), [`Order.java:68`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L68), [`IncludeTop.jsp:18-30`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18-L30) |
| T-20 | Jaké soubory a úložiště mimo databázi používá a kdo je zálohuje? | Soubory mimo databázi nezapisuje | netýká se | viz moduly.md ze skriptu |

## Napojení

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-21 ★ | S čím si vyměňuje data, jakým způsobem, kdo koho volá a kdo je na druhé straně? | S ničím. Nevolá žádnou službu, frontu ani cizí databázi | ověřeno | viz pasport, přečtené všechny vstupní body |
| T-22 | Co se stane, když druhá strana neodpovídá: časové limity, opakování, fronta? | Žádná druhá strana není | netýká se | viz T-21 |
| T-23 | Kdo používá její rozhraní a co by rozbila změna? | Nabízí jen stránky pro lidi, rozhraní pro jiné systémy nemá | ověřeno | viz pasport, vstupní body |
| T-24 | Je součástí dávkového řetězce: pořadí, časy, na co čeká a kdo čeká na ni? | Pravidelné úlohy nemá | netýká se | viz pasport, vstupní body |

## Přihlášení a oprávnění

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-25 ★ | Jak se uživatel přihlašuje: vlastní hesla, doména, jednotné přihlášení? | Jménem a heslem proti vlastní tabulce uživatelů, bez domény a jednotného přihlášení. Nálezy jsou v samostatném souboru | ověřeno | [`AccountController.java:88-99`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L88-L99) |
| T-26 | Kde je určené, kdo co smí: v kódu, v databázi, nebo v doméně? | V kódu kontrolerů; rozlišuje se jen přihlášený a nepřihlášený | ověřeno | [`OrderController.java:104-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L104-L108), [`OrderController.java:225-235`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L225-L235) |
| T-27 | Pod jakým účtem aplikace běží a jaká práva má do databáze a okolí? | Databáze v paměti účet nepotřebuje; účet procesu určuje server | ověřeno | [`applicationContext.xml:31`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31) |

## Architektura

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-28 ★ | Z jakých samostatně nasaditelných částí se skládá a kde která běží? | Jedna webová aplikace (war) s vestavěnou databází | ověřeno | [`pom.xml:33`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L33), viz architektura.md |
| T-29 | Jak je kód rozdělený, drží se vrstvy a kde jsou kruhové závislosti? | Tři vrstvy, dodržují se, kruhové závislosti nejsou | ověřeno | [`OrderController.java:22-60`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L22-L60), viz architektura.md |
| T-30 | Kde drží stav (relace, statické proměnné, soubory) a může běžet ve víc instancích? | Účet, košík a rozdělaná objednávka v relaci, data v paměti. Ve víc instancích běžet nemůže | ověřeno | [`AccountController.java:98`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L98), [`CartController.java:61`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L61), [`OrderController.java:112`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L112) |
| T-31 | Jak řeší transakce a co se stane, když dva lidé upraví totéž najednou? | Transakce na úrovni služeb. Souběžné změny nehlídá, dvě objednávky v jeden okamžik můžou dostat stejné číslo | odvozeno | [`OrderService.java:73-91`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L73-L91), [`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144) |
| T-32 | Které části jdou oddělit a nahradit samostatně? | Mappery s databází a služby; kontrolery jsou svázané s relací | odvozeno | viz architektura.md, [`OrderService.java:59-64`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L59-L64) |

## Výkon a dostupnost

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-33 ★ | Kolik má uživatelů a požadavků a kdy je špička? |  | neznámé | nikdo, veřejná ukázka bez provozu |
| T-34 | Jaký výpadek je přijatelný, jak se zálohuje a kdy se naposledy zkoušela obnova? | Nezálohuje se, data po restartu zaniknou | netýká se | viz T-15 |
| T-35 | Co je pomalé: dotazy, dávky, zámky, čekání na jiné systémy? |  | neznámé | aplikace se nespouštěla |
| T-36 | Co si drží v mezipaměti a jak se to obnovuje? | Výsledky dotazů, každý mapper zvlášť v paměti instance. Obnoví se zápisem přes stejný mapper | ověřeno | [`ItemMapper.xml:24`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ItemMapper.xml#L24), [`OrderMapper.xml:24`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L24) |

## Provoz

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-37 | Co, kam a jak dlouho se loguje a dívá se na to někdo? | Vlastní kód nic neloguje, knihovny píšou na chybový výstup | ověřeno | [`pom.xml:178-182`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L178-L182) |
| T-38 | Jak se pozná, že nefunguje, a kdo se to dozví první? | Kontrolní adresu ani vlastní stránku pro chyby nemá | ověřeno | [`web.xml:24-52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/web.xml#L24-L52) |
| T-39 | Co se dělá pravidelně ručně: restarty, opravy dat, přechod na nový rok? | Není v provozu | netýká se | viz T-12 |
| T-40 ★ | Kdo ji provozuje, kdo ji umí změnit a kde je dokumentace? | Udržují ji autoři MyBatis, v historii je nejvíc a naposledy Jeremy Landis. Dokumentace je v README | ověřeno | [`README.md:12`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/README.md#L12), viz otisk.md ze skriptu |

## Bezpečnost a osobní údaje

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-41 | Kde jsou hesla, klíče a certifikáty a kdy vyprší? | V nastavení žádné nejsou, databáze v paměti heslo nepotřebuje | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| T-42 | Je provoz šifrovaný, jakou verzí TLS, a neobchází se někde kontrola certifikátu? | Aplikace šifrování nevyžaduje, záleží na serveru | ověřeno | [`web.xml:24-52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/web.xml#L24-L52) |
| T-43 ★ | Jaké osobní nebo jinak citlivé údaje zpracovává a jak dlouho je drží? | Jméno, adresu, e-mail, telefon a platební údaje objednávky; drží je do restartu | ověřeno | [`jpetstore-hsqldb-schema.sql:36-50`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L36-L50), [`jpetstore-hsqldb-schema.sql:67-94`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L67-L94) |
| T-44 | Je dohledatelné, kdo co kdy změnil? | Ne, tabulky nemají autora ani čas změny a historie se nevede | ověřeno | [`jpetstore-hsqldb-schema.sql:36-50`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L36-L50), [`jpetstore-hsqldb-schema.sql:67-94`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L67-L94) |

## Klient a uživatelské rozhraní

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-45 | Co potřebuje uživatel na počítači: prohlížeč, doplňky, instalaci, tiskárny, čtečky? | Jen prohlížeč | odvozeno | [`IncludeTop.jsp:18-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18-L40) |
| T-46 | Funguje v dnešních prohlížečích, nebo jen v režimu Internet Exploreru? | Měla by fungovat všude, stránky nepoužívají žádný JavaScript. V prohlížeči se nezkoušelo | odvozeno | [`IncludeTop.jsp:18-40`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18-L40) |
| T-47 | Jaké má jazyky, tiskové sestavy a exporty? | Jen angličtina s texty přímo ve stránkách. Volba jazyka v profilu nic nemění, sestavy ani exporty nemá | ověřeno | [`AccountController.java:52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L52), [`IncludeTop.jsp:74-84`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L74-L84) |

## Vývoj a budoucnost

| ID | Otázka | Odpověď | Jistota | Důkaz, nebo koho se ptát |
|---|---|---|---|---|
| T-48 | Jsou automatické testy, co pokrývají a procházejí? | Ano, 20 souborů; pouštějí se při každé změně na Javě 21, 25 a 26. Jestli teď procházejí, se neověřovalo | ověřeno | [`ci.yaml:19-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/ci.yaml#L19-L34) |
| T-49 ★ | Co z technologií už nemá podporu a co z toho hrozí? | Spring 5.3 je od 31. 8. 2024 bez bezplatné podpory ([zdroj](https://endoflife.date/spring-framework)). Tomcat 9.0 ji má do 31. 3. 2027 ([zdroj](https://endoflife.date/tomcat)) | ověřeno | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76), [`pom.xml:337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L337) |
| T-50 | Co brání přechodu na novou platformu: věci bez náhrady a odstraněné funkce? | Balíky `javax.servlet` ve čtyřech souborech; Spring 6 a Tomcat 10 je chtějí přejmenované na `jakarta` | ověřeno | [`StaxFactoryInitializationListener.java:18`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/configuration/StaxFactoryInitializationListener.java#L18), [`AccountController.java:22`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L22) |
