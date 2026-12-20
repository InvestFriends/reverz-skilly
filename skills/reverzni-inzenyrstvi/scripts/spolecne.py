"""Společný základ všech skriptů.

Jen standardní knihovna. Nic tu nespouští kód z rozebíraného repozitáře: soubory se
čtou jako text a git se volá s vypnutými háčky.
"""
from __future__ import annotations

import bisect
import csv
import os
import re
import subprocess
import sys
import unicodedata

try:
    import re._parser as _sre  # Python 3.11+
except ImportError:  # pragma: no cover
    import sre_parse as _sre

# ---------------------------------------------------------------- výstup na konzoli


def priprav_konzoli() -> None:
    """Windows konzole neumí vždy UTF-8; raději nahradit znak než spadnout."""
    for proud in (sys.stdout, sys.stderr):
        try:
            proud.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


# ---------------------------------------------------------------- git


def git(repo: str, *argumenty: str, vstup: bytes | None = None, limit: int = 600) -> bytes | None:
    """Zavolá git jen pro čtení. Vrátí výstup, nebo None, když příkaz selže."""
    prikaz = [
        "git", "-C", repo,
        "-c", "core.quotepath=off",
        "-c", "core.fsmonitor=false",
        "-c", "core.hooksPath=" + os.devnull,
        "-c", "color.ui=false",
        *argumenty,
    ]
    prostredi = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_PAGER="cat")
    try:
        beh = subprocess.run(prikaz, input=vstup, capture_output=True, timeout=limit, env=prostredi)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return beh.stdout if beh.returncode == 0 else None


def git_text(repo: str, *argumenty: str) -> str:
    vystup = git(repo, *argumenty)
    return vystup.decode("utf-8", "replace").strip() if vystup else ""


def adresa_repozitare(repo: str) -> tuple[str, str]:
    """Vrátí (web adresa bez přihlašovacích údajů, 'vlastnik/repozitar'); prázdné, když není remote."""
    url = git_text(repo, "config", "--get", "remote.origin.url")
    if not url:
        return "", ""
    url = re.sub(r"^git@([^:]+):", r"https://\1/", url)
    url = re.sub(r"^ssh://(?:[^@/]+@)?", "https://", url)
    url = re.sub(r"^(https?://)[^@/]+@", r"\1", url)
    url = re.sub(r"\.git/?$", "", url).rstrip("/")
    shoda = re.search(r"https?://[^/]+/(?:.*/)?([^/]+/[^/]+)$", url)
    return (url, shoda.group(1)) if shoda else (url, "")


def seznam_souboru(koren: str, jen: str = "") -> list[str]:
    """Cesty souborů v repozitáři (u složky bez gitu všechny soubory), volitelně jen z podsložky."""
    if git(koren, "rev-parse", "HEAD") is not None:
        cesty = [c for c in (git(koren, "ls-files", "-z") or b"").decode("utf-8", "replace").split("\0") if c]
    else:
        cesty = [os.path.relpath(os.path.join(a, f), koren).replace(os.sep, "/") for a, _, fs in os.walk(koren)
                 for f in fs if "/.git/" not in a.replace(os.sep, "/") + "/"]
    jen = jen.strip("/").replace("\\", "/")
    return sorted(c for c in cesty if not jen or c.startswith(jen + "/"))


def bez_diakritiky(text: str) -> str:
    return "".join(z for z in unicodedata.normalize("NFD", text) if not unicodedata.combining(z))


# ---------------------------------------------------------------- jazyky podle přípon

KOD = {
    # Java
    ".java": "Java", ".kt": "Kotlin", ".scala": "Scala", ".groovy": "Groovy",
    ".jsp": "JSP", ".jspf": "JSP", ".jspx": "JSP", ".tag": "JSP", ".xhtml": "JSF/XHTML", ".gsp": "GSP",
    ".drl": "Drools",
    # .NET a Microsoft
    ".cs": "C#", ".vb": "VB.NET", ".fs": "F#",
    ".aspx": "ASP.NET WebForms", ".ascx": "ASP.NET WebForms", ".master": "ASP.NET WebForms",
    ".asax": "ASP.NET WebForms", ".ashx": "ASP.NET WebForms", ".asmx": "ASP.NET WebForms", ".svc": "WCF",
    ".cshtml": "Razor", ".vbhtml": "Razor", ".razor": "Razor", ".xaml": "XAML",
    ".asp": "Classic ASP", ".asa": "Classic ASP",
    ".frm": "VB6/VBA", ".bas": "VB6/VBA", ".cls": "VB6/VBA", ".vbs": "VBScript", ".wsf": "VBScript",
    # databáze
    ".sql": "SQL", ".ddl": "SQL", ".pks": "PL/SQL", ".pkb": "PL/SQL", ".pck": "PL/SQL", ".pls": "PL/SQL",
    ".plb": "PL/SQL", ".prc": "PL/SQL", ".fnc": "PL/SQL", ".trg": "PL/SQL", ".tps": "PL/SQL", ".tpb": "PL/SQL",
    # mainframe a AS/400
    ".cbl": "COBOL", ".cob": "COBOL", ".cobol": "COBOL", ".pco": "COBOL", ".cpy": "COBOL copybook",
    ".jcl": "JCL", ".proc": "JCL", ".bms": "CICS BMS", ".csd": "CICS CSD", ".psb": "IMS", ".dbd": "IMS",
    ".dcl": "DB2 DCLGEN", ".pli": "PL/I", ".pl1": "PL/I", ".asm": "Assembler", ".mac": "Assembler",
    ".rpg": "RPG", ".rpgle": "RPG", ".sqlrpgle": "RPG", ".clp": "CL (AS/400)", ".clle": "CL (AS/400)",
    ".dspf": "DDS (AS/400)", ".pf": "DDS (AS/400)", ".lf": "DDS (AS/400)", ".ezt": "Easytrieve",
    ".rexx": "REXX", ".rex": "REXX",
    # desktop devadesátých let
    ".pas": "Delphi/Pascal", ".dpr": "Delphi/Pascal", ".dpk": "Delphi/Pascal", ".dfm": "Delphi formulář",
    ".srw": "PowerBuilder", ".sru": "PowerBuilder", ".srd": "PowerBuilder", ".srf": "PowerBuilder",
    ".srm": "PowerBuilder", ".sra": "PowerBuilder", ".srs": "PowerBuilder", ".prg": "FoxPro",
    ".lss": "LotusScript", ".abap": "ABAP",
    # web a skripty
    ".php": "PHP", ".php3": "PHP", ".php4": "PHP", ".php5": "PHP", ".phtml": "PHP",
    ".latte": "Latte (Nette)", ".tpl": "Šablony", ".twig": "Šablony",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".vue": "Vue", ".coffee": "CoffeeScript", ".mxml": "Flex", ".as": "ActionScript",
    ".py": "Python", ".rb": "Ruby", ".erb": "Ruby", ".rake": "Ruby", ".go": "Go", ".rs": "Rust",
    ".swift": "Swift", ".pl": "Perl", ".pm": "Perl", ".cgi": "Perl", ".tcl": "Tcl",
    ".sh": "Shell", ".ksh": "Shell", ".bash": "Shell", ".csh": "Shell",
    ".bat": "Batch", ".cmd": "Batch", ".ps1": "PowerShell", ".psm1": "PowerShell",
    ".c": "C", ".h": "C/C++ hlavičky", ".pc": "Pro*C", ".cpp": "C++", ".cc": "C++", ".cxx": "C++",
    ".hpp": "C/C++ hlavičky", ".rc": "Windows resource", ".idl": "IDL",
    ".f": "Fortran", ".for": "Fortran", ".f77": "Fortran", ".f90": "Fortran",
    ".xsl": "XSLT", ".xslt": "XSLT",
    # sestavy a ETL
    ".dtsx": "SSIS", ".rdl": "SSRS", ".rdlc": "SSRS", ".jrxml": "JasperReports",
}

NASTAVENI = {
    ".xml", ".config", ".properties", ".yml", ".yaml", ".json", ".ini", ".conf", ".cfg", ".cnf", ".env",
    ".toml", ".neon", ".wsdl", ".xsd", ".resx", ".csproj", ".vbproj", ".vbp", ".sln", ".gradle", ".ctl",
    ".params", ".parm", ".prm", ".edmx", ".dbml", ".tld", ".wsdd", ".reg", ".inf", ".dproj",
}

BINARNI_KNIHOVNY = {
    ".dll", ".exe", ".ocx", ".jar", ".war", ".ear", ".class", ".so", ".lib", ".tlb", ".msi", ".cab", ".bpl",
    ".dcu", ".pbl", ".pbd", ".fmb", ".fmx", ".pll", ".rpt", ".nsf", ".ntf", ".mdb", ".accdb", ".mde",
    ".scx", ".vcx", ".frx", ".dbf", ".xap", ".swf", ".pyc", ".xlsm", ".xlsb",
}

SOUBORY_KLICU = {".pfx", ".p12", ".jks", ".keystore", ".pem", ".key", ".ppk", ".snk", ".kdb", ".kdbx"}

DOKUMENTY = {".md", ".txt", ".doc", ".docx", ".pdf", ".rtf", ".chm", ".hlp", ".odt", ".adoc", ".rst", ".vsd", ".vsdx"}

# ---------------------------------------------------------------- cizí a generovaný kód

CIZI_SLOZKY = re.compile(
    r"(?:^|/)(?:node_modules|bower_components|jspm_packages|vendor|vendors|third[-_]?party|3rd[-_]?party|"
    r"\.mvn|\.gradle|\.yarn|wwwroot/lib|site-packages)/|"
    r"(?:^|/)packages/[^/]+\.\d+(?:\.\d+)+[^/]*/",
    re.I,
)
CIZI_SOUBORY = re.compile(
    r"(?:^|/)(?:jquery|bootstrap|modernizr|angular|knockout|react|respond|popper|prototype|scriptaculous|"
    r"dojo|ext-all|mootools|yui|tiny_?mce|ckeditor|fckeditor|prettify|underscore|backbone|moment|require|"
    r"html5shiv|font-?awesome|handlebars|swfobject|esm/popper|umd/popper|microsoftajax|webforms/|_references)"
    r"[^/]*\.(?:js|css|ts|map)$|"
    r"\.min\.(?:js|css)$|-vsdoc\.js$|(?:^|/)(?:gradlew|mvnw)(?:\.(?:bat|cmd))?$|"
    r"(?:^|/)scripts/webforms/|\.d\.ts$",
    re.I,
)
# popis aplikace, ne aplikace: hledat v nich vstupní body nebo dotazy by dávalo falešné nálezy
SLOZKY_DOKUMENTACE = re.compile(r"(?:^|/)(?:docs?|documentation|dokumentace|site|xdoc|javadoc|apidocs)/", re.I)
GENEROVANE_SOUBORY = re.compile(
    r"\.designer\.(?:cs|vb)$|\.g\.(?:i\.)?cs$|(?:^|/)reference\.(?:cs|vb)$|\.generated\.\w+$|"
    r"(?:^|/)(?:bin|obj|target|dist|build/classes|generated|generated-sources|temporaryasmfiles)/",
    re.I,
)
GENEROVANA_HLAVICKA = re.compile(
    r"<auto-?generated|auto-?generated by|generated by (?:the )?(?:protocol|a tool|axis|wsimport|jaxb|xjc|antlr|"
    r"javacc|hibernate tools|jasper|swagger|openapi)|do not edit|do not modify",
    re.I,
)
TESTY = re.compile(
    r"(?:^|/)(?:test|tests|spec|specs|__tests__|src/(?:test|it))/|"
    r"(?:Test|Tests|TestCase|IT)\.(?:java|cs|vb|php|kt)$|(?:[._]test|[._]spec)\.(?:js|jsx|ts|tsx|py|rb|go)$|"
    r"(?:^|/)test_[^/]+\.py$|\.Tests?/",
)
# Jméno třídy zakončené na Test ještě test neznamená: EMailTest bývá proces, QualityTest číselník zkoušek, AmtInWords_IT
# italština. Mimo složky s testy proto o takovém souboru rozhoduje obsah: skutečný test se hlásí k testovacímu rámci.
TESTY_SLOZKA = re.compile(r"(?:^|/)(?:test|tests|spec|specs|__tests__|src/(?:test|it))/|\.Tests?/")
TESTY_JMENO_TRIDY = re.compile(r"(?:Test|Tests|TestCase|IT)\.(?:java|cs|vb|php|kt)$")
ZNAMKY_TESTU = re.compile(
    r"org\.junit|junit\.framework|org\.testng|org\.mockito|org\.assertj|org\.hamcrest|@Test\b|@ParameterizedTest\b|@RunWith\b|@ExtendWith\b|"
    r"NUnit\.Framework|\bXunit\b|Microsoft\.VisualStudio\.TestTools|[\[<](?:Test|TestMethod|TestFixture|TestClass|Fact|Theory)\b|"
    r"PHPUnit|extends\s+\\?(?:\w+\\)*\w*TestCase\b|kotlin\.test|io\.kotest")


def test_jen_jmenem(cesta: str) -> bool:
    """Soubor, který na test vypadá jen jménem třídy a neleží ve složce s testy."""
    return TESTY_JMENO_TRIDY.search(cesta) is not None and TESTY_SLOZKA.search(cesta) is None


def je_test(cesta: str, text: str | None = None) -> bool:
    """Test podle cesty; kde o tom svědčí jen jméno třídy, rozhodne obsah souboru, pokud ho volající má."""
    if not TESTY.search(cesta):
        return False
    if text is None or not test_jen_jmenem(cesta):
        return True
    return ZNAMKY_TESTU.search(text) is not None


# Knihovna přibalená pod vlastním jménem (billboard.js, d3.v6.js, pdf.mjs) se podle cesty nepozná, podle začátku souboru ano:
# poznámka určená k zachování (/*!), licence volného softwaru, adresa projektu s verzí nebo obal pro více způsobů načtení.
# Vlastní kód firmy takovou hlavičku skoro nikdy nemá; co se takhle vyřadilo, vypisuje otisk, aby se to dalo zkontrolovat.
SKRIPTY_PROHLIZECE = {".js", ".mjs", ".cjs"}
CIZI_HLAVICKA = re.compile(
    r"@licen[sc]e\b|@licstart\b|@preserve\b|"
    r"/\*![\s\S]{0,400}?(?:\bv?\d+\.\d+(?:\.\d+)*\b|copyright|\(c\)|licen[sc]e)|"
    r"(?:released|licensed|distributed)\s+under\s+(?:the\s+)?(?:MIT|BSD|Apache|ISC|MPL|LGPL)\b|"
    r"\b(?:MIT|BSD|Apache|ISC)\s+licen[sc]e\b|"
    r"\A\s*(?://|/\*+)\s*https?://\S+\s+v?\d+\.\d+|"
    r"created by the \w+ downloader|"
    r"typeof\s+exports\s*={2,3}\s*[\"']object[\"']\s*&&\s*typeof\s+module\s*!={1,2}|[\"']object[\"']\s*={2,3}\s*typeof\s+exports\s*&&|"
    r"typeof\s+define\s*={2,3}\s*[\"']function[\"']\s*&&\s*define\.amd|[\"']function[\"']\s*={2,3}\s*typeof\s+define\s*&&\s*define\.amd",
    re.I,
)
# Složka mezi skripty webu, která má vlastní soubor s licencí, je stažená knihovna (js/pdf.js/LICENSE).
JMENA_LICENCI = {"LICENSE", "LICENSE.txt", "LICENSE.md", "LICENCE", "LICENCE.txt", "LICENCE.md", "COPYING", "COPYING.txt"}
SLOZKY_SKRIPTU = {"js", "javascript", "scripts", "lib", "libs", "static", "assets", "plugins", "ext", "external", "extern", "contrib"}
KOD_PROHLIZECE = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".coffee", ".as", ".mxml", ".xsl", ".xslt"}

# Skripty, které databázi postupně mění. Nejsou to části aplikace: stejný objekt v nich bývá definovaný mnohokrát a platí
# poslední provedená definice.
MIGRACE = re.compile(r"(?:^|/)(?:migrations?|migration[-_][\w\-]+|migrace|upgrades?|updates?|patch(?:es)?|changelogs?|liquibase|flyway|db/migrate|deltas?)/|"
                     r"(?:^|/)V\d+(?:[._]\d+)*__[^/]+\.sql$", re.I)

# ---------------------------------------------------------------- poznání technologií z názvů souborů

ZNAKY = [
    ("Maven", r"(?:^|/)pom\.xml$"), ("Gradle", r"(?:^|/)build\.gradle(?:\.kts)?$"), ("Ant", r"(?:^|/)build\.xml$"),
    ("Java web (web.xml)", r"web-inf/web\.xml$"), ("JSP", r"\.jspx?$"), ("Struts 1", r"struts-config[^/]*\.xml$"),
    ("Struts 2", r"(?:^|/)struts\.xml$"), ("JSF", r"faces-config\.xml$"), ("EJB", r"ejb-jar\.xml$"),
    ("Hibernate (XML)", r"\.hbm\.xml$"), ("Spring (XML)", r"(?:applicationcontext|-servlet|spring)[^/]*\.xml$"),
    ("GWT", r"\.gwt\.xml$"), ("OSGi (Eclipse)", r"\.target$|(?:^|/)osgi-inf/|(?:^|/)(?:plugin|feature)\.xml$"), ("JasperReports", r"\.jrxml$"), ("Drools", r"\.drl$"), ("Axis", r"\.wsdd$"),
    (".NET", r"\.(?:csproj|vbproj|sln)$"), ("WebForms", r"\.aspx$"), ("ASP.NET MVC/Razor", r"\.(?:cshtml|vbhtml)$"),
    ("WCF", r"\.svc$"), ("ASMX", r"\.asmx$"), ("WPF/XAML", r"\.xaml$"), ("Entity Framework (edmx)", r"\.edmx$"),
    ("LINQ to SQL", r"\.dbml$"), ("SSIS", r"\.dtsx$"), ("SSRS", r"\.rdlc?$"), ("Crystal Reports", r"\.rpt$"),
    ("BizTalk", r"\.(?:btproj|odx|btm)$"), ("VB6", r"\.vbp$"), ("Classic ASP", r"\.asp$"),
    ("COBOL", r"\.(?:cbl|cob|cobol|pco)$"), ("JCL", r"\.jcl$"), ("CICS", r"\.(?:bms|csd)$"), ("IMS", r"\.(?:psb|dbd)$"),
    ("PL/I", r"\.(?:pli|pl1)$"), ("RPG (AS/400)", r"\.(?:rpg|rpgle|sqlrpgle)$"),
    ("PL/SQL", r"\.(?:pks|pkb|pck|pls|plb)$"), ("Oracle Forms", r"\.(?:fmb|pll)$"),
    ("Delphi", r"\.(?:dpr|dfm|dproj)$"), ("PowerBuilder", r"\.(?:pbl|srw|srd|pbt)$"), ("FoxPro", r"\.(?:scx|vcx|pjx)$"),
    ("Access", r"\.(?:mdb|accdb|mde)$"), ("Excel s makry", r"\.(?:xlsm|xlsb|xla)$"), ("Lotus Notes", r"\.(?:nsf|ntf)$"),
    ("ABAP", r"\.abap$"), ("Nette", r"(?:\.latte|\.neon|presenter\.php)$"), ("Composer (PHP)", r"(?:^|/)composer\.json$"),
    ("WordPress", r"(?:^|/)wp-(?:config|login)\.php$"), ("PHP", r"\.(?:php|php3|phtml)$"),
    ("Node.js", r"(?:^|/)package\.json$"), ("Bower", r"(?:^|/)bower\.json$"), ("Angular", r"(?:^|/)angular\.json$"),
    ("Python", r"(?:^|/)(?:requirements[^/]*\.txt|setup\.py|pyproject\.toml|pipfile)$"),
    ("Ruby", r"(?:^|/)gemfile$"), ("Go", r"(?:^|/)go\.mod$"), ("Rust", r"(?:^|/)cargo\.toml$"),
    ("Perl", r"\.(?:pl|pm|cgi)$"), ("Flex/Flash", r"\.mxml$"), ("Silverlight", r"\.xap$"), ("Pro*C", r"\.pc$"),
    ("C/C++", r"\.(?:vcproj|vcxproj|dsp|dsw)$|(?:^|/)(?:makefile|cmakelists\.txt)$"),
    ("Docker", r"(?:^|/)(?:dockerfile[^/]*|docker-compose[^/]*\.ya?ml)$"), ("Jenkins", r"(?:^|/)jenkinsfile[^/]*$"),
    ("GitHub Actions", r"^\.github/workflows/[^/]+\.ya?ml$"), ("Azure Pipelines", r"azure-pipelines[^/]*\.ya?ml$"),
    ("GitLab CI", r"(?:^|/)\.gitlab-ci\.yml$"), ("Kubernetes/Helm", r"(?:^|/)(?:chart\.yaml|kustomization\.ya?ml)$"),
]
ZNAKY = [(nazev, re.compile(vzor, re.I)) for nazev, vzor in ZNAKY]


def pripona(cesta: str) -> str:
    jmeno = cesta.rsplit("/", 1)[-1]
    return "." + jmeno.rsplit(".", 1)[1].lower() if "." in jmeno[1:] else ""


def cizi_prefixy(cesty) -> tuple[str, ...]:
    """Začátky cest složek se staženými knihovnami, které prozradil vlastní soubor s licencí.
    Složka, ve které je i kód pro server (PHP, Java, C#…), se nebere: to bývá vlastní modul aplikace s přiloženou licencí."""
    cesty = list(cesty)
    kandidati = set()
    for c in cesty:
        slozka, _, jmeno = c.rpartition("/")
        if slozka and jmeno in JMENA_LICENCI and any(x in SLOZKY_SKRIPTU for x in slozka.lower().split("/")[:-1]):
            kandidati.add(slozka)
    if not kandidati:
        return ()
    se_serverovym_kodem = set()
    for c in cesty:
        ext = pripona(c)
        if ext in KOD and ext not in KOD_PROHLIZECE:
            slozka = c.rpartition("/")[0]
            while slozka and slozka not in se_serverovym_kodem:
                se_serverovym_kodem.add(slozka)
                slozka = slozka.rpartition("/")[0]
    return tuple(sorted(k + "/" for k in kandidati - se_serverovym_kodem))


def je_cizi(cesta: str, prefixy: tuple[str, ...] = ()) -> bool:
    """Cizí knihovna podle cesty; `prefixy` jsou složky z cizi_prefixy()."""
    return bool(CIZI_SLOZKY.search(cesta) or CIZI_SOUBORY.search(cesta) or (prefixy and cesta.startswith(prefixy)))


def ma_cizi_hlavicku(cesta: str, text: str) -> bool:
    """Skript pro prohlížeč, který se hlavičkou hlásí jako hotová knihovna (viz CIZI_HLAVICKA)."""
    return pripona(cesta) in SKRIPTY_PROHLIZECE and CIZI_HLAVICKA.search(text[:800]) is not None


ZDROJOVE_SLOZKY = {"src", "source", "sources", "java", "main", "app", "lib", "classes", "webapp", "web-inf", "kotlin", "scala", "php", "python", "code"}


def je_dokumentace(cesta: str) -> bool:
    """Soubor ve složce s dokumentací. Složka doc uvnitř zdrojového stromu je ale balík s kódem (src/…/acct/doc jsou
    účetní doklady, ne příručka), a ten se přeskočit nesmí."""
    m = SLOZKY_DOKUMENTACE.search(cesta)
    return bool(m) and not any(cast in ZDROJOVE_SLOZKY for cast in cesta[:m.start()].lower().split("/"))


def je_generovany(cesta: str) -> bool:
    return bool(GENEROVANE_SOUBORY.search(cesta))


def technologie(cesty) -> dict[str, str]:
    """{technologie: první soubor, podle kterého se pozná}; cizí knihovny se nepočítají."""
    nalez: dict[str, str] = {}
    zbyva = list(ZNAKY)
    for cesta in cesty:
        if not zbyva:
            break
        if je_cizi(cesta):
            continue
        for polozka in zbyva[:]:
            if polozka[1].search(cesta):
                nalez[polozka[0]] = cesta
                zbyva.remove(polozka)
    return nalez


# ---------------------------------------------------------------- čtení textu včetně starých kódování

CESKE = set("áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ")
MAX_SOUBOR = 2_000_000


def dekoduj(data: bytes) -> tuple[str | None, str]:
    """Vrátí (text, kódování). Text je None u binárních dat.

    Staré české systémy bývají ve Windows-1250, ISO-8859-2 nebo CP852, skripty ze SQL Serveru
    v UTF-16. Vybírá se kódování, ve kterém vyjde nejvíc českých písmen a nejmíň nesmyslů.
    """
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace"), "utf-16"
    if b"\0" in data[:8000]:
        return None, "binární"
    try:
        return data.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        pass
    vzorek = data[:200_000]
    if vzorek and sum(1 for b in vzorek if b in (9, 10, 13) or 32 <= b < 127) / len(vzorek) < 0.6:
        return None, "binární"
    nejlepsi, nejskore = "cp1252", 0
    for kod in ("cp1250", "iso8859_2", "cp852"):
        text = vzorek.decode(kod, "replace")
        skore = 0
        for znak in text:
            if znak in CESKE:
                skore += 1
            elif "\x80" <= znak <= "\x9f" or "─" <= znak <= "▟" or znak == "�":
                skore -= 3
        if skore > nejskore:
            nejlepsi, nejskore = kod, skore
    return data.decode(nejlepsi, "replace"), {"iso8859_2": "iso-8859-2"}.get(nejlepsi, nejlepsi)


def precti(cesta: str, maximum: int = MAX_SOUBOR) -> tuple[str | None, str]:
    try:
        if os.path.islink(cesta):
            return None, "odkaz"
        if os.path.getsize(cesta) > maximum:
            return None, "velký"
        with open(cesta, "rb") as soubor:
            return dekoduj(soubor.read())
    except OSError:
        return None, "nečitelný"


class Radky:
    """Převod pozice v textu na číslo řádku bez opakovaného počítání."""

    def __init__(self, text: str):
        self.zacatky = [0]
        pozice = text.find("\n")
        while pozice != -1:
            self.zacatky.append(pozice + 1)
            pozice = text.find("\n", pozice + 1)

    def cislo(self, pozice: int) -> int:
        return bisect.bisect_right(self.zacatky, pozice)


# ---------------------------------------------------------------- přihlašovací údaje

_SLOVO = (r"(?:password|passwd|passphrase|pwd|heslo|secret|api[_\-.]?key|access[_\-.]?key|"
          r"(?:auth|access|api|bearer|refresh|oauth|client|user)[_\-.]?token)")


def _nektere(*slova):
    return lambda n: any(s in n for s in slova)


# Třetí položka je síto: dostane text malými písmeny a řekne, jestli vzor vůbec může sedět. Nález nemění, jen šetří čas.
# Vzory s volným začátkem jinak zkoušejí každý znak každého souboru a na velkém repozitáři to dělá minuty.
_ADRESA_S_HESLEM = re.compile(r"://[^\s/@]{4,165}@")
_HESLO_ROVNA_SE = re.compile(r"(?:password|pwd)\s*=")
_SLOVA_HESLA = ("password", "passwd", "passphrase", "pwd", "heslo", "secret", "key", "token")
TAJNE_VSUDE = [
    ("soukromý klíč", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY"), _nektere("-----begin")),
    ("klíč AWS", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), _nektere("akia", "asia")),
    ("token GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b"),
     _nektere("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"), _nektere("xoxa-", "xoxb-", "xoxp-", "xoxr-", "xoxs-")),
    ("klíč Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"), _nektere("aiza")),
    ("přihlášení v adrese", re.compile(r"\b[a-z][a-z0-9+.\-]{1,15}://[^\s/:@\"'<>]{1,80}:(?P<h>[^\s/@\"'<>]{3,80})@", re.I),
     lambda n: "://" in n and "@" in n and _ADRESA_S_HESLEM.search(n) is not None),
    ("heslo v připojení k databázi", re.compile(
        r"(?:data source|server|user id|uid|initial catalog|database|dsn)\s*=[^\n\"']{0,300}?"
        r"\b(?:password|pwd)\s*=\s*(?P<h>[^;\"'\s<>]{2,})", re.I),
     lambda n: ("password" in n or "pwd" in n) and _HESLO_ROVNA_SE.search(n) is not None),
    ("heslo v XML", re.compile(
        r"\b(?:name|key|property)\s*=\s*\"[^\"]{0,80}" + _SLOVO + r"[^\"]{0,20}\"\s+value\s*=\s*\"(?P<h>[^\"]{3,})\"", re.I),
     lambda n: "value" in n and any(s in n for s in _SLOVA_HESLA)),
    ("heslo v XML", re.compile(r"\b(?:password|passwd|pwd)\s*=\s*\"(?P<h>[^\"]{3,})\"", re.I), _nektere("password", "passwd", "pwd")),
    ("heslo v XML", re.compile(r"<[\w:.\-]{0,40}(?:password|passwd|pwd|heslo|secret)>(?P<h>[^<\s]{3,})</", re.I),
     _nektere("password>", "passwd>", "pwd>", "heslo>", "secret>")),
    ("heslo v JCL", re.compile(r"^//.*\bPASSWORD=\(?(?P<h>[\w$#@]{3,8})", re.I | re.M), _nektere("password=")),
]
TAJNE_V_KODU = ("heslo přímo v kódu", re.compile(
    r"\b[\w.\-]{0,40}" + _SLOVO + r"\w{0,12}[\"']?\s*(?:=>|:=|=|:)\s*[\"'](?P<h>[^\"'\s]{4,})[\"']", re.I))
SLOVO_HESLA = re.compile(_SLOVO, re.I)
_SLOVO_HESLA_MALE = re.compile(_SLOVO)  # na text převedený na malá písmena, bez re.I je několikrát rychlejší
TAJNE_V_NASTAVENI = ("heslo v nastavení", re.compile(
    r"^[ \t]*[\w.\-]{0,60}" + _SLOVO + r"[\w.\-]{0,20}[ \t]*[=:][ \t]*[\"']?(?P<h>[^\"'\s#;,<>]{3,})", re.I | re.M))
ZASTUPNE = re.compile(
    r"^(?:\$[\{\(\w]|%|\{\{|\{\d|@|#\{|\*+$|x{3,}$|\.{3}|<|\[|/|\\)|"
    r"^(?:null|none|nil|true|false|empty|string|undefined|text|password|passwd|pwd|heslo|token|secret|"
    r"change_?me|your[\w\-]*|todo|example|required|optional|hidden|input|submit|label|integrated|encrypted)$|"
    r"[()]|:$",
    re.I,
)


def cisty_cobol(text: str) -> str:
    """Bez komentářů (sloupec 7), pořadových čísel (sloupce 1-6) a poznámek za sloupcem 72. Řádky i sloupce zůstanou na místě."""
    radky = []
    for r in text.split("\n"):
        radky.append("" if len(r) > 6 and r[6] in "*/" else "      " + r[6:72] if re.match(r"^(?:\d{6}| {6}|[\w$#@+\-* ]{6})[ \-dD]", r) else r)
    return "\n".join(radky)


def predpony(vzor: re.Pattern) -> tuple[str, ...] | None:
    """Doslovné začátky, jimiž musí každá shoda vzoru začínat, malými písmeny. None, když je určit nejde.
    Python neumí rychle přeskočit text u vzorů typu \\b(?:a|b|c), na velkých repozitářích to stojí minuty.
    Síto `any(p in text.lower() for p in predpony)` vyřadí soubory, kde vzor najít nemůže, výsledek se nezmění."""
    def zacatky(polozky) -> list[str] | None:
        polozky = [x for x in polozky]
        while polozky and polozky[0][0] == _sre.AT:
            polozky.pop(0)
        if not polozky:
            return None
        op, av = polozky[0]
        if op == _sre.BRANCH:
            vysledek = []
            for vetev in av[1]:
                r = zacatky(vetev)
                if r is None:
                    return None
                vysledek += r
            return vysledek
        if op == _sre.SUBPATTERN:
            return zacatky(av[-1])
        doslovne = ""
        for op2, av2 in polozky:
            if op2 != _sre.LITERAL:
                break
            doslovne += chr(av2)
        return [doslovne.lower()] if len(doslovne) >= 3 else None
    try:
        r = zacatky(_sre.parse(vzor.pattern, vzor.flags))
    except Exception:  # neznámá podoba stromu v jiné verzi Pythonu, síto se prostě nepoužije
        return None
    return tuple(sorted(set(r))) if r else None


def muze_sedet(vzor_predpony: tuple[str, ...] | None, nizky_text: str) -> bool:
    return vzor_predpony is None or any(p in nizky_text for p in vzor_predpony)


def najdi_tajne(text: str, ext: str, nizky: str | None = None) -> list[tuple[int, str]]:
    """[(řádek, druh)]. Samotnou hodnotu nevrací nikdy, aby nemohla protéct do výstupu.
    `nizky` je text malými písmeny, pokud ho volající už má; jinak se spočítá tady."""
    if nizky is None:
        nizky = text.lower()
    vzory = [(druh, vzor) for druh, vzor, sito in TAJNE_VSUDE if sito(nizky)]
    # rychlé síto, dlouhé vzory níž se jinak zbytečně pouští na každé slovo
    slovo = any(s in nizky for s in _SLOVA_HESLA) and _SLOVO_HESLA_MALE.search(nizky) is not None
    if slovo and (ext in NASTAVENI or ext in ("", ".sh", ".ksh", ".bat", ".cmd")):
        vzory.append(TAJNE_V_NASTAVENI)
    if slovo and ext in KOD:
        vzory.append(TAJNE_V_KODU)
    nalez: dict[int, str] = {}
    radky = None
    for druh, vzor in vzory:
        for shoda in vzor.finditer(text):
            hodnota = shoda.groupdict().get("h")
            if hodnota is not None and ZASTUPNE.search(hodnota):
                continue
            radky = radky or Radky(text)
            nalez.setdefault(radky.cislo(shoda.start("h") if hodnota is not None else shoda.start()), druh)
    return sorted(nalez.items())


# ---------------------------------------------------------------- věcné a strojové změny

# Jména lidí (Mendel, Jenkins) se nesmí splést s nástroji, proto celé tvary a hranice slov.
BOT = re.compile(
    r"\[bot\]|\bbot\b|dependabot|renovate|\bsnyk|greenkeeper|github-actions|^jenkins$|jenkins[-_ ]?(?:ci|user|build)|"
    r"\bsonar(?:qube|cloud)|whitesource|mend-for|semantic-release|service.?account|^svc[-_.]|^srv[-_.]|"
    r"build[-_ ]?(?:agent|user|server)|^tfs|teamcity",
    re.I,
)
STROJOVA_ZPRAVA = re.compile(
    r"^(?:chore\(deps|build\(deps|bump |update dependency|update [\w.\-/@:]+ to v?\d|"
    r"merge pull request #\d+ from [\w.\-]+/(?:renovate|dependabot|snyk)|\[maven-release-plugin\]|"
    r"(?:add|create|update|delete) (?:codeowners|license|security\.md|readme)\b)",
    re.I,
)


def je_vecna_zmena(autor: str, zprava: str) -> bool:
    """False u robotů a u hromadných zásahů do README, licence nebo CODEOWNERS.

    Datum posledního commitu u starých repozitářů často patří robotovi; o životě aplikace neříká nic.
    """
    return not (BOT.search(autor or "") or STROJOVA_ZPRAVA.search(zprava or ""))


# ---------------------------------------------------------------- seznam vstupních bodů (vstupni-body.csv)

SLOUPCE_VSTUPU = ["id", "typ", "nazev", "soubor", "radek", "poznamka", "stav", "oblast"]
STAVY = ("nečteno", "přečteno", "zběžně", "vynecháno", "mrtvé")
STAVY_S_DUVODEM = ("vynecháno", "mrtvé")
_STAV_BEZ_HACKU = {bez_diakritiky(s): s for s in STAVY}


def rozloz_stav(stav: str | None) -> tuple[str, str]:
    """„vynecháno: kopie“ -> („vynecháno“, „kopie“). Prázdný stav je „nečteno“; neznámý vrátí („“, původní text).
    Snese zápis bez háčků a s velkým písmenem, v tabulkovém editoru se to stává."""
    text = (stav or "").strip()
    if not text:
        return "nečteno", ""
    zaklad, _, duvod = text.partition(":")
    znamy = _STAV_BEZ_HACKU.get(bez_diakritiky(zaklad.strip().lower()), "")
    return (znamy, duvod.strip()) if znamy else ("", text)


def chyba_stavu(stav: str | None) -> str:
    """Prázdný text, když je stav v pořádku; jinak co je na něm špatně."""
    zaklad, duvod = rozloz_stav(stav)
    if not zaklad:
        return f"neznámý stav „{duvod}“ (povolené: přečteno, zběžně, vynecháno: důvod, mrtvé: důvod, nečteno)"
    if zaklad in STAVY_S_DUVODEM and len(duvod) < 3:
        return f"stav „{zaklad}“ nemá důvod (piš „{zaklad}: proč“)"
    return ""


def cislo_bodu(oznaceni: str) -> int:
    m = re.match(r"V-(\d+)$", (oznaceni or "").strip())
    return int(m.group(1)) if m else 0


def dopln_cisla(radky: list[dict]) -> int:
    """Řádkům připsaným ručně bez čísla dá další volné V-xxx. Vrátí, kolika."""
    nejvyssi, doplneno = max([cislo_bodu(r["id"]) for r in radky] + [0]), 0
    for r in radky:
        if not cislo_bodu(r["id"]):
            nejvyssi, doplneno = nejvyssi + 1, doplneno + 1
            r["id"] = f"V-{nejvyssi:03d}"
    return doplneno


def nacti_vstupy(cesta: str) -> list[dict]:
    """Řádky vstupni-body.csv jako slovníky. Starším souborům sloupec oblast chybí, doplní se prázdný;
    sloupce, které si někdo přidal navíc, zůstanou."""
    if not os.path.exists(cesta):
        return []
    with open(cesta, encoding="utf-8-sig", newline="") as f:
        surove = list(csv.DictReader(f, delimiter=";"))
    radky = []
    for r in surove:
        r = {k: (v or "").strip() for k, v in r.items() if isinstance(k, str) and isinstance(v, (str, type(None)))}
        if any(r.values()):
            radky.append({**{s: "" for s in SLOUPCE_VSTUPU}, **r})
    return radky


def zapis_vstupy(cesta: str, radky: list[dict]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(cesta)), exist_ok=True)
    navic = list(dict.fromkeys(k for r in radky for k in r if k not in SLOUPCE_VSTUPU))
    with open(cesta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(SLOUPCE_VSTUPU + navic)
        for r in radky:
            w.writerow([r.get(s, "") for s in SLOUPCE_VSTUPU + navic])


def pokryti(radky: list[dict]) -> dict:
    """Počty stavů a věta o pokrytí, která patří na začátek každého předání."""
    pocty = {s: 0 for s in STAVY}
    pocty["neznámý stav"] = 0
    bez_duvodu = {s: 0 for s in STAVY_S_DUVODEM}
    for r in radky:
        zaklad, duvod = rozloz_stav(r.get("stav"))
        pocty[zaklad or "neznámý stav"] += 1
        if zaklad in STAVY_S_DUVODEM and len(duvod) < 3:
            bez_duvodu[zaklad] += 1
    celkem = len(radky)
    casti = [f"{pocty['přečteno']} z {celkem} vstupních bodů přečteno celé"]
    for pocet, popis in ((pocty["zběžně"], "zběžně"), (pocty["vynecháno"] - bez_duvodu["vynecháno"], "vynecháno s důvodem"), (pocty["mrtvé"] - bez_duvodu["mrtvé"], "mrtvých")):
        if pocet:
            casti.append(f"{pocet} {popis}")
    casti.append(f"{pocty['nečteno']} nečteno")
    if sum(bez_duvodu.values()):
        casti.append(f"{sum(bez_duvodu.values())} vynecháno nebo označeno za mrtvé bez důvodu")
    if pocty["neznámý stav"]:
        casti.append(f"{pocty['neznámý stav']} s neplatným stavem")
    return {"celkem": celkem, "pocty": pocty, "veta": ", ".join(casti) + "."}
