# Karta aplikace: JPetStore 6

> Ukázka výstupu na veřejné výukové aplikaci. Bezpečnostní nálezy jsou zde záměrně pouze zmíněny; v praxi patří do samostatného dokumentu s omezeným přístupem.

| Manažerské shrnutí | |
|---|---|
| **Účel** | Internetový obchod se zvířaty: katalog, košík, účet zákazníka a objednávka. Jde o výukovou aplikaci, platby pouze simuluje. |
| **Doporučení** | **Aktualizovat.** Základní rámec je od 31. 8. 2024 bez bezplatné podpory, jinak je aplikace pro výuku v pořádku. Pro skutečný prodej není vhodná. |
| **Hlavní rizika** | Nálezy v oblasti přihlášení a plateb (R-01). Ztráta všech účtů a objednávek při každém restartu (R-02). Rámec bez podpory (R-03). |
| **Dopad výpadku** | Žádný zjištěný. Aplikace není napojena na jiné systémy a trvalá data neuchovává. |
| **Potřebná rozhodnutí** | Prodej zboží, které není skladem (O-01), a okamžik, ke kterému platí cena (O-02): rozhoduje obchod. Význam stavu objednávky „P“ (O-03): autor aplikace. |
| **Spolehlivost analýzy** | Přečteno 25 z 25 vstupních bodů. Aplikace nebyla spuštěna, testy a dokumentace nebyly součástí analýzy. |

| Identifikace dokumentu | |
|---|---|
| **Repozitář a verze** | [mybatis/jpetstore-6](https://github.com/mybatis/jpetstore-6), větev `master`, commit `54e74db4b1` z 15. 12. 2026 |
| **Vlastník aplikace** | neurčen (veřejný projekt) |
| **Datum analýzy** | 16. 12. 2026 |
| **Stav dokumentu** | Návrh, úplná karta |
| **Klasifikace** | Veřejné |

## 1. Funkční rozsah

| Oblast | Podporované činnosti | Vstupní body |
|---|---|---|
| Katalog | procházení pěti kategorií, zobrazení produktu a jeho variant, vyhledávání podle názvu | V-013 až V-017 |
| Košík | přidání a odebrání zboží, změna množství, zobrazení mezisoučtu | V-008 až V-011 |
| Účet | registrace, přihlášení, odhlášení, úprava údajů a předvoleb | V-001 až V-007 |
| Objednávka | zadání platby a adres, potvrzení, přehled vlastních objednávek | V-018 až V-021 |

Stránka se souhrnem košíku (V-012) existuje, ale nevede na ni žádný odkaz. Tlačítko v košíku směřuje přímo na objednávku ([`Cart.jsp:68-70`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/cart/Cart.jsp#L68-L70)).

## 2. Architektura

```mermaid
flowchart LR
  z([Zákazník]) --> k[Stránky JSP<br/>a 5 kontrolerů]
  k --> s[3 služby]
  s --> m[7 mapperů MyBatis<br/>SQL v XML]
  m --> d[(HSQLDB<br/>v paměti)]
  k -.- r[/Relace: účet, košík,<br/>rozpracovaná objednávka/]
```

Aplikace má tři vrstvy, které jsou důsledně dodržovány. Veškeré SQL je uloženo v sedmi souborech XML, databáze nemá procedury ani triggery. Rozpracovaná objednávka je uložena v relaci na serveru. Vzniká otevřením formuláře a do databáze se zapisuje až při potvrzení.

Moduly, průběh objednávky a překážky změn popisuje [architektura](architektura.md).

Pět kategorií zboží je zapsáno pevně v horní nabídce ([`IncludeTop.jsp:74-84`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L74-L84)), na úvodní stránce ([`Main.jsp:33-41`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/catalog/Main.jsp#L33-L41)), v seznamu oblíbených ([`AccountController.java:54-55`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L54-L55)) i v databázi. Přidání další kategorie vyžaduje změnu na všech čtyřech místech.

## 3. Technologický základ

| Komponenta | Verze | Konec podpory | Poznámka | Doklad |
|---|---|---|---|---|
| Java | 8 | [podle dodavatele](https://endoflife.date/oracle-jdk) | cíl překladu; kontejner používá Javu 25, testy 21, 25 a 26 | [`pom.xml:62`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L62), [`Dockerfile:17`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17), [`ci.yaml:19`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/ci.yaml#L19) |
| Tomcat | 9.0.120 | [31. 3. 2027](https://endoflife.date/tomcat) | výchozí z osmi připravených serverů | [`pom.xml:331-337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L337) |
| Spring Framework | 5.3.39 | [31. 8. 2024](https://endoflife.date/spring-framework), placená do 30. 6. 2029 | poslední volně vydaná verze řady | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76) |
| MyBatis | 3.5.19 | neověřeno | s mybatis-spring 2.1.2 | [`pom.xml:106-114`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L106-L114) |
| HSQLDB | 2.7.4 | neověřeno | databáze v paměti | [`pom.xml:73`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L73) |

Ostatní údaje obsahuje [technologický profil](technologie.md).

## 4. Data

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

## 5. Obchodní pravidla

### P-01 Objednat může jen přihlášený zákazník [ověřeno]
Kontroluje se při otevření objednávkového formuláře. Nepřihlášený zákazník je přesměrován na přihlášení, obsah košíku zůstává zachován.
- Doklad: [`OrderController.java:104-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L104-L108)

### P-02 Zákazník vidí jen vlastní objednávky [ověřeno]
Při pokusu o zobrazení cizí objednávky se zobrazí hláška „You may only view your own orders.“
- Doklad: [`OrderController.java:225-235`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L225-L235)

### P-03 Objednat lze i zboží, které není skladem [ověřeno]
Dostupnost se zjišťuje při prvním vložení do košíku a pouze se zobrazuje. Nákup není omezen v detailu zboží, v košíku ani při potvrzení.
- Doklad: [`CartController.java:102-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L102-L108), [`CatalogService.java:151-153`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/CatalogService.java#L151-L153), [`Item.jsp:38-49`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/catalog/Item.jsp#L38-L49)
- Příklad: sklad 0 ks → detail zobrazí „Back ordered.“, zboží lze přesto vložit a objednat
- Upozornění: viz O-01

### P-04 Potvrzení objednávky sníží skladovou zásobu i pod nulu [ověřeno]
Od zásoby se odečte objednané množství bez kontroly dostatečnosti. Omezení není ani v databázi.
- Doklad: [`OrderService.java:76-83`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L76-L83), [`ItemMapper.xml:76-80`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ItemMapper.xml#L76-L80), [`jpetstore-hsqldb-schema.sql:154-158`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L154-L158)
- Příklad: sklad 3 ks, objednávka 5 ks → sklad −2 ks

### P-05 Platí cena z okamžiku prvního vložení do košíku [ověřeno]
Údaje o zboží se načítají pouze při prvním vložení. Další kusy i objednávka používají tutéž cenu bez ohledu na pozdější změnu ceníku.
- Doklad: [`CartController.java:102-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L102-L108), [`LineItem.java:59-66`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/LineItem.java#L59-L66)
- Příklad: do košíku za 16,50, ceník se změní na 18,00 → objednávka za 16,50
- Upozornění: viz O-02 a P-14

### P-06 Cena objednávky je součet cena krát množství [ověřeno]
Daň ani doprava se nepřičítají, přestože objednávka nese dopravce (vždy „UPS“).
- Doklad: [`Cart.java:156-160`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Cart.java#L156-L160), [`Order.java:634-641`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L634-L641)
- Příklad: 2 × 16,50 + 1 × 5,00 = 38,00

### P-07 Množství pod 1 položku z košíku odstraní, nečíselný údaj se ignoruje [ověřeno]
Při přepočtu košíku nula i záporné číslo položku odstraní. Při zadání textu zůstává původní množství a zákazník není upozorněn.
- Doklad: [`CartController.java:161-169`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L161-L169)
- Příklad: „0“ → položka zmizí; „dva“ → množství zůstane

### P-08 Dodací adresa se bere z profilu, ne z fakturační adresy [ověřeno]
Formulář předvyplní obě adresy z profilu, zobrazuje však pouze fakturační. Pokud ji zákazník změní a nezvolí jinou dodací adresu, zásilka směřuje na původní adresu z profilu.
- Doklad: [`Order.java:616-632`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L616-L632), [`OrderController.java:169-206`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L169-L206)
- Příklad: v profilu Brno, ve formuláři přepsáno na Plzeň → faktura Plzeň, dodání Brno

### P-09 Datum objednávky je okamžik otevření formuláře [ověřeno]
Nikoli okamžik potvrzení. Ukládá se pouze den, pořadí objednávek z téhož dne proto není určeno.
- Doklad: [`Order.java:611-614`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L611-L614), [`OrderController.java:109-112`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L109-L112), [`jpetstore-hsqldb-schema.sql:70`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-schema.sql#L70), [`OrderMapper.xml:87-90`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L87-L90)
- Příklad: otevřeno 23.58, potvrzeno 0.05 → datum předchozího dne

### P-10 Číslo objednávky je pořadové, řada začíná na 1000 [ověřeno]
Číslo se přečte a zvýší ve dvou krocích, viz R-04.
- Doklad: [`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144), [`jpetstore-hsqldb-dataload.sql:17`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-dataload.sql#L17)

### P-11 Vyhledává se podle slov v názvu a postačuje shoda jednoho [ověřeno]
Velikost písmen se nerozlišuje. Produkt odpovídající dvěma slovům je ve výsledku uveden dvakrát.
- Doklad: [`CatalogService.java:111-117`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/CatalogService.java#L111-L117), [`ProductMapper.xml:46-54`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ProductMapper.xml#L46-L54)

### P-12 Objednávka má stav „P“ a žádná část aplikace ho nemění [ověřeno]
- Doklad: [`Order.java:641`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Order.java#L641), [`OrderMapper.xml:104-107`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L104-L107)
- Upozornění: význam stavu „P“ nelze z kódu určit, viz O-03

### P-13 Oblíbené zboží a reklama se zobrazují pouze na základě volby zákazníka [ověřeno]
Zákazník v profilu volí oblíbenou kategorii a samostatně zapíná nabídku oblíbeného zboží (v košíku) a reklamní obrázek (v patičce). Obojí platí jen po přihlášení.
- Doklad: [`Cart.jsp:73-81`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/cart/Cart.jsp#L73-L81), [`IncludeBottom.jsp:25-31`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeBottom.jsp#L25-L31), [`AccountController.java:97-98`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L97-L98)

### Chování k posouzení

#### P-14 Cena řádku v detailu objednávky nemusí odpovídat uložené ceně [ověřeno]
Sloupec *Price* zobrazuje cenu uloženou s objednávkou, *Total Cost* se však počítá z aktuálního ceníku. Součet celé objednávky zůstává původní.
- Doklad: [`OrderService.java:106-110`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L106-L110), [`LineItem.java:168-171`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/LineItem.java#L168-L171), [`LineItem.java:196-199`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/LineItem.java#L196-L199), [`ViewOrder.jsp:146-152`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/order/ViewOrder.jsp#L146-L152)
- Příklad: objednáno 2 ks za 16,50, dnes 18,00 → řádek zobrazí cenu 16,50 a součet 36,00, celková cena objednávky je 33,00

#### P-15 Opakované potvrzení založí objednávku znovu [ověřeno]
Po potvrzení se vyprázdní košík, rozpracovaná objednávka však v relaci zůstává. Opětovné odeslání, například obnovením stránky, ji uloží pod novým číslem a znovu sníží skladovou zásobu.
- Doklad: [`OrderController.java:146-152`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L146-L152), [`OrderService.java:74-91`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L74-L91)

#### P-16 Přihlášení selže, když oblíbená kategorie nemá reklamní obrázek [ověřeno]
Účet se při přihlášení spojuje s tabulkou obrázků. Pokud v ní kategorie chybí, aplikace hlásí chybné jméno nebo heslo. Všech pět současných kategorií obrázek má, chyba by se projevila až při přidání další.
- Doklad: [`AccountMapper.xml:71-76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/AccountMapper.xml#L71-L76), [`AccountController.java:91-95`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L91-L95), [`jpetstore-hsqldb-dataload.sql:28-32`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-dataload.sql#L28-L32)

#### P-17 Zopakované heslo se neporovnává [ověřeno]
Formulář vyžaduje heslo dvakrát, server však druhé pole nevyhodnocuje a překlep neodhalí. Prázdné heslo při úpravě profilu ponechá původní.
- Doklad: [`EditAccountForm.jsp:31-38`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/account/EditAccountForm.jsp#L31-L38), [`AccountService.java:90-96`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/AccountService.java#L90-L96)

## 6. Role a oprávnění

| Role | Oprávnění | Místo kontroly |
|---|---|---|
| Návštěvník | katalog, košík, registrace | bez kontroly, volně přístupné |
| Zákazník | objednávka, vlastní objednávky, profil | jednotlivě v metodách, společná kontrola neexistuje |

Konfigurace webu chráněné adresy neurčuje ([`web.xml:28-52`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/web.xml#L28-L52)). Každá nová funkce proto musí kontrolu obsahovat samostatně.

## 7. Provoz a nasazení

- Sestavení `./mvnw clean package` vytvoří WAR pro libovolný server s podporou Servlet 3.0; profily jsou připravené pro osm z nich.
- `Dockerfile` aplikaci sestaví a spustí v Tomcatu 9 ([`Dockerfile:17-21`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17-L21)).
- Pravidelné úlohy ani konfigurace podle prostředí neexistují.

## 8. Rizika

| # | Závažnost | Riziko | Doklad | Navržené opatření |
|---|---|---|---|---|
| R-01 | vysoká | Nálezy v oblasti přihlášení, účtů a platebních údajů | v samostatném dokumentu, zde nezveřejněno | vyřešit před jakýmkoli použitím mimo výuku |
| R-02 | vysoká | Restart odstraní všechny účty i objednávky | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) | pro skutečný provoz databáze na disku a migrace |
| R-03 | střední | Spring 5.3 je bez bezplatné podpory, použitá 5.3.39 je poslední volně vydaná | [`pom.xml:76`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L76) | přejít na podporovanou řadu, znamená to i Javu 17 a nové názvy balíčků |
| R-04 | nízká | Dvě objednávky ve stejný okamžik mohou získat stejné číslo a druhá skončí chybou (odvozeno, prakticky neověřeno) | [`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144) | přenést číslování na databázi |

## 9. Chybějící podklady

- Konfigurace pro produkční provoz, se kterým aplikace nepočítá.
- Nadbytečné položky: skript [`jpetstore-hsqldb-data.sql:1`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/database/jpetstore-hsqldb-data.sql#L1) se nenačítá a tabulka SUPPLIER se nevyužívá.

## 10. Otevřené otázky

| # | Otázka a dosavadní zjištění | Návrh řešení | Rozhoduje |
|---|---|---|---|
| O-01 | Smí se prodávat zboží, které není skladem? Aplikace prodej umožňuje a zásoba klesá pod nulu (P-03, P-04). | zachovat a zákazníka upozornit již v košíku | obchod |
| O-02 | Platí cena z vložení do košíku, nebo z potvrzení objednávky? V současnosti platí první možnost (P-05), detail objednávky však zobrazuje i aktuální ceník (P-14). | platí cena z potvrzení, uložená s objednávkou | obchod |
| O-03 | Co znamená stav „P“ a kdo jej má měnit (P-12)? Aplikace jej nemění ani nevyhodnocuje. | zavést pouze stavy, které mají využití | autor aplikace |

## Příloha A: Slovník pojmů

| Označení v kódu | Význam |
|---|---|
| Product / Item | druh zvířete / konkrétní varianta na prodej |
| SIGNON | přihlašovací údaje |
| PROFILE.MYLISTOPT, BANNEROPT | zobrazení oblíbeného zboží / reklamního obrázku (1 ano, 0 ne) |
| PROFILE.LANGPREF | jazyk; ukládá se, aplikace jej však nevyužívá |
| ORDERSTATUS.LINENUM | číslo řádku, aplikace sem však zapisuje číslo objednávky ([`OrderMapper.xml:104-107`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/OrderMapper.xml#L104-L107)) |

## Příloha B: Metodika a rozsah analýzy

Podklady byly připraveny skriptem, následně bylo přečteno všech 25 vstupních bodů, tři služby, všechny dotazy, stránky a definice databáze. Testy a dokumentace ve složce `src/site` nebyly součástí analýzy. Aplikace nebyla spuštěna, závěry P-14 až P-16 a R-04 vycházejí ze čtení kódu a doporučuje se je prakticky ověřit. Odkazy na kód byly ověřeny skriptem `over_dukazy.py`.
