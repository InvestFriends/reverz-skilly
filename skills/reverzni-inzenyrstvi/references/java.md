# Java: J2EE, Struts, Spring, JSF, EJB, Swing

## Kde začít

1. `WEB-INF/web.xml`: servlety, filtry, posluchače a hlavně `<security-constraint>`, kde jsou role a chráněné adresy.
2. Sestavení: `pom.xml`, `build.xml` (Ant), `build.gradle`. U Antu leží knihovny jako `.jar` ve složce `lib/`; verzi zjistíš z názvu, nebo z `META-INF/MANIFEST.MF` uvnitř archivu.
3. Popisy pro aplikační server: `weblogic*.xml`, `ibm-*.xml`, `jboss-*.xml`, `context.xml`. Říkají, kde to běží a co je nastavené mimo repozitář.

## Vstupní body

| Rámec | Kde |
|---|---|
| Servlety | `web.xml` (`servlet-mapping`), `@WebServlet` |
| Struts 1 | `struts-config*.xml`: `<action path type name input>`, formuláře v `<form-beans>`, pravidla polí ve `validation.xml` |
| Struts 2 | `struts*.xml`: `<action name class method>`, i se zástupnými znaky (`*_*`), a soubory vložené přes `<include>` |
| Spring MVC | `@RequestMapping` a příbuzné; ve starším stylu v XML `SimpleUrlHandlerMapping` nebo bean pojmenovaný adresou (`/objednavka.do`) |
| JSF | stránky `.xhtml`/`.jsp` volají `#{bean.metoda}`; navigace a beany ve `faces-config.xml` |
| JSP | stránka mimo `WEB-INF` jde otevřít přímo adresou, i když na ni nic neodkazuje |
| SOAP | `@WebService`, Axis 1 `server-config.wsdd`, Axis 2 `services.xml`, CXF `<jaxws:endpoint>` |
| REST | `@Path` |
| EJB | `@Stateless`, `@Stateful`, `ejb-jar.xml`; vzdálené rozhraní (`@Remote`) znamená, že ho volá jiná aplikace |
| Zprávy | `@MessageDriven`, `onMessage()`, `@JmsListener`, kontejnery posluchačů ve Spring XML |
| Časované a dávky | `@Scheduled`, `@Schedule`, Quartz (`quartz_jobs.xml`, `CronTrigger` ve Spring XML, tabulky `QRTZ_*`), Spring Batch (`Tasklet`, `ItemReader`, `ItemProcessor`, `ItemWriter`, `<batch:job>`), Kuali (třídy z `AbstractStep`, beany `parent="scheduledJobDescriptor"` v `*SpringBeans.xml`), OFBiz (`JobSandbox`) |
| OFBiz | služby v `servicedef/*.xml`, adresy `<request-map>` v `controller.xml`, obrazovky ve `widget/*Screens.xml` |
| Desktop | `main()`, `JFrame`, obsluha v `actionPerformed`, `.jnlp` u Java Web Start |
| Compiere, ADempiere, iDempiere | procesy (potomci `SvrProcess`), doklady (`DocAction`), obsluha polí (`CalloutEngine`, `IColumnCallout`), validátory modelu, účtování (`Doc_*`), formuláře. Které jsou zapojené a pod jakým jménem, je v databázi (Aplikační slovník: `AD_Process`, `AD_Column`, `AD_Form`), ne v kódu |
| OSGi, Eclipse | služby v `OSGI-INF/*.xml` a s `@Component`, rozšíření v `plugin.xml`, továrny (`I…Factory`), `BundleActivator` |
| GWT | `*.gwt.xml`, rozhraní `RemoteService` |

Když otisk najde málo vstupních bodů na velikost kódu, zapojuje rámec třídy jménem. Projdi v `otisk.md` oddíl Rodiny tříd a rodiny, jejichž členy někdo spouští, přidej přes `otisk.py … --rodina "Předek=typ"`.

## Kde se schovává logika

- **JSP se skriptlety** (`<% %>`): výpočty, dotazy a kontrola práv přímo ve stránce. Také vlastní značky z `.tld` a `<sql:query>`.
- **Filtry, interceptory a aspekty** (`<aop:config>`, `@Aspect`): transakce, audit, práva. Ve volající metodě po nich není ani stopa.
- **Hibernate**: `formula=`, `where=`, `<filter>` v `.hbm.xml`, `@Formula`, `@Where`, posluchače entit, pojmenované dotazy, kaskády. Entita tak může tiše vynechávat „smazané“ řádky.
- **MyBatis a iBATIS**: podmíněné SQL v mapovacích XML (`<if test>`, `<isNotEmpty>`). Pravidlo bývá v tom, kdy se podmínka přidá.
- **Pravidlové stroje**: Drools `.drl` a rozhodovací tabulky v `.xls`, procesy jBPM `.jpdl.xml` a `.bpmn`.
- **`messages*.properties`**: seznam chybových hlášek je seznam validací.
- **Volání procedur**: `CallableStatement`, `{call balik.procedura(?)}`. Logika pokračuje v databázi.
- **Třídy `Constants`, výčtové typy a rozhraní plná konstant**: číselné kódy stavů a typů.

## Pasti

- **Databáze přes JNDI** (`java:comp/env/jdbc/…`): adresa a účet jsou na aplikačním serveru, v repozitáři je jen jméno. Patří do „co chybí“.
- **Více `applicationContext*.xml`**: při stejném `id` platí poslední načtená definice. Zjisti pořadí z `contextConfigLocation`.
- **Profily a filtrování prostředků Mavenu**: hodnota `${db.url}` závisí na profilu, se kterým se sestavovalo.
- **Vazby přes XML a reflexi**: třída bez jediného odkazu v Javě může být zapsaná ve Spring XML, `struts-config.xml` nebo v databázi. Než ji označíš za mrtvou, hledej její jméno ve všech souborech.
- **Zapojení v databázi**: u systémů s vlastním slovníkem aplikace (Compiere a jeho následníci, podobně jiná ERP) repozitář neřekne, které procesy, okna a sestavy jsou zapnuté ani jaké mají parametry. Popros o výpis těch tabulek; bez něj je seznam vstupních bodů jen seznam tříd.
- **OSGi a Tycho**: knihovny nejsou v závislostech `pom.xml`, ale v cílové platformě (`*.target`) a v `META-INF/MANIFEST.MF`. Soupis komponent je čte; verzi serveru a rámců hledej tam, ne v pomech pomocných projektů. Pom, který není modulem hlavního sestavení, má v soupisu poznámku a jeho verze se aplikace týkat nemusí.
- **Transakce u volání uvnitř stejné třídy**: `@Transactional` na metodě volané z téže třídy se při výchozím nastavení Springu neuplatní. Popiš, co se děje, ne co anotace slibuje.
- **`SimpleDateFormat` a `Locale`**: formát čísel a dat závisí na nastavení serveru.
