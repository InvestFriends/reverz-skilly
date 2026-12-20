#!/usr/bin/env python3
"""Technologické otázky: stejná sada pro každou aplikaci, ke každé otázce stopy z kódu a přehled napříč aplikacemi.

  python3 -I otazky.py KLON --vystup reverz/APLIKACE     # 14 hlavních otázek: stopy a arch odpovědí (hotové nepřepíše)
  python3 -I otazky.py KLON --vystup reverz/APLIKACE --vsechny     # přidá zbylé otázky, před přepisem nebo vypnutím
  python3 -I otazky.py --stav reverz/APLIKACE            # co je zodpovězené a co chybí
  python3 -I otazky.py --souhrn reverz                   # srovnání aplikací a dotazník pro správce a vlastníky

Otázky se čtou z references/technologicke-otazky.md; když tam nějakou přidáš, bude ve všem.
Stopy jsou vodítka podle vzorů v textu, ne odpovědi. Hodnoty hesel se nevypisují.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne as sp  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KATALOG = os.path.join(SKILL, "references", "technologicke-otazky.md")
SABLONA = os.path.join(SKILL, "assets", "technologie.md")
JISTOTY = ("ověřeno", "odvozeno", "neznámé", "netýká se")


def S(otazka, popis, vzor, pripony="", cesta="", citlive=False, velka=False, nutne=""):
    """Stopa: vzor v textu. Co je v první závorce vzoru, ukáže se jako hodnota.
    `nutne` jsou slova malými písmeny oddělená svislítkem: když v souboru není ani jedno, vzor se nezkouší. Bez nich se síto
    odvodí ze začátku vzoru, a když to nejde, zkouší se vzor na každém souboru, což u velkých repozitářů trvá."""
    vzor = re.compile(vzor, re.M if velka else re.M | re.I)
    return (otazka, popis, vzor, frozenset(pripony.split()), re.compile(cesta, re.I) if cesta else None, citlive, tuple(nutne.split("|")) if nutne else sp.predpony(vzor))


HODNOT_NA_STOPU = 100  # víc různých hodnot jedné stopy už nikdo nepřečte; dál se u ní nehledá


KOD_NET, KOD_JAVA = ".cs .vb", ".java .kt .groovy .scala .jsp"
STRANKY = ".html .htm .jsp .jspf .aspx .ascx .master .cshtml .vbhtml .php .phtml .asp .js .tpl .latte .xhtml .inc"
DATA = ".sql .ddl .pks .pkb .trg .cpy .dcl .java .cs .vb .php .xml .prisma"
STOPY = [
    S("T-03", "počet instancí", r"^\s*replicas:\s*(\d+)", ".yml .yaml"), S("T-03", "počítá s více servery", r"<distributable\s*/?>|\bloadBalancer|\bsticky\b", ".xml .config .yml .yaml .conf"),
    S("T-04", "pevná cesta na disku", r"(?<![\w/])([A-Za-z]:(?:\\\\?|/(?!/))(?:[\w .\-$]+(?:\\\\?|/)?){1,3})", ".java .cs .vb .php .asp .config .properties .ini .xml .bas .frm .cls .pas .bat .cmd .ps1 .yml", nutne=":\\|:/"),
    S("T-04", "pevná cesta na serveru", r"[\"'=>]\s*(/(?:opt|home|data|var|u\d\d|srv|export|mnt)/[\w./\-]{3,60})", ".java .php .properties .xml .sh .ksh .py .pl .yml .conf .ini"),
    S("T-04", "registry Windows", r"\bRegistry\.(?:LocalMachine|CurrentUser|GetValue)|HKEY_|RegOpenKey|\bGetSetting\(", ".cs .vb .bas .frm .cls .pas .cpp"),
    S("T-04", "volá knihovnu systému nebo COM", r"\[DllImport\(\"([^\"]+)|\bDeclare\s+(?:\w+\s+)*(?:Function|Sub)\s+\w+\s+Lib\s+\"([^\"]+)|\bCreateObject\(\s*\"([^\"]+)", ".cs .vb .bas .frm .cls .asp .vbs .php"),
    S("T-04", "pevná IP adresa", r"\b((?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3})\b(?![.\d])"), S("T-04", "úložiště certifikátů", r"\bX509Store\b|javax\.net\.ssl\.(?:keyStore|trustStore)\b"),
    S("T-05", "instalační postup", r"\A", ".md .txt .adoc .doc .docx .rst", r"(?:^|/)(?:readme|install|instalace|setup|deploy|nasazen)[^/]*$"),
    S("T-05", "instalátor", r"\A", ".wixproj .wxs .iss .nsi .vdproj"), S("T-09", "licenční soubor", r"\A", ".licx .lic .licenses"),
    S("T-10", "závislosti z vlastního repozitáře balíčků", r"<(?:repository|mirror|pluginRepository)>[\s\S]{0,300}?<url>\s*([^<\s]+)|<add\s+key=\"[^\"]*\"\s+value=\"(https?://[^\"]+|\\\\[^\"]+)\"|^registry\s*=\s*(\S+)",
      ".xml .config .npmrc", r"(?:pom\.xml|settings\.xml|nuget\.config|\.npmrc)$"),
    S("T-10", "knihovna mimo repozitář", r"<systemPath>\s*([^<]+)|<HintPath>\s*((?:[A-Za-z]:\\|\\\\|(?:\.\.\\){4,})[^<]+)", ".xml .csproj .vbproj"), S("T-10", "závislost na rozpracované verzi", r"<version>\s*([^<]*SNAPSHOT)", ".xml", r"pom\.xml$"),
    S("T-11", "nasazovací nástroj", r"\A", "", r"(?:^|/)(?:jenkinsfile[^/]*|azure-pipelines[^/]*\.ya?ml|\.gitlab-ci\.yml|bitbucket-pipelines\.yml|appveyor\.yml|buildspec\.yml|\.travis\.yml)$|\.pubxml$|^\.github/workflows/|(?:^|/)(?:ansible|puppet|helm)/"),
    S("T-11", "skript nasazení", r"\A", ".sh .bat .cmd .ps1 .ksh .py", r"(?:^|/)[^/]*(?:deploy|nasad|publish|release|install)[^/]*$"), S("T-11", "kopírování na server", r"\b(msdeploy|robocopy|xcopy|rsync|scp|pscp|winscp)\b", ".sh .bat .cmd .ps1 .ksh .xml .yml"),
    S("T-13", "nastavení pro prostředí", r"\A", "", r"(?:^|/)(?:application|appsettings|config|settings|web|app|log4j|hibernate|db)[\-_.](?:dev|development|test|tst|int|uat|stage|staging|prod|production|release|debug|local)[^/]*\.(?:properties|ya?ml|config|json|xml|ini|php)$"),
    S("T-13", "proměnné prostředí", r"\b(?:System\.getenv|GetEnvironmentVariable|getenv)\(\s*[\"']([\w.]+)", ".java .cs .vb .php .py .js .ts"), S("T-13", "nastavení v jiném souboru", r"configSource\s*=\s*\"([^\"]+)|<appSettings\s+file\s*=\s*\"([^\"]+)", ".config"),
    S("T-14", "změna databáze s cestou zpět", r"\bprotected\s+override\s+void\s+Down\b|<rollback>|^\s*def\s+downgrade\b", ".cs .xml .py"),
    S("T-16", "mapování objektů na tabulky", r"@Entity\b|<hibernate-mapping|:\s*DbContext\b|@MappedSuperclass|DataContext\b", ".java .cs .vb .xml .kt"), S("T-16", "ruční dotazy v kódu", r"\b(?:SqlCommand|OracleCommand|OleDbCommand|JdbcTemplate|PreparedStatement|createNativeQuery|mysqli?_query|pg_query|oci_parse|ADODB\.Recordset|TADOQuery)\b"),
    S("T-16", "volání procedur", r"CommandType\.StoredProcedure|prepareCall\(|\{\s*call\s+|@Procedure\b|SqlMapper.*StoredProcedure", nutne="storedprocedure|preparecall|call|@procedure"),
    S("T-17", "mazání nebo archivace dat", r"^(?!\s*(?://|\*|#|--)).*\b((?:archiv|purge|clean_?up|promaz|retention|housekeep)\w*)", ".sql .pkb .jcl .sh .ksh .bat .ps1 .yml .properties", nutne="archiv|purge|clean|promaz|retention|housekeep"),
    S("T-17", "mazání nebo archivace dat v kódu", r"\b((?:archiv|purge|cleanUp|promaz)\w*)\s*\(", ".java .cs .vb .php .py", nutne="archiv|purge|cleanup|promaz"),
    S("T-18", "řízené změny struktury", r"\A", "", r"(?:^|/)(?:db/migration|migrations?|liquibase|flyway|changelog)/|(?:^|/)V\d+__[^/]+\.sql$|db\.changelog"), S("T-18", "ruční skripty změn", r"\A", ".sql", r"(?:^|/)[^/]*(?:update|upgrade|alter|patch|zmena|release)[^/]*\.sql$"),
    S("T-19", "kolace databáze", r"\bCOLLATE\s+([\w]+)|NLS_LANG\s*=?\s*([\w.]+)", ".sql .ddl .sh .bat .config .xml .properties"), S("T-19", "kódování stránek nebo dat", r"(?:requestEncoding|responseEncoding|charset|CharacterEncoding|pageEncoding)\s*[=(:]\s*[\"']?([\w\-]{4,15})", ".config .xml .jsp .php .properties .aspx .html .asp"),
    S("T-19", "peníze v plovoucí čárce", r"\b(?:float|double|real|single)\s+\w*(?:cen|castk|částk|price|amount|total|suma|sazb)\w*", ".java .cs .vb .sql .php .pas .kt"),
    S("T-19", "čas bez pásma ze serveru", r"\b(DateTime\.Now|GETDATE\(\)|SYSDATE|new Date\(\))", ".cs .vb .java .sql .pkb"),
    S("T-20", "složka pro soubory v nastavení", r"^\s*(?:<add\s+key=\")?([\w.\-]*(?:upload|attach|priloh|export|import|temp|archiv|storage|share)[\w.\-]*(?:dir|path|folder|cesta|slozka)[\w.\-]*)", ".properties .config .ini .yml .xml"),
    S("T-22", "časový limit", r"\b(set(?:Read|Connect|Socket)Timeout\(\s*\d+|CommandTimeout\s*=\s*\d+|Connect(?:ion)? Timeout\s*=\s*\d+|(?:receive|send|socket|read|connection)_?-?Timeout\"?\s*[=:]\s*\"?[\d:]+)"),
    S("T-22", "opakování po chybě", r"@Retryable|\bPolly\b|maximumRedeliveries|CircuitBreaker|\bRetryPolicy\b|\bmaxRetries\b"),
    S("T-25", "způsob přihlášení na webu", r"<authentication\s+mode=\"(\w+)\"|<auth-method>\s*([\w\-]+)", ".config .xml"), S("T-25", "doménové přihlášení", r"\b(ldaps?://|LdapAuthenticationProvider|ActiveDirectoryMembershipProvider|SPNEGO|Kerberos|NTLM|DirectoryEntry|PrincipalContext)", ".java .cs .vb .php .py .pl .config .xml .properties .yml .conf .ini .asp .bas .frm"),
    S("T-25", "jednotné přihlášení", r"\b(SAML|OpenId ?Connect|OAuth2?|WsFederation|ADFS|Keycloak|CAS\b.{0,10}(?:server|client))"), S("T-25", "vlastní hesla", r"\b(MD5|SHA1|SHA-1|password_hash|bcrypt|BCrypt|PBKDF2|Rfc2898DeriveBytes|FormsAuthentication\.HashPassword\w*)\b"),
    S("T-25", "knihovna pro přihlášení", r"\b(spring-security|org\.springframework\.security|Microsoft\.AspNet\.Identity|IdentityServer|Apache Shiro|org\.apache\.shiro|LoginModule)\b"), S("T-25", "přihlašovací formulář", r"type\s*=\s*[\"']password[\"']|<(?:form|asp):password", STRANKY),
    S("T-26", "role v kódu", r"\[Authorize\(\s*Roles\s*=\s*\"([^\"]+)|@RolesAllowed\(\s*\{?\s*\"([^\"]+)|\b(?:isUserInRole|IsInRole|hasRole|hasAuthority)\(\s*[\"']([^\"']+)"),
    S("T-26", "role v nastavení", r"<role-name>\s*([^<]+?)\s*<|<allow\s+(?:roles|users)=\"([^\"]+)|<intercept-url\b[^>]*access=\"([^\"]+)", ".xml .config"), S("T-26", "tabulka rolí nebo práv", r"\bCREATE\s+TABLE\s+\S*?(\w*(?:role|prav[ao]|opravn|permission|privilege)\w*)", ".sql .ddl"),
    S("T-27", "připojení účtem domény", r"Integrated Security\s*=\s*(?:true|sspi)|Trusted_Connection\s*=\s*(?:yes|true)"), S("T-27", "běží pod cizím účtem", r"<identity\s+impersonate=\"true\"|<run-as>|\bWindowsIdentity\.Impersonate|\bUSER=\w+"),
    S("T-27", "připojení jménem a heslem (hodnoty neopisuj)", r"\b(?:Data Source|Server|Provider|DSN|Driver|Database)\s*=[^\"'\n]{0,200}\b(?:User ?Id|uid|user)\s*=|^\s*[\w.\-]*(?:jdbc|db|datasource|database|connection)[\w.\-]*\.?user(?:_?name)?\s*[=:]\s*\S", "", "", True),
    S("T-27", "jméno účtu v nastavení (hodnotu neopisuj)", r"name=\"(?:username|user)\"\s+value=\"[^\"$]+\"", ".xml .config", "", True),
    S("T-30", "délka relace", r"<session-timeout>\s*(\d+)|<sessionState\b[^>]*\btimeout=\"(\d+)\"|server\.(?:servlet\.)?session\.timeout\s*[=:]\s*(\S+)"), S("T-30", "kde leží relace", r"<sessionState\b[^>]*\bmode=\"(\w+)\"|session\.save_handler\s*=\s*(\S+)"),
    S("T-30", "stav v relaci", r"\bHttpSession\b|\bSession\[\"|\$_SESSION|@SessionScope|@SessionAttributes|@Scope\([^)]*session|\bDFHCOMMAREA\b", velka=True), S("T-30", "stav ve statické proměnné", r"\bstatic\s+(?:final\s+|readonly\s+|volatile\s+)*(?:\w+\.)*(?:Dictionary|Hashtable|HashMap|Map|List|ArrayList|ConcurrentHashMap|ConcurrentDictionary)\b[^=;(]*=\s*new", KOD_NET + " " + KOD_JAVA, velka=True),
    S("T-31", "hranice transakcí", r"@Transactional\b|\bTransactionScope\b|\bBeginTransaction\(|setAutoCommit\(\s*false|\bSYNCPOINT\b|<tx:method|@TransactionAttribute"), S("T-31", "úroveň izolace", r"\bIsolationLevel\.(\w+)|\bisolation\s*=\s*\"?(?:Isolation\.)?(\w+)|SET\s+TRANSACTION\s+ISOLATION\s+LEVEL\s+([\w ]+)"),
    S("T-31", "čtení rozpracovaných dat", r"\(\s*NOLOCK\s*\)"), S("T-31", "zamykání řádků", r"\bFOR\s+UPDATE\b|\(\s*UPDLOCK|EXEC\s+CICS\s+READ\b[^.]{0,200}\bUPDATE\b"), S("T-31", "hlídání souběžné změny", r"@Version\b|\browversion\b|\[Timestamp\]|<version\s+name=|ConcurrencyCheck", ".java .kt .cs .vb .xml .sql .ddl"),
    S("T-33", "velikost poolu nebo vláken", r"\b((?:maxActive|maxTotal|maximumPoolSize|maxPoolSize|Max Pool Size|maxThreads)\"?\s*[=:]\s*\"?\d+)"), S("T-34", "zálohování", r"\b(BACKUP\s+(?:DATABASE|LOG)|mysqldump|pg_dump|expdp|RMAN)\b", ".sql .sh .bat .ps1 .cmd .ksh .jcl"),
    S("T-35", "zvednutý časový limit", r"\b(CommandTimeout\s*=\s*(?:0|[1-9]\d{2,})|executionTimeout=\"\d{3,}|max_execution_time\W+\d{3,}|set_time_limit\(\s*(?:0|\d{3,}))"), S("T-35", "nápověda pro databázi", r"/\*\+\s*(\w+)|\bOPTION\s*\(\s*(\w+)|WITH\s*\(\s*INDEX", ".sql .pkb .java .cs .xml .vb .php"),
    S("T-35", "čekání v kódu", r"\bThread\.[Ss]leep\(\s*(\d+)|\bWAITFOR\s+DELAY\b|\busleep\("), S("T-36", "mezipaměť", r"(@Cacheable|<cache\b|\behcache\b|\bMemoryCache\b|HttpRuntime\.Cache|\bOutputCache\b|\bmemcached?\b|\bRedisTemplate\b|StackExchange\.Redis)"),
    S("T-37", "nastavení logování", r"\A", "", r"(?:^|/)(?:log4j2?|logback|log4net|nlog|logging|simplelogger)[^/]*\.(?:xml|properties|config|json)$"),
    S("T-37", "soubor s logem", r"<(?:file|param)\b[^>]*\bvalue=\"([^\"]+\.(?:log|txt))|<file>\s*([^<]+)|\.File\s*=\s*(\S+)|\bfileName\s*=\s*\"([^\"]+\.(?:log|txt))|error_log\s*=\s*(\S+)", ".xml .config .properties .ini"), S("T-37", "zápis do protokolu Windows", r"\bEventLog\.(?:WriteEntry|CreateEventSource)"),
    S("T-38", "kontrolní adresa", r"[\"'/](health\w*|actuator|heartbeat|isalive|ping)\b[\"'/]?", nutne="health|actuator|heartbeat|isalive|ping"), S("T-38", "stránka pro chyby", r"<error-page>|<customErrors\s+mode=\"(\w+)\"|\bApplication_Error\b"), S("T-38", "chyby posílá e-mailem", r"\b(SMTPAppender|SmtpAppender|MailAppender|ErrorMail|errorMail)\b"),
    S("T-39", "skript na opravu dat", r"\A", ".sql .sh .bat .ps1 .py", r"(?:^|/)[^/]*(?:oprava|fix|repair|korekce|hotfix|restart|rocni|uzaverka)[^/]*$"),
    S("T-42", "verze šifrování", r"\b(Ssl3|SSLv3|Tls1[0-3]?\b|Tls1[1-3]|TLSv1(?:\.[0-3])?|SecurityProtocolType\.\w+)", ".cs .vb .java .php .config .properties .xml .yml .conf"), S("T-42", "vypnutá kontrola certifikátu", r"ServerCertificateValidationCallback|TrustAll\w*|ALLOW_ALL_HOSTNAME|NoopHostnameVerifier|CURLOPT_SSL_VERIFYPEER\W+(?:false|0)|verify\s*=\s*False|rejectUnauthorized\W+false"),
    S("T-42", "vynucené HTTPS", r"<transport-guarantee>\s*(\w+)|requireSSL=\"(\w+)\"|\[RequireHttps\]|<redirect-http-to-https"), S("T-42", "volání bez šifrování", r"[\"'=>](http://(?!localhost|127\.|www\.w3|schemas?\.|[\w.]*(?:xmlsoap|java\.sun|jcp|apache|springframework|microsoft|mybatis|hibernate|w3|example|tempuri|jquery|oracle)\b)[\w.\-]+(?::\d+)?)", ".config .properties .java .cs .vb .php .yml .json"),
    S("T-43", "pole s osobními nebo citlivými údaji", r"\b(?!(?:get|set|is|has|find|validate)[A-Z_])(\w*(?:rodne_?cis|rodcis|birth_?(?:date|day|num)|datum_?naroz|date_?of_?birth|\bssn\b|passport|cislo_?op\b|iban|cislo_?uctu|account_?num|card_?(?:num|no)\b|credit_?card|cvv|diagnoz|e_?mail\b|telefon|phone)\w*)", DATA,
      nutne="rodne|rodcis|birth|naroz|ssn|passport|cislo|iban|account|card|cvv|diagnoz|mail|telefon|phone"),
    S("T-44", "kdo a kdy změnil", r"\b(\w*(?:changed_?by|modified_?by|updated_?by|created_?by|zmenil|vytvoril|last_?upd(?:ate)?_?user|audit\w*)\b)", DATA,
                                                                                                                                                                     nutne="changed|modified|updated|created|zmenil|vytvoril|last|audit"), S("T-44", "historie změn", r"\bCREATE\s+TABLE\s+\S*?(\w*(?:_hist|history|historie|_aud|audit|_log)\w*)|@Audited|SYSTEM_VERSIONING", ".sql .ddl .java"),
    S("T-45", "doplněk v prohlížeči", r"(classid\s*=\s*[\"']clsid:|<applet\b|application/x-(?:shockwave-flash|silverlight)|\.jnlp\b|\.xap\b|ActiveXObject)", STRANKY), S("T-45", "tisk z prohlížeče", r"window\.print\(\)", STRANKY), S("T-45", "instalace na stanici", r"<PublishUrl>|<InstallUrl>|ClickOnce", ".csproj .vbproj .application"),
    S("T-46", "kód jen pro Internet Explorer", r"(showModalDialog|document\.all\b|attachEvent\(|X-UA-Compatible|<script[^>]+vbscript|new ActiveXObject|\[if\s+(?:lte?\s+)?IE)", STRANKY + " .config"),
    S("T-47", "překlady", r"\A", "", r"(?:[_.](?:cs|en|de|sk|pl|fr|hu|ru)(?:[_\-][A-Za-z]{2})?\.(?:properties|resx|po|ya?ml|json|xlf|neon))$"), S("T-47", "generování dokumentů", r"\b(JasperFillManager|CrystalDecisions|ReportViewer|iTextSharp|com\.lowagie|itextpdf|FPDF|TCPDF|org\.apache\.poi|PHPExcel|Excel\.Application|EPPlus|ClosedXML)\b"),
    S("T-50", "technologie bez náhrady v novém .NET", r"\b(System\.Runtime\.Remoting|AppDomain\.CreateDomain|System\.EnterpriseServices|System\.Web\.UI|System\.ServiceModel\.(?:Activation|Web)|System\.Workflow)\b", KOD_NET + " .config .aspx"),
    S("T-50", "vnitřní třídy Javy odstraněné v novějších verzích", r"\b(sun\.misc\.BASE64\w+|com\.sun\.image\.codec|javax\.xml\.bind|sun\.reflect\.\w+)\b", KOD_JAVA), S("T-50", "balíky javax, které se v Jakarta EE 9 přejmenovaly", r"\bimport\s+(javax\.(?:servlet|persistence|ejb|jms|faces|ws\.rs|inject|mail))\b", KOD_JAVA),
    S("T-50", "funkce odstraněné z PHP", r"(?<![\w>:$])(mysql_(?:connect|query|fetch_\w+)|ereg(?:i|_replace)?|create_function|split|each|mcrypt_\w+)\s*\(|(\$HTTP_(?:GET|POST|SESSION|SERVER)_VARS)", ".php .inc .phtml .php3"),
    S("T-50", "zápis Pythonu 2", r"^\s*(print\s+[\"'\w])|\bexcept\s+\w+\s*,\s*\w+\s*:|\b(urllib2|raw_input)\b", ".py"), S("T-50", "staré spojení tabulek", r"=\s*[\w.]+\s*\(\+\)|\*=\s*[\w.]+\s*(?:and|order|$)", ".sql .pkb .pks .xml .trg"),
]
ZBYTECNE = re.compile(r"(?:^|/)(?:package-lock\.json|yarn\.lock|composer\.lock|[^/]+\.min\.(?:js|css))$|\.(?:wsdl|xsd|resx|svg)$", re.I)

# ---------------------------------------------------------------- katalog a arch odpovědí


def katalog() -> list[dict]:
    with open(KATALOG, encoding="utf-8") as f:
        text = f.read()
    otazky, oddil = [], ""
    for radek in text.splitlines():
        if radek.startswith("## "):
            oddil = radek[3:].strip()
        m = re.match(r"\|\s*(T-\d+)\s*(★?)\s*\|(.+)\|(.+)\|(.+)\|\s*$", radek)
        if m:
            otazky.append({"id": m.group(1), "hlavni": bool(m.group(2)), "oddil": oddil, "otazka": m.group(3).strip(), "kde": m.group(4).strip(), "koho": m.group(5).strip()})
    return otazky


def odpovedi(cesta: str) -> dict[str, dict]:
    """{T-01: {odpoved, jistota, dukaz}} z tabulek v technologie.md."""
    vysledek = {}
    with open(cesta, encoding="utf-8") as f:
        for radek in f:
            bunky = [b.strip() for b in re.split(r"(?<!\\)\|", radek.strip())[1:-1]]
            m = re.match(r"\**(T-\d+)", bunky[0]) if len(bunky) >= 5 else None
            if m:
                vysledek[m.group(1)] = {"odpoved": bunky[2], "jistota": bunky[3].strip("*[] ").lower(), "dukaz": bunky[4]}
    return vysledek


def je_zodpovezena(o: dict | None) -> bool:
    return bool(o and o["odpoved"] and o["jistota"] in ("ověřeno", "odvozeno", "netýká se"))


def radky_archu(otazky: list[dict]) -> str:
    radky, oddil = [], None
    for o in otazky:
        if o["oddil"] != oddil:
            oddil = o["oddil"]
            radky += ["", f"## {oddil}", "", "| ID | Otázka | Odpověď | Jistota | Doklad, nebo kdo může odpovědět |", "|---|---|---|---|---|"]
        radky.append(f"| {o['id']}{' ★' if o['hlavni'] else ''} | {o['otazka']} |  | neznámé | {o['koho']} |")
    return "\n".join(radky).strip()


def novy_arch(otazky: list[dict], nazev: str, verze: str) -> str:
    with open(SABLONA, encoding="utf-8") as f:
        text = f.read()
    return text.replace("{{APLIKACE}}", nazev).replace("{{VERZE}}", verze).replace("{{DATUM}}", cesky(date.today())).replace("{{OTAZKY}}", radky_archu(otazky))


def cesky(d: date) -> str:
    return f"{d.day}. {d.month}. {d.year}"


# ---------------------------------------------------------------- stopy


def nacti(slozka: str, jmeno: str) -> dict:
    cesta = os.path.join(slozka, jmeno)
    if not os.path.exists(cesta):
        return {}
    with open(cesta, encoding="utf-8") as f:
        return json.load(f)


def z_podkladu(slozka: str) -> dict[str, list[str]]:
    """Stopy z toho, co už zjistil otisk.py, komponenty.py a architektura.py."""
    o, k, m = nacti(slozka, "otisk.json"), nacti(slozka, "komponenty.json"), nacti(slozka, "moduly.json")
    r: dict[str, list[str]] = defaultdict(list)
    for z in k.get("komponenty", []):
        popis = f"{z['nazev']} {z['verze'] or '(verze neznámá)'}" + (f", {z['poznamka']}" if z["poznamka"] else "") + f": `{z['mista'][0]}`"
        for ot, druhy in (("T-01", ("běhové prostředí",)), ("T-02", ("aplikační server",)), ("T-03", ("operační systém",)), ("T-06", ("rámec",)), ("T-15", ("databáze",))):
            if z["druh"] in druhy:
                r[ot].append(popis)
        if z["druh"] == "binární knihovna" and (z["presnost"] == "neznámá" or "výrobce neuveden" in z["poznamka"]):
            r["T-08"].append(popis)
        if "licence" in z["poznamka"]:
            r["T-09"].append(popis)
        if z["podpora"].startswith("skončila"):
            r["T-49"].append(f"{z['nazev']} {z['verze']}: podpora {z['podpora']}")
            r["T-07"].append(f"{z['nazev']} {z['verze']}: podpora {z['podpora']}")
        if z["druh"] == "vývoj a testy" and z["pouziti"] == "test":
            r["T-48"].append(popis)
    if k and not any(z["podpora"] for z in k["komponenty"]):
        r["T-49"].append("konec podpory se ještě nezjišťoval: `komponenty.py KLON --vystup … --podpora`, nebo ručně podle odkazů v `komponenty.md`")
    h = o.get("historie") or {}
    if h:
        r["T-12"].append(f"rozebíraná verze: větev `{h['vetev']}`, commit `{h['sha'][:12]}` z {h['datum']}" + (f", poslední značky {', '.join(h['znacky'][:3])}" if h["znacky"] else ", značky verzí nejsou"))
        if h["novejsi_vetve"]:
            r["T-12"].append("novější větve: " + ", ".join(f"`{v}` ({d})" for v, d in h["novejsi_vetve"][:4]))
        r["T-40"] += [f"v historii je {a} (commitů: {p}, naposledy {d})" for a, p, d in h["autori"][:4]]
    for d in sorted((d for d in o.get("dokumentace", []) if not re.search(r"code_of_conduct|contributing|license|changelog", d, re.I)), key=lambda d: (d.count("/"), d))[:4]:
        r["T-40"].append(f"dokumentace: `{d}`")
    if o:
        objekty = Counter(x[0] for x in o["databazove_objekty"])
        if objekty:
            r["T-16"].append("v repozitáři jsou definované: " + ", ".join(f"{d.lower()} {p}" for d, p in objekty.most_common()))
        if o["tabulky"]:
            r["T-16"].append(f"tabulek v dotazech: {len(o['tabulky'])}")
        r["T-21"] += [f"{d}: `{c}` ({p}×), `{kde}`" for d, c, p, kde in o["napojeni"] if d != "databáze v paměti"][:12]
        r["T-20"] += [f"{d}: `{c}`, `{kde}`" for d, c, p, kde in o["napojeni"] if d in ("sdílená složka", "přenos souborů")][:5]
        druhy = defaultdict(list)
        for typ, nazev, soubor, radek, _ in o["vstupni_body"]:
            druhy[typ].append(f"`{soubor}:{radek}`")
        for typ, mista in druhy.items():
            ot = "T-24" if typ in ("plánovaná úloha", "dávka JCL", "databázová úloha", "úloha na pozadí") else "T-23" if typ.startswith("služba") and typ != "služba Windows" or typ == "příjem zpráv" else "T-47" if typ == "sestava" else ""
            if ot:
                r[ot].append(f"{typ}: {len(mista)}, první {mista[0]}")
        if o["tajne"]:
            r["T-41"].append(f"podezření na heslo nebo klíč v repozitáři: {len(o['tajne'])}, třeba " + ", ".join(f"`{c}:{ra}`" if ra else f"`{c}`" for c, ra, _ in o["tajne"][:4]))
        if o["projekty"]:
            r["T-10"].append(f"sestavovacích souborů: {len(o['projekty'])}, první `{o['projekty'][0]}`")
    if m:
        r["T-28"] += [f"{c['nazev']}: {c['druh']}" + (f", závisí na {', '.join(c['zavisi'])}" if c["zavisi"] else "") + f", `{c['kde']}`" for c in m["casti"][:12]]
        if m["moduly"]:
            r["T-29"].append(f"modulů {len(m['moduly'])}, kruhových závislostí {len(m['kruhy'])}, vazeb proti vrstvám {len(m['proti_vrstvam'])} (odhad), viz `moduly.md`")
            vazeb = Counter(x for a, b, *_ in m["vazby"] for x in (a, b))
            volne = [x["jmeno"] for x in m["moduly"] if vazeb[x["cesta"]] <= 1 and x["radku"] > 100]
            if volne:
                r["T-32"].append("moduly nejvýš s jednou vazbou: " + ", ".join(f"`{v}`" for v in volne[:8]))
            souboru = sum(x["dotyka_se"].get("soubory", {}).get("souboru", 0) for x in m["moduly"])
            if souboru:
                prvni = next(x["dotyka_se"]["soubory"]["poprve"] for x in m["moduly"] if "soubory" in x["dotyka_se"])
                r["T-20"].append(f"práce se soubory: {souboru} souborů kódu, první `{prvni}`")
        r["T-48"].append(f"souborů s testy: {m['testu']}" if m["testu"] else "automatické testy se nenašly")
    return r


def z_textu(koren: str, jen: str, otazky: set | None = None) -> dict[str, list[str]]:
    """Stopy jen k vybraným otázkám, ostatní vzory se na velkém repozitáři zbytečně pouští na každý soubor."""
    stopy = [(i, s) for i, s in enumerate(STOPY) if otazky is None or s[0] in otazky]
    nalezy: dict[tuple, list] = {}
    hodnot, plne = Counter(), set()  # kolik různých hodnot už stopa má; které dosáhly stropu
    cesty = sp.seznam_souboru(koren, jen)
    cizi_slozky = sp.cizi_prefixy(cesty)
    for c in cesty:
        jen_jmenem = sp.test_jen_jmenem(c)  # EMailTest.java mimo složku testů: test to být nemusí, rozhodne obsah
        if sp.je_cizi(c, cizi_slozky) or sp.je_generovany(c) or ZBYTECNE.search(c) or (sp.TESTY.search(c) and not jen_jmenem):
            continue
        ext, text, nizky = sp.pripona(c), None, ""
        for i, (ot, popis, vzor, pripony, cesta, citlive, sito) in stopy:
            if i in plne or pripony and ext not in pripony or cesta and not cesta.search(c):
                continue
            if vzor.pattern == r"\A":  # stačí, že soubor existuje
                z = nalezy.setdefault((i, ""), [0, f"`{c}`"])
                z[0] += 1
                continue
            if text is None:
                if ext in sp.BINARNI_KNIHOVNY or ext in sp.DOKUMENTY or ext in sp.SOUBORY_KLICU or ext not in sp.KOD and ext not in sp.NASTAVENI and ext not in ("", ".html", ".htm", ".inc"):
                    text = ""
                else:
                    text = sp.precti(os.path.join(koren, c))[0] or ""
                    if ext not in sp.KOD and len(text) > 300_000:
                        text = ""
                    if ext in (".xml", ".config"):
                        text = re.sub(r"<!--[\s\S]*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
                    if sp.ma_cizi_hlavicku(c, text) or (jen_jmenem and sp.je_test(c, text)):  # knihovna přibalená pod vlastním jménem; skutečný test
                        text = ""
                nizky = text.lower()
            if not text or not sp.muze_sedet(sito, nizky):
                continue
            videne = set()
            for m in vzor.finditer(text):
                hodnota = "" if citlive else " ".join(next((g for g in m.groups() if g), "").split())[:70]
                klic = hodnota.lower().replace("_", "")
                if klic in videne:
                    continue
                videne.add(klic)
                if (i, klic) not in nalezy:
                    hodnot[i] += 1
                z = nalezy.setdefault((i, klic), [0, f"`{c}:{text.count(chr(10), 0, m.start()) + 1}`", hodnota])
                z[0] += 1
                if len(videne) >= 12:
                    break
            if hodnot[i] >= HODNOT_NA_STOPU:
                plne.add(i)
    r: dict[str, list[str]] = defaultdict(list)
    podle_stopy = defaultdict(list)
    for (i, _), z in nalezy.items():
        podle_stopy[i].append(z)
    for i, skupina in sorted(podle_stopy.items()):
        ot, popis = STOPY[i][0], STOPY[i][1]
        skupina.sort(key=lambda z: -z[0])
        if len(skupina) == 1 or len(skupina[0]) < 3 or not skupina[0][2]:
            z = skupina[0]
            r[ot].append(popis + (f" `{z[2]}`" if len(z) > 2 and z[2] else "") + f": {z[1]}" + (f" (souborů: {z[0]})" if z[0] > 1 else ""))
        else:
            r[ot].append(popis + ": " + "; ".join(f"`{z[2]}` {z[1]}" + (f" ({z[0]} souborů)" if z[0] > 4 else "") for z in skupina[:5])
                         + (f" a {'nejméně ' if i in plne else ''}{len(skupina) - 5} dalších hodnot" if len(skupina) > 5 else ""))
    return r


def zpracuj(koren: str, jen: str, vystup: str, vsechny: bool = False) -> dict:
    """Společný vstup pro příkazovou řádku i pro otisk.py. Hotové odpovědi nikdy nepřepíše."""
    arch = os.path.join(vystup, "technologie.md")
    v_archu = odpovedi(arch) if os.path.exists(arch) else {}
    otazky = [o for o in katalog() if vsechny or o["hlavni"] or o["id"] in v_archu]
    podklady, text = z_podkladu(vystup), z_textu(koren, jen, {o["id"] for o in otazky})
    adresa, nazev = sp.adresa_repozitare(koren)
    nazev = (nazev or os.path.basename(os.path.abspath(koren))) + (f" / {jen.strip('/')}" if jen else "")
    r = [f"# Stopy k technologickým otázkám: {nazev}", "",
         "Vodítka podle vzorů v textu, ne odpovědi. Než některou použiješ, otevři dané místo. Odpovědi piš do `technologie.md`.", ""]
    bez = []
    for o in otazky:
        stopy = podklady.get(o["id"], []) + text.get(o["id"], [])
        if not stopy:
            bez.append(o)
            continue
        r += [f"## {o['id']}{' ★' if o['hlavni'] else ''} {o['otazka']}", ""] + [f"- {s}" for s in stopy[:14]] + ([f"- … a dalších {len(stopy) - 14}"] if len(stopy) > 14 else []) + [""]
    if bez:
        r += ["## V repozitáři se k nim nic nenašlo", "", "Nenašel je vzor, to ještě neznamená, že odpověď v kódu není. Kde hledat, je v katalogu otázek.", ""]
        r += [f"- {o['id']}{' ★' if o['hlavni'] else ''} {o['otazka']} Zeptat se: {o['koho']}." for o in bez]
    os.makedirs(vystup, exist_ok=True)
    with open(os.path.join(vystup, "technologie-stopy.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")
    novy, chybi = False, [o for o in otazky if o["id"] not in v_archu]
    if os.path.exists(arch) and vsechny and chybi:
        with open(arch, "a", encoding="utf-8") as f:
            f.write("\n" + radky_archu(chybi) + "\n")
    if not os.path.exists(arch):
        sha = sp.git_text(koren, "rev-parse", "HEAD").strip()
        verze = f"[`{sha[:12]}`]({adresa}/commit/{sha})" if sha and adresa else f"`{sha[:12]}`" if sha else "bez gitu"
        with open(arch, "w", encoding="utf-8") as f:
            f.write(novy_arch(otazky, nazev, verze))
        novy = True
    return {"otazek": len(otazky), "se_stopou": len(otazky) - len(bez), "novy": novy}


# ---------------------------------------------------------------- stav a srovnání aplikací


def stav(slozka: str) -> int:
    arch = os.path.join(slozka, "technologie.md") if os.path.isdir(slozka) else slozka
    if not os.path.exists(arch):
        print(f"Soubor {arch} neexistuje. Připraví ho: otazky.py KLON --vystup {slozka}", file=sys.stderr)
        return 2
    o = odpovedi(arch)
    otazky = [q for q in katalog() if q["id"] in o]
    pocty = Counter(o[q["id"]]["jistota"] if q["id"] in o and (o[q["id"]]["odpoved"] or o[q["id"]]["jistota"] == "neznámé") else "bez odpovědi" for q in otazky)
    hotovo = sum(1 for q in otazky if je_zodpovezena(o.get(q["id"])))
    print(f"Zodpovězeno {hotovo} z {len(otazky)}: " + ", ".join(f"{j} {p}" for j, p in pocty.most_common()) + ".")
    chybi = [q for q in otazky if not je_zodpovezena(o.get(q["id"]))]
    if chybi:
        hlavni = [q["id"] for q in chybi if q["hlavni"]]
        print("Hlavní (★) bez odpovědi: " + (", ".join(hlavni) or "žádná") + ".")
        for koho, pocet in Counter(q["koho"] for q in chybi).most_common():
            print(f"  zeptat se, {koho}: " + ", ".join(q["id"] for q in chybi if q["koho"] == koho))
    return 0


def bez_odkazu(text: str) -> str:
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("`", "").replace("\\|", "|").strip()


def zapis_csv(cesta: str, radky: list[list]) -> None:
    with open(cesta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        for radek in radky:
            w.writerow(["'" + h if isinstance(h, str) and h.startswith(("=", "+", "-", "@")) else h for h in radek])


def souhrn(slozka: str) -> int:
    aplikace = {}
    for a in sorted(os.listdir(slozka)):
        if os.path.isfile(os.path.join(slozka, a, "technologie.md")):
            aplikace[a] = odpovedi(os.path.join(slozka, a, "technologie.md"))
    if not aplikace:
        print(f"Ve složce {slozka} není žádný technologie.md.", file=sys.stderr)
        return 2
    otazky = [q for q in katalog() if any(q["id"] in o for o in aplikace.values())]
    poradi = [q for q in otazky if q["hlavni"]] + [q for q in otazky if not q["hlavni"]]

    def bunka(o):
        if o is None:  # u téhle aplikace se otázka nekladla
            return ""
        if not o or not o["odpoved"]:
            return "?"
        return bez_odkazu(o["odpoved"]) + ("" if o["jistota"] == "ověřeno" else f" [{o['jistota']}]")

    zapis_csv(os.path.join(slozka, "technologie-prehled.csv"), [["aplikace"] + [f"{q['id']} {q['otazka']}" for q in poradi]] + [[a] + [bunka(o.get(q["id"])) for q in poradi] for a, o in aplikace.items()])

    dotaznik, vyplnene = os.path.join(slozka, "dotaznik.csv"), {}
    if os.path.exists(dotaznik):  # co už lidé vyplnili, se nesmí ztratit
        with open(dotaznik, encoding="utf-8-sig", newline="") as f:
            vyplnene = {(x["aplikace"], x["id"]): x["odpoved"] for x in csv.DictReader(f, delimiter=";") if (x.get("odpoved") or "").strip()}
    radky, prenest = [], []
    for q in sorted(otazky, key=lambda q: q["koho"]):
        for a, o in aplikace.items():
            odpoved = vyplnene.get((a, q["id"]), "")
            if q["id"] in o and not je_zodpovezena(o[q["id"]]):
                radky.append([q["koho"], a, q["id"], q["otazka"], odpoved])
                if odpoved:
                    prenest.append(f"{a} {q['id']}")
    zapis_csv(dotaznik, [["koho se ptat", "aplikace", "id", "otazka", "odpoved"]] + radky)

    r = [f"# Technologické otázky napříč aplikacemi ({len(aplikace)})", "", f"Stav k {cesky(date.today())}. Srovnání odpovědí je v `technologie-prehled.csv`, nezodpovězené otázky podle toho, koho se ptát, v `dotaznik.csv`.", "",
         "| Aplikace | Zodpovězeno | Z toho ověřeno | Hlavní (★) bez odpovědi |", "|---|---|---|---|"]
    for a, o in aplikace.items():
        hotovo = [q for q in otazky if je_zodpovezena(o.get(q["id"]))]
        r.append(f"| {a} | {len(hotovo)} z {len(o)} | {sum(1 for q in hotovo if o[q['id']]['jistota'] == 'ověřeno')} | {', '.join(q['id'] for q in otazky if q['hlavni'] and q not in hotovo) or 'žádná'} |")
    r += ["", "## Koho se na co zeptat", "", "| Koho | Otázek | Aplikací | Které otázky |", "|---|---|---|---|"]
    for koho in sorted({x[0] for x in radky}):
        jeho = [x for x in radky if x[0] == koho]
        r.append(f"| {koho} | {len(jeho)} | {len({x[1] for x in jeho})} | {', '.join(sorted({x[2] for x in jeho}))} |")
    for q in (q for q in otazky if q["hlavni"]):
        r += ["", f"## {q['id']} {q['otazka']}", "", "| Aplikace | Odpověď |", "|---|---|"] + [f"| {a} | {bunka(o.get(q['id'])).replace('|', chr(92) + '|')} |" for a, o in aplikace.items()]
    with open(os.path.join(slozka, "technologie-prehled.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")
    print(f"Hotovo. Aplikací: {len(aplikace)}, nezodpovězených otázek: {len(radky)}. Výstup: technologie-prehled.md, technologie-prehled.csv a dotaznik.csv ve složce {slozka}.")
    if prenest:
        print(f"V dotazníku jsou odpovědi, které ještě nejsou v technologie.md ({len(prenest)}): " + ", ".join(prenest[:10]) + (" …" if len(prenest) > 10 else ""))
    return 0


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("klon", nargs="?", help="složka s kódem")
    p.add_argument("--jen", default="", help="jen podsložka")
    p.add_argument("--vystup", help="složka aplikace v reverz/ (mimo rozebíraný repozitář)")
    p.add_argument("--vsechny", action="store_true", help="všechny otázky z katalogu, nejen hlavní (★)")
    p.add_argument("--stav", metavar="SLOZKA", help="co je v technologie.md zodpovězené")
    p.add_argument("--souhrn", metavar="SLOZKA", help="srovnat všechny aplikace ve složce a připravit dotazník")
    a = p.parse_args()
    if a.stav:
        return stav(a.stav)
    if a.souhrn:
        return souhrn(a.souhrn)
    if not a.klon or not a.vystup:
        p.error("zadej složku s kódem a --vystup, nebo --stav, nebo --souhrn")
    if not os.path.isdir(a.klon):
        print(f"Složka {a.klon} neexistuje.", file=sys.stderr)
        return 2
    if os.path.abspath(a.vystup).startswith(os.path.abspath(a.klon) + os.sep):
        print("Výstup nepatří do rozebíraného repozitáře, zvol složku mimo něj.", file=sys.stderr)
        return 2
    v = zpracuj(a.klon, a.jen, a.vystup, a.vsechny)
    print(f"Hotovo. Otázek: {v['otazek']}, se stopou v kódu: {v['se_stopou']}. Stopy jsou v {os.path.join(a.vystup, 'technologie-stopy.md')}, "
          + ("prázdný arch odpovědí v technologie.md." if v["novy"] else "hotové odpovědi v technologie.md zůstaly."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
