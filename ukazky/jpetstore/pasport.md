# JPetStore 6

Repozitář [mybatis/jpetstore-6](https://github.com/mybatis/jpetstore-6) · verze `master` @ `54e74db4b1` z 15. 12. 2026 · rozbor z 16. 12. 2026 · hloubka: pasport

> Ukázka výstupu skillu na veřejné výukové aplikaci. Bezpečnostní nálezy jsou tu schválně jen zmíněné; ve firemním pasportu patří podrobnosti do samostatného souboru s omezeným přístupem.

## Stručně

JPetStore je malý internetový obchod se zvířaty: katalog, košík, účet zákazníka a objednávka. Vznikl jako výuková aplikace projektu MyBatis, takže platby jen předstírá a s okolím nekomunikuje. Data drží v paměti, takže každý restart smaže všechny účty i objednávky. Kdyby zítra přestala běžet, nepřijde nikdo o nic. Doporučuju povýšit knihovny a jako ukázku ji nechat být; pro skutečný prodej by se muselo předělat přihlášení, placení a uložení dat.

| | |
|---|---|
| **Návrh** | Povýšit: stojí na verzi Springu, které skončila podpora, jinak je v pořádku |
| **Kdo ji používá** | nepřihlášený návštěvník a přihlášený zákazník; správce v aplikaci není |
| **Technologie** | Java (překládá se pro 8, běží i na 25), Tomcat 9, Spring MVC 5.3.39 ([podpora skončila 31. 8. 2024](https://endoflife.date/spring-framework)), MyBatis 3.5.19, JSP |
| **Data** | databáze HSQLDB v paměti, 13 tabulek |
| **Napojená na** | nic |
| **Poslední věcná změna** | 15. 8. 2026 úpravy práce s datem; 9. 8. 2026 přechod ze Stripes na Spring MVC. Novější změny se týkají jen sestavení a dokumentace |
| **Spolehlivost rozboru** | přečteno 25 z 25 vstupních bodů; aplikace se nespouštěla, testy a dokumentace se nečetly |

**Co rozhodne nejvíc:** smí se prodávat zboží, které není skladem (O-01), která cena platí, když se mezitím změní ceník (O-02), a co znamená stav objednávky „P“ (O-03).

## Co aplikace umí

| Oblast | Co v ní jde dělat | Vstupní body |
|---|---|---|
| Katalog | projít pět kategorií, zobrazit produkt a jeho varianty, hledat podle názvu | V-013 až V-017 |
| Košík | přidat, odebrat, změnit množství, vidět mezisoučet | V-008 až V-011 |
| Účet | registrace, přihlášení, odhlášení, úprava údajů a předvoleb | V-001 až V-007 |
| Objednávka | zadat platbu a adresy, potvrdit, prohlížet vlastní objednávky | V-018 až V-021 |

Stránka se souhrnem košíku (V-012) existuje, ale nevede na ni žádný odkaz; tlačítko v košíku jde rovnou na objednávku ([`Cart.jsp:68-70`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/cart/Cart.jsp#L68-L70)).

## Jak je postavená

```mermaid
flowchart LR
  z([Zákazník]) --> k[Stránky JSP<br/>a 5 kontrolerů]
  k --> s[3 služby]
  s --> m[7 mapperů MyBatis<br/>SQL v XML]
  m --> d[(HSQLDB<br/>v paměti)]
  k -.- r[/Relace: účet, košík,<br/>rozdělaná objednávka/]
```

Klasické tři vrstvy bez překvapení. Veškeré SQL leží v sedmi souborech XML, databáze nemá procedury ani triggery. Rozdělaná objednávka žije v relaci na serveru: vznikne otevřením formuláře a do databáze se dostane až potvrzením.

Moduly, průchod objednávkou a věci, které brání změnám, jsou v [architektuře](architektura.md).

Pět kategorií zboží je zapsaných napevno v horní nabídce ([`IncludeTop.jsp:74-84`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L74-L84)), na úvodní stránce ([`Main.jsp:33-41`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/catalog/Main.jsp#L33-L41)), v seznamu oblíbených ([`AccountController.java:54-55`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L54-L55)) i v databázi. Přidat šestou znamená změnu na všech čtyřech místech.

## Na čem stojí

| Komponenta | Verze | Podpora | Poznámka | Důkaz |
|---|---|---|---|---|
| Java | 8 | [podle dodavatele](https://endoflife.date/oracle-jdk) | cíl překladu; kontejner běží na Javě 25, testy na 21, 25 a 26 | [`pom.xml:62`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L62), [`Dockerfile:17`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17), [`ci.yaml:19`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/ci.yaml#L19) |
| Tomcat | 9.0.120 | [do 31. 3. 2027](https://endoflife.date/tomcat) | výchozí z osmi připravených serverů | [`pom.xml:331-337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L337) |
| Spring Framework | 5.3.39 | [skončila 31. 8. 2024](https://endoflife.date/spring-framework), placená do 30. 6. 2029 | poslední volně vydaná verze řady | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76) |
| MyBatis | 3.5.19 | neověřeno | s mybatis-spring 2.1.2 | [`pom.xml:106-114`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L106-L114) |
| HSQLDB | 2.7.4 | neověřeno | databáze v paměti | [`pom.xml:73`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L73) |

Odpovědi na ostatní technologické otázky jsou v [samostatném přehledu](technologie.md).

## Data

Produkt je druh zvířete, *item* jeho konkrétní prodejná varianta s cenou a skladovou zásobou.

| Tabulka | Vzniká | Čte | Mění |
|---|---|---|---|
| ACCOUNT, PROFILE, SIGNON | registrace (V-005) | přihlášení, profil | úprava profilu (V-007) |
| ORDERS, ORDERSTATUS, LINEITEM | potvrzení objednávky (V-020) | V-018, V-021 | nikdo |
| INVENTORY | při startu ze skriptu | detail zboží, vložení do košíku, detail objednávky | potvrzení objednávky |
| CATEGORY, PRODUCT, ITEM, BANNERDATA | při startu ze skriptu | katalog, přihlášení | nikdo |
| SEQUENCE | při startu ze skriptu | číslo objednávky | potvrzení objednávky |
| SUPPLIER | při startu ze skriptu | nikdo | nikdo |

Databáze se při každém startu založí znovu ze dvou skriptů ([`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34)).

## Obchodní pravidla

### P-01 Objednat může jen přihlášený zákazník [ověřeno]
Kontroluje se při otevření objednávkového formuláře. Nepřihlášeného aplikace pošle na přihlášení a košík mu zůstane.
- Kde: [`OrderController.java:104-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L104-L108)

### P-02 Zákazník vidí jen vlastní objednávky [ověřeno]
Při pokusu o cizí objednávku dostane hlášku „You may only view your own orders.“
- Kde: [`OrderController.java:225-235`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L225-L235)

### P-03 Objednat jde i zboží, které není skladem [ověřeno]
Dostupnost se zjistí při prvním vložení do košíku a jen se zobrazí. Nákupu nebrání ani detail zboží, ani košík, ani potvrzení.
- Kde: [`CartController.java:102-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L102-L108), [`CatalogService.java:151-153`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/CatalogService.java#L151-L153), [`Item.jsp:38-49`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/catalog/Item.jsp#L38-L49)
- Příklad: sklad 0 ks → detail ukáže „Back ordered.“, zboží jde přesto vložit a objednat
- Pozor: viz O-01

### P-04 Potvrzení objednávky sníží sklad, klidně pod nulu [ověřeno]
Od zásoby se odečte objednané množství bez kontroly, jestli stačí. Nebrání tomu ani databáze.
- Kde: [`OrderService.java:76-83`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L76-L83), [`ItemMapper.xml:76-80`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ItemMapper.xml#L76-L80), [`jpetstore-hsqldb-schema.sql:154-158`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L154-L158)
- Příklad: sklad 3 ks, objednávka 5 ks → sklad −2 ks

### P-05 Platí cena z okamžiku prvního vložení do košíku [ověřeno]
Zboží se z databáze načte jen při prvním vložení. Další kusy i objednávka používají tutéž cenu, i když se ceník mezitím změní.
- Kde: [`CartController.java:102-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L102-L108), [`LineItem.java:59-66`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/LineItem.java#L59-L66)
- Příklad: do košíku za 16,50, ceník se změní na 18,00 → objednávka za 16,50
- Pozor: viz O-02 a P-14

### P-06 Cena objednávky je součet cena krát množství [ověřeno]
Daň ani doprava se nepřičítají, přestože objednávka nese dopravce (vždy „UPS“).
- Kde: [`Cart.java:156-160`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Cart.java#L156-L160), [`Order.java:634-641`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L634-L641)
- Příklad: 2 × 16,50 + 1 × 5,00 = 38,00

### P-07 Množství pod 1 položku z košíku odstraní, nečíslo se ignoruje [ověřeno]
Při přepočtu košíku nula i záporné číslo položku vyřadí. Text místo čísla nechá původní množství a zákazník se nic nedozví.
- Kde: [`CartController.java:161-169`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L161-L169)
- Příklad: „0“ → položka zmizí; „dva“ → množství zůstane

### P-08 Dodací adresa se bere z profilu, ne z fakturační adresy [ověřeno]
Formulář objednávky předvyplní obě adresy z profilu, ale ukáže jen fakturační. Když ji zákazník přepíše a nezaškrtne jinou dodací adresu, zásilka jde na původní adresu z profilu.
- Kde: [`Order.java:616-632`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L616-L632), [`OrderController.java:169-206`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L169-L206)
- Příklad: v profilu Brno, ve formuláři přepsáno na Plzeň → faktura Plzeň, dodání Brno

### P-09 Datum objednávky je okamžik otevření formuláře [ověřeno]
Ne okamžik potvrzení. Ukládá se jen den, takže pořadí objednávek z jednoho dne není dané.
- Kde: [`Order.java:611-614`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L611-L614), [`OrderController.java:109-112`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L109-L112), [`jpetstore-hsqldb-schema.sql:70`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L70), [`OrderMapper.xml:87-90`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L87-L90)
- Příklad: otevřeno 23.58, potvrzeno 0.05 → datum předchozího dne

### P-10 Číslo objednávky je pořadové, řada začíná na 1000 [ověřeno]
Číslo se přečte a zvýší ve dvou krocích, viz R-04.
- Kde: [`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144), [`jpetstore-hsqldb-dataload.sql:17`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-dataload.sql#L17)

### P-11 Hledá se podle slov v názvu a stačí shoda jednoho [ověřeno]
Velikost písmen nerozhoduje. Produkt, který odpovídá dvěma slovům, je ve výsledku dvakrát.
- Kde: [`CatalogService.java:111-117`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/CatalogService.java#L111-L117), [`ProductMapper.xml:46-54`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ProductMapper.xml#L46-L54)

### P-12 Objednávka má stav „P“ a žádná část aplikace ho nemění [ověřeno]
- Kde: [`Order.java:641`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L641), [`OrderMapper.xml:104-107`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L104-L107)
- Pozor: co „P“ znamená, z kódu poznat nejde, viz O-03

### P-13 Oblíbené zboží a reklama se ukazují jen na přání [ověřeno]
Zákazník si v profilu vybere oblíbenou kategorii a zvlášť zapne nabídku oblíbeného zboží (v košíku) a reklamní obrázek (v patičce). Obojí platí jen po přihlášení.
- Kde: [`Cart.jsp:73-81`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/cart/Cart.jsp#L73-L81), [`IncludeBottom.jsp:25-31`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeBottom.jsp#L25-L31), [`AccountController.java:97-98`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L97-L98)

### Chování, které vypadá jako chyba

#### P-14 V detailu objednávky nemusí sedět cena řádku [ověřeno]
Sloupec *Price* ukazuje cenu uloženou s objednávkou, *Total Cost* se ale počítá z dnešního ceníku. Součet celé objednávky zůstává původní.
- Kde: [`OrderService.java:106-110`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L106-L110), [`LineItem.java:168-171`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/LineItem.java#L168-L171), [`LineItem.java:196-199`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/LineItem.java#L196-L199), [`ViewOrder.jsp:146-152`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/order/ViewOrder.jsp#L146-L152)
- Příklad: objednáno 2 ks za 16,50, dnes 18,00 → řádek ukáže 16,50 a vedle 36,00, celkem 33,00

#### P-15 Druhé potvrzení založí stejnou objednávku znovu [ověřeno]
Po potvrzení se vyprázdní košík, ale rozdělaná objednávka v relaci zůstane. Opětovné odeslání, třeba obnovením stránky, ji uloží pod novým číslem a znovu sníží sklad.
- Kde: [`OrderController.java:146-152`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L146-L152), [`OrderService.java:74-91`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L74-L91)

#### P-16 Přihlášení selže, když oblíbená kategorie nemá reklamní obrázek [ověřeno]
Účet se při přihlášení spojuje s tabulkou obrázků. Když v ní kategorie chybí, aplikace tvrdí, že jméno nebo heslo nesedí. Dnešních pět kategorií obrázek má; nastane to při přidání šesté.
- Kde: [`AccountMapper.xml:71-76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/AccountMapper.xml#L71-L76), [`AccountController.java:91-95`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L91-L95), [`jpetstore-hsqldb-dataload.sql:28-32`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-dataload.sql#L28-L32)

#### P-17 Zopakované heslo se neporovnává [ověřeno]
Formulář chce heslo dvakrát, server ale druhé pole nečte. Překlep v novém hesle projde. Prázdné heslo při úpravě profilu nechá staré.
- Kde: [`EditAccountForm.jsp:31-38`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/account/EditAccountForm.jsp#L31-L38), [`AccountService.java:90-96`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/AccountService.java#L90-L96)

## Role a oprávnění

| Role | Co smí | Kde se to kontroluje |
|---|---|---|
| Návštěvník | katalog, košík, registrace | nikde, je to volně přístupné |
| Zákazník | objednávka, vlastní objednávky, profil | jednotlivě v metodách, společná kontrola není |

Nastavení webu žádné chráněné adresy neurčuje ([`web.xml:28-52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/web.xml#L28-L52)), proto záleží na tom, že na kontrolu nikdo nezapomene.

## Provoz

- Sestavení `./mvnw clean package` vytvoří WAR pro libovolný server s podporou Servlet 3.0; profily jsou připravené pro osm z nich.
- `Dockerfile` aplikaci sestaví a spustí v Tomcatu 9 ([`Dockerfile:17-21`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17-L21)).
- Pravidelné úlohy ani nastavení podle prostředí nemá.

## Rizika

| # | Závažnost | Riziko | Důkaz | Co s tím |
|---|---|---|---|---|
| R-01 | vysoká | Nálezy v oblasti přihlášení, účtů a platebních údajů | v samostatném souboru, tady nezveřejněno | vyřešit před jakýmkoli použitím mimo výuku |
| R-02 | vysoká | Restart smaže účty i objednávky | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) | pro skutečný provoz databáze na disku a migrace |
| R-03 | střední | Spring 5.3 je bez bezplatné podpory, použitá 5.3.39 je poslední volně vydaná | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76) | přejít na podporovanou řadu, znamená to i Javu 17 a nové názvy balíčků |
| R-04 | nízká | Dvě objednávky ve stejný okamžik můžou dostat stejné číslo a druhá skončí chybou (odvozeno, nezkoušeno) | [`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144) | číslování nechat na databázi |

## Co v repozitáři chybí

- Nastavení pro skutečný provoz. Aplikace s ním nepočítá.
- Naopak přebývá: skript [`jpetstore-hsqldb-data.sql:1`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-data.sql#L1) nikdo nenačítá a tabulku SUPPLIER nikdo nečte.

## Otázky

| # | Otázka a co o ní víme | Návrh | Koho se ptát |
|---|---|---|---|
| O-01 | Smí se prodávat zboží, které není skladem? Aplikace to dovolí a zásoba jde do minusu (P-03, P-04). | zachovat, ale zákazníkovi to říct už v košíku | obchod |
| O-02 | Platí cena z vložení do košíku, nebo z potvrzení objednávky? Dnes první z nich (P-05), detail objednávky ale ukazuje i dnešní ceník (P-14). | platí cena z potvrzení, uložená s objednávkou | obchod |
| O-03 | Co znamená stav „P“ a kdo ho má měnit (P-12)? Nic v aplikaci ho nemění ani podle něj nerozhoduje. | zavést jen stavy, které někdo opravdu používá | autor aplikace |

## Slovníček

| V kódu | Znamená |
|---|---|
| Product / Item | druh zvířete / konkrétní varianta na prodej |
| SIGNON | přihlašovací údaje |
| PROFILE.MYLISTOPT, BANNEROPT | ukazovat oblíbené zboží / reklamní obrázek (1 ano, 0 ne) |
| PROFILE.LANGPREF | jazyk; ukládá se, ale aplikace podle něj nic nemění |
| ORDERSTATUS.LINENUM | číslo řádku, aplikace sem ale zapisuje číslo objednávky ([`OrderMapper.xml:104-107`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L104-L107)) |

## Jak rozbor vznikl

Otisk skriptem, potom přečteno všech 25 vstupních bodů, tři služby, všechny dotazy, stránky a definice databáze. Testy a dokumentace ve složce `src/site` se nečetly. Aplikace se nespouštěla, takže P-14 až P-16 a R-04 plynou ze čtení kódu a je dobré je vyzkoušet. Odkazy na kód ověřil skript `over_dukazy.py`.
