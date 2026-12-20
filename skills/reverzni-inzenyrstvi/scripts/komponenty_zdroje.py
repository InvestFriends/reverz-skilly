"""Odkud se berou verze: čtení Mavenu, Gradlu, cílové platformy Eclipse, NuGetu, npm, archivů, popisů serverů, výpisů databází a JCL.

Používá ho komponenty.py. Nový zdroj verzí se přidává sem: buď řádek do některé z tabulek, nebo funkce volaná ze soupis().
"""
from __future__ import annotations

import json
import os
import posixpath
import re
import struct
import zipfile

import spolecne as sp

DRUHY = ["běhové prostředí", "operační systém", "aplikační server", "specifikace", "databáze", "ovladač databáze", "rámec", "služba", "součást systému",
         "knihovna", "webová knihovna", "binární knihovna", "obraz kontejneru", "sestavení", "vývoj a testy", "vlastní modul"]
HLAVNI = set(DRUHY[:9])
# produkty, které se v sestavení objevují po částech; v přehledu se ukazují jako jedna věc
CELKY = {"spring-framework": "Spring Framework", "spring-boot": "Spring Boot", "apache-struts": "Apache Struts", "hibernate-orm": "Hibernate",
         "apache-camel": "Apache Camel", "log4j": "Log4j", "tomcat": "Tomcat", "eclipse-jetty": "Jetty", "apache-kafka": "Kafka",
         "apache-activemq": "ActiveMQ", "quarkus-framework": "Quarkus", "grails": "Grails", "jquery": "jQuery", "jquery-ui": "jQuery UI",
         "bootstrap": "Bootstrap", "angularjs": "AngularJS"}
CIL_PREKLADU = "verze, pro kterou se překládá"

# (vzor názvu, produkt na endoflife.date nebo prázdno, druh). Názvy produktů jsou ověřené proti jejich seznamu;
# co v něm není (WebSphere, WebLogic, IIS, Nette, Entity Framework…), má prázdno a ověřuje se u výrobce.
PRODUKTY = [(re.compile(v, re.I), p, d) for v, p, d in [
    (r"^Java$", "oracle-jdk", "běhové prostředí"), (r"^\.NET Framework$", "dotnetfx", "běhové prostředí"),
    (r"^\.NET(?: Core)?$", "dotnet", "běhové prostředí"), (r"^PHP$", "php", "běhové prostředí"),
    (r"^Python$", "python", "běhové prostředí"), (r"^Node\.js$", "nodejs", "běhové prostředí"),
    (r"^Ruby$", "ruby", "běhové prostředí"), (r"^Go$", "go", "běhové prostředí"), (r"^Perl$", "perl", "běhové prostředí"),
    (r"^Tomcat$|^org\.apache\.tomcat(?:\.embed)?:", "tomcat", "aplikační server"),
    (r"^Jetty$|^org\.(?:eclipse|mortbay)\.jetty:", "eclipse-jetty", "aplikační server"),
    (r"^JBoss EAP$", "redhat-jboss-eap", "aplikační server"), (r"^nginx$", "nginx", "aplikační server"),
    (r"^Apache HTTP Server$", "apache-http-server", "aplikační server"),
    (r"^Windows Server$", "windows-server", "operační systém"), (r"^Debian$", "debian", "operační systém"),
    (r"^Ubuntu$", "ubuntu", "operační systém"), (r"^CentOS$", "centos", "operační systém"),
    (r"^Alpine Linux$", "alpine-linux", "operační systém"), (r"^RHEL$", "rhel", "operační systém"),
    (r"^SQL Server$", "mssqlserver", "databáze"), (r"^Oracle Database$", "oracle-database", "databáze"),
    (r"^MySQL$", "mysql", "databáze"), (r"^MariaDB$", "mariadb", "databáze"), (r"^PostgreSQL$", "postgresql", "databáze"),
    (r"^org\.hsqldb:|^hsqldb:|^com\.h2database:|^org\.apache\.derby:", "", "databáze"),
    (r"^(?:com\.mysql:|mysql:)mysql-connector|^org\.mariadb\.jdbc:|^(?:org\.)?postgresql:|ojdbc|mssql-jdbc|sqljdbc|\bjtds\b|db2jcc|^com\.ibm\.db2|\bjt400\b|"
     r"^com\.informix|^(?:classes12|sqljdbc\d*|ifxjdbc|jconn\d|postgresql|mysql-connector-java)$|^Oracle\.(?:Managed)?DataAccess|^Npgsql$|^MySql(?:\.Data|Connector)$|^IBM\.Data\.|^System\.Data\.SQLite|^FirebirdSql|"
     r"^Microsoft\.Data\.SqlClient$|^(?:psycopg2|cx_Oracle|pymssql|pyodbc|mysqlclient|pg|mysql2|tedious|oracledb)$", "", "ovladač databáze"),
    (r"^Db2$", "ibm-db2", "databáze"), (r"^MongoDB$", "mongodb", "databáze"), (r"^SQLite$", "sqlite", "databáze"),
    (r"^Redis$", "redis", "služba"), (r"^RabbitMQ$", "rabbitmq", "služba"), (r"^Elasticsearch$", "elasticsearch", "služba"),
    (r"^Kafka$|^org\.apache\.kafka:", "apache-kafka", "služba"), (r"^ActiveMQ$|^org\.apache\.activemq:", "apache-activemq", "služba"),
    (r"^org\.springframework\.boot(?::|$)", "spring-boot", "rámec"), (r"^org\.springframework:spring(?:-|$)|^springframework:spring|^spring(?:-(?:core|beans|context|context-support|web|webmvc|webflux|jdbc|orm|tx|aop|"
     r"aspects|expression|jms|oxm|asm|dao|hibernate\d|support|remoting|portlet|messaging|websocket))?$|^org\.springframework\.(?:core|beans|context|web|"
     r"web\.servlet|jdbc|orm|transaction|aop|expression|asm|jms|oxm)$", "spring-framework", "rámec"),
    (r"^(?:org\.apache\.struts|struts):|^struts(?:2?-(?:core|taglib|tiles|extras|el|bean|html|logic))?$", "apache-struts", "rámec"), (r"^org\.hibernate(?:\.orm)?:hibernate(?:-core|-entitymanager)?$|^hibernate:hibernate\d?$|^hibernate(?:\d|-core|-entitymanager)?$", "hibernate-orm", "rámec"),
    (r"^org\.apache\.camel:", "apache-camel", "rámec"), (r"^io\.quarkus(?:\.platform)?:", "quarkus-framework", "rámec"),
    (r"^org\.grails:", "grails", "rámec"), (r"^(?:log4j:log4j|org\.apache\.logging\.log4j:log4j-(?:core|api))$|^log4j(?:-core|-api)?$", "log4j", "knihovna"),
    (r"^ZK Framework$|^org\.zkoss\.(?:zk|common|zul|zkplus)(?::|$)", "", "rámec"),
    (r"^@angular/core$", "angular", "rámec"), (r"^(?:angular|angularjs(?:\.core)?)$", "angularjs", "webová knihovna"), (r"^react$", "react", "rámec"),
    (r"^vue$", "vue", "rámec"), (r"^jquery[-. ]?ui(?:\.combined)?$", "jquery-ui", "webová knihovna"), (r"^jquery$", "jquery", "webová knihovna"),
    (r"^bootstrap$", "bootstrap", "webová knihovna"), (r"^electron$", "electron", "rámec"),
    (r"^laravel/framework$", "laravel", "rámec"), (r"^symfony/(?:symfony|framework-bundle)$", "symfony", "rámec"),
    (r"^drupal/core", "drupal", "rámec"), (r"^django$", "django", "rámec"), (r"^rails$", "rails", "rámec"),
    (r"^Gradle$", "gradle", "sestavení"), (r"^Maven$", "apache-maven", "sestavení"), (r"^Composer$", "composer", "sestavení"),
    (r"^Visual Studio$", "visual-studio", "sestavení"),
    (r"^wordpress$", "wordpress", "rámec"), (r"^IIS$|^WebLogic$|^WebSphere$|^JBoss/WildFly$", "", "aplikační server"),
    # rámce bez záznamu na endoflife.date, ale pro obraz aplikace podstatné
    (r"^(?:ibatis(?:-\w+)*|mybatis|axis2?|axis2-kernel|quartz(?:-all)?|jsf-(?:api|impl)|myfaces-(?:api|impl)|richfaces-\w+|primefaces|gwt-(?:user|servlet)|"
     r"jboss-seam|stripes|wicket|tapestry|velocity|freemarker|drools-core|jbpm-jpdl|cxf|xfire-all|smarty/smarty)$", "", "rámec"),
    (r"^(?:org\.mybatis:mybatis|org\.apache\.ibatis|ibatis|com\.ibatis|net\.sourceforge\.stripes:|com\.sun\.faces|org\.apache\.myfaces|"
     r"org\.richfaces|org\.primefaces|com\.google\.gwt|org\.apache\.wicket|org\.apache\.tapestry|org\.jboss\.seam|org\.apache\.axis|axis:|"
     r"org\.apache\.cxf|org\.quartz-scheduler|opensymphony:quartz|org\.drools|org\.jbpm|org\.activiti|org\.camunda|io\.micronaut|"
     r"org\.eclipse\.persistence|org\.apache\.openjpa|org\.springframework\.(?:security|batch|integration|ws|data))", "", "rámec"),
    (r"^(?:Microsoft\.AspNet\.(?:Mvc|WebApi(?:\.Core)?|SignalR(?:\.Core)?|WebPages)|EntityFramework|NHibernate|Dapper|Autofac|Unity|Ninject|"
     r"Castle\.Windsor|StructureMap|Quartz|Hangfire(?:\.Core)?|MassTransit|NServiceBus|Microsoft\.EntityFrameworkCore|Prism(?:\.\w+)?)$", "", "rámec"),
    (r"^(?:nette/(?:nette|application)|doctrine/orm|zendframework/|laminas/|cakephp/|yiisoft/yii2?$|codeigniter|dibi/dibi|"
     r"express|backbone|ember-source|knockout|flask|zope|plone|celery|sinatra|dojo|ext ?js|extjs)", "", "rámec"),
]]
PLACENE = re.compile(
    r"telerik|devexpress|infragistics|componentone|\bc1\.|syncfusion|crystaldecisions|crystalreports|sapbusinessobjects|aspose|itextsharp|"
    r"com\.lowagie|itextpdf|highcharts|kendo|ext-?js|spire\.|abcpdf|dundas|teechart|farpoint|grapecity|gembox|leadtools|"
    r"activereports|ojdbc|com\.oracle|ibm\.mq|mqjms|db2jcc|sapjco|weblogic|websphere", re.I)
TESTOVACI = re.compile(
    r"junit|mockito|testng|easymock|powermock|hamcrest|assertj|nunit|xunit|mstest|moq$|rhinomocks|nsubstitute|fluentassertions|phpunit|"
    r"pytest|rspec|jasmine|karma|mocha|selenium|spock|jacoco|checkstyle|findbugs|spotbugs|coverlet|microsoft\.net\.test", re.I)

# ---------------------------------------------------------------- verze jako čísla


def cisla(verze: str) -> list[int]:
    m = re.search(r"\d+(?:\.\d+)*", verze or "")
    return [int(x) for x in m.group(0).split(".")] if m else []


def je_rozsah(verze: str) -> bool:
    return bool(re.search(r"[\^~<>*|\[\](),]|\bx\b|^latest$", verze or "", re.I))


def java_verze(v: str) -> str:
    """1.8 a 8 je totéž; ukazuje se novější zápis. Java 1.4 a starší zůstává, tak se jí říkalo."""
    m = re.match(r"1\.([5-9])\b", v.strip()) or re.match(r"([5-9]|[1-9]\d)\.0$", v.strip())
    return m.group(1) if m else v.strip()


def dotnet_verze(v: str) -> tuple[str, str]:
    v = v.strip()
    for vzor, jmeno in ((r"^v(\d+(?:\.\d+)*)$", ".NET Framework"), (r"^netcoreapp(\d+\.\d+)", ".NET Core"),
                        (r"^netstandard(\d+\.\d+)", ".NET Standard"), (r"^net(\d+\.\d+)", ".NET")):
        m = re.match(vzor, v, re.I)
        if m:
            return jmeno, m.group(1)
    m = re.match(r"^net(\d{2,3})(?:-\w+)?$", v, re.I)
    return (".NET Framework", ".".join(m.group(1))) if m else ("", v)


# ---------------------------------------------------------------- soupis


class Soupis:
    def __init__(self, koren: str, cesty: list[str]):
        self.koren, self.cesty = koren, cesty
        self.zaznamy: dict[tuple, dict] = {}
        self.texty: dict[str, str] = {}
        self.poznamky: list[str] = []

    def text(self, cesta: str) -> str:
        if cesta not in self.texty:
            self.texty[cesta] = sp.precti(os.path.join(self.koren, cesta), 20_000_000)[0] or ""
        return self.texty[cesta]

    def pridej(self, druh: str, nazev: str, verze: str, cesta: str, pozice: int = 0, *, presnost: str = "", pouziti: str = "běh",
               system: str = "", poznamka: str = "") -> None:
        nazev, verze = " ".join(nazev.split()), (verze or "").strip().strip("\"'")
        if not nazev:
            return
        if "${" in verze or "$(" in verze:
            poznamka, verze = (poznamka + "; " if poznamka else "") + f"verze je v proměnné {verze}, hodnota v repozitáři není", ""
        presnost = presnost or ("neznámá" if not verze else "rozsah" if je_rozsah(verze) else "přesná")
        produkt = ""
        for vzor, p, d in PRODUKTY:
            if vzor.search(nazev):
                produkt, druh = p, druh if druh in ("sestavení", "vlastní modul") and d != "sestavení" else d
                break
        if pouziti == "běh" and TESTOVACI.search(nazev):
            pouziti = "test"
        if pouziti != "běh" and druh not in ("sestavení", "vlastní modul"):
            druh, produkt = ("vývoj a testy" if pouziti == "test" else "sestavení"), ""
        klic = (nazev.lower(), verze, druh)
        z = self.zaznamy.setdefault(klic, {
            "druh": druh, "nazev": nazev, "verze": verze, "presnost": presnost, "pouziti": pouziti, "system": system,
            "produkt": produkt, "mista": [], "poznamka": "", "podpora": ""})
        radek = self.texty.get(cesta, "").count("\n", 0, pozice) + 1 if cesta in self.texty else 0
        misto = f"{cesta}:{radek}" if radek else cesta
        if misto not in z["mista"]:
            z["mista"].append(misto)
        if PLACENE.search(nazev) and druh != "specifikace" and "licence" not in z["poznamka"]:
            poznamka = (poznamka + "; " if poznamka else "") + "komerční nebo omezená licence, ověřit"
        if not verze and not poznamka and not z["poznamka"]:
            poznamka = "verze není uvedená"
        mam = z["poznamka"].split("; ") if z["poznamka"] else []
        for cast in poznamka.split("; ") if poznamka else ():  # stejná poznámka z více míst se neopakuje
            if cast and cast not in mam and cast not in z["poznamka"]:
                mam.append(cast)
        z["poznamka"] = "; ".join(mam)


def prvek(blok: str, jmeno: str) -> str:
    m = re.search(rf"<{jmeno}>\s*([^<]*?)\s*</{jmeno}>", blok)
    return m.group(1) if m else ""


def atributy(znacka: str) -> dict[str, str]:
    return {k.lower(): v for k, v in re.findall(r"([\w:.\-]+)\s*=\s*[\"']([^\"']*)[\"']", znacka)}


def zakryj(text: str, vzor: str) -> str:
    """Vymaže části textu, ale nechá délku a řádky, aby seděla čísla řádků."""
    return re.sub(vzor, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


# ---------------------------------------------------------------- Java: Maven, Gradle, Ivy, archivy


def maven(s: Soupis, cesty: list[str]) -> None:
    pomy: dict[str, dict] = {}
    for cesta in cesty:
        t = zakryj(s.text(cesta), r"<!--[\s\S]*?-->")
        rodic = re.search(r"<parent>([\s\S]*?)</parent>", t)
        hlavicka = zakryj(t, r"<(parent|dependencyManagement|dependencies|build|profiles|reporting|properties|developers|licenses|scm|modules|repositories|"
                             r"pluginRepositories|distributionManagement|contributors|organization|issueManagement|mailingLists)>[\s\S]*?</\1>")
        bez_profilu = zakryj(t, r"<profiles>[\s\S]*?</profiles>")
        vlastnosti: dict[str, str] = {}
        for zdroj in (t, bez_profilu):  # hodnoty mimo profily mají přednost
            for blok in re.findall(r"<properties>([\s\S]*?)</properties>", zdroj):
                vlastnosti.update(re.findall(r"<([\w.\-]+)>\s*([^<]*?)\s*</\1>", blok))
        r = rodic.group(1) if rodic else ""
        pomy[cesta] = {
            "text": t, "vlastnosti": vlastnosti, "rodic": (prvek(r, "groupId"), prvek(r, "artifactId"), prvek(r, "version")),
            "rodic_pozice": rodic.start(1) if rodic else 0,
            "g": prvek(hlavicka, "groupId") or prvek(r, "groupId"), "a": prvek(hlavicka, "artifactId"),
            "v": prvek(hlavicka, "version") or prvek(r, "version"), "rizene": {},
        }
    podle_jmena = {p["a"]: c for c, p in pomy.items() if p["a"]}
    mimo_sestaveni = mimo_hlavni_sestaveni(pomy, podle_jmena)

    def predci(cesta: str) -> list[dict]:
        rada, videne = [], set()
        while cesta and cesta not in videne:
            videne.add(cesta)
            rada.append(pomy[cesta])
            cesta = podle_jmena.get(pomy[cesta]["rodic"][1], "")
        return rada

    def dosad(hodnota: str, cesta: str) -> str:
        for _ in range(6):
            if "${" not in hodnota:
                break

            def nahrad(m):
                jmeno = m.group(1)
                for pom in predci(cesta):
                    if jmeno in pom["vlastnosti"]:
                        return pom["vlastnosti"][jmeno]
                    if jmeno in ("project.version", "pom.version", "version"):
                        return pom["v"] or m.group(0)
                    if jmeno in ("project.groupId", "pom.groupId", "groupId"):
                        return pom["g"] or m.group(0)
                    if jmeno in ("project.parent.version", "parent.version"):
                        return pom["rodic"][2] or m.group(0)
                return m.group(0)

            nova = re.sub(r"\$\{([^}]+)\}", nahrad, hodnota)
            if nova == hodnota:
                break
            hodnota = nova
        return hodnota

    def zavislosti(text: str):
        for m in re.finditer(r"<dependency>([\s\S]*?)</dependency>", text):
            blok = zakryj(m.group(1), r"<exclusions>[\s\S]*?</exclusions>")
            pozice = m.start() + max(0, m.group(0).find("<version>") if "<version>" in blok else m.group(0).find("<artifactId>"))
            yield prvek(blok, "groupId"), prvek(blok, "artifactId"), prvek(blok, "version"), prvek(blok, "scope"), pozice

    for cesta, pom in pomy.items():
        for m in re.finditer(r"<dependencyManagement>([\s\S]*?)</dependencyManagement>", pom["text"]):
            for g, a, v, rozsah, pozice in zavislosti(m.group(1)):
                pom["rizene"][dosad(g, cesta), dosad(a, cesta)] = (dosad(v, cesta), rozsah, m.start(1) + pozice)
    vlastni = {(p["g"], p["a"]) for p in pomy.values()}
    for cesta, pom in pomy.items():
        t, (rg, ra, rv) = pom["text"], pom["rodic"]
        navic = POM_MIMO if cesta in mimo_sestaveni else ""

        def pridej(*a, poznamka: str = "", _navic=navic, **k) -> None:  # co je v pomu mimo sestavení, nese o tom poznámku
            s.pridej(*a, poznamka="; ".join(x for x in (poznamka, _navic) if x), **k)

        if pom["a"]:
            s.pridej("vlastní modul", ":".join(x for x in (pom["g"], pom["a"]) if x), dosad(pom["v"], cesta), cesta, t.find(f"<artifactId>{pom['a']}"), system="Maven")
        mimo = ra and ra not in podle_jmena
        if mimo:
            pridej("sestavení", f"{rg}:{ra}", rv, cesta, pom["rodic_pozice"], system="Maven", pouziti="sestavení",
                     poznamka="rodičovský projekt mimo repozitář, může určovat další verze")
            if rg == "org.springframework.boot":
                pridej("rámec", rg, rv, cesta, pom["rodic_pozice"], system="Maven")
        for klic in ("maven.compiler.release", "maven.compiler.target", "maven.compiler.source", "java.version", "jdk.version", "javaVersion", "java.release.version"):
            hodnota = dosad(pom["vlastnosti"].get(klic, ""), cesta)
            if re.match(r"\d", hodnota):
                pridej("běhové prostředí", "Java", java_verze(hodnota), cesta, max(0, t.find(f"<{klic}>")), poznamka=CIL_PREKLADU)
                break
        else:
            m = re.search(r"maven-compiler-plugin</artifactId>[\s\S]{0,600}?<(release|target|source)>\s*([^<]+?)\s*</\1>", t)
            if m:
                pridej("běhové prostředí", "Java", java_verze(dosad(m.group(2), cesta)), cesta, m.start(2), poznamka=CIL_PREKLADU)
        profily = [(m.start(), m.end(), prvek(m.group(0), "id")) for m in re.finditer(r"<profile>[\s\S]*?</profile>", t)]

        def profil_na(pozice):
            return next((jmeno for zac, kon, jmeno in profily if zac <= pozice < kon), None)

        for m in re.finditer(r"<(tomcat|tomee|jetty|jboss|wildfly|glassfish|payara|liberty|resin|weblogic|websphere)[\w\-]*\.version>\s*([\d][\w.\-]*)\s*<", t, re.I):
            jmeno = {"tomcat": "Tomcat", "jetty": "Jetty", "jboss": "JBoss/WildFly", "wildfly": "JBoss/WildFly", "weblogic": "WebLogic",
                     "websphere": "WebSphere", "liberty": "WebSphere Liberty", "glassfish": "GlassFish", "tomee": "TomEE"}.get(m.group(1).lower(), m.group(1).capitalize())
            profil = profil_na(m.start())
            pridej("aplikační server", jmeno, m.group(2), cesta, m.start(), presnost="nepřímo",
                     poznamka="server nastavený v sestavení" + (f" (profil {profil})" if profil else "") + ", ostrý může být jiný")
        telo = zakryj(zakryj(t, r"<dependencyManagement>[\s\S]*?</dependencyManagement>"), r"<(build|reporting)>[\s\S]*?</\1>")
        for g, a, v, rozsah, pozice in zavislosti(telo):
            g, a, v, poznamka = dosad(g, cesta), dosad(a, cesta), dosad(v, cesta), ""
            profil = profil_na(pozice)
            if (g, a) in vlastni or not a:
                continue
            if not v:
                for predek in predci(cesta):
                    if (g, a) in predek["rizene"]:
                        v, rozsah2, _ = predek["rizene"][g, a]
                        rozsah = rozsah or rozsah2
                        break
                else:
                    bom = next((f"{bg}:{ba}:{bv}" for p in predci(cesta) for (bg, ba), (bv, br, _) in p["rizene"].items() if br == "import"), "")
                    urcuje = bom or next((":".join(p["rodic"]) for p in predci(cesta) if p["rodic"][1] and p["rodic"][1] not in podle_jmena), "")
                    if g == "org.springframework.boot" and urcuje.startswith("org.springframework.boot:"):
                        v, poznamka = urcuje.rsplit(":", 1)[1], "podle rodičovského projektu"
                    else:
                        poznamka = f"verzi určuje {urcuje}" if urcuje else "verze není v repozitáři"
            if profil is not None:
                poznamka = (poznamka + "; " if poznamka else "") + f"jen v profilu {profil}"
            pridej("knihovna", f"{g}:{a}", v, cesta, pozice, system="Maven", pouziti="test" if rozsah == "test" else "běh", poznamka=poznamka)
        for m in re.finditer(r"<plugin>([\s\S]*?)</plugin>", t):
            blok = zakryj(m.group(1), r"<(dependencies|configuration|executions)>[\s\S]*?</\1>")
            if prvek(blok, "version"):
                pridej("sestavení", f"{prvek(blok, 'groupId') or 'org.apache.maven.plugins'}:{prvek(blok, 'artifactId')}", dosad(prvek(blok, "version"), cesta),
                         cesta, m.start(), system="Maven", pouziti="sestavení")


POM_MIMO = "pom není modulem hlavního sestavení, do aplikace se dostat nemusí"


def mimo_hlavni_sestaveni(pomy: dict[str, dict], podle_jmena: dict[str, str]) -> set[str]:
    """Pomy, ke kterým se z kořenového pomu nedá dojít přes <module> ani přes <parent>. Bývají to pomůcky a pokusy:
    jejich knihovny v aplikaci být nemusí, a přesto by v soupisu vypadaly stejně vážně jako ty skutečné.
    Když kořenový pom s moduly není právě jeden, nehodnotí se nic."""
    nejvys = min((c.count("/") for c in pomy), default=0)
    koreny = [c for c in pomy if c.count("/") == nejvys and "<module>" in pomy[c]["text"]]
    if len(koreny) != 1 or len(pomy) < 3:
        return set()
    dosazitelne, fronta = set(), [koreny[0]]
    while fronta:
        cesta = fronta.pop()
        if cesta in dosazitelne or cesta not in pomy:
            continue
        dosazitelne.add(cesta)
        slozka = cesta.rsplit("/", 1)[0] if "/" in cesta else ""
        for modul in re.findall(r"<module>\s*([^<]+?)\s*</module>", pomy[cesta]["text"]):
            cil = posixpath.normpath(posixpath.join(slozka, modul))
            fronta.append(cil if cil.endswith(".xml") else "pom.xml" if cil == "." else cil + "/pom.xml")
        rodic = podle_jmena.get(pomy[cesta]["rodic"][1], "")
        if rodic:
            fronta.append(rodic)
    return set(pomy) - dosazitelne


def gradle(s: Soupis, cesta: str, promenne: dict[str, str]) -> None:
    t = zakryj(s.text(cesta), r"(?m)(?:^|(?<=\s))//.*$|/\*[\s\S]*?\*/")
    promenne = {**promenne, **dict(re.findall(r"(?:ext\.|def |val |var |set\(|(?:^|\{)\s*|\bext\[)[\"']?([A-Za-z_]\w*)[\"'\])]*\s*(?:=|,)\s*[\"']([\w.\-]+)[\"']", t, re.M))}

    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*:\s*[\"'](\d[\w.\-]*)[\"']", t):  # ext.versions = [spring: '5.0.1']
        if m.group(1) not in ("version", "name", "group"):
            promenne.setdefault(m.group(1), m.group(2))

    def dosad(v):
        return re.sub(r"\$\{?(?:\w+\.)*(\w+)\}?", lambda m: promenne.get(m.group(1), m.group(0).replace("$", "${", 1) + ("" if "{" in m.group(0) else "}")), v or "")

    konfigurace = r"(?P<k>\w*(?:implementation|compile|api|runtime|runtimeOnly|compileOnly|provided|providedCompile|classpath|annotationProcessor|kapt))"
    for m in re.finditer(r"\b" + konfigurace + r"\b\s*\(?\s*(?:platform\(|enforcedPlatform\()?\s*[\"'](?P<g>[\w.\-]+):(?P<a>[\w.\-]+)(?::(?P<v>[^\"'@:]+))?[^\"']*[\"']", t, re.I):
        k = m.group("k").lower()
        s.pridej("knihovna", f"{m.group('g')}:{m.group('a')}", dosad(m.group("v")), cesta, m.start(), system="Gradle",
                 pouziti="test" if k.startswith("test") else "sestavení" if k == "classpath" else "běh",
                 poznamka="" if m.group("v") else "verze je určená jinde (BOM nebo katalog)")
    for m in re.finditer(r"group\s*[:=]\s*[\"']([\w.\-]+)[\"']\s*,\s*name\s*[:=]\s*[\"']([\w.\-]+)[\"'](?:\s*,\s*version\s*[:=]\s*[\"']?([^\"',)\s]+))?", t):
        s.pridej("knihovna", f"{m.group(1)}:{m.group(2)}", promenne.get(m.group(3) or "", dosad(m.group(3))), cesta, m.start(), system="Gradle")
    for m in re.finditer(r"\bid\s*\(?\s*[\"']([\w.\-]+)[\"']\s*\)?\s*version\s*\(?\s*[\"']([^\"']+)", t):
        s.pridej("rámec" if m.group(1) == "org.springframework.boot" else "sestavení", m.group(1), dosad(m.group(2)), cesta, m.start(), system="Gradle",
                 pouziti="běh" if m.group(1) == "org.springframework.boot" else "sestavení")
    m = re.search(r"(?:sourceCompatibility|targetCompatibility|languageVersion\S*)\s*(?:=|\()?\s*(?:JavaLanguageVersion\.of\()?[\"']?(?:JavaVersion\.VERSION_)?([\d._]+)", t)
    if m:
        s.pridej("běhové prostředí", "Java", java_verze(m.group(1).replace("_", ".")), cesta, m.start(1), poznamka=CIL_PREKLADU)


def katalog_gradle(s: Soupis, cesta: str) -> None:
    t = s.text(cesta)
    verze = dict(re.findall(r"^\s*([\w.\-]+)\s*=\s*\"([^\"]+)\"\s*$", t.split("[libraries]")[0], re.M))
    for m in re.finditer(r"^\s*[\w.\-]+\s*=\s*(?:\"([\w.\-]+):([\w.\-]+):([^\"]+)\"|\{([^}]*)\})", t, re.M):
        if m.group(1):
            s.pridej("knihovna", f"{m.group(1)}:{m.group(2)}", m.group(3), cesta, m.start(), system="Gradle")
            continue
        a = atributy(m.group(4))
        nazev = a.get("module") or (f"{a['group']}:{a['name']}" if "group" in a and "name" in a else a.get("id", ""))
        if nazev:
            s.pridej("sestavení" if "id" in a and nazev != "org.springframework.boot" else "knihovna", nazev, a.get("version") or verze.get(a.get("version.ref", ""), ""),
                     cesta, m.start(), system="Gradle", pouziti="sestavení" if "id" in a and nazev != "org.springframework.boot" else "běh")


def ant(s: Soupis, cesta: str) -> None:
    t, slozka = zakryj(s.text(cesta), r"<!--[\s\S]*?-->"), cesta.rsplit("/", 1)[0] + "/" if "/" in cesta else ""
    hodnoty: dict[str, str] = {}
    for c in s.cesty:
        if c.startswith(slozka) and "/" not in c[len(slozka):] and c.endswith(".properties"):
            hodnoty.update(re.findall(r"^\s*([\w.\-]+)\s*[=:]\s*(\S+)\s*$", s.text(c), re.M))
    for m in re.finditer(r"<property\b([^>]*)", t):
        a = atributy(m.group(1))
        if "name" in a and "value" in a:
            hodnoty.setdefault(a["name"], a["value"])
    for m in re.finditer(r"<javac\b([^>]*)", t):
        a = atributy(m.group(1))
        verze = a.get("release") or a.get("target") or a.get("source") or ""
        for _ in range(4):
            verze = re.sub(r"\$\{([^}]+)\}", lambda p: hodnoty.get(p.group(1), p.group(0)), verze)
        if verze:
            s.pridej("běhové prostředí", "Java", java_verze(verze), cesta, m.start(), poznamka=CIL_PREKLADU)


# jednotky p2, které patří k jednomu produktu a pod svým jménem by nikomu nic neřekly
JEDNOTKY_P2 = {**{j: "ZK Framework" for j in ("zk", "zul", "zhtml", "zkbind", "zkplus", "zcommon", "zweb", "zel", "zkwebfragment", "zweb-dsp", "zkmax", "zkex")}}


def cilova_platforma(s: Soupis, cesta: str) -> None:
    """Soubor .target (Eclipse, Tycho): seznam toho, z čeho se skládá aplikace postavená na OSGi. Knihovny tu nejsou
    v závislostech pom.xml, takže bez něj soupis ukáže jen nástroje sestavení a skutečné verze serveru a rámců chybí."""
    t = zakryj(s.text(cesta), r"<!--[\s\S]*?-->")
    if "<target" not in t or "<location" not in t:
        return
    for m in re.finditer(r"<location\b([^>]*)>([\s\S]*?)</location>", t):
        telo, zacatek = m.group(2), m.start(2)
        if atributy(m.group(1)).get("type", "").lower() == "maven":
            bloky = [(b.group(1), zacatek + b.start(1)) for b in re.finditer(r"<dependency>([\s\S]*?)</dependency>", telo)] or [(telo, zacatek)]
            for blok, pozice in bloky:
                g, a, v = prvek(blok, "groupId"), prvek(blok, "artifactId"), prvek(blok, "version")
                if a:
                    s.pridej("knihovna", f"{g}:{a}", "" if v == "0.0.0" else v, cesta, pozice + max(0, blok.find("<version>")), system="Eclipse (Maven)")
        else:
            for u in re.finditer(r"<unit\b([^>]*?)/?>", telo):
                a = atributy(u.group(1))
                jmeno, verze = a.get("id", ""), a.get("version", "")
                if jmeno.endswith((".source", ".feature.group")) and jmeno.rsplit(".", 2)[0] in t:
                    jmeno = re.sub(r"\.(?:source|feature\.group)$", "", jmeno)
                s.pridej("knihovna", JEDNOTKY_P2.get(jmeno, jmeno), "" if verze == "0.0.0" else verze, cesta, zacatek + u.start(), system="Eclipse p2",
                         poznamka="" if verze != "0.0.0" else "verze 0.0.0 znamená nejnovější z úložiště, skutečnou určí sestavení")


def manifest_osgi(s: Soupis, cesta: str) -> None:
    """META-INF/MANIFEST.MF vlastního modulu OSGi: pro jakou Javu je psaný."""
    t = s.text(cesta)
    cely = re.sub(r"\r?\n ", "", t)
    for m in re.finditer(r"^Bundle-RequiredExecutionEnvironment:\s*(.+)$|osgi\.ee=JavaSE\)\(version=([\d.]+)\)", cely, re.M):
        for verze in re.findall(r"(?:JavaSE|J2SE)-([\d.]+)", m.group(1) or "") or ([m.group(2)] if m.group(2) else []):
            s.pridej("běhové prostředí", "Java", java_verze(verze), cesta, max(0, t.find("Bundle-RequiredExecutionEnvironment")),
                     poznamka=CIL_PREKLADU + "; podle manifestu OSGi")


SERVER_V_PROSTREDI = re.compile(
    r"(?P<j>Apache Tomcat|WebSphere Application Server|JBoss|WildFly|(?:Oracle |BEA )?WebLogic(?: Server)?|GlassFish|Jetty)[^\"\d<>/]{0,40}?v?(?P<v>\d+(?:\.\d+)*)", re.I)


def prostredi_javy(s: Soupis, cesta: str) -> None:
    """Nastavení Eclipse, NetBeans a IDEA prozradí cílový server a verzi Javy i tam, kde sestavení nic neříká."""
    t = s.text(cesta)
    for vzor in (r"compiler\.codegen\.targetPlatform=([\d.]+)", r"^javac\.target=([\d.]+)", r"JavaSE-([\d.]+)", r"languageLevel=\"JDK_(\d+(?:_\d+)?)\"",
                 r"facet=\"(?:jst\.)?java\" version=\"([\d.]+)\""):
        m = re.search(vzor, t, re.M)
        if m:
            s.pridej("běhové prostředí", "Java", java_verze(m.group(1).replace("_", ".")), cesta, m.start(), poznamka=CIL_PREKLADU + "; podle vývojového prostředí")
            break
    for m in SERVER_V_PROSTREDI.finditer(t):
        jmeno = re.sub(r"^(?:Apache|Oracle|BEA) | (?:Application )?Server$", "", m.group("j"))
        s.pridej("aplikační server", {"JBoss": "JBoss/WildFly", "WildFly": "JBoss/WildFly"}.get(jmeno, jmeno), m.group("v"), cesta, m.start(), presnost="nepřímo",
                 poznamka="server nastavený ve vývojovém prostředí, ostrý může být jiný")


JMENO_S_VERZI = re.compile(r"^(.+?)[-_]v?(\d+(?:\.\d+)*(?:[.\-_]?(?:RELEASE|GA|Final|SP\d+|SNAPSHOT|beta\w*|alpha\w*|b\d+|rc\w*|m\d+|jre\d+|jdk\d+|\d[\w.]*))*)(?:[-.](?:min|all|bin|full|slim|custom|jar))*$", re.I)


def archiv(s: Soupis, cesta: str) -> None:
    jmeno = cesta.rsplit("/", 1)[-1]
    zaklad = jmeno.rsplit(".", 1)[0]
    m = JMENO_S_VERZI.match(zaklad)
    nazev, verze, poznamka = (m.group(1), m.group(2), "") if m else (zaklad, "", "")
    try:
        with zipfile.ZipFile(os.path.join(s.koren, cesta)) as z:
            obsah = z.infolist()[:50_000]
            vnorene = [i.filename for i in obsah if re.search(r"(?:^|/)lib/[^/]+\.jar$", i.filename, re.I)]
            vlastnosti = [i for i in obsah if re.match(r"META-INF/maven/.+/pom\.properties$", i.filename) and i.file_size < 100_000]
            manifest = next((i for i in obsah if i.filename.upper() == "META-INF/MANIFEST.MF" and i.file_size < 1_000_000), None)
            if len(vlastnosti) == 1:
                h = dict(re.findall(r"^(\w+)=(.*?)\s*$", z.read(vlastnosti[0]).decode("utf-8", "replace"), re.M))
                if h.get("artifactId"):
                    nazev, verze = f"{h.get('groupId', '')}:{h['artifactId']}", h.get("version", verze)
            elif manifest and not verze:
                h = dict(re.findall(r"^([\w\-]+): (.*?)\s*$", re.sub(r"\r?\n ", "", z.read(manifest).decode("utf-8", "replace")), re.M))
                verze = h.get("Implementation-Version") or h.get("Bundle-Version") or h.get("Specification-Version") or ""
                poznamka = f"verze z manifestu ({h.get('Implementation-Title') or h.get('Bundle-Name') or 'bez názvu'})" if verze else "v archivu verze není"
            for v in vnorene:
                n = JMENO_S_VERZI.match(v.rsplit("/", 1)[-1][:-4])
                s.pridej("knihovna", n.group(1) if n else v.rsplit("/", 1)[-1][:-4], n.group(2) if n else "", cesta, system="archiv", poznamka=f"uvnitř {jmeno}")
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError):
        poznamka = "archiv se nepodařilo otevřít"
    if not cesta.lower().endswith((".war", ".ear")):
        s.pridej("binární knihovna", nazev, verze, cesta, system="jar v repozitáři", poznamka=poznamka)


# ---------------------------------------------------------------- .NET a Windows


def hlavicka_pe(cesta: str) -> tuple[str, str]:
    """(verze souboru, výrobce) z prostředků Windows programu; soubor se jen čte."""
    try:
        if os.path.getsize(cesta) > 100_000_000:
            return "", ""
        with open(cesta, "rb") as f:
            data = f.read()
    except OSError:
        return "", ""
    verze, i = "", data.find(b"\xbd\x04\xef\xfe")
    if i >= 0 and len(data) >= i + 16:
        vysoke, nizke = struct.unpack_from("<II", data, i + 8)
        verze = f"{vysoke >> 16}.{vysoke & 0xffff}.{nizke >> 16}.{nizke & 0xffff}"
    vyrobce, klic = "", "CompanyName".encode("utf-16-le") + b"\0\0"
    i = data.find(klic)
    if i >= 0:
        konec = i + len(klic)
        konec += konec % 2
        while data[konec:konec + 2] == b"\0\0" and konec < i + len(klic) + 6:
            konec += 2
        text = data[konec:konec + 200].decode("utf-16-le", "replace").split("\0")[0]
        vyrobce = text.strip() if text.isprintable() else ""
    return ("" if verze == "0.0.0.0" else verze), vyrobce


def projekt_net(s: Soupis, cesta: str) -> None:
    t = zakryj(s.text(cesta), r"<!--[\s\S]*?-->")
    for m in re.finditer(r"<TargetFramework(?:Version|s)?>([^<]+)<", t):
        for cil in m.group(1).split(";"):
            jmeno, verze = dotnet_verze(cil)
            if jmeno == ".NET Standard":
                s.pridej("specifikace", jmeno, verze, cesta, m.start(1))
            elif jmeno:
                s.pridej("běhové prostředí", jmeno, verze, cesta, m.start(1), poznamka=CIL_PREKLADU if jmeno == ".NET Framework" else "")
    if "<TargetFramework" not in t:
        m = re.search(r"ProductVersion\s*=\s*\"7\.(\d+)", t)
        if m:
            s.pridej("běhové prostředí", ".NET Framework", "1.1" if m.group(1).startswith("1") else "1.0", cesta, m.start(), presnost="nepřímo", poznamka="podle typu projektu")
        elif "<Project" in t and "ToolsVersion=" not in t and "Sdk=" not in t and cesta.endswith("proj"):
            s.pridej("běhové prostředí", ".NET Framework", "2.0", cesta, t.find("<Project"), presnost="nepřímo", poznamka="podle typu projektu (Visual Studio 2005)")
    for m in re.finditer(r"<Package(?:Reference|Version)\b([^>]*?)(/>|>([\s\S]*?)</Package(?:Reference|Version)>)", t):
        a = atributy(m.group(1))
        nazev, verze = a.get("include") or a.get("update") or "", a.get("version") or prvek(m.group(3) or "", "Version")
        soukroma = "PrivateAssets" in m.group(0) and "all" in m.group(0).lower()
        s.pridej("knihovna", nazev, verze, cesta, m.start(), system="NuGet", pouziti="sestavení" if soukroma else "běh",
                 poznamka="" if verze else "verzi určuje Directory.Packages.props nebo rámec")
    for m in re.finditer(r"<Reference\s+Include=\"([^\"]+)\"\s*(/>|>([\s\S]*?)</Reference>)", t):
        casti = [c.strip() for c in m.group(1).split(",")]
        cil = prvek(m.group(3) or "", "HintPath").replace("\\", "/")
        if not cil or re.search(r"(?:^|/)packages/", cil, re.I):
            continue  # systémové sestavení, nebo balíček zapsaný v packages.config
        verze = next((c.split("=", 1)[1] for c in casti if c.lower().startswith("version=")), "")
        s.pridej("binární knihovna", casti[0], verze, cesta, m.start(), system="odkaz .NET", poznamka=f"soubor {cil}")
    for m in re.finditer(r"<COMReference\s+Include=\"([^\"]+)\">([\s\S]*?)</COMReference>", t):
        s.pridej("součást systému", m.group(1), f"{prvek(m.group(2), 'VersionMajor')}.{prvek(m.group(2), 'VersionMinor')}", cesta, m.start(), system="COM")


def vb6(s: Soupis, cesta: str) -> None:
    for m in re.finditer(r"^(?:Reference|Object)\s*=.*?#(\d+\.\d+)#\d+(?:#([^#\r\n]*)#([^\r\n]*)|\"?;\s*\"?([^\"\r\n]+))", s.text(cesta), re.M):
        nazev = (m.group(3) or "").strip() or (m.group(4) or "").strip() or (m.group(2) or "").replace("\\", "/").rsplit("/", 1)[-1]
        s.pridej("součást systému", nazev, m.group(1), cesta, m.start(), system="COM", poznamka="musí být zaregistrovaná na počítači")


# ---------------------------------------------------------------- web


WEB_V_HLAVICCE = re.compile(
    r"(?P<n>jQuery UI|jQuery Validation|jQuery Migrate|jQuery|Bootstrap|AngularJS|Knockout|Modernizr|Prototype JavaScript framework|MooTools|script\.aculo\.us|"
    r"Dojo|Ext JS(?: Library)?|YUI|Underscore|Backbone|Handlebars|Moment|Respond|TinyMCE|CKEditor|FCKeditor|D3|Highcharts|SWFObject|Font Awesome|Raphael|"
    r"DataTables|Select2|Chart|RequireJS|React|Vue|Lodash|Fancybox|jqGrid|Kendo UI|Sencha)"
    r"(?:\.js)?(?:\s+(?:JavaScript|JS|core))?(?:\s+library)?[\s,:\-–*!]*(?:version|ver\.?|v\.?|-)?[\s:]*(?P<v>\d+\.\d+(?:\.\d+)*(?:[\-.]?(?:rc|beta|alpha)\w*)?)", re.I)
WEB_V_ADRESE = [
    re.compile(r"(?:ajax/libs|libs)/(?P<n>[\w.\-]+)/(?P<v>\d[\w.\-]*)/"), re.compile(r"(?:npm/|unpkg\.com/)(?P<n>@?[\w.\-/]+?)@(?P<v>\d[\w.\-]*)"),
    re.compile(r"code\.jquery\.com/(?:ui/(?P<v2>\d[\d.]*)/)?(?P<n>jquery(?:-ui)?)-?(?P<v>\d+\.\d+(?:\.\d+)*)?"),
    re.compile(r"(?:bootstrapcdn\.com|cdn)/(?P<n>bootstrap|font-awesome)/(?P<v>\d[\d.]*)/"),
]
BEZNE_JMENO = {"prototype javascript framework": "prototype", "script.aculo.us": "scriptaculous", "ext js library": "ext js", "jquery.ui": "jquery-ui",
               "jquery ui": "jquery-ui", "jqueryui": "jquery-ui", "angular.js": "angularjs", "angular": "angularjs", "angularjs": "angularjs",
               "twitter-bootstrap": "bootstrap", "jquery.js": "jquery"}


# knihovna, kterou tabulka výše nezná: jméno a verze v poznámce na začátku souboru
WEB_OBECNE = [
    re.compile(r"(?:/\*!?|//)[\s*]*(?P<n>[A-Za-z][\w.\-]{1,40}?)(?:\.js)?\s+v?(?P<v>\d+\.\d+(?:\.\d+)*(?:[\-.]?(?:rc|beta|alpha)\w*)?)\b"),
    re.compile(r"@version\s+v?(?P<v>\d+\.\d+(?:\.\d+)*)"),
    re.compile(r"https?://\S+\s+v(?P<v>\d+\.\d+(?:\.\d+)*)"),
]
NEJSOU_JMENA_KNIHOVEN = {"version", "copyright", "license", "licence", "build", "date", "author", "http", "https", "the", "this", "file", "released", "generated", "revision"}


def webova(s: Soupis, cesta: str, jista: bool = False, slozka_knihovny: str = "") -> None:
    """Knihovna pro prohlížeč uložená jako soubor. Verzi řekne jméno souboru, jinak poznámka na jeho začátku.
    `jista` znamená, že soubor je cizí už podle cesty; jinak se bere, jen když se sám hlásí jako hotová knihovna.
    `slozka_knihovny` je jméno složky s vlastní licencí: všechny její soubory patří k jedné knihovně."""
    jmeno = cesta.rsplit("/", 1)[-1]
    zaklad = re.sub(r"(?:[.\-](?:min|slim|bundle|pack|debug|custom|all|src|umd|esm|prod|intellisense|unobtrusive|vsdoc|map))+$", "", jmeno.rsplit(".", 1)[0], flags=re.I)
    m = JMENO_S_VERZI.match(zaklad)
    if m:
        s.pridej("webová knihovna", BEZNE_JMENO.get(m.group(1).lower(), m.group(1).lower()), m.group(2), cesta, system="soubor v repozitáři")
        return
    try:
        with open(os.path.join(s.koren, cesta), "rb") as f:
            hlavicka = f.read(1200).decode("utf-8", "replace")
    except OSError:
        return
    zname = {}
    for h in WEB_V_HLAVICCE.finditer(hlavicka):  # spojený soubor jich nese víc: „jQuery 3.7.0, DataTables 2.0.8“
        zname.setdefault(BEZNE_JMENO.get(h.group("n").lower(), h.group("n").lower()), h.group("v"))
    for nazev, verze in list(zname.items())[:8]:
        s.pridej("webová knihovna", nazev, verze, cesta, system="soubor v repozitáři")
    if zname or not (jista or slozka_knihovny or sp.CIZI_HLAVICKA.search(hlavicka[:800])):
        return
    nazev, verze = slozka_knihovny or re.sub(r"\.v\d+$", "", zaklad).lower(), ""
    for vzor in WEB_OBECNE:
        h = vzor.search(hlavicka)
        if h and (h.groupdict().get("n") or "x").lower() not in NEJSOU_JMENA_KNIHOVEN:
            verze = h.group("v")
            if h.groupdict().get("n") and not slozka_knihovny:
                nazev = h.group("n").lower()
            break
    if verze or slozka_knihovny or sp.CIZI_HLAVICKA.search(hlavicka[:800]):
        s.pridej("webová knihovna", BEZNE_JMENO.get(nazev, nazev), verze, cesta, system="soubor v repozitáři",
                 poznamka="" if verze else "knihovna přibalená jako soubor, verze v jeho hlavičce není")


def npm(s: Soupis, cesta: str, zamky: dict[str, dict]) -> None:
    try:
        data = json.loads(s.text(cesta))
    except ValueError:
        return
    if not isinstance(data, dict):
        return
    slozka = cesta.rsplit("/", 1)[0] if "/" in cesta else ""
    zamek, t = zamky.get(slozka, {}), s.text(cesta)
    bower = cesta.endswith("bower.json")
    if data.get("name") and data.get("version") and not bower:
        s.pridej("vlastní modul", str(data["name"]), str(data["version"]), cesta, system="npm")
    uzel = (data.get("engines") or {}).get("node") if isinstance(data.get("engines"), dict) else ""
    if uzel:
        s.pridej("běhové prostředí", "Node.js", str(uzel), cesta, t.find('"engines"'))
    for skupina, pouziti in (("dependencies", "běh"), ("devDependencies", "vývoj")):
        for nazev, verze in (data.get(skupina) or {}).items() if isinstance(data.get(skupina), dict) else ():
            presna = zamek.get(nazev, "")
            s.pridej("webová knihovna" if bower else "knihovna", nazev, presna or str(verze), cesta, max(0, t.find(f'"{nazev}"', max(0, t.find(f'"{skupina}"')))),
                     system="Bower" if bower else "npm", pouziti=pouziti, poznamka=f"povoleno {verze}" if presna and presna != verze else "")


def zamek_npm(s: Soupis, cesta: str) -> dict[str, str]:
    t = s.text(cesta)
    if cesta.endswith("yarn.lock"):
        return {m.group(1): m.group(2) for m in re.finditer(r"^\"?(@?[^@\"\s]+)@[^\n]*:\n\s+version:? \"?([^\"\s]+)", t, re.M)}
    try:
        data = json.loads(t)
    except ValueError:
        return {}
    if "packages" in data:
        vse = {k.split("node_modules/")[-1]: v.get("version", "") for k, v in data["packages"].items() if k.count("node_modules/") == 1}
        celkem = sum(1 for k in data["packages"] if k)
    else:
        vse = {k: v.get("version", "") for k, v in (data.get("dependencies") or {}).items()}
        celkem = len(vse)
    s.poznamky.append(f"{cesta}: celkem {celkem} balíčků včetně nepřímých; v soupisu jsou jen přímé")
    return vse


# ---------------------------------------------------------------- PHP, Python, Ruby, Go


def composer(s: Soupis, cesta: str) -> None:
    try:
        data = json.loads(s.text(cesta))
    except ValueError:
        return
    t, zamek = s.text(cesta), {}
    soubor_zamku = cesta[:-5] + ".lock"
    if soubor_zamku in s.cesty:
        try:
            z = json.loads(s.text(soubor_zamku))
            zamek = {p["name"]: p.get("version", "").lstrip("v") for p in z.get("packages", []) + (z.get("packages-dev") or [])}
        except ValueError:
            pass
    for skupina, pouziti in (("require", "běh"), ("require-dev", "vývoj")):
        for nazev, verze in (data.get(skupina) or {}).items() if isinstance(data.get(skupina), dict) else ():
            if nazev.startswith("ext-"):
                continue
            s.pridej("běhové prostředí" if nazev == "php" else "knihovna", "PHP" if nazev == "php" else nazev, zamek.get(nazev) or str(verze), cesta,
                     max(0, t.find(f'"{nazev}"')), system="" if nazev == "php" else "Composer", pouziti=pouziti)


def python_pozadavky(s: Soupis, cesta: str) -> None:
    t = s.text(cesta)
    if cesta.endswith((".py", ".toml", ".cfg")):
        m = re.search(r"(?:python_requires|requires-python)\s*=\s*[\"']?([^\"'\n]+)", t)
        if m:
            s.pridej("běhové prostředí", "Python", m.group(1), cesta, m.start(1))
        useky = [(m.start(1), m.group(1)) for m in re.finditer(r"(?:install_requires|(?m:^)dependencies)\s*=\s*\[([\s\S]*?)\]", t)]
        polozky = [(z + m.start(1), m.group(1)) for z, u in useky for m in re.finditer(r"[\"']([^\"']+)[\"']", u)]
    else:
        polozky = [(m.start(), m.group(0)) for m in re.finditer(r"^[A-Za-z][^\n#;]*", t, re.M)]
    for pozice, p in polozky:
        m = re.match(r"([A-Za-z][\w.\-]*)(?:\[[^\]]*\])?\s*((?:[=<>~!]=?|===)\s*[^\s,;]+)?", p.strip())
        if m:
            verze = re.sub(r"^={2,3}\s*", "", m.group(2) or "")
            s.pridej("knihovna", m.group(1), verze, cesta, pozice, system="PyPI", pouziti="vývoj" if re.search(r"dev|test", cesta, re.I) else "běh")


def ruby(s: Soupis, cesta: str) -> None:
    t = s.text(cesta)
    if cesta.lower().endswith("gemfile.lock"):
        prime = {m.group(1) for m in re.finditer(r"^  ([\w\-.]+)(?: \([^)]*\))?!?$", t.split("DEPENDENCIES", 1)[-1], re.M)}
        for m in re.finditer(r"^    ([\w\-.]+) \(([^)]+)\)$", t, re.M):
            if m.group(1) in prime:
                s.pridej("knihovna", m.group(1), m.group(2), cesta, m.start(), system="RubyGems")
        m = re.search(r"RUBY VERSION\s+ruby (\d+\.\d+\.\d+)", t)
    else:
        m = re.search(r"^\s*ruby\s+[\"']([^\"']+)", t, re.M)
    if m:
        s.pridej("běhové prostředí", "Ruby", m.group(1), cesta, m.start(1))


def golang(s: Soupis, cesta: str) -> None:
    t = s.text(cesta)
    m = re.search(r"^go\s+([\d.]+)", t, re.M)
    if m:
        s.pridej("běhové prostředí", "Go", m.group(1), cesta, m.start(1))
    for m in re.finditer(r"^\s*(?:require\s+)?([\w.\-]+\.[\w.\-/]+)\s+v([\w.\-+]+)(?!.*// indirect)\s*$", t, re.M):
        s.pridej("knihovna", m.group(1), m.group(2), cesta, m.start(1), system="Go")


# ---------------------------------------------------------------- obrazy, servery, databáze, mainframe

OBRAZY = [(re.compile(v, re.I), n) for v, n in [
    (r"^(?:library/)?(?:openjdk|java|eclipse-temurin|adoptopenjdk(?:/.+)?|amazoncorretto|azul/zulu-openjdk.*|ibmjava)$", "Java"),
    (r"^(?:library/)?tomcat$|/tomcat$", "Tomcat"), (r"^(?:library/)?node$", "Node.js"), (r"^(?:library/)?python$", "Python"),
    (r"^(?:library/)?php$", "PHP"), (r"^(?:library/)?ruby$", "Ruby"), (r"^(?:library/)?golang$", "Go"), (r"^(?:library/)?perl$", "Perl"),
    (r"^(?:library/)?nginx$", "nginx"), (r"^(?:library/)?httpd$", "Apache HTTP Server"), (r"^(?:library/)?jetty$", "Jetty"),
    (r"^(?:library/)?mysql$", "MySQL"), (r"^(?:library/)?mariadb$", "MariaDB"), (r"^(?:library/)?postgres$|/postgis$", "PostgreSQL"),
    (r"^(?:library/)?mongo$", "MongoDB"), (r"^(?:library/)?redis$", "Redis"), (r"^(?:library/)?rabbitmq$", "RabbitMQ"),
    (r"elasticsearch$", "Elasticsearch"), (r"mssql(?:[/-]server.*)?$|mssql-server-.*$", "SQL Server"), (r"oracle.*(?:database|db|xe).*", "Oracle Database"),
    (r"dotnet/framework/", ".NET Framework"), (r"^microsoft/aspnet$", "ASP.NET (obraz)"), (r"dotnet(?:/core)?/(?:aspnet|runtime|sdk)$|^microsoft/(?:dotnet|aspnetcore).*", ".NET"),
    (r"windows(?:/|server)", "Windows Server"), (r"^(?:library/)?ubuntu$", "Ubuntu"), (r"^(?:library/)?debian$", "Debian"),
    (r"^(?:library/)?centos$", "CentOS"), (r"^(?:library/)?alpine$", "Alpine Linux"), (r"ubi\d?(?:-.+)?$|rhel", "RHEL"), (r"jboss-eap", "JBoss EAP"),
    (r"wildfly", "WildFly"), (r"weblogic", "WebLogic"), (r"websphere|open-liberty", "WebSphere/Liberty"), (r"activemq", "ActiveMQ"), (r"kafka", "Kafka"),
]]


def obraz(s: Soupis, cesta: str, odkaz: str, pozice: int) -> None:
    odkaz = re.sub(r"\$\{\w+:?-([^}]*)\}", r"\1", odkaz.strip("\"' ")).split("@")[0]
    if not odkaz or "$" in odkaz and ":" not in odkaz or odkaz == "scratch":
        return
    nazev, _, znacka = odkaz.rpartition(":") if ":" in odkaz.rsplit("/", 1)[-1] else (odkaz, "", "latest")
    kratky = re.sub(r"^(?:docker\.io|mcr\.microsoft\.com|registry\.access\.redhat\.com|quay\.io)/", "", nazev)
    jmeno = next((n for v, n in OBRAZY if v.search(kratky)), "")
    m = re.search(r"\d+(?:\.\d+)*", znacka)
    rok = re.search(r"(?:ltsc|windowsservercore-|nanoserver-)(20\d\d)", znacka)
    verze = rok.group(1) if jmeno == "Windows Server" and rok else m.group(0) if m and "$" not in znacka else ""
    if jmeno:
        s.pridej("služba", jmeno, java_verze(verze) if jmeno == "Java" else verze, cesta, pozice, system="Docker", poznamka=f"obraz {odkaz}")
    elif "/" in kratky or "$" not in odkaz:
        s.pridej("obraz kontejneru", kratky, "" if "$" in znacka else znacka, cesta, pozice, system="Docker", presnost="" if znacka != "latest" else "rozsah")


KOMPATIBILITA = {"80": "2000", "90": "2005", "100": "2008", "110": "2012", "120": "2014", "130": "2016", "140": "2017", "150": "2019", "160": "2022", "170": "2025"}
STOPY = [  # (přípony nebo prázdno, vzor názvu souboru nebo None, vzor, jméno, druh, poznámka)
    (".xml", r"web\.xml$", r"<web-app\b[^>]*?\bversion\s*=\s*\"([\d.]+)\"|web-app_(\d_\d)\.dtd", "Servlet API", "specifikace", "podle popisu aplikace"),
    (".xml", r"ejb-jar\.xml$", r"<ejb-jar\b[^>]*?\bversion\s*=\s*\"([\d.]+)\"|ejb-jar_(\d_\d)\.dtd", "EJB", "specifikace", "podle popisu aplikace"),
    (".xml", r"faces-config[^/]*\.xml$", r"<faces-config\b[^>]*?\bversion\s*=\s*\"([\d.]+)\"|web-facesconfig_(\d_\d)\.dtd", "JSF", "specifikace", "podle popisu aplikace"),
    (".xml", r"persistence\.xml$", r"<persistence\b[^>]*?\bversion\s*=\s*\"([\d.]+)\"", "JPA", "specifikace", "podle popisu aplikace"),
    (".xml", r"struts[^/]*\.xml$", r"struts-(?:config_)?(\d[_.]\d)\.dtd", "Struts (formát nastavení)", "specifikace", "podle popisu aplikace"),
    (".xml", r"weblogic[^/]*\.xml$", r"weblogic(\d{2,3})-\w+-jar\.dtd|weblogic-(?:web-app|ejb-jar|application)/([\d.]+)", "WebLogic (formát popisu)", "specifikace", "verze popisu, ne serveru"),
    (".xml", r"jboss[^/]*\.xml$", r"jboss(?:-web|-app)?_(\d_\d)\.dtd|jboss-deployment-structure:([\d.]+)", "JBoss (formát popisu)", "specifikace", "verze popisu, ne serveru"),
    (".sql .ddl", None, r"COMPATIBILITY_LEVEL\s*=\s*(\d{2,3})|sp_dbcmptlevel[^\n]*?(\d{2,3})\s*$", "SQL Server", "databáze", "úroveň kompatibility, server může být novější"),
    (".sqlproj", None, r"Schema\.Sql\.Sql(\d{2,3})DatabaseSchemaProvider", "SQL Server", "databáze", "cíl databázového projektu"),
    (".sql .dump", None, r"-- Dumped from database version ([\d.]+)", "PostgreSQL", "databáze", "podle výpisu databáze"),
    (".sql .dump", None, r"-- Server version\s+([\d.]+)(?!\S*MariaDB)", "MySQL", "databáze", "podle výpisu databáze"),
    (".sql .dump", None, r"-- Server version\s+(?:5\.5\.5-)?([\d.]+)-MariaDB", "MariaDB", "databáze", "podle výpisu databáze"),
    ("", None, r"\b(?:org\.hibernate\.(?:community\.)?dialect\.)?SQLServer(20\d\d)Dialect", "SQL Server", "databáze", "podle nastavení Hibernate"),
    ("", None, r"\bOracle(\d{1,2})[gic]?Dialect", "Oracle Database", "databáze", "podle nastavení Hibernate"),
    ("", None, r"\bMySQL(\d{1,2})(?:InnoDB)?Dialect", "MySQL", "databáze", "podle nastavení Hibernate"),
    ("", None, r"\bPostgreSQL(\d{1,3})Dialect", "PostgreSQL", "databáze", "podle nastavení Hibernate"),
    (".config .udl .asp .asa .vb .cs .frm .bas .cls .ini .xml .php", None, r"Provider\s*=\s*(?:SQLNCLI(\d{0,2})|MSOLEDBSQL)", "SQL Server Native Client", "součást systému", "ovladač"),
    (".config .udl .asp .asa .vb .cs .frm .bas .cls .ini .xml .php", None, r"Microsoft\.(?:Jet\.OLEDB|ACE\.OLEDB)\.(\d+\.\d+)", "Jet/ACE OLEDB (Access, Excel)", "součást systému", "ovladač na serveru"),
    (".srw .sru .srd .sra .srf", None, r"^release\s+([\d.]+);", "PowerBuilder", "běhové prostředí", ""),
    (".dproj", None, r"<ProjectVersion>([\d.]+)</ProjectVersion>", "Delphi (formát projektu)", "specifikace", "číslo projektu, ne prodejní verze"),
    (".dtsx", None, r"PackageFormatVersion\">(\d+)<", "SSIS (formát balíčku)", "specifikace", "2 = SQL Server 2005, 3 = 2008, 6 = 2012, 8 = 2014 a novější"),
    (".rdl .rdlc", None, r"sqlserver/reporting/(20\d\d)/\d\d/reportdefinition", "SSRS (formát sestavy)", "specifikace", ""),
    (".sln", None, r"^VisualStudioVersion\s*=\s*(\d+)\.", "Visual Studio", "sestavení", "číslo verze, ne rok"),
    (".properties", r"gradle-wrapper\.properties$", r"gradle-([\d.]+)-", "Gradle", "sestavení", ""),
    (".properties", r"maven-wrapper\.properties$", r"apache-maven-([\d.]+)-", "Maven", "sestavení", ""),
    (".jcl .prc .proc .txt", None, r"\bIGY\.[\w.&]*?V(\d)(?:R?(\d))", "Enterprise COBOL", "běhové prostředí", "podle knihovny překladače v JCL"),
    (".jcl .prc .proc .txt .csd", None, r"\bCICSTS?\.?V?0?(\d)(?:R0?|\.?)(\d)", "CICS TS", "aplikační server", "podle knihovny v JCL"),
    (".jcl .prc .proc .txt", None, r"\bIMS\.V(\d\d)R0?(\d+)", "IMS", "databáze", "podle knihovny v JCL"),
    (".jcl .prc .proc .txt", None, r"\bDSN(?:\w*\.)?V(\d\d)R0?(\d)", "Db2 pro z/OS", "databáze", "podle knihovny v JCL"),
]
STOPY = [(frozenset(p.split()), re.compile(n, re.I) if n else None, re.compile(v, re.I | re.M), j, d, pozn) for p, n, v, j, d, pozn in STOPY]
# připojení prozradí druh databáze, verzi musí říct správce
PRIPOJENI = [(re.compile(v, re.I | re.M), j, d, jak) for v, j, d, jak in [
    (r"jdbc:oracle:|OraOLEDB|MSDAORA|Oracle\.(?:Managed)?DataAccess|System\.Data\.OracleClient|\boci_connect\s*\(|\bocilogon\s*\(", "Oracle Database", "databáze", "SELECT banner FROM v$version"),
    (r"jdbc:(?:jtds:|microsoft:)?sqlserver:|Provider\s*=\s*SQLOLEDB|System\.Data\.SqlClient|\bmssql_connect\s*\(|\bsqlsrv_connect\s*\(|Driver=\{SQL Server", "SQL Server", "databáze", "SELECT @@VERSION"),
    (r"jdbc:db2:|IBM\.Data\.DB2|IBMDADB2", "Db2", "databáze", "správce databáze"), (r"jdbc:as400:|IBMDA400|iSeries Access ODBC", "Db2 for i (AS/400)", "databáze", "správce systému"),
    (r"jdbc:mysql:|\bmysqli?_connect\s*\(|mysql:host=|Driver=\{MySQL", "MySQL", "databáze", "SELECT VERSION()"),
    (r"jdbc:postgresql:|\bpg_connect\s*\(|pgsql:host=", "PostgreSQL", "databáze", "SELECT version()"),
    (r"jdbc:informix-sqli:|Ifxoledbc", "Informix", "databáze", "správce databáze"), (r"jdbc:sybase:|ASEOLEDB", "Sybase ASE", "databáze", "SELECT @@version"),
    (r"jdbc:firebirdsql|\bTIBDatabase\b|FirebirdSql", "Firebird/InterBase", "databáze", "správce databáze"), (r"mongodb(?:\+srv)?://", "MongoDB", "databáze", "db.version()"),
    (r"\bcom\.ibm\.mq\b|\bMQCONN\b|CALL\s+['\"]MQ(?:OPEN|GET|PUT1?)\b|\bIBM\.WMQ\b|\bMQSeries\b", "IBM MQ", "služba", "dspmqver nebo správce front"), (r"EXEC\s+CICS\b", "CICS TS", "aplikační server", "správce mainframu"),
    (r"\bCBLTDLI\b|EXEC\s+DLI\b", "IMS", "databáze", "správce mainframu"), (r"^.{6} +EXEC\s+SQL\b", "Db2 pro z/OS", "databáze", "správce mainframu"),
]]
PRIPOJENI_SITO = [sp.predpony(v) for v, *_ in PRIPOJENI]
KDE_HLEDAT_PRIPOJENI = {".xml", ".properties", ".config", ".yml", ".yaml", ".json", ".ini", ".conf", ".neon", ".udl", ".java", ".cs", ".vb", ".php", ".asp", ".asa", ".bas",
                        ".frm", ".cls", ".pas", ".dfm", ".py", ".pl", ".pm", ".cbl", ".cob", ".sh", ".bat", ".cmd", ".ps1", ".inc", ".srw", ".sra", ".sru"}
PRITOMNOST = [(re.compile(v, re.I), j, jak) for v, j, jak in [
    (r"(?:^|/)weblogic[\w\-]*\.xml$", "WebLogic", "konzole serveru"), (r"(?:^|/)(?:jboss[\w\-]*|standalone[\w\-]*)\.xml$", "JBoss/WildFly", "konzole serveru"),
    (r"(?:^|/)ibm-(?:web|application|ejb-jar|portlet)[\w\-]*\.(?:xml|xmi)$|(?:^|/)was\.policy$", "WebSphere", "versionInfo.sh na serveru"),
    (r"META-INF/context\.xml$|(?:^|/)catalina\.properties$", "Tomcat", "version.sh na serveru"), (r"(?:^|/)(?:sun|glassfish)-(?:web|ejb-jar|application|resources)\.xml$", "GlassFish/Payara", "asadmin version"),
    (r"(?:^|/)orion-(?:web|application|ejb-jar)\.xml$", "Oracle OC4J", "správce serveru"), (r"(?:^|/)resin(?:-web)?\.(?:xml|conf)$", "Resin", "správce serveru"),
    (r"(?:^|/)(?<!views/)web\.config$|\.asp$", "IIS", "Správce IIS; verze odpovídá verzi Windows Serveru"),
    (r"(?:^|/)\.htaccess$|(?:^|/)httpd[\w\-]*\.conf$", "Apache HTTP Server", "httpd -v"), (r"(?:^|/)nginx[\w\-]*\.conf$", "nginx", "nginx -v"),
]]
PHP_KNIHOVNY = [(re.compile(c, re.I), re.compile(v, re.I), j) for c, v, j in [
    (r"(?:^|/)nette(?:\.min)?\.php$|/Nette/(?:common/|Utils/)?Framework\.php$", r"Nette Framework \(version ([\d.]+)|const\s+VERSION\s*=\s*'([\d.]+)", "nette/nette"),
    (r"(?:^|/)dibi(?:\.min)?\.php$", r"const\s+VERSION\s*=\s*'([\d.]+)|\(version ([\d.]+)", "dibi/dibi"), (r"(?:^|/)Zend/Version\.php$", r"const\s+VERSION\s*=\s*'([\d.]+)", "zendframework/zendframework1"),
    (r"(?:^|/)Smarty\.class\.php$", r"_version\s*=\s*'([\d.]+)|SMARTY_VERSION\s*=\s*'(?:Smarty-)?([\d.]+)", "smarty/smarty"),
    (r"(?:^|/)class\.phpmailer\.php$|/PHPMailer\.php$", r"\$Version\s*=\s*'([\d.]+)|const\s+VERSION\s*=\s*'([\d.]+)", "phpmailer/phpmailer"),
    (r"(?:^|/)wp-includes/version\.php$", r"\$wp_version\s*=\s*'([\d.]+)", "wordpress"), (r"(?:^|/)(?:includes/bootstrap\.inc|system\.module)$", r"define\('VERSION',\s*'([\d.]+)", "drupal/core"),
    (r"(?:^|/)CodeIgniter\.php$", r"CI_VERSION'?\s*[,=]\s*'([\d.]+)", "codeigniter"), (r"(?:^|/)HttpKernel/Kernel\.php$", r"const\s+VERSION\s*=\s*'([\d.]+)", "symfony/symfony"),
    (r"(?:^|/)(?:cake|Cake)/VERSION\.txt$", r"^(\d+\.\d+\.\d+)", "cakephp/cakephp"), (r"(?:^|/)tcpdf\.php$", r"tcpdf_version\s*=\s*'([\d.]+)|@version\s+([\d.]+)", "tcpdf"),
    (r"(?:^|/)jpgraph\.php$", r"JPG_VERSION'\s*,\s*'([\d.]+)", "jpgraph"), (r"(?:^|/)PHPExcel\.php$", r"@version\s+v?([\d.]+)", "phpexcel"), (r"(?:^|/)adodb\.inc\.php$", r"\bV(\d+\.\d+)", "adodb"),
]]
# kód je, ale verze prostředí nikde: (jméno, druh, přípony, čím se to dá nahradit, jak verzi zjistit)
PROSTREDI = [
    ("Java", "běhové prostředí", ".java .jsp .jspx", "", "java -version na serveru"), ("PHP", "běhové prostředí", ".php .php3 .phtml", "", "php -v nebo phpinfo() na serveru"),
    (".NET Framework", "běhové prostředí", ".cs .vb .aspx .ascx", ".NET|.NET Core", "na serveru v registru NET Framework Setup\\NDP\\v4\\Full, hodnota Release"),
    ("Python", "běhové prostředí", ".py", "", "python --version na serveru"), ("Perl", "běhové prostředí", ".pl .pm .cgi", "", "perl -v na serveru"),
    ("Ruby", "běhové prostředí", ".rb", "", "ruby -v na serveru"), ("Delphi", "běhové prostředí", ".pas .dpr", "", "vývojáři, případně přípona projektu (.dof = 7 a starší)"),
    ("PowerBuilder", "běhové prostředí", ".pbl .srw .sru", "", "vývojáři, podle cílového souboru .pbt"), ("Visual FoxPro", "běhové prostředí", ".prg .scx .vcx", "", "vývojáři"),
    ("Microsoft Access", "běhové prostředí", ".mdb .accdb .mde", "", "verze Office na stanicích"), ("Lotus/HCL Notes", "běhové prostředí", ".nsf .ntf", "", "správce serveru Domino"),
    ("Oracle Forms", "běhové prostředí", ".fmb .fmx .pll", "", "správce aplikačního serveru Oracle"), ("ColdFusion", "běhové prostředí", ".cfm .cfc", "", "konzole ColdFusion"),
    ("Crystal Reports", "rámec", ".rpt", "", "instalace na serveru a licence"), ("COBOL", "běhové prostředí", ".cbl .cob .cobol", "Enterprise COBOL", "hlavička výpisu překladu"),
    ("IBM i (AS/400)", "operační systém", ".rpg .rpgle .sqlrpgle .clp .clle", "", "GO LICPGM, volba 10"), ("Oracle Database", "databáze", ".pkb .pks .pck .pls", "", "SELECT banner FROM v$version"),
    ("SAP", "aplikační server", ".abap", "", "Systém, Stav v SAP GUI"),
]
KDE_HLEDAT_NASTAVENI = {".xml", ".properties", ".config", ".cfg", ".yml", ".yaml", ".java", ".ini", ".json"}


def stopy(s: Soupis, cesta: str, ext: str) -> None:
    text = None
    for pripony, jmeno_souboru, vzor, jmeno, druh, poznamka in STOPY:
        if (pripony and ext not in pripony) or (not pripony and ext not in KDE_HLEDAT_NASTAVENI) or (jmeno_souboru and not jmeno_souboru.search(cesta)):
            continue
        if text is None:
            text = sp.precti(os.path.join(s.koren, cesta))[0]
            if not text:
                return
            if ext in (".xml", ".config"):
                text = zakryj(text, r"<!--[\s\S]*?-->")
            s.texty[cesta] = text
        videne = set()
        for m in vzor.finditer(text):
            casti = [g for g in m.groups() if g]
            verze = ".".join(casti).replace("_", ".") if len(casti) > 1 and jmeno in ("Enterprise COBOL", "CICS TS", "IMS", "Db2 pro z/OS") else (casti[0] if casti else "").replace("_", ".")
            if jmeno == "SQL Server" and len(verze) < 4:
                verze = KOMPATIBILITA.get(verze, verze)
            if jmeno.startswith("WebLogic (") and re.fullmatch(r"\d{3}", verze):
                verze = f"{verze[0]}.{verze[1]}"
            if jmeno in ("MySQL", "PostgreSQL") and "Hibernate" in poznamka and len(verze) == 2 and int(verze) > 20:
                verze = ".".join(verze)
            if verze in videne:
                continue
            videne.add(verze)
            s.pridej(druh, jmeno, verze, cesta, m.start(), presnost="nepřímo" if poznamka and verze else "", poznamka=poznamka,
                     pouziti="sestavení" if druh == "sestavení" else "běh")


def pripojeni(s: Soupis, cesta: str, text: str) -> None:
    if not text:
        return
    nizky = text.lower()
    for (vzor, jmeno, druh, jak), sito in zip(PRIPOJENI, PRIPOJENI_SITO):
        m = vzor.search(text) if sp.muze_sedet(sito, nizky) else None
        if m:
            s.texty.setdefault(cesta, text)
            s.pridej(druh, jmeno, "", cesta, m.start(), poznamka=f"podle připojení v kódu; verzi řekne: {jak}")


def dopln_chybejici(s: Soupis, cesty: list[str]) -> None:
    """Co kód zjevně potřebuje, ale verze v repozitáři není, se zapíše jako neznámé, aby to nezapadlo."""
    zname = {z["nazev"].lower() for z in s.zaznamy.values()}
    for jmeno, druh, pripony, nahrada, jak in PROSTREDI:
        soubory = [c for c in cesty if sp.pripona(c) in pripony.split()]
        if soubory and jmeno.lower() not in zname and not any(n.lower() in zname for n in nahrada.split("|") if n):
            s.pridej(druh, jmeno, "", soubory[0], poznamka=f"souborů: {len(soubory)}; verzi řekne: {jak}")
    if not any(sp.pripona(c) == ".jcl" for c in cesty):  # COBOL mimo mainframe může volat jakoukoli databázi
        for z in s.zaznamy.values():
            if z["nazev"] == "Db2 pro z/OS":
                z["nazev"], z["poznamka"] = "databáze volaná z COBOLu", "podle EXEC SQL; druh i verzi řekne správce databáze"
    # neznámá verze nic nepřidá, když ji odjinud známe
    s_verzi = {z["nazev"].lower() for z in s.zaznamy.values() if z["verze"]}
    for klic in [k for k, z in s.zaznamy.items() if not z["verze"] and z["nazev"].lower() in s_verzi and z["system"] != "Docker"]:
        del s.zaznamy[klic]


# ---------------------------------------------------------------- průchod repozitářem


def soupis(koren: str, jen: str = "") -> Soupis:
    cesty = sp.seznam_souboru(koren, jen)
    s = Soupis(koren, cesty)
    instalovane = re.compile(r"(?:^|/)(?:node_modules|bower_components|site-packages|vendor/(?:composer|bundle)|packages/[^/]+\.\d+(?:\.\d+)+[^/]*)/", re.I)
    vlastni = [c for c in cesty if not instalovane.search(c)]
    if len(vlastni) < len(cesty):
        s.poznamky.append(f"v repozitáři jsou uložené stažené balíčky (souborů: {len(cesty) - len(vlastni)}); verze se berou z jejich seznamu, ne z těchto složek")
    vlastni = [c for c in vlastni if not sp.je_dokumentace(c)]
    cizi_slozky = sp.cizi_prefixy(cesty)
    nase = [c for c in vlastni if not sp.je_cizi(c, cizi_slozky) and not sp.TESTY.search(c)]
    nase_mnozina = set(nase)

    maven(s, [c for c in vlastni if c.rsplit("/", 1)[-1] == "pom.xml" and not sp.CIZI_SLOZKY.search(c)])
    vlastnosti_gradle: dict[str, str] = {}
    for c in vlastni:
        if c.endswith("gradle.properties"):
            vlastnosti_gradle.update(re.findall(r"^\s*([\w.\-]+)\s*=\s*(\S+)", s.text(c), re.M))
    zamky = {}
    for c in vlastni:
        if re.search(r"(?:^|/)(?:package-lock\.json|npm-shrinkwrap\.json|yarn\.lock)$", c):
            zamky[c.rsplit("/", 1)[0] if "/" in c else ""] = zamek_npm(s, c)

    for c in vlastni:
        jmeno, ext, plna = c.rsplit("/", 1)[-1].lower(), sp.pripona(c), os.path.join(koren, c)
        if jmeno.endswith((".gradle", ".gradle.kts")):
            gradle(s, c, vlastnosti_gradle)
        elif jmeno == "libs.versions.toml":
            katalog_gradle(s, c)
        elif jmeno == "build.xml" or ext == ".xml" and jmeno.startswith("build"):
            ant(s, c)
        elif jmeno in (".classpath", "project.properties") and (jmeno == ".classpath" or "nbproject/" in c) or jmeno.startswith("org.eclipse.") and "/.settings/" in "/" + c \
                or c.endswith(".idea/misc.xml"):
            prostredi_javy(s, c)
        elif ext == ".target":
            cilova_platforma(s, c)
        elif jmeno == "manifest.mf" and c.upper().endswith("META-INF/MANIFEST.MF"):
            manifest_osgi(s, c)
        elif jmeno == "ivy.xml":
            for m in re.finditer(r"<dependency\b([^>]*)", s.text(c)):
                a = atributy(m.group(1))
                s.pridej("knihovna", f"{a.get('org', '')}:{a.get('name', '')}", a.get("rev", ""), c, m.start(), system="Ivy")
        elif ext in (".jar", ".war", ".ear") and "wrapper" not in jmeno:
            archiv(s, c)
        elif ext in (".dll", ".ocx", ".exe", ".bpl"):
            verze, vyrobce = hlavicka_pe(plna)
            nastroj = jmeno in ("nuget.exe",)
            s.pridej("binární knihovna", c.rsplit("/", 1)[-1], verze, c, system="soubor Windows", pouziti="sestavení" if nastroj else "běh",
                     poznamka=f"výrobce {vyrobce}" if vyrobce else "výrobce neuveden, může být vlastní" if verze else "bez údaje o verzi")
        elif ext in (".csproj", ".vbproj", ".fsproj") or jmeno in ("directory.packages.props", "directory.build.props"):
            projekt_net(s, c)
        elif jmeno == "packages.config":
            for m in re.finditer(r"<package\b([^>]*)", s.text(c)):
                a = atributy(m.group(1))
                s.pridej("knihovna", a.get("id", ""), a.get("version", ""), c, m.start(), system="NuGet",
                         pouziti="vývoj" if a.get("developmentdependency", "").lower() == "true" else "běh")
        elif jmeno == "global.json":
            m = re.search(r"\"sdk\"[\s\S]{0,80}?\"version\"\s*:\s*\"([^\"]+)", s.text(c))
            if m:
                s.pridej("sestavení", ".NET SDK", m.group(1), c, m.start(1), pouziti="sestavení")
        elif re.match(r"(?:web|app)\.config$", jmeno):
            nastaveni = zakryj(s.text(c), r"<!--[\s\S]*?-->")
            for m in re.finditer(r"<(?:compilation|httpRuntime)\b[^>]*targetFramework=\"([\d.]+)\"|sku=\"\.NETFramework,Version=v([\d.]+)", nastaveni):
                s.pridej("běhové prostředí", ".NET Framework", m.group(1) or m.group(2), c, m.start(), poznamka=CIL_PREKLADU)
            if "argetFramework=" not in nastaveni and "sku=" not in nastaveni:
                m = re.search(r"System\.Core, Version=(3\.5)|<supportedRuntime\s+version=\"v(\d\.\d)", nastaveni)
                if m:
                    s.pridej("běhové prostředí", ".NET Framework", m.group(1) or m.group(2), c, m.start(), presnost="nepřímo", poznamka="podle nastavení aplikace")
        elif ext == ".vbp":
            s.pridej("běhové prostředí", "Visual Basic", "6.0", c, presnost="nepřímo", poznamka="podle typu projektu")
            vb6(s, c)
        elif jmeno == "assemblyinfo.cs" or jmeno == "assemblyinfo.vb":
            m = re.search(r"AssemblyVersion\(\"([\d.*]+)\"\)", s.text(c))
            n = re.search(r"AssemblyTitle\(\"([^\"]+)\"\)", s.text(c))
            if m and n:
                s.pridej("vlastní modul", n.group(1), m.group(1), c, m.start(), system=".NET", presnost="přesná")
        elif jmeno == ".bower.json":
            m, n = re.search(r"\"version\"\s*:\s*\"([^\"]+)", s.text(c)), re.search(r"\"name\"\s*:\s*\"([^\"]+)", s.text(c))
            if m and n:
                s.pridej("webová knihovna", BEZNE_JMENO.get(n.group(1).lower(), n.group(1).lower()), m.group(1), c, m.start(), system="Bower")
        elif jmeno == "libman.json":
            for m in re.finditer(r"\"library\"\s*:\s*\"(@?[^\"@]+)@([^\"]+)", s.text(c)):
                s.pridej("webová knihovna", BEZNE_JMENO.get(m.group(1).lower(), m.group(1).lower()), m.group(2), c, m.start(), system="LibMan")
        elif jmeno in ("package.json", "bower.json", "composer.json") and sp.CIZI_SLOZKY.search(c):
            pass  # popis cizí knihovny, ne naší aplikace
        elif jmeno in ("package.json", "bower.json"):
            npm(s, c, zamky)
        elif jmeno == "composer.json":
            composer(s, c)
        elif re.match(r"requirements[^/]*\.txt$", jmeno) or jmeno in ("setup.py", "pyproject.toml", "setup.cfg"):
            python_pozadavky(s, c)
        elif jmeno in ("runtime.txt", ".python-version"):
            m = re.search(r"\d+\.\d+(?:\.\d+)?", s.text(c))
            if m:
                s.pridej("běhové prostředí", "Python", m.group(0), c)
        elif jmeno in ("gemfile", "gemfile.lock"):
            ruby(s, c)
        elif jmeno in (".ruby-version", ".nvmrc", ".node-version", ".java-version"):
            m = re.search(r"\d+(?:\.\d+)*", s.text(c))
            if m:
                s.pridej("běhové prostředí", {".ruby-version": "Ruby", ".java-version": "Java"}.get(jmeno, "Node.js"), m.group(0), c)
        elif jmeno == "go.mod":
            golang(s, c)
        elif jmeno.startswith("dockerfile") or ext == ".dockerfile":
            t = s.text(c)
            promenne = dict(re.findall(r"^ARG\s+(\w+)=(\S+)", t, re.M | re.I))
            etapy = {m.lower() for m in re.findall(r"^FROM\s+.*?\s+AS\s+(\S+)", t, re.M | re.I)}
            for m in re.finditer(r"^FROM\s+(?:--\S+\s+)*(\S+)", t, re.M | re.I):
                cil = re.sub(r"\$\{?(\w+)\}?", lambda p: promenne.get(p.group(1), p.group(0)), m.group(1))
                if cil.lower() not in etapy:
                    obraz(s, c, cil, m.start(1))
        elif ext in (".yml", ".yaml") and not c.startswith(".github/"):
            t = s.text(c)
            if re.search(r"^\s*(?:-\s+)?image:", t, re.M):
                for m in re.finditer(r"^\s*(?:-\s+)?image:\s*([^\s#]+)", t, re.M):
                    obraz(s, c, m.group(1), m.start(1))
        if ext in (".js", ".css", ".mjs") and not jmeno.endswith(("-vsdoc.js", ".intellisense.js", ".map")):
            slozka = next((p.rstrip("/").rsplit("/", 1)[-1] for p in cizi_slozky if c.startswith(p)), "")
            webova(s, c, jista=sp.je_cizi(c) or bool(re.search(r"\d\.\d", jmeno)), slozka_knihovny=slozka)
        if ext in (".html", ".htm", ".jsp", ".aspx", ".ascx", ".master", ".cshtml", ".vbhtml", ".php", ".asp", ".tpl", ".latte", ".erb", ".ejs"):
            t = sp.precti(plna)[0] or ""
            if "//" in t:
                for vzor in WEB_V_ADRESE:
                    for m in vzor.finditer(t):
                        g = m.groupdict()
                        nazev = g["n"].lower()
                        verze = g.get("v2") or g.get("v") or ""
                        if verze:
                            s.texty.setdefault(c, t)
                            s.pridej("webová knihovna", BEZNE_JMENO.get(nazev, nazev), verze.strip("."), c, m.start(), system="načítá se z internetu",
                                     poznamka="stahuje se z cizího serveru")
        if ext in (".php", ".inc", ".module", ".txt"):
            for kde, vzor, nazev in PHP_KNIHOVNY:
                if kde.search(c):
                    t = s.text(c)
                    m = vzor.search(t)
                    if m:
                        s.pridej("knihovna", nazev, next(g for g in m.groups() if g), c, m.start(), system="soubor v repozitáři")
                    break
        if c in nase_mnozina:
            stopy(s, c, ext)
            if ext in KDE_HLEDAT_PRIPOJENI:
                pripojeni(s, c, s.texty.get(c) or sp.precti(plna)[0] or "")
            for vzor, nazev, jak in PRITOMNOST:
                if vzor.search(c):
                    s.pridej("aplikační server", nazev, "", c, poznamka=f"podle nastavení v repozitáři; verzi řekne: {jak}")
    dopln_chybejici(s, nase)
    return s
