#!/usr/bin/env python3
"""Otisk aplikace: co se o kódu dá zjistit strojově, než se začne číst.

  python3 -I otisk.py KLON --vystup reverz/nazev-aplikace
  python3 -I otisk.py KLON --jen src/Fakturace --vystup reverz/fakturace     (víc aplikací v jednom repozitáři)

Výstup do zadané složky:
  otisk.md            souhrn k přečtení
  otisk.json          úplné seznamy (v souhrnu jsou jen začátky)
  vstupni-body.csv    seznam vstupních bodů k odškrtávání; sloupec "stav" vyplňuje ten, kdo kód čte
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


def V(typ, pripony, vzor, nazev="{n}", cesta=None):
    return typ, frozenset(pripony.split()), re.compile(vzor, re.M), nazev, re.compile(cesta, re.I) if cesta else None


JAVA = ".java .kt .groovy .scala"
COBOL = {".cbl", ".cob", ".cobol", ".pco", ".cpy"}
SQL = ".sql .ddl .pks .pkb .pck .pls .plb .prc .fnc .trg"
VSTUPY = [
    # Java
    V("HTTP", JAVA, r'@(?P<m>Request|Get|Post|Put|Delete|Patch)Mapping\b(?:\s*\(\s*(?:(?:value|path)\s*=\s*)?\{?\s*"(?P<n>[^"]*)")?', "{m} {n}"),
    V("HTTP", JAVA, r'@Path\s*\(\s*"(?P<n>[^"]*)"'),
    V("HTTP", JAVA, r'@WebServlet\s*\(\s*(?P<n>[^)]{0,120})\)'),
    V("HTTP", JAVA, r'public\s+\w*Resolution\s+(?P<n>\w+)\s*\(', "{soubor}.{n}"),  # Stripes
    V("HTTP", JAVA, r'public\s+(?:ActionForward|ModelAndView)\s+(?P<n>\w+)\s*\(', "{soubor}.{n}"),  # Struts 1, starý Spring
    V("HTTP", ".xml", r'<action\b[^>]*?\bpath\s*=\s*"(?P<n>[^"]+)"', "{n}", r"struts-config"),
    V("HTTP", ".xml", r'<action\b[^>]*?\bname\s*=\s*"(?P<n>[^"]+)"', "{n}", r"(?:^|/)struts(?!-config)[^/]*\.xml$"),
    V("HTTP", ".xml", r'<servlet-mapping>[\s\S]{0,400}?<url-pattern>\s*(?P<n>[^<]+?)\s*</', "web.xml {n}", r"web\.xml$"),
    V("start aplikace", ".xml", r'<listener-class>\s*(?P<n>[^<]+?)\s*</', "{n}", r"web\.xml$"),
    V("start aplikace", JAVA, r'@WebListener\b[^;{]*?\bclass\s+(?P<n>\w+)'),
    V("filtr požadavků", JAVA, r'@WebFilter\b[^;{]*?\bclass\s+(?P<n>\w+)'),
    V("filtr požadavků", ".xml", r'<filter-class>\s*(?P<n>[^<]+?)\s*</', "{n}", r"web\.xml$"),
    V("služba SOAP", JAVA, r'@WebMethod\b[^;{]*?\b(?P<n>\w+)\s*\(', "{soubor}.{n}"),
    V("EJB", JAVA, r'@(?P<m>Stateless|Stateful|MessageDriven)\b[^;{]*?\bclass\s+(?P<n>\w+)', "{m} {n}"),
    V("plánovaná úloha", JAVA, r'@(?:Scheduled|Schedule)\s*\((?P<n>[^)]{0,160})\)', "{soubor}: {n}"),
    V("plánovaná úloha", JAVA + " .cs", r'class\s+(?P<n>\w+)[^{;]*(?:\bimplements\b|\bextends\b|:)[^{;]*\b(?:Job|StatefulJob|QuartzJobBean|IJob|TimerTask)\b'),
    V("dávkový krok", JAVA, r'class\s+(?P<n>\w+)[^{;]*(?:\bimplements\b|\bextends\b)[^{;]*\b(?:AbstractStep|AbstractWrappedBatchStep|Tasklet|ItemReader|ItemStreamReader|ItemProcessor|ItemWriter|ItemStreamWriter)\b'),  # Kuali, Spring Batch
    V("dávkový krok", JAVA, r'class\s+(?P<n>\w+)[^{;]*\bimplements\s+(?:[\w.<>]+\s*,\s*)*Step\b'),
    V("dávková úloha", ".xml", r'<bean\b[^>]*?\bid="(?P<n>[^"]+)"[^>]*?\bparent="(?P<m>scheduled|unscheduled)JobDescriptor"', "{n} ({m})"),  # Kuali
    V("dávková úloha", ".xml", r'<batch:job\b[^>]*?\bid="(?P<n>[^"]+)"'),  # Spring Batch
    V("služba", ".xml", r'<service\s+name="(?P<n>[^"]+)"', "{n}", r"(?:^|/)servicedef/"),  # OFBiz
    V("HTTP", ".xml", r'<request-map\s+uri="(?P<n>[^"]+)"', "{n}", r"(?:^|/)controller\.xml$"),  # OFBiz
    V("plánovaná úloha", ".xml", r'<JobSandbox\b[^>]*?\bjobName="(?P<n>[^"]+)"'),  # OFBiz
    V("plánovaná úloha", ".xml", r'(?:name="cronExpression"[^>]*?(?:value="|>\s*<value>)|<cron-expression>|<task:scheduled\b[^>]*?cron=")\s*(?P<n>[^"<]+)'),
    V("příjem zpráv", JAVA, r'@(?:JmsListener|KafkaListener|RabbitListener)\s*\((?P<n>[^)]{0,160})\)', "{soubor}: {n}"),
    V("příjem zpráv", JAVA, r'void\s+(?P<n>onMessage)\s*\(', "{soubor}.{n}"),
    V("program", JAVA, r'public\s+static\s+void\s+main\s*\(', "{soubor}"),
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
    V("databázový trigger", SQL, r'(?i:CREATE\s+(?:OR\s+(?:REPLACE|ALTER)\s+)?(?:(?:NON)?EDITIONABLE\s+)?TRIGGER)\s+(?P<n>[\w.$#\[\]"`]+)'),
    V("databázová úloha", SQL, r'(?i:DBMS_SCHEDULER\.CREATE_JOB\s*\([^;]{0,200}?job_name\s*=>\s*|sp_add_job\b[^;]{0,200}?@job_name\s*=\s*N?)\'(?P<n>[^\']+)\''),
    V("databázová úloha", SQL, r'(?i:CREATE\s+EVENT)\s+(?:(?i:IF\s+NOT\s+EXISTS)\s+)?(?P<n>[\w.`]+)'),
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
    if re.match(r"""\s*(?://[^\n]*\n\s*|/\*[\s\S]*?\*/\s*)*["']use server["']""", text):
        for m in SERVEROVA_AKCE.finditer(text):
            nalez.append(["serverová akce", m.group("n"), cesta, radky.cislo(m.start("n")), ""])
    return nalez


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

PODMINKY = re.compile(r"\b(?:if|elseif|elsif|elif|else if|case|when|switch|evaluate|iif|decode)\b", re.I)
OBCHODNI = re.compile(
    r"cen[ayu]|castk|částk|sazb|slev|uctov|účtov|faktur|splatn|urok|úrok|zustat|zůstat|provi[zs]|pojist|smlouv|smluv|limit|stav\b|"
    r"platn|poplat|dan[eě]|dph|mzd|rabat|marz|marž|kurz|zaokr|penal|pokut|"
    r"price|amount|rate\b|discount|invoice|due.?date|interest|balance|commission|premium|contract|status|valid|fee\b|tax|vat\b|"
    r"salary|credit|debit|round|total|quantity|expir|eligib|approv", re.I)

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


def rozbor(koren: str, jen: str) -> dict:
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

    next_js = any(c.rsplit("/", 1)[-1] == "package.json" and not sp.je_cizi(c) and re.search(r'"next"\s*:', sp.precti(os.path.join(koren, c))[0] or "")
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
        cizi, generovany = sp.je_cizi(cesta), sp.je_generovany(cesta)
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
        if not generovany and (sp.GENEROVANA_HLAVICKA.search(text[:1500]) and ext in sp.KOD):
            generovany = True
        if generovany:
            kategorie["generovaný kód"] += 1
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
        test = bool(sp.TESTY.search(cesta))
        if jazyk:
            if neprazdnych and len(text) / neprazdnych > 400 and jazyk in ("JavaScript", "TypeScript"):
                kategorie["zmenšený (minifikovaný) kód"] += 1
                continue
            radky_jazyk[jazyk] += neprazdnych
            souboru_jazyk[jazyk] += 1
            kategorie["testy" if test else "vlastní kód"] += 1
        else:
            kategorie["nastavení a popisy"] += 1

        # hesla se hledají všude, i v testech: právě tam zůstávají
        for radek, druh in sp.najdi_tajne(text, ext):
            tajne.append([cesta, radek, druh + (" (v testech)" if test else "")])

        if re.search(r"(?:^|/)(?:pom\.xml|build\.xml|build\.gradle|package\.json|composer\.json|gemfile|go\.mod|setup\.py|makefile)$|"
                     r"\.(?:sln|csproj|vbproj|vbp|dpr|pbt|pjx)$", cesta, re.I):
            projekty.append(cesta)
        if ext == ".resx":
            hlasky.append([cesta, len(re.findall(r"<data\s", text))])
        elif ext == ".properties" and re.search(r"message|label|text|hlask|resource|error", jmeno, re.I):
            hlasky.append([cesta, len(re.findall(r"^\s*[^#!\s][^=:]*[=:]", text, re.M))])
        if test or sp.SLOZKY_DOKUMENTACE.search(cesta):
            continue

        # vstupní body
        if ext in COBOL:
            text = sp.cisty_cobol(text)
            radky = sp.Radky(text)
        zaklad = jmeno.rsplit(".", 1)[0]
        predpona = ""
        if ext in (".java", ".kt", ".groovy"):
            m = re.search(r'@(?:RequestMapping|Path)\s*\(\s*(?:(?:value|path)\s*=\s*)?\{?\s*"([^"]*)"[^)]*\)'
                          r'(?:\s*@\w+(?:\([^)]*\))?)*\s*(?:(?:public|abstract|final|open)\s+)*(?:class|interface)\b', text)
            predpona, konec_predpony = (m.group(1), m.end()) if m else ("", -1)
        for typ, pripony, vzor, tvar, kde in VSTUPY:
            if ext_vzoru not in pripony or (kde and not kde.search(cesta)):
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
        if ext in (".js", ".jsx", ".ts", ".tsx", ".mjs"):
            vstupy += webove_vstupy(cesta, text, radky, next_js)
            vstupy = [v for v in vstupy if not (v[0] == "obrazovka" and v[1] in ("*", "**", "/*"))]  # zachytávací trasa jen přesměrovává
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
        if ext in (".sql", ".ddl"):
            for m in POLITIKA.finditer(text):
                objekty.append(["POLICY", f"{holy_nazev(m.group('t'))}: {m.group('n').strip()}", cesta, radky.cislo(m.start())])
        if jazyk or ext == ".xml":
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
                cte_jmena = {m.group(1).lower() for m in CTE.finditer(usek)}
                for vzor in () if jen_skript else (ZAPIS, UPDATE):
                    for m in vzor.finditer(usek):
                        t = holy_nazev(m.group("t"))
                        if t.lower() not in NEJSOU_TABULKY and not SYSTEMOVE.match(m.group("t")):
                            z = tabulky[t.lower()]
                            z["pise"] += 1
                            z["nazev"] = z["nazev"] or t
                            z["soubory"].add(cesta)
                selecty = [] if jen_skript else [m.start() for m in SELECT.finditer(usek)]
                for m in CTENI.finditer(usek):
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
                for m in OBJEKT.finditer(usek):
                    druh = re.sub(r"\s+", " ", m.group("d")).upper().replace("PACKAGE BODY", "PACKAGE")
                    druh = "PROCEDURE" if druh == "PROC" else druh
                    jmeno_objektu = holy_nazev(m.group("t"))
                    if jmeno_objektu.lower() not in NEJSOU_TABULKY:
                        objekty.append([druh, jmeno_objektu, cesta, radky.cislo(posun + m.start())])
            for vzor in MAPOVANI:
                for m in vzor.finditer(text):
                    mapovane.setdefault(holy_nazev(m.group("t")).lower(), [holy_nazev(m.group("t")), cesta, radky.cislo(m.start())])
        if jazyk and ext not in COBOL and jazyk != "JCL":
            for vzor in VOLANI_PROCEDUR:
                for m in vzor.finditer(text):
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

        for druh, pripony, vzor in DYNAMICKE:
            if ext in pripony:
                for m in vzor.finditer(text):
                    zaznam = dynamicke[druh, " ".join(next(g for g in m.groups() if g).split())]
                    zaznam[0] += 1
                    zaznam[1] = zaznam[1] or f"{cesta}:{radky.cislo(m.start())}"

        # napojení
        if ext not in (".html", ".htm", ".xsd", ".txt") and not SESTAVENI.search(cesta):
            for druh, vzor in NAPOJENI:
                if druh == "sdílená složka" and jazyk in ("JavaScript", "TypeScript", "Perl", "Shell", "Python", "PHP"):
                    continue  # tady bývají dvojitá lomítka součástí regulárních výrazů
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
            podminek, slov = len(PODMINKY.findall(text)), len(OBCHODNI.findall(text))
            velikost_souboru[cesta] = neprazdnych
            if podminek >= 3:
                husta.append([cesta, neprazdnych, podminek, slov, round(podminek * math.log2(2 + slov))])

    for v in vstupy:
        if v[0] == "dávka JCL" and jcl_programy.get(v[2]):
            v[4] = "spouští: " + ", ".join(sorted(jcl_programy[v[2]]))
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
        if sp.pripona(c) in (".csproj", ".vbproj") and not sp.je_cizi(c):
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
        dokumentace=[c for c in cesty if sp.pripona(c) in sp.DOKUMENTY and not sp.je_cizi(c)
                     and not re.search(r"licen[cs]e|/data/|requirements[^/]*\.txt", c, re.I)],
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
    else:
        r.append("- Není to git repozitář: chybí historie i odkazy na verzi.")
    r.append("- Technologie: " + (", ".join(o["technologie"]) or "nepoznáno"))
    r += ["", "## Rozsah", ""] + tabulka(["Jazyk", "Souborů", "Řádků (neprázdných)"], o["jazyky"], 15)
    r += ["", "Soubory celkem {}: ".format(o["souboru"]) + ", ".join(f"{k} {v}" for k, v in o["kategorie"].items()) + "."]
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


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("klon", help="složka s kódem")
    p.add_argument("--jen", default="", help="rozebrat jen podsložku")
    p.add_argument("--vystup", required=True, help="kam zapsat výsledek (mimo rozebíraný repozitář)")
    p.add_argument("--podpora", action="store_true", help="u komponent zjistit konec podpory na endoflife.date")
    p.add_argument("--zdroj-podpory", default=komponenty.ZDROJ_PODPORY, help="jiná adresa, např. firemní kopie")
    a = p.parse_args()
    if not os.path.isdir(a.klon):
        print(f"Složka {a.klon} neexistuje.", file=sys.stderr)
        return 2
    if os.path.abspath(a.vystup).startswith(os.path.abspath(a.klon) + os.sep):
        print("Výstup nepatří do rozebíraného repozitáře, zvol složku mimo něj.", file=sys.stderr)
        return 2
    zacatek = time.monotonic()
    velky = len(sp.seznam_souboru(a.klon, a.jen)) > 2000

    def prubeh(co: str) -> None:  # u velkých repozitářů je vidět, že běh nestojí
        if velky:
            print(f"[{time.monotonic() - zacatek:4.0f} s] {co}", file=sys.stderr, flush=True)
    prubeh("vstupní body, data a tajné údaje")
    o = rozbor(a.klon, a.jen)
    os.makedirs(a.vystup, exist_ok=True)
    prubeh("verze komponent")
    zaznamy, upozorneni = komponenty.zpracuj(a.klon, a.jen, a.vystup, a.podpora, a.zdroj_podpory)
    o["hlavni_komponenty"] = komponenty.hlavni(zaznamy)
    with open(os.path.join(a.vystup, "otisk.json"), "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.vystup, "otisk.md"), "w", encoding="utf-8") as f:
        f.write(souhrn(o))

    cil = os.path.join(a.vystup, "vstupni-body.csv")
    stare = {}
    if os.path.exists(cil):  # rozpracované odškrtávání se opakovaným během nesmí ztratit
        with open(cil, encoding="utf-8-sig", newline="") as f:
            stare = {(x["typ"], x["nazev"], x["soubor"]): x for x in csv.DictReader(f, delimiter=";")}
    with open(cil, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "typ", "nazev", "soubor", "radek", "poznamka", "stav"])
        for i, (typ, nazev, soubor, radek, poznamka) in enumerate(o["vstupni_body"], 1):
            minule = stare.get((typ, nazev, soubor), {})
            w.writerow([f"V-{i:03d}", typ, nazev, soubor, radek, poznamka or minule.get("poznamka", ""), minule.get("stav") or "nečteno"])
    prubeh("moduly")
    m = architektura.zpracuj(a.klon, a.jen, a.vystup, vstupni_body=o["vstupni_body"])
    prubeh("stopy k technologickým otázkám")
    t = otazky.zpracuj(a.klon, a.jen, a.vystup)
    prubeh("hotovo")
    print(f"Hotovo. Souborů: {o['souboru']}, vstupních bodů: {len(o['vstupni_body'])}, tabulek v dotazech: {len(o['tabulky'])}, komponent: {len(zaznamy)}, "
          f"modulů: {len(m['moduly'])}, podezření na hesla nebo klíče: {len(o['tajne'])}.")
    print(f"Ve složce {a.vystup} přečti nejdřív otisk.md, pak komponenty.md a moduly.md. Technologických otázek se stopou v kódu: {t['se_stopou']} z {t['otazek']} (technologie-stopy.md).")
    if upozorneni:
        print(upozorneni)
    return 0


if __name__ == "__main__":
    sys.exit(main())
