#!/usr/bin/env python3
"""Stavba kódu: z jakých částí se skládá, kdo na kom závisí a čeho se která část dotýká.

  python3 -I architektura.py KLON --vystup reverz/APLIKACE
  python3 -I architektura.py KLON --vystup reverz/APLIKACE --modulu 25     # jemnější (víc) nebo hrubší (míň) dělení

Výstup: moduly.md (souhrn s diagramem) a moduly.json (všechny vazby i s místy).

Závislosti se čtou z importů, using, uses, include, odkazů mezi projekty, volání programů a jmen tříd.
Volání přes reflexi, řetězec v nastavení nebo databázi v nich být nemusí, takže "nikdo na to neodkazuje"
neznamená "je to mrtvé". Vrstvy jsou odhad podle jmen a obsahu, potvrdí je až čtení kódu.
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne as sp  # noqa: E402

JAVA = {".java", ".kt", ".groovy", ".scala"}
WEB_JAVA = {".jsp", ".jspf", ".jspx", ".tag", ".xhtml"}
NET = {".cs", ".aspx", ".ascx", ".master", ".ashx", ".asmx", ".svc", ".cshtml", ".asax"}
VB = {".vb", ".vbhtml"}
PHP = {".php", ".php3", ".phtml", ".inc"}
JS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue"}
COBOL = {".cbl", ".cob", ".cobol", ".pco"}
DRUH_MAINFRAME = {".cpy": "copybooky", ".dcl": "copybooky", ".mac": "copybooky", ".jcl": "dávky JCL", ".proc": "dávky JCL", ".bms": "obrazovky", ".csd": "transakce CICS",
                  ".psb": "popisy IMS", ".dbd": "popisy IMS", ".asm": "podprogramy", ".pli": "podprogramy", ".pl1": "podprogramy", **{e: "programy" for e in COBOL}}
MAINFRAME = set(DRUH_MAINFRAME)
VB6 = {".frm", ".bas", ".cls", ".ctl", ".dsr"}
PB = {".srw", ".sru", ".srd", ".sra", ".srm", ".srf", ".srs"}
SQL = {".sql", ".ddl", ".pks", ".pkb", ".pck", ".pls", ".plb", ".prc", ".fnc", ".trg"}
POHLEDY = WEB_JAVA | {".aspx", ".ascx", ".master", ".cshtml", ".vbhtml", ".phtml", ".latte", ".tpl", ".twig", ".html", ".htm", ".gsp", ".erb", ".bms", ".dfm", ".xaml"}
SLOVA = re.compile(r"[A-Za-z_]\w*")
RETEZEC = re.compile(r"\"[^\"\n]{5,}\"|'[^'\n]{5,}'")

# ---------------------------------------------------------------- co soubor nabízí a na co odkazuje


class Kod:
    """Rejstřík jmen v repozitáři a vazby mezi soubory."""

    def __init__(self, cesty: list[str]):
        self.cesty = set(cesty)
        self.mala = {c.lower(): c for c in cesty}  # odkazy ve Windows nehlídají velikost písmen
        self.podle_jmena: dict[str, list[str]] = defaultdict(list)
        self.pohledy: dict[str, list[str]] = defaultdict(list)  # "kosik/detail" -> obrazovky; kontroler je volá jménem
        for c in cesty:
            self.podle_jmena[c.rsplit("/", 1)[-1].lower()].append(c)
            if sp.pripona(c) in POHLEDY and c.count("/") >= 1:
                self.pohledy["/".join(c.lower().rsplit(".", 1)[0].split("/")[-2:])].append(c)
        self.tridy: dict[str, list[str]] = defaultdict(list)  # plné jméno třídy -> soubory
        self.baliky: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))  # balík -> jméno -> soubory
        self.jmena: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))  # svět -> jméno -> soubory
        self.vazby: dict[tuple[str, str], int] = Counter()

    def nabizi_tridu(self, balik: str, jmeno: str, cesta: str) -> None:
        self.tridy[f"{balik}.{jmeno}" if balik else jmeno].append(cesta)
        self.baliky[balik][jmeno].append(cesta)

    def vazba(self, odkud: str, kam: str | None) -> None:
        if kam and kam != odkud:
            self.vazby[odkud, kam] += 1

    def vazba_jmenem(self, odkud: str, kandidati: list[str], nejvys: int = 3) -> None:
        """Stejné jméno mívá víc souborů (kopie aplikace vedle sebe). Platí ten, který leží nejblíž."""
        if odkud in kandidati:
            return
        shoda = {c: len(os.path.commonprefix([posixpath.dirname(odkud).split("/"), posixpath.dirname(c).split("/")])) for c in kandidati}
        blizke = [c for c in kandidati if shoda[c] == max(shoda.values())]
        if len(blizke) <= nejvys:
            for c in blizke:
                self.vazba(odkud, c)

    def soubor(self, cil: str, odkud: str, pripony: tuple[str, ...] = ("",)) -> str | None:
        """Najde soubor podle relativní cesty: od odkazujícího souboru, pak od každé nadřazené složky."""
        cil = cil.replace("\\", "/").lstrip("~").split("?")[0]
        zaklad = posixpath.dirname(odkud)
        while True:
            for p in pripony:
                cesta = posixpath.normpath(posixpath.join(zaklad, cil.lstrip("/") + p)).lower()
                if cesta in self.mala:
                    return self.mala[cesta]
            if not zaklad:
                return None
            zaklad = posixpath.dirname(zaklad)


def bez_komentaru(t: str) -> str:
    return re.sub(r"/\*[\s\S]*?\*/|(?m:(?<![:\w\"'])//.*$)", " ", t)


def nabidka(k: Kod, cesta: str, ext: str, t: str, koreny_vb: dict[str, str]) -> None:
    jmeno = cesta.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    if ext in JAVA:
        m = re.search(r"^\s*package\s+([\w.]+)", t, re.M)
        balik = m.group(1) if m else ""
        for j in {jmeno, *re.findall(r"^(?:public\s+|abstract\s+|final\s+|open\s+|data\s+)*(?:class|interface|enum|object|trait)\s+(\w+)", t, re.M)}:
            k.nabizi_tridu(balik, j, cesta)
    elif ext == ".cs":
        prostory = re.findall(r"^\s*namespace\s+([\w.]+)", t, re.M) or [""]
        for j in set(re.findall(r"\b(?:class|interface|struct|enum|record)\s+([A-Z_]\w*)", bez_komentaru(t))):
            k.nabizi_tridu(prostory[0], j, cesta)
    elif ext == ".vb":
        slozka, koren = posixpath.dirname(cesta), ""
        while slozka and slozka not in koreny_vb:
            slozka = posixpath.dirname(slozka)
        koren = koreny_vb.get(slozka, "")
        m = re.search(r"^\s*Namespace\s+([\w.]+)", t, re.M | re.I)
        balik = ".".join(x for x in (koren, m.group(1) if m else "") if x)
        for j in set(re.findall(r"^\s*(?:\w+\s+)*(?:Class|Module|Interface|Structure|Enum)\s+(\w+)", t, re.M | re.I)):
            k.nabizi_tridu(balik, j, cesta)
    elif ext in PHP:
        m = re.search(r"^\s*(?:<\?php\s+)?namespace\s+([\w\\]+)", t, re.M)
        for j in set(re.findall(r"^\s*(?:abstract\s+|final\s+)*(?:class|interface|trait)\s+(\w+)", t, re.M | re.I)):
            k.nabizi_tridu("php:" + (m.group(1) if m else ""), j, cesta)
    elif ext in MAINFRAME:
        m = re.search(r"PROGRAM-ID\.\s*['\"]?([\w$#@\-]+)", t, re.I) if ext in COBOL else None
        k.jmena[DRUH_MAINFRAME[ext]][(m.group(1) if m else jmeno).upper()].append(cesta)
    elif ext in (".pas", ".dpr"):
        m = re.search(r"^\s*(?:unit|program|library)\s+([\w.]+)\s*;", t, re.M | re.I)
        k.jmena["delphi"][(m.group(1) if m else jmeno).lower()].append(cesta)
    elif ext in VB6:
        m = re.search(r'^Attribute VB_Name = "(\w+)"', t, re.M)
        k.jmena["vb6"][(m.group(1) if m else jmeno).lower()].append(cesta)
        if ext == ".bas":
            for j in re.findall(r"^\s*Public\s+(?:Sub|Function)\s+(\w{5,})", t, re.M | re.I):
                k.jmena["vb6"][j.lower()].append(cesta)
    elif ext in PB:
        k.jmena["pb"][jmeno.lower()].append(cesta)
    # Migrační skripty do rejstříku databázových objektů nepatří: stejný objekt definují mnohokrát a nejsou částí aplikace.
    # Vazba „kód → migrační skript“ by tvrdila závislost na složce, která se jednou provede a víc se na ni nesáhne.
    if ext in SQL and not sp.MIGRACE.search(cesta) and "create" in t.lower():
        for j in re.findall(r"\bCREATE\s+(?:OR\s+(?:REPLACE|ALTER)\s+)?(?:(?:NON)?EDITIONABLE\s+)?(?:PROCEDURE|PROC|FUNCTION|PACKAGE(?:\s+BODY)?|VIEW|TRIGGER)\s+"
                            r"(?:[\[\"`]?\w+[\]\"`]?\.)?[\[\"`]?(\w+)", t, re.I):
            if len(j) >= 5 and cesta not in k.jmena["db"][j.lower()]:
                k.jmena["db"][j.lower()].append(cesta)


def odkazy(k: Kod, cesta: str, ext: str, t: str) -> None:
    def podle_slov(baliky: set[str], slova: set[str]) -> None:
        for balik in baliky:
            obsah = k.baliky.get(balik)
            if obsah:
                for j in slova & obsah.keys():
                    k.vazba_jmenem(cesta, obsah[j])

    def predci(balik: str) -> set[str]:
        casti = balik.split(".")
        return {".".join(casti[:i]) for i in range(1, len(casti) + 1)}

    cisty = bez_komentaru(t)
    if ext in JAVA:
        for staticky, jmeno, vse in re.findall(r"^\s*import\s+(static\s+)?([\w.]+?)(\.\*)?\s*;?\s*$", cisty, re.M):
            if staticky and not vse:
                jmeno = jmeno.rsplit(".", 1)[0]
            if vse and not staticky:
                podle_slov({jmeno}, set(SLOVA.findall(cisty)))
                continue
            for _ in range(3):  # vnitřní třída se importuje přes vnější
                if jmeno in k.tridy or "." not in jmeno:
                    break
                jmeno = jmeno.rsplit(".", 1)[0]
            k.vazba_jmenem(cesta, k.tridy.get(jmeno, []))
    elif ext in NET or ext in VB:
        videne = set(re.findall(r"^\s*(?:global\s+)?using\s+(?:static\s+)?(?:\w+\s*=\s*)?([\w.]+)\s*;", t, re.M))
        videne |= set(re.findall(r"^\s*Imports\s+(?:\w+\s*=\s*)?([\w.]+)", t, re.M | re.I)) | set(re.findall(r"@(?:using|model)\s+([\w.]+)", t))
        videne |= {m.rsplit(".", 1)[0] for m in re.findall(r"(?:Inherits|Service|Class|type)\s*=\s*\"([\w.]+\.\w+)", t)} | set(re.findall(r"Import\s+Namespace=\"([\w.]+)", t))
        vlastni = set(re.findall(r"^\s*namespace\s+([\w.]+)", t, re.M | re.I)) | {b for b, o in k.baliky.items() if any(cesta in s for s in o.values())} if ext in (".cs", ".vb") else set()
        for v in vlastni:
            videne |= predci(v)
        podle_slov(videne | {""}, set(SLOVA.findall(cisty)))
        for cil in re.findall(r"(?:Src|VirtualPath|MasterPageFile|CodeBehind|CodeFile)\s*=\s*\"([^\"<]+)\"", t):
            k.vazba(cesta, k.soubor(cil, cesta))
    elif ext in PHP:
        m = re.search(r"^\s*(?:<\?php\s+)?namespace\s+([\w\\]+)", t, re.M)
        vlastni = "php:" + (m.group(1) if m else "")
        for skupina in re.findall(r"^\s*use\s+([\w\\][\w\\\s,{}]*);", t, re.M):
            predpona, _, zbytek = skupina.partition("{")
            for jmeno in ([predpona.strip() + x.strip() for x in zbytek.rstrip("} ").split(",")] if zbytek else skupina.split(",")):
                jmeno = jmeno.split(" as ")[0].strip().lstrip("\\")
                balik, _, trida = jmeno.rpartition("\\")
                k.vazba_jmenem(cesta, k.tridy.get(f"php:{balik}.{trida}", []))
        pouzite = set(re.findall(r"\b(?:new|extends|instanceof)\s+\\?(\w+)", cisty)) | set(re.findall(r"\b(\w+)::", cisty))
        pouzite |= {x.strip().lstrip("\\") for s in re.findall(r"\bimplements\s+([\w\\,\s]+)", cisty) for x in s.split(",")}
        podle_slov({vlastni, "php:"}, pouzite)
        for vyraz in re.findall(r"\b(?:require|include)(?:_once)?\b\s*\(?([^;\n]+)", cisty):
            cil = "".join(re.findall(r"['\"]([^'\"$]+)['\"]", vyraz))
            if re.search(r"\.\w+$", cil):
                k.vazba(cesta, k.soubor(cil, cesta))
    elif ext == ".py":
        for tecky, odkud, co in re.findall(r"^\s*from\s+(\.*)([\w.]*)\s+import\s+\(?([\w, *]+)", t, re.M):
            zaklad = "/".join([".."] * (len(tecky) - 1)) + "/" if len(tecky) > 1 else ""
            cil = zaklad + odkud.replace(".", "/")
            nalez = k.soubor(cil, cesta, (".py", "/__init__.py")) if cil else None
            for x in co.split(","):
                k.vazba(cesta, k.soubor(f"{cil}/{x.split(' as ')[0].strip()}".lstrip("/") if cil else x.strip(), cesta, (".py",)) or nalez)
        for seznam in re.findall(r"^\s*import\s+([\w., ]+)", t, re.M):
            for x in seznam.split(","):
                k.vazba(cesta, k.soubor(x.split(" as ")[0].strip().replace(".", "/"), cesta, (".py", "/__init__.py")))
    elif ext in JS:
        for cil in re.findall(r"(?:\bfrom|\bimport|\brequire\s*\()\s*\(?\s*['\"](\.{1,2}/[^'\"]+)['\"]", cisty):
            k.vazba(cesta, k.soubor(cil, cesta, ("", ".js", ".ts", ".jsx", ".tsx", ".vue", ".mjs", "/index.js", "/index.ts")))
    elif ext in MAINFRAME:
        radky = "\n".join(r for r in t.split("\n") if not (len(r) > 6 and r[6] == "*") and not r.startswith("//*"))
        hodnoty = {x.upper() for x in re.findall(r"['\"]([A-Z$#@][A-Z0-9$#@\-]{2,29})\s*['\"]", radky)}
        hledat = [("copybooky", set(re.findall(r"\b(?:COPY|INCLUDE)\s+['\"]?([A-Z$#@][\w$#@\-]{1,29})", radky, re.I))), ("popisy IMS", hodnoty)]
        if ext in COBOL or ext == ".csd":
            hledat += [("programy", hodnoty | set(re.findall(r"PROGRAM\((\w+)\)", radky))), ("podprogramy", hodnoty), ("obrazovky", hodnoty),
                       ("dávky JCL", set(re.findall(r"//(\w{3,8})\s+JOB\b", radky)))]  # program, který odesílá dávku
        elif ext in (".jcl", ".proc"):
            hledat += [(d, set(re.findall(r"\bPGM=(\w+)", radky)) | set(re.findall(r"\bRUN\s+PROGRAM\s*\(\s*(\w+)", radky, re.I)) | set(re.findall(r"PARM='?\(?\w{2,4},(\w+)", radky))) for d in ("programy", "podprogramy")]
            hledat += [("dávky JCL", set(re.findall(r"\bEXEC\s+(?:PROC=)?(?!PGM=)(\w+)", radky)))]
        elif ext == ".asm":
            hledat.append(("copybooky", set(re.findall(r"^\S*\s+([A-Z$#@]\w{2,7})\b", radky, re.M))))  # makra se volají jako instrukce
        for druh, jmena in hledat:
            for j in {x.upper() for x in jmena}:
                k.vazba_jmenem(cesta, k.jmena[druh].get(j, []))
    elif ext in (".pas", ".dpr"):
        for seznam in re.findall(r"\b(?:uses|contains)\s+([^;]+);", re.sub(r"\{[^}]*\}|\(\*[\s\S]*?\*\)", " ", cisty), re.I):
            for x in seznam.split(","):
                k.vazba_jmenem(cesta, k.jmena["delphi"].get(re.split(r"\s+in\s+", x.strip(), flags=re.I)[0].strip().lower(), []))
    elif ext in VB6 or ext in PB:
        svet = k.jmena["vb6" if ext in VB6 else "pb"]
        bez = re.sub(r"(?m)'.*$", " ", t) if ext in VB6 else cisty
        for j in {x.lower() for x in SLOVA.findall(bez)} & svet.keys():
            k.vazba_jmenem(cesta, svet[j], 2)
    elif ext in (".asp", ".asa", ".shtml"):
        for cil in re.findall(r"<!--\s*#include\s+(?:file|virtual)\s*=\s*\"([^\"]+)\"", t, re.I):
            k.vazba(cesta, k.soubor(cil, cesta))
    if ext in WEB_JAVA:
        for cil in re.findall(r"(?:<%@\s*include\s+file|<jsp:include\s+page|<ui:(?:include|composition)\s+(?:src|template))\s*=\s*[\"']([^\"'<]+)", t):
            k.vazba(cesta, k.soubor(cil, cesta))
        for j in set(re.findall(r"\b((?:[a-z_]\w*\.)+[A-Z]\w*)\b", t)):
            k.vazba_jmenem(cesta, k.tridy.get(j, []))
    if ext in JAVA | PHP:  # return "kosik/detail"
        for j in set(re.findall(r"[\"']/?((?:[\w\-]+/)+[\w\-]+)(?:\.\w{2,5})?[\"']", cisty)):
            k.vazba_jmenem(cesta, k.pohledy.get("/".join(j.lower().split("/")[-2:]), []))
    elif ext == ".cs":  # ASP.NET MVC: KosikController.Detail -> Views/Kosik/Detail.cshtml
        for kontroler in re.findall(r"\bclass\s+(\w+)Controller\b", t):
            for j in set(SLOVA.findall(cisty)):
                k.vazba_jmenem(cesta, k.pohledy.get(f"{kontroler}/{j}".lower(), []))
    db = k.jmena.get("db")
    # Kód volá proceduru nebo balík, který je v repozitáři taky. Migrační skript se jako zdroj vazby nepočítá: zmiňuje
    # objekty, které mění, a ze dvou složek skriptů by vznikla zdánlivá kruhová závislost.
    if db and not sp.MIGRACE.search(cesta):
        # mimo SQL se jméno objektu počítá jen uvnitř textového řetězce: dotaz v kódu je vždycky řetězec, kdežto volné
        # slovo bývá shoda jmen (metoda charAt a funkce charat)
        kde = t if ext in SQL else " ".join(RETEZEC.findall(t))
        for j in {x.lower() for x in SLOVA.findall(kde) if len(x) >= 5} & db.keys():
            if len(db[j]) <= 3 and cesta not in db[j]:
                k.vazba(cesta, db[j][-1])


def skutecna_volani(k: Kod, texty: dict[str, str]) -> None:
    """Nabídka programů bývá v copybooku: volá je program, který copybook používá, ne copybook sám."""
    programy = k.jmena.get("programy", {})
    for c, t in texty.items():
        if sp.pripona(c) == ".cpy":
            cile = {j for j in re.findall(r"['\"]([A-Z$#@][A-Z0-9$#@\-]{2,29})\s*['\"]", t) if j in programy}
            for (a, b) in list(k.vazby) if cile else []:
                if b == c and sp.pripona(a) in COBOL:
                    for j in cile:
                        k.vazba_jmenem(a, programy[j])


# ---------------------------------------------------------------- dělení na moduly


OBECNA_JMENA = {"src", "app", "web", "core", "common", "main", "java", "code", "lib", "libs", "classes", "controllers", "controller", "views", "pages", "models", "impl", "cbl", "cpy",
                "jcl", "bms", "api", "server", "client", "model", "data", "shared", "utils", "util", "site", "www", "public", "scripts", "sql"}


SLOZKY_PODLE_TYPU = re.compile(r"(?:^|/)(?:cbl|cob|cobol|cpy[\w\-]*|copy|copybooks?|bms|maps?|jcl|proc|procs|proclib|asm|maclib|mac|ims|dcl|csd|src|source)$", re.I)


def mainframe_cesta(cesta: str, text: str, volane: set[str]) -> str:
    """app/cbl/X.cbl -> app/online programy/X.cbl; u ostatních jazyků zůstává skutečná cesta."""
    druh = DRUH_MAINFRAME.get(sp.pripona(cesta))
    if not druh:
        return cesta
    if druh == "programy":
        druh = "online programy" if re.search(r"EXEC\s+CICS", text, re.I) else "podprogramy" if cesta in volane else "dávkové programy"
    slozka, _, jmeno = cesta.rpartition("/")
    while SLOZKY_PODLE_TYPU.search(slozka):
        slozka = slozka.rpartition("/")[0]
    return f"{slozka}/{druh}/{jmeno}".lstrip("/")


def rozdel(soubory: dict[str, float], cil: int, projekty: set[str]) -> dict[str, list[str]]:
    """Dělí strom složek od kořene: nejdřív po projektech, pak vždycky největší část, dokud nevyjde rozumný počet modulů."""
    celkem = sum(soubory.values())

    def vic_projektu(slozka: str) -> bool:
        return sum(1 for p in projekty if p == slozka or p.startswith(slozka + "/" if slozka else "")) > 1

    def obsah(slozka: str) -> dict[str, float]:
        zac = slozka + "/" if slozka else ""
        return {c: v for c, v in soubory.items() if c.startswith(zac)}

    def stlac(slozka: str) -> str:
        while True:
            zac = len(slozka) + 1 if slozka else 0
            dalsi = {c[zac:].split("/")[0] if "/" in c[zac:] else None for c in obsah(slozka)}
            if len(dalsi) != 1 or None in dalsi:
                return slozka
            slozka = f"{slozka}/{dalsi.pop()}".lstrip("/")

    casti = {stlac(""): obsah("")}
    hotove = set()
    while len(casti) < cil * 2:
        kandidati = [(vic_projektu(s), sum(o.values()), s) for s, o in casti.items() if s not in hotove]
        if not kandidati:
            break
        po_projektech, vaha, slozka = max(kandidati)
        if po_projektech:
            pass
        elif len(casti) >= cil and vaha < celkem * 0.25 or vaha < max(4, celkem * 0.04) and len(casti) >= 4:
            break
        zac = len(slozka) + 1 if slozka else 0
        deti, prime = defaultdict(dict), {}
        for c, v in casti[slozka].items():
            if "/" in c[zac:]:
                deti[f"{slozka}/{c[zac:].split('/')[0]}".lstrip("/")][c] = v
            else:
                prime[c] = v
        # drobné složky zůstanou pohromadě, ať se největší část nerozpadne na desítky střípků
        velke = {s: o for s, o in deti.items() if sum(o.values()) >= 2 or vic_projektu(s) or s in projekty}
        if len(casti) + len(velke) > cil * 2.5:
            # Desítky modulů vedle sebe (OSGi, Maven): samostatně zůstanou ty největší, zbytek dohromady pod společnou složkou.
            # Dřív se v tomhle případě nedělilo vůbec a celá aplikace skončila jako jediný modul.
            misto = cil * 2 - len(casti)
            if misto >= 2:
                for s in sorted(velke, key=lambda s: (-sum(velke[s].values()), s))[misto:]:
                    del velke[s]
        if not velke or len(velke) == len(deti) == 1 and not prime or len(casti) + len(velke) > cil * 2.5:
            hotove.add(slozka)
            continue
        for s, o in deti.items():
            if s not in velke:
                prime.update(o)
        del casti[slozka]
        for s, o in velke.items():
            casti[stlac_v(s, o)] = o
        if prime:
            casti[slozka] = prime
            hotove.add(slozka)
    return {s or ".": sorted(o) for s, o in casti.items() if o}


def stlac_v(slozka: str, soubory) -> str:
    """Složka s jedinou podsložkou a bez vlastních souborů se přeskočí (org/firma/aplikace)."""
    while True:
        dalsi = {c[len(slozka) + 1:].split("/")[0] if "/" in c[len(slozka) + 1:] else None for c in soubory}
        if len(dalsi) != 1 or None in dalsi:
            return slozka
        slozka = f"{slozka}/{dalsi.pop()}"


def popisky(cesty: list[str]) -> dict[str, str]:
    """Nejkratší konec cesty, který modul odliší od ostatních; u obecných jmen o složku delší."""
    vysledek = {}
    for c in cesty:
        casti = c.split("/")
        for delka in range(1, len(casti) + 1):
            konec = "/".join(casti[-delka:])
            jine = any(x != c and (x == konec or x.endswith("/" + konec)) for x in cesty)
            if not jine and (delka > 1 or len(casti) == 1 or casti[-1].lower() not in OBECNA_JMENA):
                break
        vysledek[c] = konec if konec != "." else "kořen"
    return vysledek


# ---------------------------------------------------------------- čeho se část dotýká a co je to za vrstvu

DOTYKA_SE = [(n, re.compile(v, re.I if i else 0)) for n, i, v in [
    ("databáze", 1, r"java\.sql|JdbcTemplate|SqlSession|EntityManager|SessionFactory|\bDbContext\b|SqlConnection|SqlCommand|OracleCommand|OleDb|OdbcConnection|ADODB\.|mysqli?_|\bPDO\b|pg_query|"
                    r"oci_(?:parse|connect)|\bdibi\b|EXEC\s+SQL|EXEC\s+CICS\s+(?:READ|WRITE|REWRITE|DELETE|STARTBR)|CBLTDLI|EXEC\s+DLI|TADOQuery|TQuery\b|SQLCA\b|@Mapper\b|<mapper\b|@(?:Select|Insert|Update)\(|@Repository|"
                    r"psycopg2|cx_Oracle|sqlite3|(?-i:\bSELECT\s[^;]{1,200}?\sFROM\s)|[\"'`]\s*select\s[^;\"']{1,200}\sfrom\s"),
    ("volání služeb", 1, r"HttpClient|WebClient\b|HttpWebRequest|RestTemplate|HttpURLConnection|SoapClient|SoapHttpClientProtocol|ChannelFactory|WebServiceTemplate|XMLHTTP|curl_init|requests\.(?:get|post)|\baxios\b|\bfetch\("),
    ("fronty", 1, r"JmsTemplate|javax\.jms|System\.Messaging|RabbitMQ|KafkaTemplate|MQQueueManager|CALL\s+'MQ(?:OPEN|PUT|GET)"),
    ("soubory", 1, r"FileInputStream|FileOutputStream|FileWriter|\bFile\.(?:Open|Read|Write|Copy|Move|Delete|Exists)|StreamWriter|StreamReader|\bfopen\(|file_put_contents|FileSystemObject|\bOpen\s+\S+\s+For\s+(?:Input|Output|Append)|"
                   r"FTPClient|SftpClient|UTL_FILE|AssignFile|SELECT\s+[\w\-]+\s+ASSIGN"),
    ("e-mail", 1, r"SmtpClient|javax\.mail|JavaMailSender|PHPMailer|CDO\.Message|smtplib|UTL_SMTP|sp_send_dbmail|(?<![\w.$>])mail\s*\(\s*\$"),
    ("přihlášení a hesla", 1, r"FormsAuthentication|\[Authorize|@Secured|@PreAuthorize|@RolesAllowed|isUserInRole|\bIsInRole\b|HttpContext\.(?:Current\.)?User|DirectoryEntry|ldap_(?:bind|connect)|getRemoteUser|SecurityContextHolder|signon|sign-?on|password"),
    ("relace", 0, r"HttpSession|\bSession\s*\[|\bSession\(\"|\$_SESSION|@SessionAttributes|@SessionScope|DFHCOMMAREA|\bCOMMAREA\b"),
    ("transakce", 0, r"@Transactional|TransactionScope|BeginTransaction|setAutoCommit\(\s*false|SYNCPOINT|begin_?[tT]ransaction\(|<tx:|\bBEGIN TRAN"),
    ("plánování", 1, r"org\.quartz|@Scheduled|TimerTask|System\.Timers|Hangfire|IJob\b|DBMS_SCHEDULER|DBMS_JOB"),
    ("tisk a export", 1, r"lowagie|itextpdf|iTextSharp|CrystalDecisions|JasperFill|ReportViewer|\bT?FPDF\b|TCPDF|apache\.poi|Excel\.Application|PrintDocument|Interop\.Excel|PHPExcel"),
    ("mezipaměť", 1, r"@Cacheable|HttpRuntime\.Cache|MemoryCache|ehcache|memcache|OutputCache|<cache\b"),
]]
# Síta k DOTYKA_SE: funkce nad textem malými písmeny, která řekne, jestli vzor vůbec může sedět. Bez nich stál tenhle
# krok na velkém repozitáři víc než všechno ostatní dohromady.
def _nektere(*slova):
    return lambda n: any(s in n for s in slova)


SITA_DOTYKU = {
    "databáze": _nektere("java.sql", "jdbctemplate", "sqlsession", "entitymanager", "sessionfactory", "dbcontext", "sqlconnection", "sqlcommand", "oraclecommand",
                         "oledb", "odbcconnection", "adodb.", "mysql", "pdo", "pg_query", "oci_", "dibi", "exec", "cbltdli", "tadoquery", "tquery", "sqlca",
                         "@mapper", "<mapper", "@select(", "@insert(", "@update(", "@repository", "psycopg2", "cx_oracle", "sqlite3", "select"),
    "soubory": lambda n: any(s in n for s in ("fileinputstream", "fileoutputstream", "filewriter", "file.", "streamwriter", "streamreader", "fopen(", "file_put_contents",
                                              "filesystemobject", "ftpclient", "sftpclient", "utl_file", "assignfile"))
    or ("open" in n and ("input" in n or "output" in n or "append" in n)) or ("select" in n and "assign" in n),
    "e-mail": _nektere("mail", "smtp", "cdo.message"),
    "přihlášení a hesla": _nektere("formsauthentication", "[authorize", "@secured", "@preauthorize", "@rolesallowed", "isuserinrole", "isinrole", "httpcontext.",
                                   "directoryentry", "ldap_", "getremoteuser", "securitycontextholder", "signon", "sign-on", "password"),
    "tisk a export": _nektere("lowagie", "itextpdf", "itextsharp", "crystaldecisions", "jasperfill", "reportviewer", "fpdf", "tcpdf", "apache.poi", "excel.application",
                              "printdocument", "interop.excel", "phpexcel"),
}
DOTYKY_V_SQL = {"e-mail", "soubory", "plánování", "transakce"}  # co má smysl hledat v souboru SQL; databáze se ho týká vždycky

VRSTVY = [
    ("vstup", r"(?:^|[/._\-])(?:web|www|ui|gui|controllers?|actions?|servlets?|views?|pages?|jsp|rest|api|forms?|presenters?|webforms|portal|screens?|bms|front|client|app_?code|templates?)(?:$|[/._\-])|WebForms|WinForms|\.Web$|\.UI$"),
    ("data", r"(?:^|[/._\-])(?:dao|dal|repositor(?:y|ies)|mappers?|persistence|data|db|database|sql|jdbc|orm|dcl|ddl|migrations?|infrastructure)(?:$|[/._\-])|\.Data$|\.DAL$"),
    ("logika", r"(?:^|[/._\-])(?:services?|business|bl|bll|logic|managers?|facades?|process(?:es|ing)?|engine|rules|usecases?|application|batch|jobs?|workflow)(?:$|[/._\-])|\.BLL?$|\.Services?$|\.Business$"),
    ("model", r"(?:^|[/._\-])(?:domain|models?|entit(?:y|ies)|beans?|dto|vo|cpy|copybooks?|types?)(?:$|[/._\-])|\.Models?$|\.Entities$"),
    ("společné", r"(?:^|[/._\-])(?:util(?:s|ities)?|common|shared|helpers?|core|base|framework|lib|tools?|support|infrastructure)(?:$|[/._\-])|\.Common$|\.Utilities$|\.Core$"),
]
VRSTVY = [(n, re.compile(v, re.I)) for n, v in VRSTVY]
VRSTVY_MAINFRAME = {"online programy": "logika", "dávkové programy": "logika", "podprogramy": "společné", "copybooky": "model", "obrazovky": "model", "popisy IMS": "model",
                    "dávky JCL": "vstup", "transakce CICS": "vstup"}
PORADI = {"vstup": 0, "logika": 1, "data": 2}


def odhadni_vrstvu(cesta: str, pohledu: int, vstupu: int, databaze: int, souboru: int) -> tuple[str, str]:
    """(vrstva, proč). Obsah má přednost před jménem tam, kde je jednoznačný."""
    if cesta.rsplit("/", 1)[-1] in VRSTVY_MAINFRAME:
        return VRSTVY_MAINFRAME[cesta.rsplit("/", 1)[-1]], "podle druhu"
    if pohledu * 2 > souboru:
        return "vstup", "většinou obrazovky"
    casti = cesta.split("/")
    for usek in ("/".join(casti[-1:]), "/".join(casti[-2:])):
        for jmeno, vzor in VRSTVY:
            if vzor.search(usek):
                return jmeno, "podle jména"
    if vstupu * 3 > souboru:
        return "vstup", "obsahuje vstupní body"
    if databaze * 2 > souboru:
        return "data", "většina souborů pracuje s databází"
    return "nezařazeno", ""


# ---------------------------------------------------------------- nasaditelné části


NET_DRUHY = [("3D9AD99F-2412-4246-B90B-4EAA41C64699", "služba WCF"), ("349C5851-65DF-11DA-9384-00065B846F21", "webová aplikace ASP.NET"),
             ("3AC096D0-A1C2-E12C-1390-A8335801FDAB", "testy"), ("60DC8134-EBA5-43B8-BCC9-BB4BC16C2548", "aplikace WPF")]


def casti_k_nasazeni(koren: str, cesty: list[str]) -> list[dict]:
    """Co se sestavuje a nasazuje jako celek a co na čem závisí; čte se ze souborů sestavení."""
    casti: list[dict] = []
    mala = {c.lower(): c for c in cesty}

    def text(c):
        return sp.precti(os.path.join(koren, c))[0] or ""

    def prvek(t, j):
        m = re.search(rf"<{j}>\s*([^<]+?)\s*</{j}>", t)
        return m.group(1) if m else ""

    pomy = {}
    for c in cesty:
        jmeno, ext = c.rsplit("/", 1)[-1], sp.pripona(c)
        if jmeno == "pom.xml":
            t = re.sub(r"<!--[\s\S]*?-->", "", text(c))
            bez = re.sub(r"<(parent|dependencies|dependencyManagement|build|profiles|properties|reporting)>[\s\S]*?</\1>", "", t)
            pomy[c] = (t, prvek(bez, "artifactId"), prvek(bez, "packaging") or "jar")
        elif ext in (".csproj", ".vbproj", ".fsproj"):
            t = text(c)
            vystup, druhy = prvek(t, "OutputType").lower(), t.upper()
            druh = next((d for g, d in NET_DRUHY if g in druhy), "")
            if not druh:
                druh = ("webová aplikace ASP.NET Core" if "Microsoft.NET.Sdk.Web" in t else "testy" if re.search(r"Microsoft\.NET\.Test\.Sdk|UnitTestFramework|nunit\.framework|xunit", t, re.I)
                        else "okenní program" if vystup == "winexe" else "program do příkazové řádky" if vystup == "exe" else "knihovna")
                if druh.startswith("program") and any(x.startswith(posixpath.dirname(c)) and x.endswith((".cs", ".vb")) and "ServiceBase" in text(x) for x in cesty):
                    druh = "služba Windows"
            zavisi = []
            for cil in re.findall(r"<ProjectReference\s+Include=\"([^\"]+)\"", t):
                cesta = posixpath.normpath(posixpath.join(posixpath.dirname(c), cil.replace("\\", "/"))).lower()
                zavisi.append((mala.get(cesta) or cil.replace("\\", "/")).rsplit("/", 1)[-1].rsplit(".", 1)[0])
            casti.append({"nazev": jmeno.rsplit(".", 1)[0], "druh": druh, "kde": c, "zavisi": zavisi})
        elif ext in (".vbp", ".dpr", ".dtproj", ".rptproj", ".sqlproj", ".pbt", ".wixproj", ".vdproj"):
            t = text(c)
            typ = re.search(r"^Type=(\w+)", t, re.M)
            druh = {".vbp": {"Exe": "program VB6", "OleDll": "knihovna COM (VB6)", "Control": "ovládací prvek OCX (VB6)", "OleExe": "COM server (VB6)"}.get(typ.group(1) if typ else "", "program VB6"),
                    ".dpr": "knihovna Delphi" if re.search(r"^\s*library\s", t, re.M | re.I) else "program Delphi", ".dtproj": "balíčky SSIS", ".rptproj": "sestavy SSRS",
                    ".sqlproj": "databáze", ".pbt": "aplikace PowerBuilder", ".wixproj": "instalátor", ".vdproj": "instalátor"}[ext]
            casti.append({"nazev": jmeno.rsplit(".", 1)[0], "druh": druh, "kde": c, "zavisi": []})
        elif jmeno == "package.json" and not sp.je_cizi(c):
            try:
                d = json.loads(text(c))
                skripty = d.get("scripts") or {}
            except (ValueError, AttributeError):
                continue
            if "start" in skripty or "build" in skripty or d.get("bin"):
                casti.append({"nazev": d.get("name") or posixpath.dirname(c) or "kořen", "druh": "aplikace Node.js" if "start" in skripty or d.get("bin") else "front-end", "kde": c, "zavisi": []})
        elif re.match(r"build\.gradle(?:\.kts)?$", jmeno):
            t = text(c)
            druh = ("webová aplikace (war)" if re.search(r"plugin\s*:?\s*['\"]war|id\s*\(?['\"]war|^\s*war\s*$", t, re.M) else "spustitelný jar (Spring Boot)" if "org.springframework.boot" in t
                    else "program" if re.search(r"['\"]application['\"]", t) else "aplikace Android" if "com.android.application" in t else "knihovna")
            casti.append({"nazev": posixpath.basename(posixpath.dirname(c)) or "kořen", "druh": druh, "kde": c,
                          "zavisi": [x.strip(":").rsplit(":", 1)[-1] for x in re.findall(r"project\s*\(\s*(?:path\s*:\s*)?['\"]([^'\"]+)", t)]})
    moduly = {a for _, a, _ in pomy.values()}
    for c, (t, nazev, baleni) in pomy.items():
        if baleni == "pom":
            continue
        druh = {"war": "webová aplikace (war)", "ear": "balík pro aplikační server (ear)", "ejb": "modul EJB"}.get(
            baleni, "spustitelný jar (Spring Boot)" if "spring-boot-maven-plugin" in t else "knihovna (jar)" if baleni == "jar" else baleni)
        casti.append({"nazev": nazev, "druh": druh, "kde": c,
                      "zavisi": sorted({a for a in re.findall(r"<dependency>(?:(?!</dependency>)[\s\S])*?<artifactId>\s*([^<]+?)\s*<", t) if a in moduly and a != nazev})})
    for c in cesty:  # starší weby bez projektového souboru
        jmeno = c.rsplit("/", 1)[-1].lower()
        slozka = posixpath.dirname(c)
        if jmeno == "web.config" and not re.search(r"(?:^|/)views$", slozka, re.I) and not any(slozka == posixpath.dirname(x["kde"]) or slozka.startswith(posixpath.dirname(x["kde"]) + "/") for x in casti
                                                                                           if x["kde"].endswith("proj") and posixpath.dirname(x["kde"])):
            casti.append({"nazev": posixpath.basename(slozka) or "kořen", "druh": "web ASP.NET bez projektového souboru", "kde": c, "zavisi": []})
        elif jmeno == "web.xml" and slozka.lower().endswith("web-inf") and not pomy and not any("war" in x["druh"] for x in casti):
            casti.append({"nazev": posixpath.basename(posixpath.dirname(slozka)) or "kořen", "druh": "webová aplikace Java", "kde": c, "zavisi": []})
    return sorted(casti, key=lambda x: (x["druh"] in ("testy", "knihovna", "knihovna (jar)"), x["druh"], x["nazev"].lower()))


# ---------------------------------------------------------------- rozbor


def kruhy(vazby: dict[str, set[str]]) -> list[list[str]]:
    """Skupiny modulů, které na sobě závisí dokola (silně souvislé komponenty, Tarjan bez rekurze)."""
    poradi, nejnizsi, zasobnik, na_nem, vysledek, citac = {}, {}, [], set(), [], 0
    for start in sorted(vazby):
        if start in poradi:
            continue
        prace = [(start, iter(sorted(vazby.get(start, ()))))]
        poradi[start] = nejnizsi[start] = citac
        citac += 1
        zasobnik.append(start)
        na_nem.add(start)
        while prace:
            uzel, dalsi = prace[-1]
            for soused in dalsi:
                if soused not in poradi:
                    poradi[soused] = nejnizsi[soused] = citac
                    citac += 1
                    zasobnik.append(soused)
                    na_nem.add(soused)
                    prace.append((soused, iter(sorted(vazby.get(soused, ())))))
                    break
                if soused in na_nem:
                    nejnizsi[uzel] = min(nejnizsi[uzel], poradi[soused])
            else:
                prace.pop()
                if prace:
                    nejnizsi[prace[-1][0]] = min(nejnizsi[prace[-1][0]], nejnizsi[uzel])
                if nejnizsi[uzel] == poradi[uzel]:
                    skupina = []
                    while True:
                        x = zasobnik.pop()
                        na_nem.discard(x)
                        skupina.append(x)
                        if x == uzel:
                            break
                    if len(skupina) > 1:
                        vysledek.append(sorted(skupina))
    return vysledek


def rozbor(koren: str, jen: str, cil: int, vstupni_body: list | None = None) -> dict:
    cesty = sp.seznam_souboru(koren, jen)
    cizi_slozky = sp.cizi_prefixy(cesty)
    vsechny = [c for c in cesty if not sp.je_cizi(c, cizi_slozky)]
    kodove = [c for c in vsechny if (sp.pripona(c) in sp.KOD or sp.pripona(c) in POHLEDY or sp.pripona(c) == ".inc") and not sp.je_generovany(c)
              and not sp.je_dokumentace(c) and sp.pripona(c) not in (".sh", ".bat", ".cmd", ".ps1", ".ksh")]
    # soubor, který na test vypadá jen jménem třídy (EMailTest.java), se posoudí podle obsahu
    testy = {c for c in kodove if sp.TESTY.search(c) and (not sp.test_jen_jmenem(c) or sp.je_test(c, sp.precti(os.path.join(koren, c))[0] or ""))}
    kodove = [c for c in kodove if c not in testy]
    testy = sorted(testy)

    texty, radku = {}, {}
    for c in kodove:
        t = sp.precti(os.path.join(koren, c))[0]
        if t is not None and not sp.GENEROVANA_HLAVICKA.search(t[:1500]) and not sp.ma_cizi_hlavicku(c, t):
            texty[c] = sp.cisty_cobol(t) if sp.pripona(c) in COBOL | {".cpy"} else t
            radku[c] = sum(1 for r in t.splitlines() if r.strip())
    koreny_vb = {}
    for c in vsechny:
        if c.endswith(".vbproj"):
            m = re.search(r"<RootNamespace>([^<]+)", sp.precti(os.path.join(koren, c))[0] or "")
            koreny_vb[posixpath.dirname(c)] = m.group(1) if m else c.rsplit("/", 1)[-1][:-7]

    k = Kod(list(texty))
    for c, t in texty.items():
        nabidka(k, c, sp.pripona(c), t, koreny_vb)
    for c, t in texty.items():
        odkazy(k, c, sp.pripona(c), t)
    skutecna_volani(k, texty)
    # třídy jmenované v nastavení (Spring, Struts, web.xml) nejsou osiřelé, i když je žádný kód neimportuje
    z_nastaveni = set()
    for c in vsechny:
        if sp.pripona(c) in (".xml", ".config", ".properties", ".yml", ".yaml", ".neon", ".json", ".csproj", ".vbproj"):
            t = sp.precti(os.path.join(koren, c))[0] or ""
            z_nastaveni |= {c for j in set(re.findall(r"\b((?:[A-Za-z_]\w*\.)+[A-Z]\w*)\b", t)) if j in k.tridy for c in k.tridy[j]}

    k_nasazeni = casti_k_nasazeni(koren, vsechny)
    volane = {b for (a, b) in k.vazby if sp.pripona(a) in COBOL}
    skutecna = {mainframe_cesta(c, t, volane): c for c, t in texty.items()}
    vahy = {v: 0.3 if sp.pripona(c) in POHLEDY else 1.0 for v, c in skutecna.items()}
    moduly = rozdel(vahy, cil, {posixpath.dirname(x["kde"]) for x in k_nasazeni if posixpath.dirname(x["kde"])}) if vahy else {}
    moduly = {m: sorted(skutecna[v] for v in soubory) for m, soubory in moduly.items()}
    modul_souboru = {c: m for m, soubory in moduly.items() for c in soubory}
    jmena = popisky(list(moduly))

    # mapování a dotazy v XML patří k balíku, vedle kterého leží (resources/org/firma/dao ~ java/org/firma/dao)
    slozky = defaultdict(Counter)
    for c, m in modul_souboru.items():
        casti = posixpath.dirname(c).split("/")
        for i in range(max(0, len(casti) - 6), max(0, len(casti) - 1)):
            slozky["/".join(casti[i:])][m] += 1
    xml_modulu = defaultdict(list)
    for c in vsechny:
        if c.endswith(".xml") and not sp.TESTY.search(c):
            t = sp.precti(os.path.join(koren, c))[0] or ""
            if re.search(r"<mapper\b|<sqlMap\b|<hibernate-mapping\b", t):
                casti = posixpath.dirname(c).split("/")
                cil_slozky = next(("/".join(casti[i:]) for i in range(len(casti) - 1) if "/".join(casti[i:]) in slozky), "")
                if cil_slozky:
                    xml_modulu[slozky[cil_slozky].most_common(1)[0][0]].append((c, t))

    vstupu = Counter()
    for b in vstupni_body or []:
        if b[2] in modul_souboru:
            vstupu[b[2]] += 1
    popis = {}
    sita = []
    for nazev, vzor in DOTYKA_SE:
        zacatky = sp.predpony(vzor)
        sita.append(SITA_DOTYKU.get(nazev) or (lambda n, z=zacatky: sp.muze_sedet(z, n)))
    zasahy: dict[str, set] = {}  # soubor -> čeho se dotýká; každý text se čte jednou, ne jednou za každý vzor

    def zasah(c: str, t: str) -> set:
        if c not in zasahy:
            nizky = t.lower()
            if sp.pripona(c) in SQL:
                zasahy[c] = {"databáze"} | {n for (n, v), s in zip(DOTYKA_SE, sita) if n in DOTYKY_V_SQL and s(nizky) and v.search(t)}
            else:
                zasahy[c] = {n for (n, v), s in zip(DOTYKA_SE, sita) if s(nizky) and v.search(t)}
        return zasahy[c]
    for m, soubory in moduly.items():
        dotyky = {}
        for nazev, vzor in DOTYKA_SE:
            kde = [c for c in soubory if nazev in zasah(c, texty[c])] + [c for c, t in xml_modulu[m] if nazev in zasah(c, t)]
            if kde:
                prvni = kde[0]
                obsah = texty.get(prvni) or dict(xml_modulu[m])[prvni]
                misto = vzor.search(obsah)  # u souboru SQL se databáze nehledá vzorem, místo proto být nemusí
                dotyky[nazev] = {"souboru": len(kde), "poprve": f"{prvni}:{sp.Radky(obsah).cislo(misto.start()) if misto else 1}", "soubory": kde[:30]}
        pohledu = sum(1 for c in soubory if sp.pripona(c) in POHLEDY)
        vrstva, proc = odhadni_vrstvu(m, pohledu, sum(1 for c in soubory if vstupu[c]), dotyky.get("databáze", {}).get("souboru", 0), len(soubory))
        popis[m] = {"jmeno": jmena[m], "cesta": m, "vrstva": vrstva, "proc": proc, "souboru": len(soubory), "radku": sum(radku[c] for c in soubory), "vstupu": sum(vstupu[c] for c in soubory),
                    "jazyky": list(dict.fromkeys(sp.KOD.get(e, e) for e, _ in Counter(sp.pripona(c) for c in soubory).most_common(5)))[:3], "dotyka_se": dotyky}

    mezi, uvnitr = defaultdict(lambda: {"vazeb": 0, "priklady": []}), defaultdict(list)
    dovnitr, ven = Counter(), Counter()
    for (a, b), _ in sorted(k.vazby.items()):
        dovnitr[b] += 1
        ven[a] += 1
        ma, mb = modul_souboru[a], modul_souboru[b]
        if ma == mb:
            uvnitr[ma].append([a, b])
        else:
            z = mezi[ma, mb]
            z["vazeb"] += 1
            if len(z["priklady"]) < 5:
                z["priklady"].append([a, b])
    graf = defaultdict(set)
    for a, b in mezi:
        graf[a].add(b)

    programy = []
    if any(sp.pripona(c) in COBOL for c in texty):
        zna = lambda c: sp.pripona(c) in COBOL | {".asm", ".pli", ".pl1"}  # noqa: E731
        kratce = lambda c: c.rsplit("/", 1)[-1].rsplit(".", 1)[0]  # noqa: E731
        for c in sorted((c for c in texty if zna(c)), key=lambda c: kratce(c).upper()):
            kdo = sorted({c2.rsplit("/", 1)[-1] if sp.pripona(c2) in (".jcl", ".proc", ".csd") else kratce(c2) for (c2, cil_) in k.vazby if cil_ == c and sp.pripona(c2) != ".cpy"})
            programy.append([kratce(c), kdo, sorted({kratce(b) for (a, b) in k.vazby if a == c and zna(b)})])

    ma_logiku = any(p["vrstva"] == "logika" for p in popis.values())
    proti = []
    for (a, b), z in mezi.items():
        va, vb = PORADI.get(popis[a]["vrstva"]), PORADI.get(popis[b]["vrstva"])
        if va is None or vb is None:
            continue
        if va > vb:
            proti.append([a, b, f"{popis[a]['vrstva']} závisí na vrstvě {popis[b]['vrstva']}", z["vazeb"], z["priklady"][0]])
        elif va == 0 and vb == 2 and ma_logiku:
            proti.append([a, b, "vstup sahá na data mimo logiku", z["vazeb"], z["priklady"][0]])
    osirele = [c for c in texty if not dovnitr[c] and c not in z_nastaveni and not vstupu[c] and sp.pripona(c) not in POHLEDY | SQL | {".jcl", ".dpr", ".asa", ".asax", ".js", ".inc", ".csd", ".psb", ".dbd", ".proc"}
               and not re.search(r"(?:^|/)(?:index|main|program|startup|setup|manage|__init__|app|application|global|assemblyinfo|package-info|module-info)\.\w+$", c, re.I)]
    return {
        "koren": os.path.abspath(koren), "jen": jen, "nazev": (sp.adresa_repozitare(koren)[1] or os.path.basename(os.path.abspath(koren))) + (f" / {jen}" if jen else ""),
        "casti": k_nasazeni, "moduly": [popis[m] for m in sorted(popis, key=lambda m: (-popis[m]["radku"], m))],
        "vazby": sorted(([a, b, z["vazeb"], z["priklady"]] for (a, b), z in mezi.items()), key=lambda v: -v[2]),
        "uvnitr": {m: v for m, v in sorted(uvnitr.items())}, "kruhy": kruhy(graf), "proti_vrstvam": sorted(proti, key=lambda p: -p[3]),
        "programy": programy, "nejvic_pouzivane": [[c, n, ven[c]] for c, n in dovnitr.most_common(20)], "osirele": sorted(osirele, key=lambda c: -radku[c]), "souboru": len(texty), "testu": len(testy),
    }


# ---------------------------------------------------------------- zápis


def sklonuj(n: int, jeden: str, par: str, hodne: str) -> str:
    return f"{n} {jeden if n == 1 else par if 2 <= n <= 4 else hodne}"


def diagram(o: dict, nejvys: int = 30) -> tuple[list[str], str]:
    popis = {m["cesta"]: m for m in o["moduly"]}
    zavislych = Counter(b for _, b, _, _ in o["vazby"])
    vazby, vynechano = o["vazby"], []
    while len(vazby) > nejvys:  # moduly, na kterých závisí skoro všechno, by obrázek jen zamotaly
        spolecny = max((m for m in zavislych if m not in vynechano), key=lambda m: (popis[m]["vrstva"] in ("společné", "model"), zavislych[m]), default=None)
        if spolecny is None or len(vynechano) >= 3:
            break
        vynechano.append(spolecny)
        vazby = [v for v in vazby if v[1] not in vynechano]
    vazby = vazby[:nejvys]
    uzly = {x for a, b, _, _ in vazby for x in (a, b)}
    if not uzly:
        return [], ""
    cislo = {m: f"m{i}" for i, m in enumerate(sorted(uzly))}
    r = ["```mermaid", "flowchart TD"]
    for vrstva in ("vstup", "logika", "data", "model", "společné", "nezařazeno"):
        clenove = [m for m in sorted(uzly) if popis[m]["vrstva"] == vrstva]
        if clenove:
            r.append(f'  subgraph {sp.bez_diakritiky(vrstva)}["{vrstva}"]')
            r += [f'    {cislo[m]}["{popis[m]["jmeno"]}<br/>{sklonuj(popis[m]["souboru"], "soubor", "soubory", "souborů")}"]' for m in clenove]
            r.append("  end")
    r += [f"  {cislo[a]} -->|{n}| {cislo[b]}" for a, b, n, _ in vazby]
    r.append("```")
    pozn = "Číslo u šipky je počet vazeb mezi soubory."
    if vynechano:
        pozn += " Kvůli čitelnosti nejsou zakreslené vazby na " + ", ".join(f"`{popis[m]['jmeno']}` (používá ho {sklonuj(zavislych[m], 'modul', 'moduly', 'modulů')})" for m in vynechano) + "."
    if len(o["vazby"]) > len(vazby) and not vynechano:
        pozn += f" Zakresleno je {len(vazby)} nejsilnějších vazeb z {len(o['vazby'])}."
    return r, pozn


def tabulka(hlavicka: list[str], radky: list[list], nejvys: int = 40) -> list[str]:
    cisty = lambda h: str(h).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    r = ["| " + " | ".join(hlavicka) + " |", "|" + "---|" * len(hlavicka)] + ["| " + " | ".join(cisty(h) for h in x) + " |" for x in radky[:nejvys]]
    return r + ([f"\nZobrazeno {nejvys} z {len(radky)}, zbytek je v `moduly.json`."] if len(radky) > nejvys else [])


def souhrn(o: dict) -> str:
    popis = {m["cesta"]: m for m in o["moduly"]}
    jm = lambda m: f"`{popis[m]['jmeno']}`"  # noqa: E731
    do, ven = Counter(b for _, b, _, _ in o["vazby"]), Counter(a for a, _, _, _ in o["vazby"])
    r = [f"# Stavba kódu: {o['nazev']}", "",
         "Strojově vytvořené vodítko, ne důkaz. Vrstvy jsou odhad, vazby přes reflexi, nastavení a databázi tu být nemusí. Úplné seznamy i s příklady vazeb jsou v `moduly.json`.", "",
         f"Rozebráno {sklonuj(o['souboru'], 'soubor', 'soubory', 'souborů')} vlastního kódu" + (f", mimo to {sklonuj(o['testu'], 'soubor', 'soubory', 'souborů')} s testy." if o["testu"] else ", automatické testy nenalezeny."),
         "", "## Co se sestavuje a nasazuje", ""]
    r += tabulka(["Část", "Druh", "Závisí na", "Kde"], [[c["nazev"], c["druh"], ", ".join(c["zavisi"]) or "–", f"`{c['kde']}`"] for c in o["casti"]]) if o["casti"] else [
        "Soubory sestavení v repozitáři nejsou. Co je samostatně nasaditelný celek, zjisti z instalačních postupů a od správce."]
    if not o["moduly"]:
        return "\n".join(r) + "\n"
    r += ["", f"## Moduly ({len(o['moduly'])})", ""]
    r += tabulka(["Modul", "Vrstva (odhad)", "Souborů", "Řádků", "Vstupních bodů", "Závisí na", "Závisí na něm", "Jazyk", "Cesta"],
                 [[m["jmeno"], m["vrstva"] + (f", {m['proc']}" if m["proc"] else ""), m["souboru"], m["radku"], m["vstupu"] or "", ven[m["cesta"]] or "", do[m["cesta"]] or "", ", ".join(m["jazyky"]), f"`{m['cesta']}`"]
                  for m in o["moduly"]], 45)
    obrazek, pozn = diagram(o)
    r += ["", "## Závislosti mezi moduly", ""]
    r += obrazek + ["", pozn] if obrazek else ["Mezi moduly se nenašla žádná vazba. Buď je kód v jedné hromadě, nebo se části volají způsobem, který z textu poznat nejde (databáze, soubory, nastavení)."]

    r += ["", "## Na co se podívat", ""]
    if o["kruhy"]:
        r += ["**Kruhové závislosti.** Tyhle moduly nejde měnit ani oddělit samostatně:", ""]
        for skupina in o["kruhy"]:
            clenove = set(skupina)
            slabe = sorted((v for v in o["vazby"] if v[0] in clenove and v[1] in clenove), key=lambda v: v[2])[:3]
            r.append("- " + ", ".join(jm(m) for m in skupina) + ". Nejslabší vazby: " + "; ".join(f"{jm(a)} → {jm(b)} ({n}×, třeba `{p[0][0]}` → `{p[0][1].rsplit('/', 1)[-1]}`)" for a, b, n, p in slabe))
        r.append("")
    if o["proti_vrstvam"]:
        r += ["**Vazby proti vrstvám.** Podezření podle odhadu vrstev, ověř v kódu:", ""]
        r += tabulka(["Odkud", "Kam", "Proč je to divné", "Vazeb", "Příklad"], [[jm(a), jm(b), proc, n, f"`{p[0]}` → `{p[1].rsplit('/', 1)[-1]}`"] for a, b, proc, n, p in o["proti_vrstvam"]], 15) + [""]
    if o["nejvic_pouzivane"]:
        r += ["**Nejpoužívanější soubory.** Změna tady zasáhne nejvíc míst:", ""]
        r += tabulka(["Soubor", "Používá ho souborů", "Sám používá"], [[f"`{c}`", n, v] for c, n, v in o["nejvic_pouzivane"]], 12) + [""]
    if not o["kruhy"] and not o["proti_vrstvam"]:
        r += ["Kruhové závislosti ani vazby proti vrstvám se nenašly.", ""]

    sloupce = [n for n, _ in DOTYKA_SE if any(n in m["dotyka_se"] for m in o["moduly"])]
    if sloupce:
        r += ["## Čeho se která část dotýká", "", "Počet souborů, ve kterých se to objevuje. Místa jsou v `moduly.json`.", ""]
        r += tabulka(["Modul", *sloupce], [[m["jmeno"], *[m["dotyka_se"].get(s, {}).get("souboru", "") for s in sloupce]] for m in o["moduly"] if m["dotyka_se"]], 45)
    if o["programy"]:
        r += ["", "## Kdo spouští a volá programy", "", "Z JCL, z definic transakcí, z volání a z nabídek. Program, jehož jméno se skládá za běhu, tu chybí.", ""]
        r += tabulka(["Program", "Kdo ho spouští nebo volá", "Koho volá sám"], [[f"`{a}`", ", ".join(b) or "nenalezeno", ", ".join(c) or "–"] for a, b, c in o["programy"]], 60)
    for m, vazby in sorted(o["uvnitr"].items(), key=lambda x: -len(x[1]))[:2]:
        if not o["programy"] and popis[m]["souboru"] >= 12 and popis[m]["souboru"] > o["souboru"] * 0.4 and len(vazby) >= 10:
            volany = Counter(b for _, b in vazby)
            volajici = defaultdict(list)
            for a, b in vazby:
                volajici[b].append(a.rsplit("/", 1)[-1])
            r += ["", f"## Uvnitř modulu {popis[m]['jmeno']}", "", f"{sklonuj(len(vazby), 'vazba', 'vazby', 'vazeb')} mezi soubory. Nejvíc volané:", ""]
            r += tabulka(["Soubor", "Kdo ho volá"], [[f"`{c.rsplit('/', 1)[-1]}`", ", ".join(volajici[c][:8]) + (f" a {len(volajici[c]) - 8} dalších" if len(volajici[c]) > 8 else "")] for c, _ in volany.most_common(15)], 15)
    if o["osirele"]:
        r += ["", f"## Nikdo na ně neodkazuje ({len(o['osirele'])})", "",
              "Kandidáti na mrtvý kód, nic víc. Než to o některém řekneš, ověř volání přes reflexi, nastavení, plánovač a jiné repozitáře.", "",
              ", ".join(f"`{c}`" for c in o["osirele"][:20]) + (f" a {len(o['osirele']) - 20} dalších" if len(o["osirele"]) > 20 else "") + "."]
    return "\n".join(r) + "\n"


def zpracuj(koren: str, jen: str, vystup: str, cil: int = 14, vstupni_body: list | None = None) -> dict:
    """Společný vstup pro příkazovou řádku i pro otisk.py."""
    o = rozbor(koren, jen.strip("/").replace("\\", "/"), cil, vstupni_body)
    os.makedirs(vystup, exist_ok=True)
    with open(os.path.join(vystup, "moduly.json"), "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    with open(os.path.join(vystup, "moduly.md"), "w", encoding="utf-8") as f:
        f.write(souhrn(o))
    return o


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("klon", help="složka s kódem")
    p.add_argument("--jen", default="", help="jen podsložka")
    p.add_argument("--vystup", required=True, help="kam zapsat výsledek (mimo rozebíraný repozitář)")
    p.add_argument("--modulu", type=int, default=14, help="přibližný počet modulů (výchozí 14)")
    a = p.parse_args()
    if not os.path.isdir(a.klon):
        print(f"Složka {a.klon} neexistuje.", file=sys.stderr)
        return 2
    if os.path.abspath(a.vystup).startswith(os.path.abspath(a.klon) + os.sep):
        print("Výstup nepatří do rozebíraného repozitáře, zvol složku mimo něj.", file=sys.stderr)
        return 2
    vstupni_body = None
    otisk = os.path.join(a.vystup, "otisk.json")
    if os.path.exists(otisk):  # vstupní body zpřesní odhad vrstev
        with open(otisk, encoding="utf-8") as f:
            vstupni_body = json.load(f).get("vstupni_body")
    o = zpracuj(a.klon, a.jen, a.vystup, max(3, a.modulu), vstupni_body)
    print(f"Hotovo. Částí k nasazení: {len(o['casti'])}, modulů: {len(o['moduly'])}, vazeb mezi nimi: {len(o['vazby'])}, "
          f"kruhových závislostí: {len(o['kruhy'])}. Přečti {os.path.join(a.vystup, 'moduly.md')}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
