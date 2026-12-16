# Architektura: JPetStore 6

Repozitář [mybatis/jpetstore-6](https://github.com/mybatis/jpetstore-6) · verze `master` @ `54e74db4b1` · 16. 12. 2026 · doplňuje [pasport](pasport.md)

> Takhle malé aplikaci by stačil oddíl v pasportu. Samostatný soubor je tu jen jako ukázka.

## Stručně

Jedna webová aplikace ve třech vrstvách: kontrolery Spring MVC, tři služby a sedm mapperů MyBatis, ve kterých je veškeré SQL. Vrstvy se dodržují a kruhové závislosti nemá. Těžiště logiky je ve třídách košíku a objednávky, ne ve službách. Ve víc instancích běžet nemůže, protože databáze i rozdělaná objednávka jsou v paměti jednoho serveru. Povýšení brání hlavně přejmenované balíky `javax.servlet`.

## Části a nasazení

| Část | Co dělá | Technologie a verze | Kde běží | Jistota | Důkaz |
|---|---|---|---|---|---|
| `jpetstore.war` | celý obchod | překládá se pro Javu 8, Spring MVC 5.3.39 | Tomcat 9.0.120, sestavení zná i sedm dalších serverů | ověřeno | [`pom.xml:33`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L33), [`pom.xml:62`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L62), [`pom.xml:331-337`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L331-L337) |
| databáze | zboží, účty, objednávky | HSQLDB 2.7.4 uvnitř aplikace | ve stejném procesu, jen v paměti | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34), [`pom.xml:73`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L73) |
| obraz Dockeru | sestaví a spustí totéž | Java 25 | jeden kontejner | ověřeno | [`Dockerfile:17-21`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/Dockerfile#L17-L21), [`docker-compose.yaml:19-26`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/docker-compose.yaml#L19-L26) |

Překládá se pro Javu 8, ale v kontejneru běží na Javě 25 a testy se pouštějí na 21, 25 a 26 ([`ci.yaml:19`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/ci.yaml#L19)). Java 8 je tedy spodní hranice, ne to, na čem se aplikace opravdu zkouší.

## Moduly

```mermaid
flowchart TD
  web["kontrolery<br/>5 tříd"] --> jsp["stránky JSP<br/>20 souborů"]
  web --> sluzby["služby<br/>3 třídy"]
  web --> model["košík, objednávka a ostatní<br/>9 tříd"]
  sluzby --> mapper["mappery<br/>7 rozhraní a 7 XML"]
  sluzby --> model
  mapper --> model
  mapper --> db[("HSQLDB")]
```

| Modul | Za co odpovídá | Na čem závisí | Jde oddělit? | Důkaz |
|---|---|---|---|---|
| `web/controllers` | adresy, formuláře, relace | služby, model, stránky | ne, drží rozdělanou objednávku | [`OrderController.java:99-112`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L99-L112) |
| `service` | transakce a skládání dotazů | mappery, model | ano, kontrolery znají jen její veřejné metody | [`OrderService.java:73-91`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L73-L91) |
| `mapper` | veškeré SQL | model | ano, jiná databáze znamená úpravu sedmi XML | [`ItemMapper.xml:76-80`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ItemMapper.xml#L76-L80) |
| `domain` | data a výpočty košíku a objednávky | nic | ano | [`Cart.java:156-159`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/domain/Cart.java#L156-L159) |

Kontrolery na mappery nikde nesahají přímo, všechno jde přes služby.

## Jak proběhne potvrzení objednávky

```mermaid
sequenceDiagram
  participant Z as Zákazník
  participant K as OrderController
  participant S as OrderService
  participant D as Databáze
  Z->>K: potvrdí objednávku
  K->>K: vezme ji z relace
  K->>S: insertOrder
  Note over S,D: začátek transakce
  S->>D: další číslo objednávky
  S->>D: sníží sklad u každé položky
  S->>D: zapíše objednávku, stav a položky
  Note over S,D: konec transakce
  K->>K: vyprázdní košík v relaci
```

Když cokoli uvnitř transakce selže, nezapíše se nic ([`OrderService.java:73-91`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L73-L91)). Číslo objednávky se čte a zvyšuje dvěma dotazy za sebou bez zámku ([`OrderService.java:135-144`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/service/OrderService.java#L135-L144)), viz riziko R-04 v pasportu.

## Průřezové věci

| Oblast | Jak to je | Co se změní na nové platformě | Jistota | Důkaz |
|---|---|---|---|---|
| Přihlášení a oprávnění | vlastní tabulka uživatelů, rozlišuje se jen přihlášený a nepřihlášený | převzít do Spring Security | ověřeno | [`OrderController.java:104-108`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L104-L108) |
| Stav a relace | účet, košík a rozdělaná objednávka v relaci na serveru | pro víc instancí uložit mimo server | ověřeno | [`AccountController.java:98`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/AccountController.java#L98), [`CartController.java:61`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/CartController.java#L61), [`OrderController.java:112`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/controllers/OrderController.java#L112) |
| Transakce | na úrovni služeb, anotací | beze změny | ověřeno | [`applicationContext.xml:37-45`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L37-L45) |
| Chování při výpadku okolí | okolí žádné není | – | ověřeno | viz pasport |
| Logování | vlastní kód nic nezapisuje, knihovny píšou na chybový výstup | přidat logování objednávek | ověřeno | [`pom.xml:178-182`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/pom.xml#L178-L182) |
| Mezipaměť | každý mapper má vlastní, v paměti instance | ve víc instancích by vracela stará data | ověřeno | [`ItemMapper.xml:24`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/resources/org/mybatis/jpetstore/mapper/ItemMapper.xml#L24) |
| Nastavení a prostředí | nastavení podle prostředí nemá | doplnit připojení k databázi | ověřeno | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) |
| Kódování | stránka posílá UTF-8, ale v hlavičce HTML má windows-1252 | sjednotit na UTF-8 | ověřeno | [`IncludeTop.jsp:18`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L18), [`IncludeTop.jsp:30`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/jsp/common/IncludeTop.jsp#L30) |

## Rozhodnutí, která jsou v kódu vidět

| Rozhodnutí | Kde je vidět | Důvod | Důsledek |
|---|---|---|---|
| databáze v paměti, zakládaná při startu | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) | aby ukázka šla spustit bez instalace (odvozeno) | restart smaže účty i objednávky |
| Spring MVC místo Stripes | commit z 9. 8. 2026 | neznámý | kontrolery jsou nové, stránky a model původní |
| podpora osmi aplikačních serverů | [`support.yaml:33`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/.github/workflows/support.yaml#L33) | veřejná ukázka, každý má jiný server (odvozeno) | sestavení je složitější než aplikace sama |

## Co brání změnám

| Překážka | Co způsobuje | Důkaz | Nejlevnější první krok |
|---|---|---|---|
| balíky `javax.servlet` | Spring 6 a Tomcat 10 je chtějí pod novým jménem | [`StaxFactoryInitializationListener.java:18`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/java/org/mybatis/jpetstore/web/configuration/StaxFactoryInitializationListener.java#L18) | jsou jen ve čtyřech souborech, přejmenovat najednou |
| stav v paměti jedné instance | nejde spustit dvě instance ani aktualizovat bez výpadku | [`applicationContext.xml:31-34`](https://github.com/mybatis/jpetstore-6/blob/54e74db4b1a1e1bd277242f585cd4e4808147ea0/src/main/webapp/WEB-INF/applicationContext.xml#L31-L34) | přejít na databázi na disku |
