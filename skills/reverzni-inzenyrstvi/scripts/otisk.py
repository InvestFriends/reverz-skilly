#!/usr/bin/env python3
"""Otisk aplikace: co se o kódu dá zjistit strojově, než se začne číst.

  python3 -I otisk.py KLON --vystup reverz/nazev-aplikace
  python3 -I otisk.py KLON --jen src/Fakturace --vystup reverz/fakturace     (víc aplikací v jednom repozitáři)
  python3 -I otisk.py KLON --vystup reverz/nazev-aplikace --rodina "SvrProcess=proces"     (potomky třídy přidat mezi vstupní body)

Výstup do zadané složky:
  otisk.md            souhrn k přečtení
  otisk.json          úplné seznamy (v souhrnu jsou jen začátky)
  vstupni-body.csv    seznam vstupních bodů k odškrtávání; sloupce "stav" a "oblast" vyplňuje ten, kdo kód čte.
                      Opakovaný běh je zachová, nechá i ručně připsané řádky a čísla V-xxx nemění
  rodiny.csv          které rodiny tříd se berou jako vstupní body (jen když se použije --rodina)
  komponenty.md/.csv  z čeho je aplikace složená a v jakých verzích (dělá komponenty.py)
  moduly.md           části, moduly, závislosti a diagram (dělá architektura.py)
  technologie.md      14 hlavních technologických otázek (všechny přidá otazky.py --vsechny), technologie-stopy.md k nim místa v kódu (dělá otazky.py)

Z repozitáře se nic nespouští. Nálezy jsou vodítka podle vzorů v textu, ne důkazy: než něco z nich
napíšeš do karty aplikace, otevři dané místo. Hodnoty hesel se nikam nezapisují.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
import time
from bisect import bisect_left
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import architektura  # noqa: E402
import komponenty  # noqa: E402
import otazky  # noqa: E402
import spolecne as sp  # noqa: E402

# ---------------------------------------------------------------- vstupní body


def V(typ, pripony, vzor, nazev="{n}", cesta=None, nutne=None):
    """Vzor vstupního bodu. `nutne` jsou slova malými písmeny, z nichž aspoň jedno musí v souboru být, jinak se vzor
    vůbec nezkouší; když chybí, odvodí se z doslovného začátku vzoru. Na velkých repozitářích to šetří minuty."""
    vzor = re.compile(vzor, re.M)
    return typ, frozenset(pripony.split()), vzor, nazev, re.compile(cesta, re.I) if cesta else None, tuple(nutne.split("|")) if nutne else sp.predpony(vzor)


JAVA = ".java .kt .groovy .scala"
COBOL = {".cbl", ".cob", ".cobol", ".pco", ".cpy"}
SQL = ".sql .ddl .pks .pkb .pck .pls .plb .prc .fnc .trg"
VSTUPY = [
    # Java
    V("HTTP", JAVA, r'@(?P<m>Request|Get|Post|Put|Delete|Patch)Mapping\b(?:\s*\(\s*(?:(?:value|path)\s*=\s*)?\{?\s*"(?P<n>[^"]*)")?', "{m} {n}", nutne="mapping"),
    V("HTTP", JAVA, r'@Path\s*\(\s*"(?P<n>[^"]*)"'),
    V("HTTP", JAVA, r'@WebServlet\s*\(\s*(?P<n>[^)]{0,120})\)'),
    V("HTTP", JAVA, r'public\s+\w*Resolution\s+(?P<n>\w+)\s*\(', "{soubor}.{n}", nutne="net.sourceforge.stripes"),  # Stripes; bez importu je to jen metoda, která vrací něco na -Resolution
    V("HTTP", JAVA, r'public\s+(?:ActionForward|ModelAndView)\s+(?P<n>\w+)\s*\(', "{soubor}.{n}", nutne="actionforward|modelandview"),  # Struts 1, starý Spring
    V("HTTP", ".xml", r'<action\b[^>]*?\bpath\s*=\s*"(?P<n>[^"]+)"', "{n}", r"struts-config"),
    V("HTTP", ".xml", r'<action\b[^>]*?\bname\s*=\s*"(?P<n>[^"]+)"', "{n}", r"(?:^|/)struts(?!-config)[^/]*\.xml$"),
    V("HTTP", ".xml", r'<servlet-mapping>[\s\S]{0,400}?<url-pattern>\s*(?P<n>[^<]+?)\s*</', "web.xml {n}", r"web\.xml$"),
    V("start aplikace", ".xml", r'<listener-class>\s*(?P<n>[^<]+?)\s*</', "{n}", r"web\.xml$"),
    V("start aplikace", JAVA, r'@WebListener\b[^;{]*?\bclass\s+(?P<n>\w+)'),
    V("filtr požadavků", JAVA, r'@WebFilter\b[^;{]*?\bclass\s+(?P<n>\w+)'),
    V("filtr požadavků", ".xml", r'<filter-class>\s*(?P<n>[^<]+?)\s*</', "{n}", r"web\.xml$"),
    V("služba SOAP", JAVA, r'@WebMethod\b[^;{]*?\b(?P<n>\w+)\s*\(', "{soubor}.{n}"),
    V("EJB", JAVA, r'@(?P<m>Stateless|Stateful|MessageDriven)\b[^;{]*?\bclass\s+(?P<n>\w+)', "{m} {n}", nutne="@stateless|@stateful|@messagedriven"),
    V("plánovaná úloha", JAVA, r'@(?:Scheduled|Schedule)\s*\((?P<n>[^)]{0,160})\)', "{soubor}: {n}", nutne="@schedule"),
    V("plánovaná úloha", JAVA + " .cs", r'class\s+(?P<n>\w+)[^{;]*(?:\bimplements\b|\bextends\b|:)[^{;]*\b(?:Job|StatefulJob|QuartzJobBean|IJob|TimerTask)\b', nutne="job|timertask"),
    V("dávkový krok", JAVA, r'class\s+(?P<n>\w+)[^{;]*(?:\bimplements\b|\bextends\b)[^{;]*\b(?:AbstractStep|AbstractWrappedBatchStep|Tasklet|ItemReader|ItemStreamReader|ItemProcessor|ItemWriter|ItemStreamWriter)\b', nutne="step|tasklet|itemreader|itemstreamreader|itemprocessor|itemwriter|itemstreamwriter"),  # Kuali, Spring Batch
    V("dávkový krok", JAVA, r'class\s+(?P<n>\w+)[^{;]*\bimplements\s+(?:[\w.<>]+\s*,\s*)*Step\b', nutne="step"),
    V("dávková úloha", ".xml", r'<bean\b[^>]*?\bid="(?P<n>[^"]+)"[^>]*?\bparent="(?P<m>scheduled|unscheduled)JobDescriptor"', "{n} ({m})", nutne="jobdescriptor"),  # Kuali
    V("dávková úloha", ".xml", r'<batch:job\b[^>]*?\bid="(?P<n>[^"]+)"'),  # Spring Batch
    V("služba", ".xml", r'<service\s+name="(?P<n>[^"]+)"', "{n}", r"(?:^|/)servicedef/"),  # OFBiz
    V("HTTP", ".xml", r'<request-map\s+uri="(?P<n>[^"]+)"', "{n}", r"(?:^|/)controller\.xml$"),  # OFBiz
    V("plánovaná úloha", ".xml", r'<JobSandbox\b[^>]*?\bjobName="(?P<n>[^"]+)"'),  # OFBiz
    V("plánovaná úloha", ".xml", r'(?:name="cronExpression"[^>]*?(?:value="|>\s*<value>)|<cron-expression>|<task:scheduled\b[^>]*?cron=")\s*(?P<n>[^"<]+)'),
    V("příjem zpráv", JAVA, r'@(?:JmsListener|KafkaListener|RabbitListener)\s*\((?P<n>[^)]{0,160})\)', "{soubor}: {n}", nutne="listener"),
    V("příjem zpráv", JAVA, r'void\s+(?P<n>onMessage)\s*\(', "{soubor}.{n}", nutne="onmessage"),
    V("program", JAVA, r'public\s+static\s+void\s+main\s*\(', "{soubor}", nutne="main"),
    # .NET
    V("HTTP", ".cs", r'public\s+(?:(?:virtual|override|async|new)\s+)*(?:[\w.]*Task<)?\s*[\w.]*(?:ActionResult|JsonResult|ViewResult|HttpResponseMessage|FileResult|ContentResult)\b(?:<[^>]+>)?>?\s+(?P<n>\w+)\s*\(', "{soubor}.{n}", r"controller"),
    V("HTTP", ".cs", r'public\s+(?!class|static)(?:[\w<>\[\],.?]+)\s+(?P<n>(?:Get|Post|Put|Delete|Patch)\w*)\s*\(', "{soubor}.{n}", r"controller"),
    V("HTTP", ".vb", r'Public\s+(?:Async\s+)?Function\s+(?P<n>\w+)\s*\([^)]*\)\s+As\s+\w*ActionResult', "{soubor}.{n}"),
    V("služba ASMX", ".cs", r'\[WebMethod[^\]]*\]\s*(?:\[[^\]]*\]\s*)*public\s+(?:static\s+)?[\w<>\[\],.\s]+?\s+(?P<n>\w+)\s*\(', "{soubor}.{n}"),
    V("služba ASMX", ".vb", r'<[^>\n]*WebMethod[^>]*>\s*_?\s*(?:<[^>]*>\s*_?\s*)*Public\s+(?:Shared\s+)?(?:Function|Sub)\s+(?P<n>\w+)', "{soubor}.{n}"),
    V("služba WCF", ".cs", r'\[OperationContract[^\]]*\]\s*(?:\[[^\]]*\]\s*)*[\w<>\[\],.\s]+?\s+(?P<n>\w+)\s*\(', "{soubor}.{n}"),
    V("služba WCF", ".vb", r'<OperationContract[^>]*>\s*_?\s*(?:Function|Sub)\s+(?P<n>\w+)', "{soubor}.{n}"),
    V("služba Windows", ".cs", r'class\s+(?P<n>\w+)\s*:\s*(?:[\w.]+\.)?ServiceBase\b'),
    V("služba Windows", ".vb", r'Inherits\s+(?:[\w.]+\.)?ServiceBase\b', "{soubor}"),
    V("okno", ".cs", r'class\s+(?P<n>\w+)\s*:\s*(?:[\w.]+\.)?(?:Form|XtraForm|RibbonForm)\b'),
    V("okno", ".vb", r'Inherits\s+(?:System\.Windows\.Forms\.|DevExpress\.XtraEditors\.)?(?:Form|XtraForm)\b', "{soubor}"),
    V("okno", ".xaml", r'^\s*<Window\b', "{soubor}"),
    V("program", ".cs", r'static\s+(?:async\s+)?(?:void|int|Task(?:<int>)?)\s+Main\s*\(', "{soubor}"),
    V("program", ".vb .bas", r'^\s*(?:Public\s+|Shared\s+|Private\s+)*Sub\s+Main\s*\(', "{soubor}"),
    V("plánovaná úloha", ".cs", r'RecurringJob\.AddOrUpdate[^(]*\(\s*(?P<n>[^,)]{0,80})'),
    V("start aplikace", ".cs .asax", r'void\s+(?P<n>Application_(?:Start|BeginRequest|AuthenticateRequest|Error))\s*\('),
    V("start aplikace", ".vb", r'Sub\s+(?P<n>Application_(?:Start|BeginRequest|AuthenticateRequest|Error))\s*\('),
    # PHP
    V("HTTP", ".php", r'function\s+(?P<n>(?:action|render|handle)[A-Z]\w*)\s*\(', "{soubor}.{n}", r"presenter\.php$"),  # Nette
    V("HTTP", ".php", r'function\s+(?P<n>\w+Action)\s*\(', "{soubor}.{n}", r"controller\.php$"),  # Zend, Symfony
    V("HTTP", ".php", r'Route::(?P<m>get|post|put|delete|patch|any|match|resource)\s*\(\s*[\'"](?P<n>[^\'"]+)', "{m} {n}"),
    V("HTTP", ".php .java", r'(?:@|#\[)Route\(\s*(?:path:\s*)?["\'](?P<n>[^"\']+)'),
    # Python, Ruby, Node, Go
    V("HTTP", ".py", r'@\w+(?:\.\w+)*\.route\(\s*[\'"](?P<n>[^\'"]+)'),
    V("HTTP", ".py", r'\b(?:url|path|re_path)\(\s*r?[\'"](?P<n>[^\'"]*)', "{n}", r"urls\.py$"),
    V("program", ".py", r'^if\s+__name__\s*==\s*[\'"]__main__[\'"]', "{soubor}"),
    V("úloha na pozadí", ".py", r'@(?:\w+\.)?(?:shared_task|periodic_task|task)\b[^\n]*\n(?:@[^\n]*\n)*\s*def\s+(?P<n>\w+)'),
    V("HTTP", ".rb", r'^\s*(?P<m>get|post|put|delete|patch|match|resources?|root)\b\s*\(?\s*:?[\'"]?(?P<n>[\w/:#.\-]+)', "{m} {n}", r"routes[^/]*\.rb$|config/routes/"),
    V("HTTP", ".js .ts .mjs", r'\b(?:app|router|server|api)\.(?P<m>get|post|put|delete|patch|all)\(\s*[\'"`](?P<n>/[^\'"`]*)', "{m} {n}"),
    V("obrazovka", ".jsx .tsx .js .ts", r'<Route\b[^>]*?\bpath\s*=\s*\{?\s*["\'`](?P<n>[^"\'`]+)'),  # React Router
    V("HTTP", ".js .ts .mjs .cjs", r'^export\s+default\s+(?:async\s+)?function\s*\w*\s*\(\s*(?:req|request)\b', "{cesta}", r"(?:^|/)api/"),  # Vercel
    V("HTTP", ".js .ts .mjs", r'^(?:export\s+(?:const|async\s+function|function)\s+handler\b|exports\.handler\s*=)', "{cesta}", r"(?:^|/)netlify/functions/"),
    V("serverová funkce", ".ts .js", r'^\s*(?:Deno\.serve|serve)\s*\(', "{funkce}", r"(?:^|/)supabase/functions/[^/_][^/]*/index\.[jt]s$"),
    V("HTTP", ".go", r'(?:HandleFunc|\.(?:GET|POST|PUT|DELETE|PATCH))\(\s*"(?P<n>/[^"]*)"'),
    # mainframe
    V("dávka JCL", ".jcl .proc .prc .txt", r'^//(?P<n>[A-Z$#@][A-Z0-9$#@]{0,7})\s+JOB\b'),
    V("transakce CICS", ".csd .jcl .txt", r'DEFINE\s+TRANSACTION\s*\(\s*(?P<n>\w+)\s*\)[\s\S]{0,600}?PROGRAM\s*\(\s*(?P<m>\w+)\s*\)', "{n} → {m}"),
    # databáze
    V("databázový trigger", SQL, r'(?i:CREATE\s+(?:OR\s+(?:REPLACE|ALTER)\s+)?(?:(?:NON)?EDITIONABLE\s+)?TRIGGER)\s+(?P<n>[\w.$#\[\]"`]+)', nutne="trigger"),
    V("databázová úloha", SQL, r'(?i:DBMS_SCHEDULER\.CREATE_JOB\s*\([^;]{0,200}?job_name\s*=>\s*|sp_add_job\b[^;]{0,200}?@job_name\s*=\s*N?)\'(?P<n>[^\']+)\''),
    V("databázová úloha", SQL, r'(?i:CREATE\s+EVENT)\s+(?:(?i:IF\s+NOT\s+EXISTS)\s+)?(?P<n>[\w.`]+)', nutne="event"),
    V("databázová úloha", SQL, r'(?i:DBMS_JOB\.SUBMIT)\s*\((?P<n>[^;]{0,80})'),
    # plánovače v souborech
    V("plánovaná úloha", ".yml .yaml", r'^\s*schedule:\s*["\'](?P<n>[^"\']+)["\']', "{soubor}: {n}"),
    V("plánovaná úloha", ".timer", r'^OnCalendar=(?P<n>.+)$', "{soubor}: {n}"),
]
PODLE_PRIPONY = {
    ".aspx": "stránka WebForms", ".ashx": "HTTP", ".asmx": "služba ASMX", ".svc": "služba WCF", ".asp": "stránka ASP",
    ".frm": "okno", ".dfm": "okno", ".srw": "okno", ".scx": "okno", ".fmb": "okno", ".dpr": "program",
    ".dtsx": "ETL balíček", ".rdl": "sestava", ".rdlc": "sestava", ".jrxml": "sestava", ".rpt": "sestava", ".cgi": "skript CGI",
    ".sh": "skript", ".ksh": "skript", ".bat": "skript", ".cmd": "skript", ".ps1": "skript",
}
SMEROVAC = re.compile(r"\b(?:create(?:Browser|Hash|Memory)Router|createRoutesFromElements|useRoutes|new\s+VueRouter|createRouter)\s*\(")
TRASA_V_OBJEKTU = re.compile(r"""\bpath\s*:\s*["'`](?P<n>[^"'`]*)["'`]""")
NEXT_APP = re.compile(r"(?:^|/)app/(?P<t>(?:[^/]+/)*)(?P<d>page|route)\.(?:jsx?|tsx?|mdx)$")
NEXT_PAGES = re.compile(r"(?:^|/)pages/(?P<t>(?:[^/]+/)*[^/]+)\.(?:jsx?|tsx?|mdx)$")
NEXT_METODA = re.compile(r"^export\s+(?:async\s+)?(?:function|const)\s+(?P<m>GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b", re.M)
SERVEROVA_AKCE = re.compile(r"^export\s+(?:async\s+)?(?:function\s+|const\s+)(?P<n>\w+)", re.M)


def zacina_direktivou(text: str, direktiva: str) -> bool:
    """Je direktiva první příkaz souboru? Před ní smějí být jen komentáře a prázdné řádky.
    Schválně bez regulárního výrazu: ten se na souboru s tisíci komentářů (pdf.mjs) zasekl na desítky minut."""
    i, n = 0, len(text)
    while i < n:
        if text[i].isspace():
            i += 1
        elif text.startswith("//", i):
            i = text.find("\n", i) + 1
            if not i:
                return False
        elif text.startswith("/*", i):
            i = text.find("*/", i + 2) + 2
            if i < 2:
                return False
        else:
            break
    return text.startswith((f'"{direktiva}"', f"'{direktiva}'"), i)


def webove_vstupy(cesta: str, text: str, radky, next_js: bool) -> list[list]:
    """Obrazovky a rozhraní moderních webů: trasy v objektu směrovače, Next.js podle souborů, serverové akce."""
    nalez = []
    if SMEROVAC.search(text):  # React Router a Vue Router zapsané jako objekty
        for m in TRASA_V_OBJEKTU.finditer(text):
            nalez.append(["obrazovka", m.group("n") or "/", cesta, radky.cislo(m.start("n")), ""])
    if next_js:
        def adresa(t):
            casti = [c for c in t.strip("/").split("/") if c and not (c.startswith("(") and c.endswith(")")) and not c.startswith("@")]
            return "/" + "/".join(casti)
        m = NEXT_APP.search(cesta)
        if m and "node_modules/" not in cesta:
            if m.group("d") == "page":
                nalez.append(["obrazovka", adresa(m.group("t")), cesta, 1, ""])
            else:
                metody = NEXT_METODA.findall(text) or ["?"]
                nalez.append(["HTTP", f"{' '.join(metody)} {adresa(m.group('t'))}", cesta, radky.cislo(NEXT_METODA.search(text).start()) if NEXT_METODA.search(text) else 1, ""])
        m = NEXT_PAGES.search(cesta)
        if m and not re.search(r"(?:^|/)_(?:app|document|error)$|(?:^|/)_middleware$", m.group("t")):
            t = re.sub(r"(?:^|/)index$", "", m.group("t"))
            nalez.append(["HTTP" if t.startswith("api/") or t == "api" else "obrazovka", "/" + t, cesta, 1, ""])
    if zacina_direktivou(text, "use server"):
        for m in SERVEROVA_AKCE.finditer(text):
            nalez.append(["serverová akce", m.group("n"), cesta, radky.cislo(m.start("n")), ""])
    return nalez


# ---------------------------------------------------------------- rodiny tříd

# Rámce zapojují třídy jménem: z nastavení, z databáze, přes továrnu. Na takový vstupní bod žádná adresa ani anotace
# neukáže, prozradí ho jen to, od čeho třída dědí. Proto se sbírá, kdo od koho dědí, a potomci známých předků se
# přidávají mezi vstupní body. Ostatní početné rodiny otisk jen vypíše; rozhodnout, co je vstupní bod, musí člověk
# (přepínač --rodina).
MODIFIKATORY = r"(?:(?:public|protected|private|internal|abstract|final|static|sealed|non-sealed|strictfp|partial|open|data|readonly|unsafe|new)\s+)*"
TRIDA_JAVA = re.compile(r"^[ \t]*(?:@\w+(?:\([^)\n]*\))?[ \t]+)*(?P<m>" + MODIFIKATORY + r")(?P<d>class|interface|record|enum)\s+(?P<n>[A-Za-z_]\w*)(?P<h>[^{;]{0,600})\{", re.M)
TRIDA_CS = re.compile(r"^[ \t]*(?P<m>" + MODIFIKATORY + r")(?P<d>class|interface|record)\s+(?P<n>[A-Za-z_]\w*)(?P<h>[^{;]{0,600})\{", re.M)
TRIDA_VB = re.compile(r"^[ \t]*(?P<m>(?:\w+[ \t]+)*?)(?P<d>Class|Interface)[ \t]+(?P<n>[A-Za-z_]\w*)[^\n]*\n(?P<h>(?:[ \t]*(?:Inherits|Implements)\b[^\n]*\n){0,6})", re.M | re.I)
TRIDA_PHP = re.compile(r"^[ \t]*(?P<m>(?:(?:abstract|final|readonly)\s+)*)(?P<d>class|interface)\s+(?P<n>[A-Za-z_]\w*)(?P<h>[^{;]{0,600})\{", re.M | re.I)
TRIDA_PY = re.compile(r"^(?P<m>)(?P<d>class)\s+(?P<n>[A-Za-z_]\w*)\s*\((?P<h>[^)]{0,400})\)\s*:", re.M)
JAZYKY_TRID = {".java": TRIDA_JAVA, ".groovy": TRIDA_JAVA, ".kt": TRIDA_JAVA, ".scala": TRIDA_JAVA, ".cs": TRIDA_CS, ".vb": TRIDA_VB,
               ".php": TRIDA_PHP, ".php3": TRIDA_PHP, ".phtml": TRIDA_PHP, ".py": TRIDA_PY}
GENERIKA = re.compile(r"<[^<>]*>")
# předek -> (typ vstupního bodu, odkud ho známe). Jen jména natolik zvláštní, že je nejde splést.
ZNAME_RODINY = {
    "HttpServlet": ("HTTP", "servlet"), "RemoteServiceServlet": ("HTTP", "služba GWT"),
    "ActionSupport": ("HTTP", "akce Struts 2"), "DispatchAction": ("HTTP", "akce Struts 1"), "LookupDispatchAction": ("HTTP", "akce Struts 1"),
    "MappingDispatchAction": ("HTTP", "akce Struts 1"), "SimpleFormController": ("HTTP", "starý Spring MVC"), "MultiActionController": ("HTTP", "starý Spring MVC"),
    "AbstractController": ("HTTP", "kontroler (Symfony, starý Spring MVC)"), "AbstractCommandController": ("HTTP", "starý Spring MVC"),
    "SessionBean": ("EJB", "EJB 2"), "EntityBean": ("EJB", "EJB 2"), "MessageDrivenBean": ("příjem zpráv", "EJB 2"),
    "JFrame": ("okno", "Swing"), "JDialog": ("okno", "Swing"), "JApplet": ("okno", "applet"), "Applet": ("okno", "applet"),
    "QuartzJobBean": ("plánovaná úloha", "Quartz"), "StatefulJob": ("plánovaná úloha", "Quartz"), "TimerTask": ("plánovaná úloha", "časovač"),
    "SvrProcess": ("proces", "Compiere, ADempiere, iDempiere: spouští se z nabídky nebo plánovače podle jména v databázi"),
    "DocAction": ("doklad", "Compiere, ADempiere, iDempiere: doklad se stavy a akcemi"),
    "CalloutEngine": ("obsluha pole", "Compiere, ADempiere, iDempiere: callout zapsaný u sloupce v databázi"),
    "IColumnCallout": ("obsluha pole", "iDempiere: callout"), "ModelValidator": ("validátor modelu", "Compiere, ADempiere, iDempiere"),
    "IHttpHandler": ("HTTP", "obsluha požadavků ASP.NET"), "IHttpModule": ("filtr požadavků", "modul ASP.NET"),
    "BackgroundService": ("úloha na pozadí", ".NET"), "IHostedService": ("úloha na pozadí", ".NET"), "Hub": ("HTTP", "SignalR"),
    "ApiController": ("HTTP", "ASP.NET Web API"), "ServiceBase": ("služba Windows", ".NET"),
    "BaseCommand": ("program", "konzolový příkaz (Django, CodeIgniter)"),
    "Controller": ("HTTP", "kontroler webového rámce"), "BaseController": ("HTTP", "kontroler webového rámce"), "ControllerBase": ("HTTP", "kontroler ASP.NET"),
    "ResourceController": ("HTTP", "kontroler webového rámce"), "APIView": ("HTTP", "Django REST"), "ModelViewSet": ("HTTP", "Django REST"), "ViewSet": ("HTTP", "Django REST"),
}
# od těchhle dědí kdeco, rodina z nich nic neříká
NEJSOU_RODINY = set("Object Exception RuntimeException Throwable Error Serializable Cloneable Comparable Comparator Iterable Iterator Runnable Callable "
                    "AutoCloseable Closeable IDisposable Attribute EventArgs Enum TestCase object ABC Protocol Generic NamedTuple TypedDict "
                    "IEquatable IComparable ICloneable INotifyPropertyChanged IEnumerable IEnumerator Externalizable".split())
# jméno předka, které na vstupní bod vypadá, a jméno, které jím skoro jistě není
VYPADA_JAKO_VSTUP = re.compile(r"(?:Process|Action|Controller|Handler|Job|Task|Form|Servlet|Listener|Command|Callout|Validator|Factory|Step|Window|Dialog|Panel|Page|"
                               r"Report|Import|Export|Loader|Service|Endpoint|Resource|Plugin|Activator|Worker|Consumer|Receiver|Processor|Scheduler|Trigger|Screen|View|"
                               r"Presenter|Wizard|Batch|Rule|Workflow|Operation|Module|Hook|Interceptor|Filter)(?:Base|Impl|Support|Adapter)?$")
PREDEK_BEZ_VYZNAMU = re.compile(r"(?:Exception|Error|ResourceBundle|Comparator|Serializer|Converter|Mapper|Dto|DTO|Entity|Bean|Model|Exception_)$")
RODINA_OD = 5      # od kolika potomků stojí rodina za zmínku
RODIN_V_SOUHRNU = 25


# Stejné jméno třídy bývá v repozitáři víckrát (Config v knihovně a Config mezi kontrolery). Aby se rodiny nepletly,
# pamatuje si otisk u každé třídy balík a u každého předka, kterou třídu soubor myslí, pokud to říká výslovně (import, use).
S_BALIKY = {".java", ".kt", ".groovy", ".cs", ".php", ".php3", ".phtml"}
PHP = {".php", ".php3", ".phtml"}
BALIK_JAVA = re.compile(r"^[ \t]*package\s+([\w.]+)", re.M)
BALIK_CS = re.compile(r"^[ \t]*namespace\s+([\w.]+)", re.M)
BALIK_PHP = re.compile(r"^[ \t]*namespace\s+([\w\\]+)\s*[;{]", re.M | re.I)
IMPORT_JAVA = re.compile(r"^[ \t]*import\s+([\w.]+?)(?:\s+as\s+(\w+))?[ \t]*;?[ \t]*(?://[^\r\n]*)?\r?$", re.M)  # bez „static“ a bez hvězdičky
IMPORT_CS = re.compile(r"^[ \t]*using\s+(\w+)\s*=\s*([\w.]+)\s*;", re.M)
HROMADNY_JAVA = re.compile(r"^[ \t]*import\s+([\w.]+)\.\*", re.M)          # import a.b.*;
HROMADNY_CS = re.compile(r"^[ \t]*(?:global\s+)?using\s+([\w.]+)\s*;", re.M)  # using A.B;
IMPORT_PHP = re.compile(r"^[ \t]*use\s+(?!function\b|const\b)\\?([\w\\]+?)(?:\s+as\s+(\w+))?\s*;", re.M | re.I)
IMPORT_PHP_SKUPINA = re.compile(r"^[ \t]*use\s+(?!function\b|const\b)\\?([\w\\]+)\\\{([^}]+)\}\s*;", re.M | re.I)


def baliky_a_importy(ext: str, text: str, do: int) -> tuple[list[tuple[int, str]], dict[str, str], list[str]]:
    """([(pozice, balík)], {jméno v souboru: plné jméno třídy}, [balíky dovezené celé]) z části souboru před první
    deklarací třídy. Jména jsou s tečkami i v PHP. Kde to jazyk neumožňuje poznat (Python, Scala, VB), je vše prázdné."""
    if ext not in S_BALIKY:
        return [], {}, []
    hlava, importy, hromadne = text[:do], {}, []
    if ext in PHP:
        mista = [(m.start(), m.group(1).strip("\\").replace("\\", ".")) for m in BALIK_PHP.finditer(text)]
        for m in IMPORT_PHP.finditer(hlava):
            plne = m.group(1).replace("\\", ".")
            importy[m.group(2) or plne.rsplit(".", 1)[-1]] = plne
        for m in IMPORT_PHP_SKUPINA.finditer(hlava):
            for cast in m.group(2).split(","):  # use A\B\{C, D as E};
                casti = re.split(r"\s+as\s+", cast.strip(), maxsplit=1, flags=re.I)
                if re.fullmatch(r"[\w\\]+", casti[0].strip()):
                    plne = (m.group(1) + "\\" + casti[0].strip()).replace("\\", ".")
                    importy[casti[1].strip() if len(casti) > 1 else plne.rsplit(".", 1)[-1]] = plne
    elif ext == ".cs":
        mista = [(m.start(), m.group(1)) for m in BALIK_CS.finditer(text)]
        importy = {m.group(1): m.group(2) for m in IMPORT_CS.finditer(hlava)}
        hromadne = HROMADNY_CS.findall(hlava)
    else:
        mista = [(m.start(), m.group(1)) for m in BALIK_JAVA.finditer(hlava)][:1]
        for m in IMPORT_JAVA.finditer(hlava):
            importy[m.group(2) or m.group(1).rsplit(".", 1)[-1]] = m.group(1)
        hromadne = HROMADNY_JAVA.findall(hlava)
    return mista, importy, list(dict.fromkeys(hromadne))


def koho_mysli(zapis: str, ext: str, balik: str, importy: dict[str, str]) -> tuple[str, str]:
    """(jméno předka bez balíku, plné jméno třídy, kterou soubor myslí, nebo prázdno, když to z textu není jisté)."""
    cisty = zapis.replace("\\", ".")
    if ext not in S_BALIKY:  # balíky tu otisk nezná, takže nesmí tvrdit, že jde o jinou třídu
        return cisty.rsplit(".", 1)[-1], ""
    if cisty.startswith("."):  # PHP: jméno zapsané od kořene
        return cisty.rsplit(".", 1)[-1], cisty.lstrip(".")
    if "." in cisty:
        prvni = cisty.split(".", 1)[0]
        if ext in PHP:  # use A\B; … extends B\C; bez use je první část podřízený jmenný prostor
            return cisty.rsplit(".", 1)[-1], importy[prvni] + cisty[len(prvni):] if prvni in importy else (balik + "." if balik else "") + cisty
        # org.firma.Trida je jméno s balíkem; „Vnejsi.Vnitrni“ jisté není a v C# velkým písmenem začíná obojí
        return cisty.rsplit(".", 1)[-1], cisty if ext != ".cs" and cisty[:1].islower() else ""
    if cisty in importy:  # i přejmenovaný import: use A\B\C as D
        return importy[cisty].rsplit(".", 1)[-1], importy[cisty]
    if ext in PHP:  # bez use je to v PHP vždycky třída téhož jmenného prostoru
        return cisty, (balik + "." if balik else "") + cisty
    return cisty, ""


def tridy_v_souboru(ext: str, text: str, radky) -> list[list]:
    """[[jméno, řádek, druh, je abstraktní, [předci], balík, [koho se předkem myslí], [balíky dovezené celé]]] pro třídy
    a rozhraní deklarované v souboru. Jen podle textu hlavičky; poslední tři položky slouží k rozlišení stejnojmenných
    tříd. Třída bez předka do rodin nevstupuje, ale v seznamu je také: jinak by se nevědělo, že jméno v repozitáři
    existuje ještě jednou."""
    vzor = JAZYKY_TRID.get(ext)
    if vzor is None or ("class" not in text and "interface" not in text and "Class" not in text):
        return []
    nalez, mista, importy, hromadne = [], None, {}, []
    for m in vzor.finditer(text):
        hlavicka, druh = m.group("h") or "", m.group("d").lower()
        if ext == ".py":
            predci = [x.strip() for x in hlavicka.split(",") if "=" not in x]
        elif ext == ".vb":
            predci = [x.strip() for cast in re.findall(r"(?:Inherits|Implements)\s+([^\n]+)", hlavicka, re.I) for x in cast.split(",")]
        else:
            for _ in range(4):  # Map<String, List<X>> -> Map
                hlavicka = GENERIKA.sub("", hlavicka)
            if ext in (".cs", ".kt"):
                for _ in range(3):  # parametry konstruktoru v hlavičce: class A(val x: Int) : B(x)
                    hlavicka = re.sub(r"\([^()]*\)", "", hlavicka)
                hlavicka = re.split(r"\bwhere\b", hlavicka)[0]
                predci = [x.strip() for x in hlavicka.split(":", 1)[1].split(",")] if ":" in hlavicka else []
            else:
                predci = [x.strip() for cast in re.findall(r"\b(?:extends|implements|with)\s+([\w.\\\s,]+?)(?=\bextends\b|\bimplements\b|\bwith\b|\bpermits\b|$)", hlavicka)
                          for x in cast.split(",")]
        predci = [x for x in predci if re.fullmatch(r"[\w.\\]+", x or "")]
        if predci or druh != "class" or ext in S_BALIKY:
            if mista is None:
                mista, importy, hromadne = baliky_a_importy(ext, text, m.start())
            balik = next((b for kde, b in reversed(mista) if kde < m.start()), "")
            mysleni = [koho_mysli(x, ext, balik, importy) for x in predci]
            nalez.append([m.group("n"), radky.cislo(m.start("n")), "rozhraní" if druh == "interface" else "třída", bool(re.search(r"abstract|mustinherit", m.group("m") or "", re.I)),
                          [j for j, _ in mysleni], balik, [k for _, k in mysleni], hromadne])
    return nalez


def strom_dedicnosti(tridy: dict[str, list]) -> tuple[dict[str, list], dict[str, set]]:
    """(předek -> [(soubor, třída)], jméno třídy -> balíky, ve kterých v repozitáři je)"""
    podle_predka, baliky = defaultdict(list), defaultdict(set)
    for cesta, seznam in tridy.items():
        for trida in seznam:
            baliky[trida[0]].add(trida[5] if len(trida) > 5 else "")
            for p in trida[4]:
                podle_predka[p].append((cesta, trida))
    return podle_predka, baliky


def dedi_od(cesta_ditete: str, dite: list, rodic: list, baliky: dict[str, set]) -> bool:
    """Myslí třída `dite` svým předkem právě třídu `rodic`, nebo jinou třídu téhož jména?
    Zamítá jen tehdy, když to z textu plyne: dítě importuje jinou třídu, nebo má stejnojmennou ve vlastním balíku."""
    jmeno, balik = rodic[0], rodic[5] if len(rodic) > 5 else ""
    mysli = next((k for p, k in zip(dite[4], dite[6]) if p == jmeno and k), "") if len(dite) > 6 else ""
    if mysli:
        if mysli == (f"{balik}.{jmeno}" if balik else jmeno):
            return True
        # import balik.Vnejsi.Vnitrni míří na třídu vnořenou v jiné; soubor s ní má týž balík
        vnorena = sp.pripona(cesta_ditete) not in PHP and bool(balik) and mysli.startswith(balik + ".") and mysli[len(balik) + 1:][:1].isupper()
        return vnorena and mysli.endswith("." + jmeno)
    stejnojmenne = baliky.get(jmeno, ())
    if len(stejnojmenne) <= 1:
        return True
    # Jméno je v repozitáři víckrát. Jazyk hledá nejdřív ve vlastním balíku (C# i v nadřazených jmenných prostorech),
    # potom v balících dovezených celých; kde z toho nic neplyne, zůstává třída v obou rodinách.
    okoli = [dite[5] if len(dite) > 5 else ""]
    while sp.pripona(cesta_ditete) == ".cs" and "." in okoli[-1]:
        okoli.append(okoli[-1].rsplit(".", 1)[0])
    for misto in okoli:
        if misto in stejnojmenne:
            return misto == balik
    dovezene = [h for h in (dite[7] if len(dite) > 7 else ()) if h in stejnojmenne]
    return balik in dovezene if dovezene else True


def potomci(podle_predka: dict[str, list], baliky: dict[str, set], predek: str, podle_jmena: bool = False) -> list[tuple[str, list]]:
    """Všichni přímí i nepřímí potomci předka. Předek je jméno bez balíku. Když třída toho jména v repozitáři je, patří
    do rodiny jen ti, kdo myslí právě ji, a ne jinou třídu stejného jména (Doc aplikace a javax.print.Doc). Když v něm
    není, nebo s `podle_jmena` (rámce známé jménem), bere se každý, kdo od toho jména dědí. O patro níž se kontroluje vždy."""
    nalez, fronta, cela_jmena = {}, [], set()
    koreny = [] if podle_jmena else [[predek, 0, "", False, [], b] for b in baliky.get(predek, ())]

    def pridej(cesta: str, trida: list) -> None:
        klic = (cesta, trida[0], trida[1])
        if klic not in nalez:
            nalez[klic] = (cesta, trida)
            fronta.append(trida)

    for cesta, trida in podle_predka.get(predek, ()):
        if not koreny or any(dedi_od(cesta, trida, k, baliky) for k in koreny):
            pridej(cesta, trida)
    while fronta:
        rodic = fronta.pop()
        if rodic[0] in cela_jmena:
            continue
        vsichni = True
        for cesta, trida in podle_predka.get(rodic[0], ()):
            if (cesta, trida[0], trida[1]) in nalez:
                continue
            if dedi_od(cesta, trida, rodic, baliky):
                pridej(cesta, trida)
            else:
                vsichni = False
        if vsichni:  # kdo od toho jména dědí, už je v rodině celý; další třídu téhož jména není třeba procházet
            cela_jmena.add(rodic[0])
    return sorted(nalez.values(), key=lambda x: (x[0], x[1][1]))


def plne_jmeno(podle_predka: dict[str, list], predek: str) -> str:
    """Jméno předka i s balíkem, jak ho potomci nejčastěji importují. U předka mimo repozitář napoví, z jakého je rámce."""
    cetnost = Counter(k for _, tr in podle_predka.get(predek, ()) if len(tr) > 6 for p, k in zip(tr[4], tr[6]) if p == predek and k)
    return cetnost.most_common(1)[0][0] if cetnost else ""


Z_RODINY = "potomek třídy "  # začátek poznámky u bodu přidaného podle dědičnosti; podle něj se při novém výběru rodin pozná a vymění


def pridej_rodiny(vstupy: list[list], tridy: dict[str, list], mimo_rodiny: set[str], vybrane: dict[str, str]) -> tuple[list[list], list[dict]]:
    """Přidá mezi vstupní body potomky známých a uživatelem vybraných předků a vrátí i přehled ostatních početných rodin.
    `vybrane` je {předek: typ vstupního bodu} z rodiny.csv; má přednost před vestavěným seznamem, prázdný typ rodinu vypíná."""
    vstupy = [v for v in vstupy if not v[4].startswith(Z_RODINY)]
    if not tridy:
        return vstupy, []
    strom, baliky = strom_dedicnosti(tridy)
    kde_vsude = defaultdict(list)  # jméno -> [(soubor, balík)]; stejné jméno může být v repozitáři víckrát
    for c, seznam in tridy.items():
        for tr in seznam:
            kde_vsude[tr[0]].append((c, tr[5] if len(tr) > 5 else ""))

    def kde_je(predek: str) -> str:
        """Soubor s definicí předka; ze stejnojmenných ten, kterého potomci nejčastěji importují."""
        plne = plne_jmeno(strom, predek)
        return next((c for c, b in kde_vsude.get(predek, ()) if plne and plne == (f"{b}.{predek}" if b else predek)), kde_vsude[predek][0][0] if predek in kde_vsude else "")

    predci_tridy = {tr[0]: tr[4] for seznam in tridy.values() for tr in seznam}
    uz_bodem = defaultdict(set)
    for v in vstupy:
        uz_bodem[v[2]].add(v[0])
    pouzite = {**{p: (typ, "známý rámec: " + odkud) for p, (typ, odkud) in ZNAME_RODINY.items()},
               **{p: (typ, "vybráno přes --rodina") for p, typ in vybrane.items() if typ}}
    vypnute = {p for p, typ in vybrane.items() if not typ}
    clenove = {p: [(c, tr) for c, tr in potomci(strom, baliky, p, p in ZNAME_RODINY) if tr[2] == "třída" and not tr[3] and c not in mimo_rodiny]
               for p in strom if p not in NEJSOU_RODINY and not PREDEK_BEZ_VYZNAMU.search(p)}
    prehled, pridane_tridy = [], set()
    for predek in sorted((p for p in clenove if p in pouzite and p not in vypnute and clenove[p]), key=lambda p: (p not in vybrane, p)):
        typ, odkud = pouzite[predek]
        novych = 0
        for c, tr in clenove[predek]:
            if typ in uz_bodem[c] or (c, tr[0]) in pridane_tridy:
                continue
            pridane_tridy.add((c, tr[0]))
            vstupy.append([typ, tr[0], c, tr[1], Z_RODINY + predek])
            novych += 1
        prehled.append({"predek": predek, "potomku": len(clenove[predek]), "typ": typ, "odkud": odkud, "pridano": novych,
                        "definice": kde_je(predek), "plne": plne_jmeno(strom, predek), "priklad": clenove[predek][0][0], "spolu": [], "nejspis": True})
    bodem = {c for c, typy in uz_bodem.items() if typy} | {c for c, _ in pridane_tridy}
    # Ostatní rodiny: bez těch, jejichž členové už vstupními body jsou (předek SvrProcess má stejné potomky jako SvrProcess sám),
    # a předci se stejnými potomky na jednom řádku. Napřed ty, jejichž jméno na vstupní bod vypadá.
    podle_clenu = defaultdict(list)
    for predek, seznam in clenove.items():
        if predek in pouzite and predek not in vypnute:
            continue
        if len(seznam) >= RODINA_OD and sum(1 for c, _ in seznam if c in bodem) < 0.8 * len(seznam):
            podle_clenu[frozenset((c, tr[0]) for c, tr in seznam)].append(predek)
    for skupina in podle_clenu.values():
        skupina.sort(key=lambda p: (not VYPADA_JAKO_VSTUP.search(p), len(predci_tridy.get(p, [])), p))
        predek = skupina[0]
        prehled.append({"predek": predek, "potomku": len(clenove[predek]), "typ": "", "odkud": "vypnuto přes --rodina" if predek in vypnute else "", "pridano": 0,
                        "definice": kde_je(predek), "plne": plne_jmeno(strom, predek), "priklad": clenove[predek][0][0], "spolu": skupina[1:],
                        "nejspis": bool(VYPADA_JAKO_VSTUP.search(predek))})
    jmena = {r["predek"] for r in prehled}
    for r in prehled:  # rodina uvnitř větší rodiny
        fronta, videne, r["pod"] = list(predci_tridy.get(r["predek"], [])), {r["predek"]}, ""
        while fronta and not r["pod"]:
            x = fronta.pop(0)
            if x in videne:
                continue
            videne.add(x)
            if x in jmena:
                r["pod"] = x
            else:
                fronta += predci_tridy.get(x, [])
    prehled.sort(key=lambda r: (not r["typ"], not r["nejspis"], -r["potomku"], r["predek"]))
    return vstupy, prehled


CRON = re.compile(r"^\s*(?P<n>(?:[\d*/,\-]+\s+){5}\S.*)$", re.M)
CRON_SOUBOR = re.compile(r"(?:^|/)(?:crontab|cron(?:\.d/|[^/]*$))|\.cron(?:tab)?$", re.I)
OBSLUHA = re.compile(
    r"void\s+\w+_\w+\s*\(\s*object\b|^\s*(?:Private|Protected|Public)\s+Sub\s+\w+_\w+\s*\(|^procedure\s+T\w+\.\w+\(Sender", re.M | re.I)

# ---------------------------------------------------------------- data

_ID = r"(?P<t>(?:[\[\"`]?[A-Za-z_][\w$#]*[\]\"`]?\.){0,3}[\[\"`]?[A-Za-z_][\w$#]*[\]\"`]?)"
ZAPIS = re.compile(r"\b(?:INSERT\s+INTO|DELETE\s+FROM|MERGE\s+INTO|TRUNCATE\s+TABLE)\s+" + _ID, re.I)
UPDATE = re.compile(r"\bUPDATE\s+" + _ID + r"(?:\s+(?:AS\s+)?\w+)?\s+SET\b", re.I)
CTENI = re.compile(r"(?P<pred>\b(?:EXTRACT|TRIM|SUBSTRING)\s*\([^()]{0,40}|\bFETCH\s+(?:NEXT\s+)?)?\b(?:FROM|JOIN)\s+" + _ID, re.I)
# starý zápis spojení: FROM A, B b, C AS c
DALSI_TABULKA = re.compile(r"(?:\s+(?:AS\s+)?(?!(?:WHERE|ORDER|GROUP|JOIN|LEFT|RIGHT|INNER|OUTER|FULL|CROSS|ON|UNION|HAVING|SET|VALUES|WITH)\b)[A-Za-z_]\w*)?\s*,\s*" + _ID, re.I)
SELECT = re.compile(r"\b(?:SELECT|DELETE)\b", re.I)
CTE = re.compile(r"\b(\w+)\s+AS\s*\(\s*SELECT\b", re.I)
OBJEKT = re.compile(
    r"\bCREATE\s+(?:OR\s+(?:REPLACE|ALTER)\s+)?(?:(?:NON)?EDITIONABLE\s+)?(?:GLOBAL\s+TEMPORARY\s+|PUBLIC\s+|FORCE\s+|MATERIALIZED\s+|UNIQUE\s+)*"
    r"(?P<d>TABLE|VIEW|PROCEDURE|PROC|FUNCTION|PACKAGE\s+BODY|PACKAGE|TRIGGER|SEQUENCE|SYNONYM|DATABASE\s+LINK)\s+(?:IF\s+NOT\s+EXISTS\s+)?" + _ID, re.I)
DOTAZ_KLIENTA = re.compile(r"""\.from\(\s*["'`](?P<t>\w+)["'`]\s*\)\s*\.\s*(?P<o>select|insert|update|upsert|delete)\b""")
RPC = re.compile(r"""\.rpc\(\s*["'`](?P<n>\w+)""")
POLITIKA = re.compile(r"""\bCREATE\s+POLICY\s+["'`]?(?P<n>[^"'`\n]+?)["'`]?\s+ON\s+(?P<t>[\w."]+)""", re.I)
MAPOVANI = [
    re.compile(r'@Table\s*\([^)]*?\bname\s*=\s*"(?P<t>[^"]+)"'),
    re.compile(r'\[Table\s*\(\s*(?:Name\s*=\s*)?"(?P<t>[^"]+)"'), re.compile(r'\.ToTable\s*\(\s*"(?P<t>[^"]+)"'),
    re.compile(r'<class\b[^>]*?\btable\s*=\s*"(?P<t>[^"]+)"'), re.compile(r'<Table\s+Name\s*=\s*"(?P<t>[^"]+)"'),
    re.compile(r'DbSet<(?P<t>\w+)>'),
]
NEJSOU_TABULKY = set(
    "the a an this that these those it its your our their his her my each all any one which where select values set on in and or "
    "to with as is are was be by for of dual inserted deleted table left right inner outer cross lateral unnest new old current file "
    "list database user users_input request response server client source target input output string stdin memory scratch here there "
    "cache disk top bottom begin end if else then not null now import export default".split())
SYSTEMOVE = re.compile(r"^[\[\"`]?(?:sysibm|syscat|sys|information_schema|pg_catalog|sysdummy1|sysobjects|all_\w+|user_\w+|dba_\w+)\b", re.I)
VOLANI_PROCEDUR = [
    re.compile(r"\{\s*(?:\?\s*=\s*)?call\s+(?P<p>[\w.$\[\]]+)", re.I),
    re.compile(r'(?:Sql|Oracle|OleDb|Odbc|Db2)Command\s*\(\s*"(?P<p>[\w.\[\]]+)"'),
    re.compile(r'CommandText\s*=\s*"(?P<p>[\w.\[\]]+)"'), re.compile(r"<CommandText>\s*(?P<p>[\w.\[\]]+)\s*</CommandText>"),
    re.compile(r"\bEXEC(?:UTE)?\s+(?:@\w+\s*=\s*)?(?P<p>(?:\[?\w+\]?\.)*\[?\w+\]?)", re.I),
]
PROCEDURY_SITA = [("call",), ("command",), None, None, None]
PROCEDURY_SITA = [s or sp.predpony(v) for s, v in zip(PROCEDURY_SITA, VOLANI_PROCEDUR)]
MAPOVANI_SITA = [sp.predpony(v) for v in MAPOVANI]
SLOVA_DOTAZU = ("select", "insert", "update", "delete", "merge", "truncate", "create")
NEJSOU_PROCEDURY = set("sql cics dli pgm proc immediate sp_executesql as the on to in sp_rename sp_addextendedproperty a and or function procedure "
                       "permission permissions command commands query if for this with sp_configure reconfigure sp_dbcmptlevel sp_fulltext_database "
                       "sp_add_job sp_add_jobstep sp_add_schedule sp_attach_schedule sp_add_jobserver sp_add_jobschedule sp_send_dbmail "
                       "sp_xml_preparedocument sp_xml_removedocument sp_addlinkedserver sp_addlinkedsrvlogin xp_cmdshell".split())
VESTAVENE = re.compile(r"^(?:IEF|IEB|IEH|IDCAMS|SORT|DFSORT|ICE|IKJ|DFH|DSN|SDSF|FTP$|CEE|MQ|CMQ|SQLCA|SQLDA|DFS|CBLTDLI|AIBTDLI|ISRUPC|IRX|AMA|BPX|ADR|GIM|HEW|ASMA|IGY|REXX|XMLG|ILBO|COBDATFT)", re.I)

# ---------------------------------------------------------------- napojení

NAPOJENI = [
    ("web adresa", re.compile(r"\b(?P<c>https?://[A-Za-z0-9][A-Za-z0-9.\-]+(?::\d+)?)")),
    ("databáze v paměti", re.compile(r"<(?P<c>jdbc:embedded-database)\b")),
    ("databáze", re.compile(r"\b(?P<c>jdbc:(?!embedded|script|initialize)[a-z0-9]+(?::[a-z0-9]+)*:[^\s\"'<>;?]{0,80})", re.I)),
    ("databáze", re.compile(r"\b(?:Data Source|Server)\s*=\s*(?!ReleaseSQLServer)(?P<c>[^;\"'<>\n={}]{2,60})\s*;", re.I)),
    ("databáze", re.compile(r"\b(?P<c>(?:mysql|pgsql|oci|sqlsrv|dblib|odbc|informix|ibm|firebird):(?:host|server|dbname)=[^;\"'\s]+)", re.I)),
    ("databáze", re.compile(r"\b(?P<c>(?:mysqli?|pg|oci|mssql|sqlsrv|odbc|ibase|ifx)_p?connect)\s*\(")),
    ("databáze (adresa je na aplikačním serveru)", re.compile(r"\b(?P<c>(?:java:(?:comp/env/)?)?jdbc/(?![\w.\-]+\.(?:xsd|dtd)\b)[\w/.\-]+)")),
    ("služba podle adresy", re.compile(r"\b(?P<c>(?:mongodb(?:\+srv)?|redis|amqps?|ldaps?|ftps?|sftp|net\.tcp|net\.msmq|smtp)://[^\s\"'<>/@]+)", re.I)),
    ("fronta zpráv", re.compile(r"\b(?P<c>MQQueueManager|com\.ibm\.mq|javax\.jms|jakarta\.jms|System\.Messaging|RabbitMQ|org\.apache\.kafka|ActiveMQ|TIBCO|CALL\s+['\"]MQ(?:OPEN|PUT1?|GET|CONN)['\"])")),
    ("přenos souborů", re.compile(r"\b(?P<c>FTPClient|FtpWebRequest|JSch|SftpClient|WinSCP|EXEC\s+PGM=FTP|UTL_FILE|BULK\s+INSERT|sqlldr)\b")),
    ("sdílená složka", re.compile(r"(?<!\\)(?:\\\\)(?P<c>[A-Za-z][\w.\-]{2,60}\\[A-Za-z][\w$.\-]{1,60})")),
    ("sdílená složka", re.compile(r"(?<!\\)(?:\\\\\\\\)(?P<c>[A-Za-z][\w.\-]{2,60}\\\\[A-Za-z][\w$.\-]{1,60})")),
    ("e-mail", re.compile(r"\b(?P<c>SmtpClient|javax\.mail|jakarta\.mail|JavaMailSender|CDO\.Message|PHPMailer|smtplib|Net::SMTP|UTL_SMTP|xp_sendmail|sp_send_dbmail)\b")),
    ("adresář uživatelů", re.compile(r"\b(?P<c>DirectoryEntry|DirectorySearcher|InitialDirContext|LdapTemplate|LdapContext|ldap_connect|PrincipalContext|ActiveDirectoryMembershipProvider)\b")),
    ("webová služba (SOAP)", re.compile(r"\b(?P<c>SoapClient|SoapHttpClientProtocol|WebServiceTemplate|basicHttpBinding|wsHttpBinding|MSXML2\.(?:Server)?XMLHTTP|JaxWsProxyFactoryBean|UTL_HTTP)\b")),
    ("SAP", re.compile(r"\b(?P<c>com\.sap\.(?:conn|mw)|SAP\.Middleware|BAPI_\w+|RFC_READ_TABLE)\b")),
    ("tisk a sestavy", re.compile(r"\b(?P<c>CrystalDecisions|JasperFillManager|ReportViewer|com\.lowagie|iTextSharp|FPDF|TCPDF|PrintDocument)\b")),
    ("Office a COM", re.compile(r"\b(?P<c>CreateObject\(\s*\"[^\"]+\"\)?|Microsoft\.Office\.Interop\.\w+|org\.apache\.poi)")),
    ("spouští jiný program", re.compile(r"\b(?P<c>Process\.Start|Runtime\.getRuntime\(\)\.exec|ProcessBuilder|xp_cmdshell|WScript\.Shell|shell_exec|proc_open)\b")),
    ("propojení databází", re.compile(r"\b(?P<c>OPENQUERY|OPENROWSET|sp_addlinkedserver|CREATE\s+(?:PUBLIC\s+)?DATABASE\s+LINK\s+\S+)", re.I)),
]
# Síta: slova malými písmeny, z nichž aspoň jedno musí v souboru být, jinak se vzor nezkouší. None = odvodit ze začátku vzoru.
NAPOJENI_NUTNE = {
    1: ("jdbc:embedded-database",), 4: ("host=", "server=", "dbname="), 5: ("connect",), 6: ("jdbc/",),
    8: ("mqqueuemanager", "com.ibm.mq", "javax.jms", "jakarta.jms", "system.messaging", "rabbitmq", "org.apache.kafka", "activemq", "tibco", "mqopen", "mqput", "mqget", "mqconn"),
    9: ("ftpclient", "ftpwebrequest", "jsch", "sftpclient", "winscp", "pgm=ftp", "utl_file", "bulk", "sqlldr"),
    10: ("\\\\",), 11: ("\\\\",), 19: ("openquery", "openrowset", "sp_addlinkedserver", "link"),
}
NAPOJENI_SITA = [NAPOJENI_NUTNE.get(i) or sp.predpony(v) for i, (_, v) in enumerate(NAPOJENI)]
# adresy schémat, licencí a dokumentace nejsou napojení
NEJSOU_NAPOJENI = re.compile(
    r"//(?:[\w\-]+\.)*(?:w3\.org|xmlsoap\.org|openxmlformats\.org|schemas\.microsoft\.com|java\.sun\.com|jcp\.org|jakarta\.ee|"
    r"springframework\.org|apache\.org|mybatis\.org|hibernate\.org|jboss\.org|jboss\.com|tempuri\.org|example\.(?:com|org|net)|"
    r"opensource\.org|gnu\.org|github\.com|githubusercontent\.com|(?:go|msdn|docs|learn|support|technet)\.microsoft\.com|stackoverflow\.com|"
    r"nuget\.org|getbootstrap\.com|jquery\.(?:com|org)|json-schema\.org|schemastore\.org|adobe\.com|purl\.org|creativecommons\.org|"
    r"sourceforge\.net|omg\.org|oasis-open\.org|wikipedia\.org|ietf\.org|mozilla\.org|jquery\.org|modernizr\.com|npmjs\.(?:com|org)|"
    r"codehaus\.org|eclipse\.org|xmlns\.oracle\.com|aka\.ms|goo\.gl|bit\.ly|kubernetes\.io|k8s\.io|spring\.io|github\.io|"
    r"readthedocs\.(?:io|org)|maven\.org|datacontract\.org|localhost|127\.0\.0\.1)(?::\d+)?$|"
    r"//(?:schemas?|docs?|blog|wiki|man)\.", re.I)
SESTAVENI = re.compile(
    r"^\.github/|(?:^|/)\.kube/|(?:^|/)(?:pom\.xml|build\.xml|build\.gradle|package(?:-lock)?\.json|composer\.(?:json|lock)|renovate\.json|"
    r"launchsettings\.json|packages\.config|bower\.json)$|\.(?:sln|csproj|vbproj|dproj)$", re.I)
DYNAMICKE = [
    ("COBOL: program podle proměnné", frozenset(COBOL), re.compile(r"\bCALL\s+(?P<c>[A-Z]\w*-[\w\-]+)|EXEC\s+CICS\s+(?:XCTL|LINK)\b[^.]*?PROGRAM\s*\(\s*(?!['\"])(?P<d>[\w\-]+)", re.I)),
    ("reflexe a vytváření podle jména", frozenset(".java .kt .groovy .cs .vb".split()), re.compile(r"(?P<c>Class\.forName|\.getBean|Activator\.CreateInstance|Type\.GetType|Assembly\.Load\w*|InitialContext\(\)\.lookup|\.getDeclaredMethod|GetMethod)\s*\(")),
    ("volání podle proměnné", frozenset(".php .php3 .phtml".split()), re.compile(r"(?P<c>call_user_func(?:_array)?\s*\(|new\s+\$\w+|\$\w+->\$\w+\s*\(|\beval\s*\(|(?:include|require)(?:_once)?[\s(]+\$\w+)")),
    ("dotaz skládaný za běhu", frozenset(SQL.split()), re.compile(r"(?P<c>EXECUTE\s+IMMEDIATE|sp_executesql|DBMS_SQL\.PARSE|EXEC(?:UTE)?\s*\(\s*@\w+)", re.I)),
]

DYNAMICKE_SITA = [sp.predpony(v) for _, _, v in DYNAMICKE]

PODMINKY = re.compile(r"\b(?:if|elseif|elsif|elif|else if|case|when|switch|evaluate|iif|decode)\b", re.I)
OBCHODNI = re.compile(
    r"cen[ayu]|castk|částk|sazb|slev|uctov|účtov|faktur|splatn|urok|úrok|zustat|zůstat|provi[zs]|pojist|smlouv|smluv|limit|stav\b|"
    r"platn|poplat|dan[eě]|dph|mzd|rabat|marz|marž|kurz|zaokr|penal|pokut|"
    r"price|amount|rate\b|discount|invoice|due.?date|interest|balance|commission|premium|contract|status|valid|fee\b|tax|vat\b|"
    r"salary|credit|debit|round|total|quantity|expir|eligib|approv", re.I)

PODMINKY_MALE, OBCHODNI_MALE = re.compile(PODMINKY.pattern), re.compile(OBCHODNI.pattern)
# stránka, která sahá na soubor podle toho, co přišlo v požadavku: bezpečnostní podezření k ověření, ne nález
STRANKY_S_PARAMETRY = {".jsp", ".jspx", ".jspf", ".asp", ".aspx", ".ashx", ".php", ".php3", ".phtml", ".cgi"}
PARAMETR_POZADAVKU = re.compile(r"request\.getParameter\s*\(|Request\.(?:QueryString|Form|Params)\b|Request\s*\(\s*\"|Request\[\s*\"")
PRACE_SE_SOUBOREM = re.compile(
    r"new\s+(?:java\.io\.)?(?:File|FileInputStream|FileReader|FileOutputStream|FileWriter|RandomAccessFile)\s*\(|\bFiles\.(?:read\w*|write\w*|new\w+|copy|delete\w*)\s*\(|"
    r"getResourceAsStream\s*\(|\bFile\.(?:Open\w*|Read\w*|Write\w*|Delete|Copy|Move)\s*\(|\.(?:TransmitFile|WriteFile)\s*\(|FileSystemObject|ADODB\.Stream")
SOUBOR_Z_POZADAVKU_PHP = re.compile(
    r"\b(?:fopen|readfile|file_get_contents|file_put_contents|unlink|file|include|require|include_once|require_once)\b\s*\(?[^;\n]{0,80}\$_(?:GET|POST|REQUEST|COOKIE)\b", re.I)
# kdo spouští třídu s metodou main: skripty, manifesty, popisy spuštění
SPOUSTECE = re.compile(r"\.(?:sh|ksh|bash|csh|bat|cmd|ps1|mf|launch|product|service|ini|jnlp|desktop|gradle|kts|ya?ml)$|"
                       r"(?:^|/)(?:pom\.xml|build\.xml|plugin\.xml|dockerfile[^/]*|procfile|makefile)$", re.I)
UNIX_SKRIPT, WINDOWS_SKRIPT = {".sh", ".ksh", ".bash", ".csh"}, {".bat", ".cmd", ".ps1"}
SYSTEM_VE_SLOZCE = re.compile(r"(?<![a-z])(?:unix|linux|posix|nix|windows|win(?:32|64)?|shell|bash|bat|cmd)(?![a-z])")

# ---------------------------------------------------------------- pomocné


def holy_nazev(t: str) -> str:
    return re.sub(r"[\[\]\"`]", "", t).split(".")[-1]


def tabulka(hlavicka: list[str], radky: list[list], nejvys: int, kde: str = "otisk.json") -> list[str]:
    if not radky:
        return ["Nic nenalezeno."]
    cisty = lambda h: str(h).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    r = ["| " + " | ".join(hlavicka) + " |", "|" + "---|" * len(hlavicka)]
    r += ["| " + " | ".join(cisty(h) for h in radek) + " |" for radek in radky[:nejvys]]
    if len(radky) > nejvys:
        r.append(f"\nZobrazeno {nejvys} z {len(radky)}, zbytek je v `{kde}`.")
    return r


# ---------------------------------------------------------------- hlavní rozbor


def uprav_vstupy(vstupy: list[list], koren: str, cesty: list[str], cizi_slozky: tuple, hlavni_tridy: dict[str, str], podezrele: list[list]) -> list[list]:
    """Úklid seznamu vstupních bodů: kdo spouští třídy s main, dvojice skriptů pro Unix a Windows, kopie téhož
    databázového objektu a poznámky k podezřelým stránkám. Nic nevyhazuje naslepo: co zmizí, je zmíněné u bodu, který zůstal."""
    if hlavni_tridy:
        spoustece = {}
        for c in [c for c in cesty if SPOUSTECE.search(c) and not sp.je_cizi(c, cizi_slozky)][:3000]:
            obsah = sp.precti(os.path.join(koren, c), 300_000)[0]
            if obsah:
                spoustece[c] = obsah
        for v in vstupy:
            trida = hlavni_tridy.get(v[2]) if v[0] == "program" else None
            if trida and not v[4]:
                hledany = re.compile(re.escape(trida) + r"(?![\w$])")
                kdo = [c for c, obsah in spoustece.items() if trida in obsah and hledany.search(obsah)]
                if kdo:
                    v[4] = "metoda main; třídu jmenuje " + ", ".join(f"`{c}`" for c in kdo[:3]) + (f" a {len(kdo) - 3} dalších" if len(kdo) > 3 else "")
                elif len(hlavni_tridy) >= 4:  # u jedné dvou tříd s main jde nejspíš o skutečný program; když jich jsou desítky, většina jsou pomůcky
                    v[4] = "metoda main; třídu žádný skript, manifest ani nastavení v repozitáři nejmenuje, může to být pomůcka vývojáře"
    zahodit = set()
    skripty = defaultdict(list)
    for v in vstupy:
        if v[0] == "skript":
            slozka, _, jmeno = v[2].lower().rpartition("/")
            skripty[SYSTEM_VE_SLOZCE.sub("*", slozka), jmeno.rsplit(".", 1)[0]].append(v)
    for skupina in skripty.values():
        unix = [v for v in skupina if sp.pripona(v[2]) in UNIX_SKRIPT]
        okna = [v for v in skupina if sp.pripona(v[2]) in WINDOWS_SKRIPT]
        if unix and okna:
            unix[0][4] = (unix[0][4] + "; " if unix[0][4] else "") + "totéž pro Windows: " + ", ".join(v[1] for v in okna)
            zahodit.update(id(v) for v in okna)
    objekty = defaultdict(list)
    for v in vstupy:
        if v[0] in ("databázový trigger", "databázová úloha"):
            objekty[v[0], holy_nazev(v[1]).lower()].append(v)
    for skupina in objekty.values():
        if len({v[2] for v in skupina}) > 1:
            skupina.sort(key=lambda v: v[2])
            mimo_migrace = [v for v in skupina if not sp.MIGRACE.search(v[2])]
            hlavni = mimo_migrace[0] if mimo_migrace else skupina[-1]
            dalsi = [v for v in skupina if v is not hlavni]
            hlavni[4] = (hlavni[4] + "; " if hlavni[4] else "") + (
                f"stejné jméno je i v {len(dalsi)} " + ("dalším souboru" if len(dalsi) == 1 else "dalších souborech") + f", poslední `{dalsi[-1][2]}`; "
                "platí definice, která se v databázi provedla naposledy")
            zahodit.update(id(v) for v in dalsi)
    vstupy = [v for v in vstupy if id(v) not in zahodit]
    for cesta, radek, co in podezrele:
        for v in vstupy:
            if v[2] == cesta and "bezpečnost:" not in v[4]:
                v[4] = (v[4] + "; " if v[4] else "") + f"bezpečnost: {co} (řádek {radek})"
    return vstupy


def nacti_rodiny(slozka: str) -> dict[str, str]:
    """{předek: typ} z rodiny.csv ve složce výstupu. Řádek bez typu rodinu vypíná."""
    cesta, vybrane = os.path.join(slozka, "rodiny.csv"), {}
    if os.path.exists(cesta):
        with open(cesta, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                if (r.get("predek") or "").strip():
                    vybrane[r["predek"].strip()] = (r.get("typ") or "").strip()
    return vybrane


def zapis_rodiny(slozka: str, vybrane: dict[str, str]) -> None:
    os.makedirs(slozka, exist_ok=True)
    with open(os.path.join(slozka, "rodiny.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["predek", "typ"])
        w.writerows(sorted(vybrane.items()))


def rozbor(koren: str, jen: str, vybrane_rodiny: dict[str, str] | None = None) -> dict:
    je_git = sp.git(koren, "rev-parse", "HEAD") is not None
    jen = jen.strip("/").replace("\\", "/")
    cesty = sp.seznam_souboru(koren, jen)

    o: dict = {"koren": os.path.abspath(koren), "jen": jen, "souboru": len(cesty)}
    radky_jazyk, souboru_jazyk, kodovani, kategorie = Counter(), Counter(), Counter(), Counter()
    vstupy, objekty, mapovane, tajne, projekty = [], [], {}, [], []
    tabulky = defaultdict(lambda: {"cte": 0, "pise": 0, "soubory": set(), "nazev": ""})
    datove_soubory = defaultdict(lambda: {"cte": 0, "pise": 0, "soubory": set()})
    napojeni, dynamicke = defaultdict(lambda: [0, ""]), defaultdict(lambda: [0, ""])
    volane, procedury = defaultdict(set), defaultdict(set)
    moduly, kopie, lfs, velke, hlasky, velikost_souboru, husta = set(), set(), [], [], [], {}, []
    jcl_programy = defaultdict(set)
    cizi_slozky = sp.cizi_prefixy(cesty)
    tridy: dict[str, list] = {}          # soubor -> třídy a jejich předci (viz rodiny tříd)
    mimo_rodiny: set[str] = set()        # generovaný kód: do stromu dědičnosti patří, mezi vstupní body ne
    cizi_hlavicka, podezrele, hlavni_tridy = [], [], {}

    next_js = any(c.rsplit("/", 1)[-1] == "package.json" and not sp.je_cizi(c, cizi_slozky) and re.search(r'"next"\s*:', sp.precti(os.path.join(koren, c))[0] or "")
                  for c in cesty)
    for cesta in cesty:
        ext, jmeno = sp.pripona(cesta), cesta.rsplit("/", 1)[-1]
        plna = os.path.join(koren, cesta)
        if ext in sp.BINARNI_KNIHOVNY:
            kategorie["binární knihovna nebo program"] += 1
            if ext in PODLE_PRIPONY:
                vstupy.append([PODLE_PRIPONY[ext], jmeno, cesta, 1, "binární soubor, zdroj je potřeba vyexportovat"])
            continue
        if ext in sp.SOUBORY_KLICU:
            tajne.append([cesta, "", "soubor s klíčem nebo certifikátem"])
            continue
        cizi, generovany = sp.je_cizi(cesta, cizi_slozky), sp.je_generovany(cesta)
        if cizi:
            kategorie["cizí knihovny"] += 1
            continue
        zajimavy = ext in sp.KOD or ext in sp.NASTAVENI or ext in ("", ".timer", ".txt", ".tpl", ".html", ".htm", ".cron")
        if not zajimavy:
            kategorie["dokumenty" if ext in sp.DOKUMENTY else "ostatní (obrázky, data, styly)"] += 1
            continue
        text, kod = sp.precti(plna)
        if text is None:
            if kod == "velký":
                velke.append(cesta)
            kategorie["přeskočeno (" + kod + ")"] += 1
            continue
        if text.startswith("version https://git-lfs.github.com/spec/"):
            lfs.append(cesta)
            continue
        if ext not in sp.KOD and len(text) > 300_000:
            kategorie["velká data"] += 1
            continue
        if sp.ma_cizi_hlavicku(cesta, text):
            kategorie["cizí knihovny"] += 1
            cizi_hlavicka.append(cesta)
            continue
        if not generovany and (sp.GENEROVANA_HLAVICKA.search(text[:1500]) and ext in sp.KOD):
            generovany = True
        if generovany:
            kategorie["generovaný kód"] += 1
            if ext in JAZYKY_TRID:
                deklarace = tridy_v_souboru(ext, text, sp.Radky(text))
                if deklarace:
                    tridy[cesta] = deklarace
                    mimo_rodiny.add(cesta)
            if ext == ".vb" and re.search(r"Inherits\s+(?:System\.Windows\.Forms\.)?Form\b", text):
                vstupy.append(["okno", re.sub(r"\.designer\.vb$", "", jmeno, flags=re.I), cesta, 1, ""])
            continue
        if ext in (".prc", ".txt", "") and re.match(r"\s*//\w*\s+(?:JOB|PROC|EXEC|\*)|\s*//\*", text):
            jazyk, ext_vzoru = "JCL", ".jcl"
        else:
            jazyk, ext_vzoru = sp.KOD.get(ext), ext
        kodovani[kod] += 1
        radky = sp.Radky(text)
        neprazdnych = sum(1 for r in text.splitlines() if r.strip())
        test = sp.je_test(cesta, text)
        if jazyk:
            if neprazdnych and len(text) / neprazdnych > 400 and jazyk in ("JavaScript", "TypeScript"):
                kategorie["zmenšený (minifikovaný) kód"] += 1
                continue
            radky_jazyk[jazyk] += neprazdnych
            souboru_jazyk[jazyk] += 1
            kategorie["testy" if test else "vlastní kód"] += 1
        else:
            kategorie["nastavení a popisy"] += 1

        nizky = text.lower()  # pro síta: hledat slovo v textu je řádově rychlejší než pustit vzor
        # hesla se hledají všude, i v testech: právě tam zůstávají
        for radek, druh in sp.najdi_tajne(text, ext, nizky):
            tajne.append([cesta, radek, druh + (" (v testech)" if test else "")])

        if re.search(r"(?:^|/)(?:pom\.xml|build\.xml|build\.gradle|package\.json|composer\.json|gemfile|go\.mod|setup\.py|makefile)$|"
                     r"\.(?:sln|csproj|vbproj|vbp|dpr|pbt|pjx)$", cesta, re.I):
            projekty.append(cesta)
        if ext == ".resx":
            hlasky.append([cesta, len(re.findall(r"<data\s", text))])
        elif ext == ".properties" and re.search(r"message|label|text|hlask|resource|error", jmeno, re.I):
            hlasky.append([cesta, len(re.findall(r"^\s*[^#!\s][^=:]*[=:]", text, re.M))])
        if test or sp.je_dokumentace(cesta):
            continue

        # vstupní body
        if ext in COBOL:
            text = sp.cisty_cobol(text)
            radky, nizky = sp.Radky(text), text.lower()
        zaklad = jmeno.rsplit(".", 1)[0]
        if ext in JAZYKY_TRID:
            deklarace = tridy_v_souboru(ext, text, radky)
            if deklarace:
                tridy[cesta] = deklarace
        predpona = ""
        if ext in (".java", ".kt", ".groovy"):
            m = re.search(r'@(?:RequestMapping|Path)\s*\(\s*(?:(?:value|path)\s*=\s*)?\{?\s*"([^"]*)"[^)]*\)'
                          r'(?:\s*@\w+(?:\([^)]*\))?)*\s*(?:(?:public|abstract|final|open)\s+)*(?:class|interface)\b', text)
            predpona, konec_predpony = (m.group(1), m.end()) if m else ("", -1)
        for typ, pripony, vzor, tvar, kde, sito in VSTUPY:
            if ext_vzoru not in pripony or (kde and not kde.search(cesta)) or not sp.muze_sedet(sito, nizky):
                continue
            for shoda in vzor.finditer(text):
                if predpona and shoda.start() < konec_predpony and shoda.group(0).startswith(("@RequestMapping", "@Path")):
                    continue  # adresa celé třídy; patří před adresy jejích metod
                skupiny = {k: " ".join((v or "").split()) for k, v in shoda.groupdict().items()}
                if predpona and shoda.group(0).startswith("@"):
                    skupiny["n"] = predpona.rstrip("/") + "/" + skupiny.get("n", "").lstrip("/") if skupiny.get("n") else predpona
                funkce = cesta.split("/functions/")[-1].split("/")[0] if "/functions/" in cesta else ""
                nazev = tvar.format(**{"n": "", "m": "", **skupiny, "soubor": zaklad, "cesta": cesta, "funkce": funkce}).strip()
                vstupy.append([typ, nazev[:120], cesta, radky.cislo(shoda.start("n") if skupiny.get("n") else shoda.start()), ""])
                if typ == "program" and ext in (".java", ".kt", ".groovy", ".scala"):
                    if "SpringApplication" in text or "@SpringBootApplication" in text:
                        vstupy[-1][4] = "spouští aplikaci Spring Boot"
                    else:
                        balik = re.search(r"^\s*package\s+([\w.]+)", text, re.M)
                        hlavni_tridy[cesta] = (balik.group(1) + "." if balik else "") + zaklad
        if ext in (".js", ".jsx", ".ts", ".tsx", ".mjs"):
            vstupy += webove_vstupy(cesta, text, radky, next_js)
        if ext in PODLE_PRIPONY and not cesta.startswith(".github/"):
            poznamka = ""
            if ext in (".aspx", ".frm", ".dfm"):
                telo = text
                for dvojce in (plna + ".cs", plna + ".vb", plna[:-4] + ".pas"):
                    if os.path.exists(dvojce):
                        telo += sp.precti(dvojce)[0] or ""
                pocet = len(OBSLUHA.findall(telo))
                poznamka = f"obsluh událostí: {pocet}" if pocet else ""
            if not (ext == ".asp" and re.search(r"(?:^|/)(?:inc|include|includes|lib)/", cesta, re.I)):
                vstupy.append([PODLE_PRIPONY[ext], zaklad if ext in (".frm", ".dfm", ".srw") else jmeno, cesta, 1, poznamka])
        elif ext in (".jsp", ".jspx") and "WEB-INF/" not in cesta:
            vstupy.append(["stránka JSP", jmeno, cesta, 1, "přístupná přímo adresou"])
        elif ext in (".php", ".php3", ".phtml"):
            shoda = re.search(r"\$_(?:GET|POST|REQUEST|COOKIE|FILES)\b|\$HTTP_(?:GET|POST)_VARS", text)
            if shoda:
                vstupy.append(["skript PHP", jmeno, cesta, radky.cislo(shoda.start()), ""])
        if ext in STRANKY_S_PARAMETRY:
            shoda = SOUBOR_Z_POZADAVKU_PHP.search(text) if ext in (".php", ".php3", ".phtml") else \
                PRACE_SE_SOUBOREM.search(text) if PARAMETR_POZADAVKU.search(text) else None
            if shoda:
                podezrele.append([cesta, radky.cislo(shoda.start()), "pracuje se soubory podle toho, co přišlo v požadavku; ověř, kam až se dá dostat"])
        if CRON_SOUBOR.search(cesta):
            for shoda in CRON.finditer(text):
                vstupy.append(["plánovaná úloha", shoda.group("n")[:120], cesta, radky.cislo(shoda.start("n")), ""])

        # data
        if ext in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte"):  # Supabase, Knex a podobní klienti databáze
            for m in DOTAZ_KLIENTA.finditer(text):
                z = tabulky[m.group("t").lower()]
                z["pise" if m.group("o") != "select" else "cte"] += 1
                z["nazev"] = z["nazev"] or m.group("t")
                z["soubory"].add(cesta)
            for m in RPC.finditer(text):
                vstupy.append(["funkce databáze (RPC)", m.group("n"), cesta, radky.cislo(m.start("n")), "funkce v databázi dostupná z prohlížeče, ověř oprávnění"])
        if ext in (".sql", ".ddl") and "policy" in nizky:
            for m in POLITIKA.finditer(text):
                objekty.append(["POLICY", f"{holy_nazev(m.group('t'))}: {m.group('n').strip()}", cesta, radky.cislo(m.start())])
        ma_dotaz = any(s in nizky for s in SLOVA_DOTAZU)
        if (jazyk or ext == ".xml") and ma_dotaz:
            if ext in COBOL or ext in (".pc", ".sqlrpgle"):
                useky = [(m.start(1), m.group(1)) for m in re.finditer(r"EXEC\s+SQL\b([\s\S]*?)(?:END-EXEC|;)", text, re.I)]
            elif jazyk in ("JCL", "CICS BMS", "CICS CSD", "Assembler", "IMS"):
                useky = []
            else:
                useky = [(0, text)]
            jen_skript = ext in (".sql", ".ddl") and not re.search(
                r"\bCREATE\s+(?:OR\s+(?:REPLACE|ALTER)\s+)?(?:\w+\s+)?(?:PROC|FUNCTION|TRIGGER|PACKAGE|VIEW)", text, re.I)
            for posun, usek in useky:
                if not re.search(r"\b(?:select|insert|update|delete|merge|truncate|create)\b", usek, re.I):
                    continue
                # ve skriptu, který jen plní nebo mění data, se čtení a zápisy nepočítají: zbývá najít definice objektů
                cte_jmena = set() if jen_skript else {m.group(1).lower() for m in CTE.finditer(usek)}
                for vzor in () if jen_skript else (ZAPIS, UPDATE):
                    for m in vzor.finditer(usek):
                        t = holy_nazev(m.group("t"))
                        if t.lower() not in NEJSOU_TABULKY and not SYSTEMOVE.match(m.group("t")):
                            z = tabulky[t.lower()]
                            z["pise"] += 1
                            z["nazev"] = z["nazev"] or t
                            z["soubory"].add(cesta)
                selecty = [] if jen_skript else [m.start() for m in SELECT.finditer(usek)]
                for m in () if jen_skript else CTENI.finditer(usek):
                    t = holy_nazev(m.group("t"))
                    i = bisect_left(selecty, m.start())
                    if m.group("pred") or t.lower() in NEJSOU_TABULKY or t.lower() in cte_jmena or SYSTEMOVE.match(m.group("t")) or not i \
                            or m.start() - selecty[i - 1] > 3000:
                        continue
                    if usek[selecty[i - 1]:selecty[i - 1] + 6].lower() == "delete" and m.start() - selecty[i - 1] < 12:
                        continue  # DELETE FROM už je započtené jako zápis
                    zacatek = usek.rfind("\n", 0, m.start()) + 1
                    if re.match(r"\s*(?:import|export|from|\*|//|#|--)\b", usek[zacatek:m.start() + 5]):
                        continue
                    nalezene, dalsi = [t], DALSI_TABULKA.match(usek, m.end())
                    while dalsi and usek[m.end() - len(m.group("t")) - 5:m.end()].lstrip()[:4].lower() != "join":
                        nalezene.append(holy_nazev(dalsi.group("t")))
                        dalsi = DALSI_TABULKA.match(usek, dalsi.end())
                    for t in nalezene:
                        if t.lower() not in NEJSOU_TABULKY:
                            z = tabulky[t.lower()]
                            z["cte"] += 1
                            z["nazev"] = z["nazev"] or t
                            z["soubory"].add(cesta)
                for m in OBJEKT.finditer(usek) if "create" in nizky else ():
                    druh = re.sub(r"\s+", " ", m.group("d")).upper().replace("PACKAGE BODY", "PACKAGE")
                    druh = "PROCEDURE" if druh == "PROC" else druh
                    jmeno_objektu = holy_nazev(m.group("t"))
                    if jmeno_objektu.lower() not in NEJSOU_TABULKY:
                        objekty.append([druh, jmeno_objektu, cesta, radky.cislo(posun + m.start())])
        if jazyk or ext == ".xml":
            for vzor, sito in zip(MAPOVANI, MAPOVANI_SITA):
                for m in vzor.finditer(text) if sp.muze_sedet(sito, nizky) else ():
                    mapovane.setdefault(holy_nazev(m.group("t")).lower(), [holy_nazev(m.group("t")), cesta, radky.cislo(m.start())])
        if jazyk and ext not in COBOL and jazyk != "JCL":
            for vzor, sito in zip(VOLANI_PROCEDUR, PROCEDURY_SITA):
                for m in vzor.finditer(text) if sp.muze_sedet(sito, nizky) else ():
                    p = holy_nazev(m.group("p"))
                    if p.lower() not in NEJSOU_PROCEDURY and len(p) > 2 and not p.isdigit():
                        procedury[p.lower()].add(f"{cesta}:{radky.cislo(m.start('p'))}")

        # COBOL a JCL: kdo koho volá a co v repozitáři není
        if ext in COBOL:
            if ext == ".cpy":
                kopie.add(zaklad.upper())
            for m in re.finditer(r"PROGRAM-ID\.\s*['\"]?([\w\-]+)", text, re.I):
                moduly.add(m.group(1).upper())
            moduly.add(zaklad.upper())
            for m in re.finditer(r"\bCALL\s+['\"]([\w$#@\-]+)['\"]|EXEC\s+CICS\s+(?:XCTL|LINK)\b[^.]*?PROGRAM\s*\(\s*['\"]([\w\-]+)['\"]", text, re.I):
                volane["program " + (m.group(1) or m.group(2)).upper()].add(f"{cesta}:{radky.cislo(m.start())}")
            for m in re.finditer(r"^.{6}\s+COPY\s+['\"]?([\w$#@\-]+)", text, re.I | re.M):
                volane["copybook " + m.group(1).upper()].add(f"{cesta}:{radky.cislo(m.start(1))}")
            for m in re.finditer(r"\bSELECT\s+(?:OPTIONAL\s+)?[\w\-]+\s+ASSIGN\s+(?:TO\s+)?['\"]?([\w\-]+)", text, re.I):
                datove_soubory[m.group(1).upper()]["soubory"].add(cesta)
            for m in re.finditer(r"EXEC\s+CICS\s+(READ|READNEXT|READPREV|STARTBR|WRITE|REWRITE|DELETE)\b([\s\S]*?)END-EXEC", text, re.I):
                d = re.search(r"\b(?:DATASET|FILE)\s*\(\s*(['\"]?)([\w\-]+)", m.group(2), re.I)
                if d:
                    jmeno_souboru = d.group(2).upper()
                    if not d.group(1):  # jméno je v konstantě: 05 LIT-X PIC X(8) VALUE 'ACCTDAT '.
                        h = re.search(re.escape(d.group(2)) + r"\b[^.]{0,200}?\bVALUE\s+(?:IS\s+)?['\"]([^'\"]+)['\"]", text, re.I)
                        jmeno_souboru = h.group(1).strip().upper() if h else jmeno_souboru
                    z = datove_soubory[jmeno_souboru]
                    z["pise" if m.group(1).upper() in ("WRITE", "REWRITE", "DELETE") else "cte"] += 1
                    z["soubory"].add(cesta)
        if jazyk == "JCL":
            job = re.search(r"^//([A-Z$#@][A-Z0-9$#@]{0,7})\s+JOB\b", text, re.M)
            # pod IMS (DFSRRC00) a pod TSO s DB2 (RUN PROGRAM) je skutečný program až v parametru
            for m in re.finditer(r"^//\S*\s+EXEC\s+PGM=([\w$#@]+)|PARM=\(?'?(?:DLI|BMP|DBB|IFP),([\w$#@]+)|\bRUN\s+PROG(?:RAM)?\s*\(\s*([\w$#@]+)", text, re.M):
                program = (m.group(1) or m.group(2) or m.group(3)).upper()
                volane["program " + program].add(f"{cesta}:{radky.cislo(m.start())}")
                if job and not VESTAVENE.match(program):
                    jcl_programy[cesta].add(program)

        for (druh, pripony, vzor), sito in zip(DYNAMICKE, DYNAMICKE_SITA):
            if ext in pripony and sp.muze_sedet(sito, nizky):
                for m in vzor.finditer(text):
                    zaznam = dynamicke[druh, " ".join(next(g for g in m.groups() if g).split())]
                    zaznam[0] += 1
                    zaznam[1] = zaznam[1] or f"{cesta}:{radky.cislo(m.start())}"

        # napojení
        if ext not in (".html", ".htm", ".xsd", ".txt") and not SESTAVENI.search(cesta):
            for (druh, vzor), sito in zip(NAPOJENI, NAPOJENI_SITA):
                if druh == "sdílená složka" and jazyk in ("JavaScript", "TypeScript", "Perl", "Shell", "Python", "PHP"):
                    continue  # tady bývají dvojitá lomítka součástí regulárních výrazů
                if not sp.muze_sedet(sito, nizky):
                    continue
                for m in vzor.finditer(text):
                    co = " ".join(m.group("c").split())
                    if druh == "sdílená složka":
                        co = "\\\\" + co.replace("\\\\", "\\")
                    if druh == "web adresa" and (NEJSOU_NAPOJENI.search(co) or ext in (".css", ".svg")):
                        continue
                    zaznam = napojeni[druh, co.rstrip(".").lower() if druh == "web adresa" else co]
                    zaznam[0] += 1
                    zaznam[1] = zaznam[1] or f"{cesta}:{radky.cislo(m.start('c'))}"

        if jazyk and jazyk not in ("SQL", "JCL", "Windows resource", "XSLT", "CICS BMS", "COBOL copybook", "C/C++ hlavičky", "Delphi formulář"):
            podminek = len(PODMINKY_MALE.findall(nizky))
            velikost_souboru[cesta] = neprazdnych
            if podminek >= 3:
                slov = len(OBCHODNI_MALE.findall(nizky))
                husta.append([cesta, neprazdnych, podminek, slov, round(podminek * math.log2(2 + slov))])

    vstupy = [v for v in vstupy if not (v[0] == "obrazovka" and v[1] in ("*", "**", "/*"))]  # zachytávací trasa jen přesměrovává
    for v in vstupy:
        if v[0] == "dávka JCL" and jcl_programy.get(v[2]):
            v[4] = "spouští: " + ", ".join(sorted(jcl_programy[v[2]]))
    vstupy = uprav_vstupy(vstupy, koren, cesty, cizi_slozky, hlavni_tridy, podezrele)
    vlastni_baliky = {tr[5] for seznam in tridy.values() for tr in seznam}
    for seznam in tridy.values():  # java.util.* a podobné k rozlišení tříd z repozitáře nepomůžou, jen by nafukovaly otisk.json
        for tr in seznam:
            tr[7] = [h for h in tr[7] if h in vlastni_baliky]
    vstupy, rodiny = pridej_rodiny(vstupy, tridy, mimo_rodiny, vybrane_rodiny or {})
    vstupy = [list(v) for v in dict.fromkeys(tuple(v) for v in vstupy)]
    vstupy.sort(key=lambda v: (v[0], v[2], v[3]))

    definovane = {n.lower() for d, n, _, _ in objekty if d in ("TABLE", "VIEW", "SYNONYM")}
    definovane_proc = {n.lower() for d, n, _, _ in objekty if d in ("PROCEDURE", "FUNCTION", "PACKAGE")}
    kod_tabulky = {k for k, z in tabulky.items() if any(sp.pripona(s) not in (".sql", ".ddl") for s in z["soubory"])}
    chybi = {
        "tabulky": sorted(tabulky[k]["nazev"] for k in kod_tabulky if k not in definovane),
        "procedury": sorted(f"{p} ({sorted(m)[0]})" for p, m in procedury.items()
                            if p not in definovane_proc and p not in definovane),
        "programy a copybooky": sorted(
            f"{k} ({sorted(m)[0]})" for k, m in volane.items()
            if not VESTAVENE.match(k.split(" ", 1)[1]) and k.split(" ", 1)[1] not in (kopie | moduly if k.startswith("copybook") else moduly)),
        "soubory v Git LFS": lfs, "příliš velké soubory": velke,
    }
    mala = {c.lower() for c in cesty}
    if je_git and os.path.exists(os.path.join(koren, ".gitmodules")):
        text = sp.precti(os.path.join(koren, ".gitmodules"))[0] or ""
        chybi["podmoduly (kód v jiných repozitářích)"] = re.findall(r"^\s*url\s*=\s*(\S+)", text, re.M)
    odkazy = []
    for c in cesty:
        if sp.pripona(c) in (".csproj", ".vbproj") and not sp.je_cizi(c, cizi_slozky):
            text = sp.precti(os.path.join(koren, c))[0] or ""
            for m in re.finditer(r'<ProjectReference\s+Include="([^"]+)"|<HintPath>([^<]+)</HintPath>', text):
                cil = (m.group(1) or m.group(2)).replace("\\", "/")
                if "$(" in cil or re.search(r"(?:^|/)packages/", cil, re.I):
                    continue
                if os.path.normpath(os.path.join(os.path.dirname(c), cil)).replace(os.sep, "/").lower() not in mala:
                    odkazy.append(f"{cil} ({c})")
    chybi["odkazované projekty a knihovny .NET"] = sorted(set(odkazy))

    zmeny, historie = Counter(), {}
    if je_git:
        adresa, nazev = sp.adresa_repozitare(koren)
        sha = sp.git_text(koren, "rev-parse", "HEAD")
        vetev = sp.git_text(koren, "rev-parse", "--abbrev-ref", "HEAD")
        datum = sp.git_text(koren, "log", "-1", "--format=%cI")
        omezeni = ["--", jen] if jen else []
        for c in (sp.git(koren, "log", "-n", "5000", "--no-merges", "--format=", "--name-only", "-z", *omezeni) or b"") \
                .decode("utf-8", "replace").replace("\n", "\0").split("\0"):
            if c in velikost_souboru:
                zmeny[c] += 1
        autori: dict[str, list] = {}
        roky, vecna = Counter(), ""
        for radek in sp.git_text(koren, "log", "--format=%cI%x1f%an%x1f%s", *omezeni).splitlines():
            kdy, kdo, zprava = (radek.split("\x1f") + ["", ""])[:3]
            roky[kdy[:4]] += 1
            if sp.je_vecna_zmena(kdo, zprava):
                vecna = vecna or kdy[:10]
                autori.setdefault(kdo, [0, kdy[:10]])[0] += 1
        vetve = []
        for radek in sp.git_text(koren, "for-each-ref", "refs/remotes", "--sort=-committerdate",
                                 "--format=%(refname:short)%09%(committerdate:iso-strict)").splitlines():
            jm, _, kdy = radek.partition("\t")
            if not jm.endswith("/HEAD") and "/" in jm and jm.split("/", 1)[1] != vetev and kdy[:10] > datum[:10]:
                vetve.append([jm.split("/", 1)[1], kdy[:10]])
        historie = {
            "adresa": adresa, "repozitar": nazev, "sha": sha, "vetev": vetev, "datum": datum[:10], "posledni_vecna_zmena": vecna,
            "commitu": sum(roky.values()), "roky": dict(sorted(roky.items())), "novejsi_vetve": vetve,
            "autori": sorted(([k, p, d] for k, (p, d) in autori.items()), key=lambda a: -a[1])[:15],
            "znacky": sp.git_text(koren, "tag", "--sort=-creatordate").splitlines()[:10],
            "melky": sp.git_text(koren, "rev-parse", "--is-shallow-repository") == "true",
        }
    skripty = {".sh", ".ksh", ".csh", ".bash", ".bat", ".cmd", ".ps1", ".psm1"}
    if sum(r for j, r in radky_jazyk.items() if j in ("Shell", "Batch", "PowerShell")) * 2 < sum(radky_jazyk.values()):
        husta = [h for h in husta if sp.pripona(h[0]) not in skripty]  # nasazovací skripty by zakryly aplikaci
    husta = [[c, n, p, s, zmeny.get(c, 0), b] for c, n, p, s, b in sorted(husta, key=lambda h: -h[4])]
    casti = Counter()
    if not any("/" not in c and re.search(r"(?:pom\.xml|build\.gradle|build\.xml|\.sln)$", c, re.I) for c in projekty):
        for c in projekty:
            if re.search(r"\.sln$|\.vbp$|\.dpr$|(?:^|/)(?:pom\.xml|build\.xml|build\.gradle|composer\.json|package\.json)$", c, re.I):
                zkracena = c[len(jen) + 1:] if jen else c
                if "/" in zkracena:
                    casti[zkracena.split("/")[0]] += 1

    o.update(
        historie=historie, technologie=sp.technologie(cesty), kategorie=dict(kategorie.most_common()), kodovani=dict(kodovani),
        jazyky=[[j, souboru_jazyk[j], r] for j, r in radky_jazyk.most_common()], projekty=projekty,
        vstupni_body=vstupy, databazove_objekty=objekty, mapovane_tabulky=sorted(mapovane.values()),
        tabulky=sorted(([z["nazev"], z["cte"], z["pise"], sorted(z["soubory"])] for z in tabulky.values()), key=lambda t: -(t[1] + t[2])),
        datove_soubory=sorted([k, z["cte"], z["pise"], sorted(z["soubory"])] for k, z in datove_soubory.items()),
        napojeni=sorted(([d, c, p, m] for (d, c), (p, m) in napojeni.items()), key=lambda n: (n[0] == "web adresa", n[0], -n[2])),
        dynamicka_volani=sorted(([d, c, p, m] for (d, c), (p, m) in dynamicke.items()), key=lambda n: (n[0], -n[2])),
        samostatne_casti=sorted(casti) if len(casti) > 1 else [],
        pravidla_kandidati=husta, nejcasteji_menene=[[c, p, velikost_souboru[c]] for c, p in zmeny.most_common(40)],
        nejvetsi=sorted(([c, n] for c, n in velikost_souboru.items()), key=lambda v: -v[1])[:40],
        hlasky=sorted(hlasky, key=lambda h: -h[1]), tajne=tajne, chybi={k: v for k, v in chybi.items() if v},
        dokumentace=[c for c in cesty if sp.pripona(c) in sp.DOKUMENTY and not sp.je_cizi(c, cizi_slozky)
                     and not re.search(r"licen[cs]e|/data/|requirements[^/]*\.txt", c, re.I)],
        rodiny=rodiny, tridy=tridy, mimo_rodiny=sorted(mimo_rodiny), podezrele=podezrele,
        cizi_podle_obsahu={"složky s vlastní licencí": list(cizi_slozky), "soubory s hlavičkou knihovny": cizi_hlavicka},
    )
    return o


# ---------------------------------------------------------------- zápis


def souhrn(o: dict) -> str:
    h = o["historie"]
    r = [f"# Otisk: {h.get('repozitar') or os.path.basename(o['koren'])}" + (f" / {o['jen']}" if o["jen"] else ""), "",
         "Strojově vytvořené vodítko, ne důkaz. Úplné seznamy jsou v `otisk.json`.", ""]
    if h:
        r += [f"- Verze: `{h['vetev']}` @ `{h['sha']}` z {h['datum']}" + (f", {h['adresa']}" if h["adresa"] else ""),
              f"- Poslední věcná změna: {h['posledni_vecna_zmena'] or 'nenalezena'}; commitů {h['commitu']}"
              + (" (mělký klon, historie není úplná)" if h["melky"] else ""),
              "- Commity po letech: " + ", ".join(f"{k}: {v}" for k, v in h["roky"].items())]
        if h["novejsi_vetve"]:
            r.append("- **Pozor, novější než rozebíraná větev:** " + ", ".join(f"`{v}` ({d})" for v, d in h["novejsi_vetve"][:6])
                     + ". Ověř, která větev běží v provozu.")
        if h["znacky"]:
            r.append("- Poslední značky verzí: " + ", ".join(f"`{z}`" for z in h["znacky"][:5]))
        if h["melky"]:
            r.append("- Mělký klon: autoři, roky a nejčastěji měněné soubory níž vycházejí jen z toho, co je stažené. Když na historii záleží, "
                     "dotáhne ji `git -C KLON fetch --unshallow` (repozitář na serveru to nemění).")
    else:
        r.append("- Není to git repozitář: chybí historie i odkazy na verzi.")
    r.append("- Technologie: " + (", ".join(o["technologie"]) or "nepoznáno"))
    r += ["", "## Rozsah", ""] + tabulka(["Jazyk", "Souborů", "Řádků (neprázdných)"], o["jazyky"], 15)
    r += ["", "Soubory celkem {}: ".format(o["souboru"]) + ", ".join(f"{k} {v}" for k, v in o["kategorie"].items()) + "."]
    podle_obsahu = o.get("cizi_podle_obsahu") or {}
    if any(podle_obsahu.values()):
        casti = []
        if podle_obsahu.get("složky s vlastní licencí"):
            casti.append("složky s vlastním souborem licence: " + ", ".join(f"`{c}`" for c in podle_obsahu["složky s vlastní licencí"][:6]))
        if podle_obsahu.get("soubory s hlavičkou knihovny"):
            soubory = podle_obsahu["soubory s hlavičkou knihovny"]
            casti.append(f"skripty s hlavičkou hotové knihovny ({len(soubory)}): " + ", ".join(f"`{c}`" for c in soubory[:6]) + (" …" if len(soubory) > 6 else ""))
        r.append("Mezi cizí knihovny se podle obsahu zařadily " + "; ".join(casti) + ". Kdyby mezi nimi byl vlastní kód, přečti ho ručně.")
    cizi = {k: v for k, v in o["kodovani"].items() if k != "utf-8"}
    if cizi:
        r.append("Kódování mimo UTF-8: " + ", ".join(f"{k} {v} souborů" for k, v in cizi.items())
                 + ". Při čtení je převeď, jinak se rozbijí české texty a vyhledávání.")
    r += ["", "## Na čem aplikace stojí", ""]
    if len(o["projekty"]) > 1:
        r += [f"Sestavovacích souborů: {len(o['projekty'])}. " + ", ".join(f"`{p}`" for p in o["projekty"][:12])
              + (" …" if len(o["projekty"]) > 12 else ""), ""]
    if o["samostatne_casti"]:
        r += ["**Vypadá to na víc aplikací v jednom repozitáři:** " + ", ".join(f"`{c}`" for c in o["samostatne_casti"][:15])
              + ". Urči, co je samostatná aplikace, a otisk udělej pro každou zvlášť přes `--jen`.", ""]
    r += tabulka(["Komponenta", "Verze", "Podpora", "Druh", "Kde"], o["hlavni_komponenty"], 25, "komponenty.md")
    r += ["", "Všechny komponenty, verze ve více podobách a to, co v repozitáři chybí, jsou v `komponenty.md`."]
    pocty = Counter(v[0] for v in o["vstupni_body"])
    r += ["", f"## Vstupní body ({len(o['vstupni_body'])})", "",
          ", ".join(f"{t}: {p}" for t, p in pocty.most_common()) + "." if pocty else "", ""]
    r += tabulka(["Typ", "Název", "Místo", "Poznámka"], [[t, n, f"`{s}:{l}`", p] for t, n, s, l, p in o["vstupni_body"]], 40, "vstupni-body.csv")
    r += souhrn_rodin(o)
    if o.get("podezrele"):
        r += ["", "## Místa k bezpečnostnímu ověření", "", "Podezření podle vzoru, ne nález. Ověř v kódu a výsledek zapiš do `bezpecnost.md`.", ""]
        r += tabulka(["Místo", "Proč"], [[f"`{c}:{l}`", co] for c, l, co in o["podezrele"]], 20)
    r += ["", "## Data", ""]
    druhy = Counter(d for d, _ in {(x[0], x[1].lower()) for x in o["databazove_objekty"]})
    r.append("Definice v repozitáři: " + (", ".join(f"{d} {p}" for d, p in druhy.most_common()) or "žádné") + ". "
             + ("Tabulky a entity mapované v kódu (ORM): " + ", ".join(f"`{m[0]}`" for m in o["mapovane_tabulky"][:25])
                + (" …" if len(o["mapovane_tabulky"]) > 25 else "") + "." if o["mapovane_tabulky"] else ""))
    r += ["", "Tabulky podle výskytu v dotazech (dotazy skládané za běhu tu nejsou):", ""]
    r += tabulka(["Tabulka", "Čtení", "Zápis", "Kde"], [[n, c, p, ", ".join(f"`{s}`" for s in so[:2]) + (f" a {len(so) - 2} dalších" if len(so) > 2 else "")]
                                                       for n, c, p, so in o["tabulky"]], 30)
    politiky = [x for x in o["databazove_objekty"] if x[0] == "POLICY"]
    if politiky:
        r += ["", f"Pravidla přístupu k řádkům (RLS), celkem {len(politiky)}. Rozhodují o tom, kdo smí data číst a měnit, přečti je všechna:", ""]
        r += tabulka(["Tabulka a pravidlo", "Kde"], [[n, f"`{c}:{l}`"] for _, n, c, l in politiky], 30)
    if o["datove_soubory"]:
        r += ["", "Datové soubory (COBOL, CICS):", ""] + tabulka(
            ["Soubor", "Čtení", "Zápis", "Programů"], [[n, c or "", p or "", len(s)] for n, c, p, s in o["datove_soubory"]], 30)
    r += ["", "## Napojení na okolí", ""] + tabulka(["Druh", "Co", "Výskytů", "Poprvé"], [[d, f"`{c}`", p, f"`{m}`"] for d, c, p, m in o["napojeni"]], 45)
    if o["dynamicka_volani"]:
        r += ["", "## Co se z textu nepozná", "", "Cíl se určuje až za běhu, takže vyhledávání podle jména tady nestačí. Dohledej, odkud se hodnota bere "
              "(nastavení, číselník v databázi, předchozí program).", ""]
        r += tabulka(["Druh", "Co", "Výskytů", "Poprvé"], [[d, f"`{c}`", p, f"`{m}`"] for d, c, p, m in o["dynamicka_volani"]], 15)
    r += ["", "## Kde nejspíš leží obchodní pravidla", "", "Soubory s nejvíc podmínkami a slovy jako cena, sazba, stav, limit, platnost.", ""]
    r += tabulka(["Soubor", "Řádků", "Podmínek", "Obchodních slov", "Změn v historii"], [[f"`{x[0]}`", *x[1:5]] for x in o["pravidla_kandidati"]], 20)
    if o["hlasky"]:
        r += ["", "Texty hlášek (každá chybová hláška bývá jedno pravidlo): " + ", ".join(f"`{c}` ({n})" for c, n in o["hlasky"][:10])]
    r += ["", "## Nejčastěji měněné soubory", ""] + tabulka(["Soubor", "Změn", "Řádků"], [[f"`{c}`", p, n] for c, p, n in o["nejcasteji_menene"]], 12)
    r += ["", "## Co v repozitáři chybí", ""]
    for druh, polozky in o["chybi"].items():
        r.append(f"- **{druh}** ({len(polozky)}): " + ", ".join(f"`{p}`" for p in polozky[:12]) + (" …" if len(polozky) > 12 else ""))
    if not o["chybi"]:
        r.append("Podle odkazů v kódu nic zjevného. Nastavení serveru a plánovač mimo repozitář se takhle poznat nedá.")
    r += ["", "## Přihlašovací údaje a klíče", "", "Hodnoty se nevypisují. Nález je podezření, ověř ho v souboru a hodnotu nikam neopisuj.", ""]
    r += tabulka(["Místo", "Druh"], [[f"`{c}:{l}`" if l else f"`{c}`", d] for c, l, d in o["tajne"]], 30)
    r += ["", "## Dokumentace v repozitáři", "", ", ".join(f"`{d}`" for d in o["dokumentace"][:25]) or "Žádná."]
    if h.get("autori"):
        r += ["", "## Kdo to psal", ""] + tabulka(["Autor", "Věcných commitů", "Naposledy"], h["autori"], 6)
    return "\n".join(r) + "\n"


def souhrn_rodin(o: dict) -> list[str]:
    rodiny = o.get("rodiny") or []
    if not rodiny:
        return []
    reflexe = sum(p for d, _, p, _ in o["dynamicka_volani"] if d.startswith("reflexe"))
    pridane = [x for x in rodiny if x["typ"]]
    r = ["", f"## Rodiny tříd ({len(rodiny)})", "",
         "Třídu, kterou rámec zapojuje jménem (z databáze, z nastavení, přes továrnu), neprozradí adresa ani anotace, jen to, od čeho dědí. "
         + (f"Potomci známých rámců a vybraných rodin už mezi vstupními body jsou (přidáno {sum(x['pridano'] for x in pridane)}). " if pridane else "")
         + "U ostatních rodin rozhodni, jestli jsou jejich členové vstupní body (procesy, obsluha polí, doklady, formuláře, úlohy), nebo jen společný základ. "
         "Rodinu přidá `otisk.py KLON --vystup SLOŽKA --rodina \"Předek=typ bodu\"`; repozitář se kvůli tomu znovu nečte.", ""]
    if reflexe:
        r += [f"Kód vytváří třídy podle jména na {reflexe} místech (oddíl Co se z textu nepozná). Kde se jména berou, tam je seznam vstupních bodů: "
              "tabulka v databázi, soubor s nastavením, registr služeb. Když je v databázi, vyžádej si její výpis.", ""]
    radky = [[f"`{x['predek']}`" + ("".join(f", `{s}`" for s in x["spolu"][:2]) + (f" a {len(x['spolu']) - 2} dalších" if len(x["spolu"]) > 2 else "") if x.get("spolu") else ""),
              x["potomku"], (f"{x['typ']}, přidáno {x['pridano']}" if x["typ"] else x["odkud"] or "ne"), f"`{x['pod']}`" if x.get("pod") else "",
              f"`{x['definice']}`" if x["definice"] else "mimo repozitář" + (f" (`{x['plne']}`)" if x.get("plne") else ""), f"`{x['priklad']}`"] for x in rodiny]
    return r + tabulka(["Předek", "Potomků", "Mezi vstupními body", "Patří pod", "Kde je definovaný", "Příklad potomka"], radky, RODIN_V_SOUHRNU)


def sluc_vstupy(cil: str, body: list[list], cesty: set[str]) -> tuple[list[dict], int, int]:
    """Spojí nově nalezené vstupní body s tím, co už ve vstupni-body.csv je. Vrátí (řádky, kolik je nových, kolik starých otisk znovu nenašel).

    Rozpracovaná práce se opakovaným během nesmí ztratit: stav, oblast a ručně doplněné řádky zůstávají, čísla V-xxx se nemění
    a nové body dostávají čísla za posledním použitým. Na čísla se odkazuje karta, oblasti i agenti, proto musí vydržet."""
    stare = sp.nacti_vstupy(cil)

    def s_poradim(trojice):  # stejný typ, název a soubor se může opakovat (dvě metody téhož jména), rozliší je pořadí
        videno = Counter()
        for klic in trojice:
            videno[klic] += 1
            yield klic + (videno[klic],)

    nove = dict(zip(s_poradim((b[0], b[1], b[2]) for b in body), body))
    shoda: dict[int, tuple[list, bool]] = {}  # pořadí starého řádku -> (nalezený bod, sedí i typ)
    for i, klic in enumerate(s_poradim((r["typ"], r["nazev"], r["soubor"]) for r in stare)):
        if klic in nove:
            shoda[i] = (nove.pop(klic), True)
    # Bod, který někdo připsal ručně pod vlastním označením typu („proces (SvrProcess)“) a otisk ho později našel sám
    # („proces“), je pořád tentýž bod: stejný soubor a stejný název. Bez toho by se seznam zdvojil.
    volne = defaultdict(list)
    for klic, bod in nove.items():
        volne[bod[2], bod[1]].append(klic)
    for i, r in enumerate(stare):
        if i not in shoda and volne.get((r["soubor"], r["nazev"])):
            shoda[i] = (nove.pop(volne[r["soubor"], r["nazev"]].pop(0)), False)

    nejvyssi = max([sp.cislo_bodu(r["id"]) for r in stare] + [0])
    nenalezeno, vysledek = 0, []
    for i, r in enumerate(stare):
        if i in shoda:
            bod, i_typ = shoda[i]
            r["radek"] = str(bod[3])
            r["poznamka"] = (bod[4] or r["poznamka"]) if i_typ else (r["poznamka"] or bod[4])
        elif r["poznamka"].startswith(Z_RODINY) and sp.rozloz_stav(r["stav"])[0] == "nečteno" and not r["oblast"]:
            continue  # bod přidaný podle rodiny, kterou mezitím někdo vypnul nebo zařadil jinam, a nikdo na něj ještě nesáhl
        else:
            nenalezeno += 1
            if r["soubor"] and r["soubor"] not in cesty and "v této verzi repozitáře není" not in r["poznamka"]:
                r["poznamka"] = (r["poznamka"] + "; " if r["poznamka"] else "") + "soubor v této verzi repozitáře není"
        if not sp.cislo_bodu(r["id"]):  # řádek připsaný ručně bez čísla
            nejvyssi += 1
            r["id"] = f"V-{nejvyssi:03d}"
        r["stav"] = r["stav"] or "nečteno"
        vysledek.append(r)
    for typ, nazev, soubor, radek, poznamka in nove.values():
        nejvyssi += 1
        vysledek.append({"id": f"V-{nejvyssi:03d}", "typ": typ, "nazev": nazev, "soubor": soubor, "radek": str(radek), "poznamka": poznamka, "stav": "nečteno", "oblast": ""})
    return vysledek, len(nove), nenalezeno


def zapis_otisk(o: dict, vystup: str) -> tuple[int, int, int]:
    """Zapíše otisk.json, otisk.md a vstupni-body.csv. Vrátí (bodů v seznamu, z toho nových, starých, které otisk znovu nenašel)."""
    os.makedirs(vystup, exist_ok=True)
    with open(os.path.join(vystup, "otisk.json"), "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    with open(os.path.join(vystup, "otisk.md"), "w", encoding="utf-8") as f:
        f.write(souhrn(o))
    cil = os.path.join(vystup, "vstupni-body.csv")
    radky, novych, nenalezeno = sluc_vstupy(cil, o["vstupni_body"], set(sp.seznam_souboru(o["koren"], o["jen"])))
    sp.zapis_vstupy(cil, radky)
    return len(radky), novych, nenalezeno


def zprava_o_bodech(celkem: int, novych: int, nenalezeno: int) -> str:
    if novych == celkem:
        return ""
    return (f" V seznamu jich je {celkem}: nových {novych}" + (f", dřívějších nebo ručně doplněných, které otisk sám nenašel, {nenalezeno} (zůstaly beze změny)" if nenalezeno else "")
            + "; stavy, oblasti a čísla V-xxx se zachovaly.")


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("klon", help="složka s kódem")
    p.add_argument("--jen", default="", help="rozebrat jen podsložku")
    p.add_argument("--vystup", required=True, help="kam zapsat výsledek (mimo rozebíraný repozitář)")
    p.add_argument("--podpora", action="store_true", help="u komponent zjistit konec podpory na endoflife.date")
    p.add_argument("--zdroj-podpory", default=komponenty.ZDROJ_PODPORY, help="jiná adresa, např. firemní kopie")
    p.add_argument("--rodina", action="append", default=[], metavar="PŘEDEK=TYP",
                   help="potomky třídy nebo rozhraní PŘEDEK přidat mezi vstupní body s daným typem, např. --rodina \"SvrProcess=proces\"; "
                        "jde opakovat, výběr se pamatuje v rodiny.csv a „PŘEDEK=“ rodinu vypne. Když už otisk existuje, repozitář se znovu nečte")
    p.add_argument("--cele", action="store_true", help="i s --rodina přečíst celý repozitář znovu")
    a = p.parse_args()
    if not os.path.isdir(a.klon):
        print(f"Složka {a.klon} neexistuje.", file=sys.stderr)
        return 2
    if os.path.abspath(a.vystup).startswith(os.path.abspath(a.klon) + os.sep):
        print("Výstup nepatří do rozebíraného repozitáře, zvol složku mimo něj.", file=sys.stderr)
        return 2
    jen = a.jen.strip("/").replace("\\", "/")
    vybrane = nacti_rodiny(a.vystup)
    for polozka in a.rodina:
        predek, rovna_se, typ = polozka.partition("=")
        if not predek.strip() or not rovna_se:
            print(f"--rodina čeká tvar PŘEDEK=TYP (třeba \"SvrProcess=proces\"), dostala „{polozka}“.", file=sys.stderr)
            return 2
        vybrane[predek.strip().rsplit(".", 1)[-1]] = typ.strip()
    if a.rodina:
        zapis_rodiny(a.vystup, vybrane)
        hotovy = os.path.join(a.vystup, "otisk.json")
        if not a.cele and os.path.exists(hotovy):
            with open(hotovy, encoding="utf-8") as f:
                o = json.load(f)
            stejny = "tridy" in o and o.get("jen", "") == jen and (o.get("historie") or {}).get("sha", "") == sp.git_text(a.klon, "rev-parse", "HEAD")
            if stejny:  # strom dědičnosti je uložený, stačí z něj vybrat jiné rodiny
                body, o["rodiny"] = pridej_rodiny([list(v) for v in o["vstupni_body"]], o["tridy"], set(o.get("mimo_rodiny", [])), vybrane)
                o["vstupni_body"] = sorted((list(v) for v in dict.fromkeys(tuple(v) for v in body)), key=lambda v: (v[0], v[2], v[3]))
                celkem, novych, nenalezeno = zapis_otisk(o, a.vystup)
                zname = {x["predek"]: x for x in o["rodiny"]}
                for predek, typ in vybrane.items():
                    x = zname.get(predek)
                    print(f"- {predek}: " + ("v kódu od něj nikdo nedědí; zkontroluj jméno, píše se bez balíku" if not x else
                                              f"{x['potomku']} potomků, mezi vstupní body přidáno {x['pridano']} jako „{typ}“" if typ else "vypnuto"))
                print(f"Hotovo bez nového čtení repozitáře. Vstupních bodů z otisku: {len(o['vstupni_body'])}." + zprava_o_bodech(celkem, novych, nenalezeno))
                return 0
            print("Uložený otisk je z jiné verze kódu, z jiné podsložky nebo ze starší verze skriptu; čtu repozitář znovu.", file=sys.stderr)
    zacatek = time.monotonic()
    velky = len(sp.seznam_souboru(a.klon, a.jen)) > 2000

    def prubeh(co: str) -> None:  # u velkých repozitářů je vidět, že běh nestojí
        if velky:
            print(f"[{time.monotonic() - zacatek:4.0f} s] {co}", file=sys.stderr, flush=True)
    prubeh("vstupní body, data a tajné údaje")
    o = rozbor(a.klon, a.jen, vybrane)
    os.makedirs(a.vystup, exist_ok=True)
    prubeh("verze komponent")
    zaznamy, upozorneni = komponenty.zpracuj(a.klon, a.jen, a.vystup, a.podpora, a.zdroj_podpory)
    o["hlavni_komponenty"] = komponenty.hlavni(zaznamy)
    celkem, novych, nenalezeno = zapis_otisk(o, a.vystup)
    prubeh("moduly")
    m = architektura.zpracuj(a.klon, a.jen, a.vystup, vstupni_body=o["vstupni_body"])
    prubeh("stopy k technologickým otázkám")
    t = otazky.zpracuj(a.klon, a.jen, a.vystup)
    prubeh("hotovo")
    print(f"Hotovo. Souborů: {o['souboru']}, vstupních bodů: {len(o['vstupni_body'])}, tabulek v dotazech: {len(o['tabulky'])}, komponent: {len(zaznamy)}, "
          f"modulů: {len(m['moduly'])}, podezření na hesla nebo klíče: {len(o['tajne'])}." + zprava_o_bodech(celkem, novych, nenalezeno))
    print(f"Ve složce {a.vystup} přečti nejdřív otisk.md, pak komponenty.md a moduly.md. Technologických otázek se stopou v kódu: {t['se_stopou']} z {t['otazek']} (technologie-stopy.md).")
    k_posouzeni = [x for x in o["rodiny"] if not x["typ"] and not x["odkud"]]
    if k_posouzeni:
        print(f"Rodin tříd k posouzení: {len(k_posouzeni)}, nejspíš vstupní body: " + ", ".join(f"{x['predek']} ({x['potomku']})" for x in k_posouzeni[:6])
              + ". Rozhodni podle otisk.md, oddíl Rodiny tříd, a vybrané přidej přes --rodina.")
    if upozorneni:
        print(upozorneni)
    return 0


if __name__ == "__main__":
    sys.exit(main())
