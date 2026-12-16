#!/usr/bin/env python3
"""Kontrola důkazů: opravdu odkazy v kartě aplikace a dalších výstupech vedou tam, kam tvrdí?

  python3 -I over_dukazy.py reverz/app/karta-aplikace.md reverz/app/architektura.md reverz/app/technologie.md --repo KLON
  python3 -I over_dukazy.py reverz/app/karta-aplikace.md --repo KLON --vstupy reverz/app/vstupni-body.csv \\
      --otisk reverz/app/otisk.json --ukaz 10

Hlídá, že:
  - každý odkaz na kód vede na existující soubor a řádek v uvedené verzi,
  - každé pravidlo (P-01, P-02 …) má aspoň jeden odkaz a štítek ověřeno / odvozeno / neznámé,
  - každá technologická otázka (T-01, T-02 …) má platnou jistotu a zodpovězená má i důkaz: odkaz na kód,
    nebo u věcí z provozu "výpis: odkud a kdy", případně "sdělil: kdo a kdy",
  - se do textu nedostalo heslo ani klíč.
S --vstupy spočítá, kolik vstupních bodů je přečtených. S --otisk vypíše soubory plné podmínek, které
text nikde necituje: tam nejspíš zůstala nepřečtená pravidla. S --ukaz N vypíše N náhodných tvrzení vedle
citovaného kódu: skript pozná jen to, že řádek existuje; jestli tvrzení dokládá, musíš posoudit ty.

Rozpozná dva zápisy odkazu: odkaz na GitHub (…/blob/VERZE/cesta#L10-L20) a `cesta/soubor.java:10-20`.
Návratový kód 1 znamená, že je co opravit.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
from collections import Counter
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne as sp  # noqa: E402

ODKAZ_WEB = re.compile(r"https?://[^/\s)]+/(?P<repo>[^/\s)]+/[^/\s)]+)/blob/(?P<verze>[^/\s)]+)/(?P<cesta>[^\s)#]+)(?:#L(?P<od>\d+)(?:C\d+)?(?:-L?(?P<do>\d+))?)?")
ODKAZ_TEXT = re.compile(r"`(?P<cesta>[^`\s:]*[^`:]*?\.[A-Za-z0-9]{1,10}):(?P<od>\d+)(?:\s*[-–]\s*(?P<do>\d+))?`")
PRAVIDLO = re.compile(r"\bP-\d{2,}\b")
STITEK = re.compile(r"\b(ověřeno|odvozeno|neznámé)\b", re.I)
MIMO_KOD = re.compile(r"\b(?:výpis|sděl\w+|viz)\b\s*:?\s*\S", re.I)  # důkaz z provozu nebo odkaz na jiný výstup rozboru


class Klon:
    def __init__(self, cesta: str):
        self.cesta = cesta
        self.je_git = sp.git(cesta, "rev-parse", "HEAD") is not None
        self.repo = sp.adresa_repozitare(cesta)[1].lower() if self.je_git else ""
        self.mezipamet: dict = {}
        vypis = (sp.git(cesta, "ls-files", "-z") or b"").decode("utf-8", "replace").split("\0") if self.je_git else [
            os.path.relpath(os.path.join(s, f), cesta).replace(os.sep, "/") for s, _, fs in os.walk(cesta) for f in fs]
        self.podle_jmena: dict[str, list[str]] = {}
        for c in filter(None, vypis):
            self.podle_jmena.setdefault(c.rsplit("/", 1)[-1].lower(), []).append(c)

    def radky(self, cesta: str, verze: str) -> list[str] | None:
        klic = (cesta, verze)
        if klic not in self.mezipamet:
            data = sp.git(self.cesta, "cat-file", "blob", f"{verze or 'HEAD'}:{cesta}") if self.je_git else None
            if data is None and not verze:
                plna = os.path.normpath(os.path.join(self.cesta, cesta))
                if plna.startswith(os.path.normpath(self.cesta) + os.sep) and os.path.isfile(plna):
                    with open(plna, "rb") as f:
                        data = f.read()
            text = sp.dekoduj(data)[0] if data is not None else None
            self.mezipamet[klic] = None if data is None else (text or "").splitlines()
        return self.mezipamet[klic]


def odkazy(radek: str) -> list[dict]:
    nalez = [m.groupdict() for m in ODKAZ_WEB.finditer(radek)]
    # text odkazu typu [`Soubor.java:12`](https://…) opakuje totéž, stačí zkontrolovat cíl
    bez_odkazu = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", radek)
    nalez += [{**m.groupdict(), "repo": "", "verze": ""} for m in ODKAZ_TEXT.finditer(bez_odkazu)]
    return nalez


def over(o: dict, klon: Klon) -> tuple[str, list[str]]:
    """Vrátí (chyba nebo prázdno, citované řádky)."""
    cesta = unquote(o["cesta"])
    radky = klon.radky(cesta, o["verze"] or "")
    if radky is None and o["verze"] and klon.je_git and sp.git(klon.cesta, "cat-file", "-e", o["verze"] + "^{commit}") is None:
        return f"verze {o['verze'][:10]} v klonu není", []
    if radky is None and not o["verze"] and "/" not in cesta:
        shody = klon.podle_jmena.get(cesta.lower(), [])
        if len(shody) > 1:
            return f"{cesta} je v repozitáři {len(shody)}×, uveď celou cestu", []
        if shody:
            radky = klon.radky(shody[0], "")
    if radky is None:
        return f"soubor {cesta} neexistuje", []
    od = int(o["od"] or 0)
    do = int(o["do"] or od)
    if od and (do < od or do > len(radky)):
        return f"{cesta} má {len(radky)} řádků, odkaz míří na {od}" + (f"–{do}" if do != od else ""), []
    if od and not any(r.strip() for r in radky[od - 1:do]):
        return f"{cesta}:{od} je prázdný řádek", []
    return "", radky[od - 1:do] if od else []


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("soubory", nargs="+")
    p.add_argument("--repo", required=True, help="klon, proti kterému se odkazy kontrolují")
    p.add_argument("--vstupy", help="vstupni-body.csv s vyplněným sloupcem stav")
    p.add_argument("--otisk", help="otisk.json: vypíše soubory s pravidly, které text necituje")
    p.add_argument("--ukaz", type=int, default=0, metavar="N", help="vypsat N náhodných tvrzení i s kódem")
    p.add_argument("--nahoda", type=int, default=None, help="pevný výběr vzorku (pro opakování)")
    a = p.parse_args()
    klon = Klon(a.repo)
    chyby, vsechna, stitky, videna, cizich, otazky = [], [], Counter(), {}, 0, Counter()

    for soubor in a.soubory:
        with open(soubor, encoding="utf-8-sig") as f:
            text = f.read()
        jmeno = os.path.basename(soubor)
        for cislo, druh in sp.najdi_tajne(text, ".java"):
            chyby.append(f"{jmeno}:{cislo}: vypadá to na {druh}; hodnotu z textu odstraň")
        blok = None  # [úroveň, id, řádek, má odkaz, má štítek, text nadpisu]
        v_kodu = False

        def uzavri():
            if blok and not blok[3]:
                chyby.append(f"{jmeno}:{blok[2]}: pravidlo {blok[1]} nemá odkaz na kód")
            if blok and not blok[4]:
                chyby.append(f"{jmeno}:{blok[2]}: pravidlo {blok[1]} nemá štítek ověřeno / odvozeno / neznámé")

        for cislo, radek in enumerate(text.splitlines(), 1):
            if radek.lstrip().startswith("```"):
                v_kodu = not v_kodu
            if v_kodu:
                continue
            nadpis = re.match(r"(#{1,6})\s", radek)
            if nadpis and blok and len(nadpis.group(1)) <= blok[0]:
                uzavri()
                blok = None
            pravidlo = PRAVIDLO.search(radek)
            v_tabulce = re.match(r"\|\s*\**(P-\d{2,})\b", radek)
            nalezene = []
            for o in odkazy(radek):
                if o["repo"] and klon.repo and o["repo"].lower() != klon.repo:
                    cizich += 1
                    continue
                chyba, kod = over(o, klon)
                nalezene.append(o)
                if chyba:
                    chyby.append(f"{jmeno}:{cislo}: {chyba}")
                else:
                    titulek = blok[5] + "\n  " if blok and not nadpis else ""
                    vsechna.append((jmeno, cislo, titulek + radek.strip(), unquote(o["cesta"]), int(o["od"] or 0), kod))
            if re.match(r"\|\s*\**T-\d{2,}\b", radek):
                bunky = [b.strip() for b in re.split(r"(?<!\\)\|", radek.strip())[1:-1]]
                cislo_otazky = re.match(r"\**(T-\d+)", bunky[0]).group(1)
                if len(bunky) < 5:
                    chyby.append(f"{jmeno}:{cislo}: otázka {cislo_otazky} nemá pět sloupců (svislítko v textu piš jako \\|)")
                    continue
                odpoved, jistota, dukaz = bunky[2], bunky[3].strip("*[] ").lower(), bunky[4]
                otazky[jistota if odpoved or jistota == "neznámé" else "bez odpovědi"] += 1
                if jistota not in ("ověřeno", "odvozeno", "neznámé", "netýká se"):
                    chyby.append(f"{jmeno}:{cislo}: otázka {cislo_otazky} má jistotu „{bunky[3]}“, povolené je ověřeno / odvozeno / neznámé / netýká se")
                elif jistota != "neznámé" and not odpoved:
                    chyby.append(f"{jmeno}:{cislo}: otázka {cislo_otazky} je {jistota}, ale odpověď je prázdná")
                elif jistota in ("ověřeno", "odvozeno") and not nalezene and not MIMO_KOD.search(dukaz):
                    chyby.append(f"{jmeno}:{cislo}: odpověď {cislo_otazky} nemá důkaz (odkaz na kód, „výpis: …“ nebo „sdělil: …“)")
                continue
            stitek = STITEK.search(radek)
            definice = pravidlo.group(0) if nadpis and pravidlo else v_tabulce.group(1) if v_tabulce else None
            if definice:
                if definice in videna:
                    chyby.append(f"{jmeno}:{cislo}: {definice} už je použité v {videna[definice]}")
                videna[definice] = f"{jmeno}:{cislo}"
            if nadpis and pravidlo:
                uzavri()
                blok = [len(nadpis.group(1)), definice, cislo, bool(nalezene), bool(stitek), radek.strip("# ")]
                if stitek:
                    stitky[stitek.group(1).lower()] += 1
            elif v_tabulce:
                if not nalezene:
                    chyby.append(f"{jmeno}:{cislo}: pravidlo {definice} nemá odkaz na kód")
                if stitek:
                    stitky[stitek.group(1).lower()] += 1
                else:
                    chyby.append(f"{jmeno}:{cislo}: pravidlo {definice} nemá štítek ověřeno / odvozeno / neznámé")
            elif blok:
                blok[3] = blok[3] or bool(nalezene)
                if stitek and not blok[4]:
                    blok[4] = True
                    stitky[stitek.group(1).lower()] += 1
        uzavri()

    print(f"Odkazů na kód: {len(vsechna)} v pořádku. Pravidel: {len(videna)}"
          + (f" ({', '.join(f'{k} {v}' for k, v in stitky.most_common())})" if stitky else "") + "."
          + (f" Odkazů do jiných repozitářů, které tu ověřit nejde: {cizich}." if cizich else ""))
    if otazky:
        hotovo = sum(otazky[j] for j in ("ověřeno", "odvozeno", "netýká se"))
        print(f"Technologické otázky: zodpovězeno {hotovo} z {sum(otazky.values())} ({', '.join(f'{k} {v}' for k, v in otazky.most_common())}).")
    if a.vstupy:
        with open(a.vstupy, encoding="utf-8-sig", newline="") as f:
            body = list(csv.DictReader(f, delimiter=";"))
        stavy = Counter((b.get("stav") or "nečteno").split(":")[0].strip().lower() or "nečteno" for b in body)
        hotovo = len(body) - stavy["nečteno"] - stavy["zběžně"]
        print(f"Vstupní body: vyřešeno {hotovo} z {len(body)} ({', '.join(f'{k} {v}' for k, v in stavy.most_common())}).")
        if stavy["nečteno"]:
            print("  Nečtené: " + ", ".join(b["id"] + " " + b["nazev"] for b in body
                                             if (b.get("stav") or "nečteno").startswith("nečteno"))[:600])
    if a.otisk:
        with open(a.otisk, encoding="utf-8") as f:
            kandidati = json.load(f).get("pravidla_kandidati", [])
        citovane = {v[3] for v in vsechna}
        jmena = {c.rsplit("/", 1)[-1] for c in citovane}
        zbyva = [k for k in kandidati if k[0] not in citovane and k[0].rsplit("/", 1)[-1] not in jmena]
        if zbyva:
            print(f"Soubory s nejvíc podmínkami, které text necituje ({len(zbyva)} z {len(kandidati)}). Namátkou otevři aspoň první tři:")
            for k in zbyva[:8]:
                print(f"  {k[0]} (podmínek {k[2]}, obchodních slov {k[3]})")
        else:
            print("Všechny soubory s větším počtem podmínek text cituje.")
    if a.ukaz and vsechna:
        s_radky = [v for v in vsechna if v[5]]
        print("\nNamátková kontrola: dokládá kód opravdu to, co tvrzení říká?")
        for jmeno, cislo, tvrzeni, cesta, od, kod in random.Random(a.nahoda).sample(s_radky, min(a.ukaz, len(s_radky))):
            citelne = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", tvrzeni)
            print(f"\n— {jmeno}:{cislo}\n  {citelne[:400]}\n  {cesta}:")
            for i, r in enumerate(kod[:25], od):
                print(f"  {i:6} {r.rstrip()[:160]}")
            if len(kod) > 25:
                print(f"         … dalších {len(kod) - 25} řádků")
    if chyby:
        print(f"\nK opravě ({len(chyby)}):")
        for c in chyby[:200]:
            print("- " + c)
        return 1
    print("Bez chyb.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
