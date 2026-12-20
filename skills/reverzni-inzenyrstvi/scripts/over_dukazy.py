#!/usr/bin/env python3
"""Kontrola důkazů: opravdu odkazy v kartě aplikace a dalších výstupech vedou tam, kam tvrdí?

  python3 -I over_dukazy.py reverz/app/karta-aplikace.md reverz/app/architektura.md reverz/app/technologie.md --repo KLON
  python3 -I over_dukazy.py reverz/app/karta-aplikace.md --repo KLON --vstupy reverz/app/vstupni-body.csv \\
      --otisk reverz/app/otisk.json --ukaz 10

Hlídá, že:
  - každý odkaz na kód vede na existující soubor a řádek v uvedené verzi,
  - každé pravidlo (P-01, P-02 …) má aspoň jeden odkaz a štítek ověřeno / odvozeno / neznámé,
  - každé chování k posouzení zapsané v tabulce (K-01, K-02 …) má odkaz na kód,
  - jedno číslo neoznačuje dvě různá pravidla; totéž pravidlo se stejným nadpisem v kartě i v pravidla.md nevadí,
  - každá technologická otázka (T-01, T-02 …) má platnou jistotu a zodpovězená má i důkaz: odkaz na kód,
    nebo u věcí z provozu "výpis: odkud a kdy", případně "sdělil: kdo a kdy",
  - se do textu nedostalo heslo ani klíč.
S --vstupy spočítá, kolik vstupních bodů je přečtených, zkontroluje stavy a vypíše větu o pokrytí, která patří do karty
i na začátek předání. S --uplna navíc řekne, jestli se výsledku smí říkat úplná analýza. S --otisk vypíše soubory plné
podmínek, které text nikde necituje: tam nejspíš zůstala nepřečtená pravidla. S --ukaz N vypíše N náhodných tvrzení vedle
citovaného kódu: skript pozná jen to, že řádek existuje; jestli tvrzení dokládá, musíš posoudit ty.

Rozpozná dva zápisy odkazu: odkaz na GitHub (…/blob/VERZE/cesta#L10-L20) a `cesta/soubor.java:10-20`.
Návratový kód 1 znamená, že je co opravit.
"""
from __future__ import annotations

import argparse
import hashlib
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
NADPIS_PRAVIDLA = re.compile(r"#{1,6}\s+\**(P-\d{2,})\b")  # definice je nadpis, který číslem začíná; zmínka „P-01 až P-34“ v jiném nadpisu není
RADEK_CHOVANI = re.compile(r"\|\s*\**(K-\d{2,})\b")
KOMENTAR = re.compile(r"<!--[\s\S]*?-->")
JISTOTY = ("ověřeno", "odvozeno", "neznámé", "netýká se")
STITEK = re.compile(r"\b(ověřeno|odvozeno|neznámé)\b", re.I)
MIMO_KOD = re.compile(r"\b(?:výpis|sděl\w+|viz)\b\s*:?\s*\S", re.I)  # důkaz z provozu nebo odkaz na jiný výstup rozboru


class Klon:
    def __init__(self, cesta: str):
        self.cesta = cesta
        self.koren = os.path.realpath(cesta)
        self.je_git = sp.git(cesta, "rev-parse", "HEAD") is not None
        self.repo = sp.adresa_repozitare(cesta)[1].lower() if self.je_git else ""
        self.mezipamet: dict = {}
        # Když odkaz míří na verzi, která je právě rozbalená, stačí přečíst soubor z disku a ověřit, že je stejný jako
        # v commitu. Volat kvůli každému souboru git zvlášť trvalo u tisíců odkazů desítky vteřin. Otisky souborů z commitu
        # dá jediné volání ls-tree; „git status“ se schválně nevolá, uměl by spustit filtr nastavený v cizím repozitáři.
        self.hlava = sp.git_text(cesta, "rev-parse", "HEAD") if self.je_git else ""
        self.v_commitu: dict[str, str] = {}
        for zaznam in (sp.git(cesta, "ls-tree", "-r", "-z", "HEAD") or b"").decode("utf-8", "replace").split("\0") if self.je_git else ():
            hlavicka, _, jmeno = zaznam.partition("\t")
            casti = hlavicka.split()
            if jmeno and len(casti) == 3 and casti[1] == "blob":
                self.v_commitu[jmeno] = casti[2]
        vypis = (sp.git(cesta, "ls-files", "-z") or b"").decode("utf-8", "replace").split("\0") if self.je_git else [
            os.path.relpath(os.path.join(s, f), cesta).replace(os.sep, "/") for s, _, fs in os.walk(cesta) for f in fs]
        self.podle_jmena: dict[str, list[str]] = {}
        for c in filter(None, vypis):
            self.podle_jmena.setdefault(c.rsplit("/", 1)[-1].lower(), []).append(c)

    def z_disku(self, cesta: str) -> bytes | None:
        """Jen soubor uvnitř klonu a bez symbolického odkazu kdekoli v cestě: odkaz uložený v repozitáři může mířit ven."""
        plna = os.path.normpath(os.path.join(self.koren, cesta))
        if plna.startswith(self.koren + os.sep) and os.path.normcase(os.path.realpath(plna)) == os.path.normcase(plna) and os.path.isfile(plna):
            with open(plna, "rb") as f:
                return f.read()
        return None

    def radky(self, cesta: str, verze: str) -> list[str] | None:
        klic = (cesta, verze)
        if klic not in self.mezipamet:
            data = None
            if self.je_git:
                otisk = self.v_commitu.get(cesta) if not verze or (len(verze) >= 7 and self.hlava.startswith(verze)) else None
                if otisk:
                    data = self.z_disku(cesta)
                    if data is not None and otisk_obsahu(data, len(otisk)) != otisk:
                        data = None  # soubor na disku se od commitu liší (úprava, jiné konce řádků): platí to, co je v gitu
                if data is None:
                    data = sp.git(self.cesta, "cat-file", "blob", f"{verze or 'HEAD'}:{cesta}")
            if data is None and not verze:
                data = self.z_disku(cesta)
            text = sp.dekoduj(data)[0] if data is not None else None
            self.mezipamet[klic] = None if data is None else (text or "").splitlines()
        return self.mezipamet[klic]


def otisk_obsahu(data: bytes, delka: int) -> str:
    """Otisk, pod kterým by git uložil tento obsah: SHA-1, v repozitářích nového formátu SHA-256."""
    h = hashlib.sha256() if delka == 64 else hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def odkazy(radek: str) -> list[dict]:
    nalez = [m.groupdict() for m in ODKAZ_WEB.finditer(radek)]
    # text odkazu typu [`Soubor.java:12`](https://…) opakuje totéž, stačí zkontrolovat cíl
    bez_odkazu = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", radek)
    nalez += [{**m.groupdict(), "repo": "", "verze": ""} for m in ODKAZ_TEXT.finditer(bez_odkazu)]
    return nalez


def holy_nadpis(text: str) -> str:
    """Nadpis pravidla bez čísla, štítku a formátování, na porovnání téhož pravidla ve dvou souborech."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\b[PK]-\d{2,}\b|\[\s*(?:ověřeno|odvozeno|neznámé)\s*\]|[#*`_|]", " ", text, flags=re.I)
    return " ".join(sp.bez_diakritiky(text).lower().split()).strip(" .:")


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
    p.add_argument("--uplna", action="store_true", help="s --vstupy: ověřit, že je splněné kritérium úplné analýzy (nic nečteno ani zběžně, každé vynechání s důvodem)")
    p.add_argument("--otisk", help="otisk.json: vypíše soubory s pravidly, které text necituje")
    p.add_argument("--ukaz", type=int, default=0, metavar="N", help="vypsat N náhodných tvrzení i s kódem")
    p.add_argument("--nahoda", type=int, default=None, help="pevný výběr vzorku (pro opakování)")
    a = p.parse_args()
    klon = Klon(a.repo)
    if a.uplna and not a.vstupy:
        p.error("--uplna potřebuje --vstupy")
    chyby, vsechna, stitky, videna, cizich, otazky = [], [], Counter(), {}, 0, Counter()
    chovani: dict[str, tuple[str, str, str]] = {}  # K-01 -> (kde, soubor, text)
    zminky: dict[str, str] = {}  # P-12 nebo K-03 zmíněné v textu -> kde poprvé

    for soubor in a.soubory:
        with open(soubor, encoding="utf-8-sig") as f:
            text = f.read()
        jmeno = os.path.basename(soubor)
        for cislo, druh in sp.najdi_tajne(text, ".java"):
            chyby.append(f"{jmeno}:{cislo}: vypadá to na {druh}; hodnotu z textu odstraň")
        # Komentáře HTML se nezobrazují a nic netvrdí (návod ze šablony, značky oblastí); čísla řádků zůstávají.
        text = KOMENTAR.sub(lambda m: "\n" * m.group(0).count("\n"), text)
        blok = None  # [úroveň, id, řádek, má odkaz, má štítek, text nadpisu, opakuje pravidlo z jiného souboru]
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
            for m in re.finditer(r"\b[PK]-\d{2,}\b", re.sub(r"`[^`]*`|\]\([^)]*\)", " ", radek)):
                zminky.setdefault(m.group(0), f"{jmeno}:{cislo}")
            nadpis = re.match(r"(#{1,6})\s", radek)
            if nadpis and blok and len(nadpis.group(1)) <= blok[0]:
                uzavri()
                blok = None
            pravidlo = NADPIS_PRAVIDLA.match(radek)
            v_tabulce = re.match(r"\|\s*\**(P-\d{2,})\b", radek)
            k_radek = RADEK_CHOVANI.match(radek)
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
                if jistota not in JISTOTY:
                    zaklad = next((j for j in JISTOTY if jistota.startswith(j)), "")
                    chyby.append(f"{jmeno}:{cislo}: otázka {cislo_otazky} má jistotu „{bunky[3]}“, povolené je ověřeno / odvozeno / neznámé / netýká se"
                                 + (f"; nech jen „{zaklad}“ a upřesnění napiš do odpovědi" if zaklad else ""))
                elif jistota != "neznámé" and not odpoved:
                    chyby.append(f"{jmeno}:{cislo}: otázka {cislo_otazky} je {jistota}, ale odpověď je prázdná")
                elif jistota in ("ověřeno", "odvozeno") and not nalezene and not MIMO_KOD.search(dukaz):
                    chyby.append(f"{jmeno}:{cislo}: odpověď {cislo_otazky} nemá důkaz (odkaz na kód, „výpis: …“ nebo „sdělil: …“)")
                continue
            stitek = STITEK.search(radek)
            definice = pravidlo.group(1) if pravidlo else v_tabulce.group(1) if v_tabulce else None
            opakovane = False  # totéž pravidlo podruhé v jiném souboru (karta opakuje to nejdůležitější z pravidla.md)
            if definice:
                titulek = holy_nadpis(radek if pravidlo else (re.split(r"(?<!\\)\|", radek) + ["", "", ""])[2])
                if definice in videna:
                    kde, odkud, puvodni = videna[definice]
                    if odkud == soubor:
                        chyby.append(f"{jmeno}:{cislo}: {definice} už je použité v {kde}")
                    elif titulek != puvodni:
                        chyby.append(f"{jmeno}:{cislo}: {definice} tu znamená něco jiného než v {kde}; jedno číslo smí označovat jedno pravidlo. "
                                     f"Když jde o totéž, sjednoť nadpis, nebo na pravidlo jen odkaž: [{definice}](pravidla.md)")
                    else:
                        opakovane = True
                else:
                    videna[definice] = (f"{jmeno}:{cislo}", soubor, titulek)
            if pravidlo:
                uzavri()
                blok = [len(nadpis.group(1)), definice, cislo, bool(nalezene), bool(stitek), radek.strip("# "), opakovane]
                if stitek and not opakovane:
                    stitky[stitek.group(1).lower()] += 1
            elif v_tabulce:
                if not nalezene:
                    chyby.append(f"{jmeno}:{cislo}: pravidlo {definice} nemá odkaz na kód")
                if stitek and not opakovane:
                    stitky[stitek.group(1).lower()] += 1
                elif not stitek:
                    chyby.append(f"{jmeno}:{cislo}: pravidlo {definice} nemá štítek ověřeno / odvozeno / neznámé")
            elif k_radek:
                oznaceni, text_radku = k_radek.group(1), holy_nadpis(radek)
                if oznaceni in chovani and (chovani[oznaceni][1] == soubor or chovani[oznaceni][2] != text_radku):
                    chyby.append(f"{jmeno}:{cislo}: {oznaceni} už je použité v {chovani[oznaceni][0]}")
                chovani.setdefault(oznaceni, (f"{jmeno}:{cislo}", soubor, text_radku))
                if not nalezene:
                    chyby.append(f"{jmeno}:{cislo}: chování {oznaceni} nemá odkaz na kód")
            elif blok:
                blok[3] = blok[3] or bool(nalezene)
                if stitek and not blok[4]:
                    blok[4] = True
                    if not blok[6]:  # opakované pravidlo se do počtů bere jen jednou
                        stitky[stitek.group(1).lower()] += 1
        uzavri()

    print(f"Odkazů na kód: {len(vsechna)} v pořádku. Pravidel: {len(videna)}"
          + (f" ({', '.join(f'{k} {v}' for k, v in stitky.most_common())})" if stitky else "") + "."
          + (f" Chování k posouzení: {len(chovani)}." if chovani else "")
          + (f" Odkazů do jiných repozitářů, které tu ověřit nejde: {cizich}." if cizich else ""))
    bez_definice = [f"{z} ({kde})" for z, kde in zminky.items() if z not in videna and z not in chovani]
    if bez_definice and (videna or chovani):
        print(f"Čísla zmíněná v textu, která v zadaných souborech nikdo nedefinuje ({len(bez_definice)}): " + ", ".join(bez_definice[:12]) + (" …" if len(bez_definice) > 12 else "")
              + ". Odkaz oprav; vymyšlený údaj v příkladu nech být. Když je definice v souboru, který jsi nezadal, přidej ho.")
    if otazky:
        hotovo = sum(otazky[j] for j in ("ověřeno", "odvozeno", "netýká se"))
        print(f"Technologické otázky: zodpovězeno {hotovo} z {sum(otazky.values())} ({', '.join(f'{k} {v}' for k, v in otazky.most_common())}).")
    if a.vstupy:
        body = sp.nacti_vstupy(a.vstupy)
        prehled = sp.pokryti(body)
        stavy = Counter({k: v for k, v in prehled["pocty"].items() if v})
        hotovo = len(body) - stavy["nečteno"] - stavy["zběžně"] - stavy["neznámý stav"]
        print(f"Vstupní body: vyřešeno {hotovo} z {len(body)} ({', '.join(f'{k} {v}' for k, v in stavy.most_common())}).")
        print(f"  Pokrytí, jak patří do karty a na začátek předání: {prehled['veta']}")
        spatne = [(b["id"], sp.chyba_stavu(b["stav"])) for b in body if sp.chyba_stavu(b["stav"])]
        for oznaceni, n in Counter(b["id"] for b in body).items():
            if not oznaceni:
                spatne.append(("řádek bez čísla", f"číslo V-xxx chybí na řádcích: {n}; doplní ho další běh otisk.py nebo oblasti.py"))
            elif n > 1:
                spatne.append((oznaceni, f"číslo je v seznamu {n}×, každý bod potřebuje vlastní"))
        chyby += [f"{os.path.basename(a.vstupy)}: {oznaceni}: {co}" for oznaceni, co in spatne[:30]]
        if len(spatne) > 30:
            chyby.append(f"{os.path.basename(a.vstupy)}: další chyby v seznamu bodů: {len(spatne) - 30}")
        duvody = Counter(sp.rozloz_stav(b["stav"])[1] for b in body if sp.rozloz_stav(b["stav"])[0] == "vynecháno" and sp.rozloz_stav(b["stav"])[1])
        if duvody:
            print("  Proč se vynechávalo: " + "; ".join(f"{d} ({n}×)" for d, n in duvody.most_common(6)) + (f" a {len(duvody) - 6} dalších důvodů" if len(duvody) > 6 else "") + ".")
        if stavy["nečteno"]:
            print("  Nečtené: " + ", ".join(b["id"] + " " + b["nazev"] for b in body if sp.rozloz_stav(b["stav"])[0] == "nečteno")[:600])
        if a.uplna:
            brani = [f"{popis}: {stavy[s]}" for s, popis in (("nečteno", "nečtených bodů"), ("zběžně", "bodů přečtených jen zběžně"), ("neznámý stav", "bodů s neplatným stavem")) if stavy[s]]
            bez_duvodu = sum("nemá důvod" in co for _, co in spatne)
            brani += [f"vynechání nebo „mrtvé“ bez důvodu: {bez_duvodu}"] if bez_duvodu else []
            if brani:
                chyby.append("úplná analýza to zatím není (" + ", ".join(brani) + "). Zbylé body dočti, nebo je s důvodem vynech; "
                             "do té doby výsledek nenazývej úplným a uváděj pokrytí")
            else:
                print("  Kritérium úplné analýzy je splněné: žádný bod nezůstal nečtený ani zběžně čtený a každé vynechání má důvod.")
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
