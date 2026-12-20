#!/usr/bin/env python3
"""Soupis komponent: z čeho je aplikace složená a v jakých verzích.

  python3 -I komponenty.py KLON --vystup reverz/APLIKACE
  python3 -I komponenty.py KLON --vystup reverz/APLIKACE --podpora     # navíc konec podpory z endoflife.date
  python3 -I komponenty.py --souhrn reverz                             # co kde běží napříč aplikacemi

Čte Maven, Gradle, Ivy, cílovou platformu Eclipse (.target) a manifesty OSGi, NuGet, npm, Bower, Composer, pip, Bundler, Go, Dockerfile, knihovny jar a dll uložené
přímo v repozitáři, webové knihovny ve složkách se skripty, popisy aplikačních serverů, výpisy databází,
projekty VB6 a jména knihoven v JCL. Nic nespouští ani nesestavuje; verzi dll čte z hlavičky souboru.

Výstup: komponenty.csv (pro Excel), komponenty.md (souhrn), komponenty.json.
S --podpora odejdou z počítače jen názvy veřejných produktů (třeba "spring-framework"), o aplikaci nic.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne as sp  # noqa: E402
from komponenty_zdroje import CELKY, CIL_PREKLADU, DRUHY, HLAVNI, POM_MIMO, Soupis, cisla, soupis  # noqa: E402

ZDROJ_PODPORY = "https://endoflife.date"

# ---------------------------------------------------------------- konec podpory


def stahni_podporu(produkty: list[str], zdroj: str, soubor: str, stahovat: bool) -> tuple[dict, str]:
    """Záznamy z endoflife.date s mezipamětí na 30 dní, aby se u dalších aplikací nestahovalo totéž."""
    mezipamet = {}
    if os.path.exists(soubor):
        with open(soubor, encoding="utf-8") as f:
            mezipamet = json.load(f)
    if not stahovat:
        return mezipamet, ""
    chyby: dict[str, str] = {}  # produkt -> důvod; jedna chyba sítě nesmí zastavit ostatní produkty
    po_sobe = 0
    for i, produkt in enumerate(produkty):
        stare = mezipamet.get(produkt)
        if stare and (date.today() - date.fromisoformat(stare["stazeno"])).days < 30:
            continue
        if po_sobe >= 3:  # třikrát za sebou nic, zdroj je zřejmě nedostupný, dál se jen čeká na časové limity
            for zbyvajici in produkty[i:]:
                if not mezipamet.get(zbyvajici):
                    chyby.setdefault(zbyvajici, "nezkoušeno, zdroj třikrát za sebou neodpověděl")
            break
        zadost = urllib.request.Request(f"{zdroj}/api/v1/products/{produkt}", headers={"Accept": "application/json", "User-Agent": "reverz-skilly"})
        try:
            with urllib.request.urlopen(zadost, timeout=20) as odpoved:
                vysledek = json.load(odpoved)["result"]
            mezipamet[produkt] = {"stazeno": date.today().isoformat(), "label": vysledek.get("label", produkt), "releases": [
                {k: r.get(k) for k in ("name", "label", "isEol", "eolFrom", "eoesFrom")} for r in vysledek["releases"]]}
            po_sobe = 0
        except urllib.error.HTTPError as e:
            if e.code == 404:
                po_sobe = 0
                continue
            chyby[produkt], po_sobe = f"HTTP {e.code}", po_sobe + 1
        except (OSError, ValueError, KeyError) as e:
            chyby[produkt], po_sobe = str(getattr(e, "reason", e))[:120], po_sobe + 1
    os.makedirs(os.path.dirname(soubor) or ".", exist_ok=True)
    with open(soubor, "w", encoding="utf-8") as f:
        json.dump(mezipamet, f, ensure_ascii=False, indent=1)
    if not chyby:
        return mezipamet, ""
    duvody = sorted(set(chyby.values()) - {"nezkoušeno, zdroj třikrát za sebou neodpověděl"}) or sorted(set(chyby.values()))
    stare = [p for p in chyby if p in mezipamet]
    return mezipamet, (f"{len(chyby)} z {len(produkty)} produktů: {', '.join(sorted(chyby))}; důvod: {'; '.join(duvody)[:200]}"
                       + (f"; u {', '.join(stare)} se použila starší stažená data" if stare else ""))


def cesky(datum: str) -> str:
    r, m, d = datum.split("-")
    return f"{int(d)}. {int(m)}. {r}"


def lze_posoudit(z: dict) -> bool:
    """Ze spodní meze (>=5.3) ani z "latest" se skutečná verze poznat nedá."""
    return bool(cisla(z["verze"])) and not re.match(r"\s*(?:>|\[|\(|\*|latest)", z["verze"], re.I) and "||" not in z["verze"]


def stav_podpory(zaznam: dict, verze: str) -> str:
    """Najde řadu, do které verze patří, a řekne, kdy jí končí podpora."""
    hledane, vhodne, shoda, upresneni = cisla(verze), [], 0, ""
    if re.match(r"20\d\d", verze):  # SQL Server a Windows Server se značí rokem, který je jen v popisku řady
        vhodne = [r for r in zaznam["releases"] if str(r.get("label") or r["name"]).startswith(verze[:4])
                  and ("R2" in str(r.get("label") or "")) == ("R2" in verze.upper())]
    if not vhodne:
        for r in zaznam["releases"]:
            rada = cisla(r["name"])
            while len(rada) > 1 and rada[-1] == 0 and len(hledane) < len(rada):
                rada = rada[:-1]
            if rada and hledane[:len(rada)] == rada and len(rada) >= shoda:
                vhodne = [*vhodne, r] if len(rada) == shoda else [r]
                shoda = len(rada)
    if not vhodne:  # známe jen hlavní číslo (Oracle 10), řady jsou jemnější (10.1, 10.2)
        vhodne = [r for r in zaznam["releases"] if hledane and cisla(r["name"])[:len(hledane)] == hledane]
        upresneni = "přesnější verze není známá" if vhodne else ""
    if not vhodne:
        return "řada není v přehledu, ověřit ručně"
    # víc řad se stejným číslem jsou opravné balíčky; platí ten, kterému podpora končí nejpozději
    nejlepsi = max(vhodne, key=lambda r: (not r.get("isEol"), str(r.get("eolFrom") or "9999"), str(r.get("eoesFrom") or "")))
    if len(vhodne) > 1:
        upresneni = upresneni or f"s posledním opravným balíčkem {nejlepsi.get('label') or nejlepsi['name']}"
    dnes, konec, placena = date.today().isoformat(), nejlepsi.get("eolFrom"), nejlepsi.get("eoesFrom")
    if nejlepsi.get("isEol"):
        text = "skončila" + (f" {cesky(konec)}" if isinstance(konec, str) else "")
        if isinstance(placena, str) and placena > dnes:
            text += f", placená do {cesky(placena)}"
    else:
        text = f"do {cesky(konec)}" if isinstance(konec, str) else "podporováno"
    return text + (f" ({upresneni})" if upresneni else "")


def je_jen_cil(z: dict) -> bool:
    return CIL_PREKLADU in z["poznamka"] and "obraz " not in z["poznamka"]


def dopln_podporu(zaznamy: list[dict], slozka: str, zdroj: str, stahovat: bool) -> str:
    """Bez stahování použije aspoň to, co už se stáhlo dřív (reverz/podpora.json)."""
    potreba = sorted({z["produkt"] for z in zaznamy if z["produkt"] and lze_posoudit(z)})
    data, chyba = stahni_podporu(potreba, zdroj.rstrip("/"), os.path.join(slozka, "podpora.json"), stahovat)
    for z in zaznamy:
        if z["produkt"] in data and lze_posoudit(z):
            z["podpora"] = stav_podpory(data[z["produkt"]], z["verze"])
            if je_jen_cil(z):
                z["podpora"] += "; rozhoduje ale verze na serveru, tohle je cíl překladu"
            if z["produkt"] == "oracle-jdk":
                z["podpora"] += "; podle Oracle, u jiných dodavatelů Javy se liší"
    return chyba


# ---------------------------------------------------------------- výstup


def serad(zaznamy: list[dict]) -> list[dict]:
    return sorted(zaznamy, key=lambda z: (DRUHY.index(z["druh"]) if z["druh"] in DRUHY else 99, z["nazev"].lower(), cisla(z["verze"])))


def konflikty(zaznamy: list[dict]) -> list[tuple[str, list[dict]]]:
    skupiny = defaultdict(list)
    for z in zaznamy:
        if z["verze"] and z["druh"] not in ("vlastní modul", "sestavení", "vývoj a testy"):
            skupiny[z["nazev"].lower()].append(z)
    nalez = [v for v in skupiny.values() if len({tuple(cisla(x["verze"])) or x["verze"] for x in v}) > 1]
    return [(v[0]["nazev"], v) for v in sorted(nalez, key=lambda v: (not je_hlavni(v[0]), v[0]["nazev"].lower()))]


def je_hlavni(z: dict) -> bool:
    return z["druh"] in HLAVNI or bool(z["produkt"] and z["druh"] in ("knihovna", "webová knihovna"))


def a_dalsi(pocet: int) -> str:
    return "" if pocet < 1 else f" a {pocet} " + ("další" if pocet < 5 else "dalších")


def slouc(zaznamy: list[dict]) -> list[dict]:
    """Součásti jednoho produktu ve stejné verzi do jednoho řádku (spring-web, spring-jdbc → Spring Framework)."""
    celky: dict[tuple, dict] = {}
    vysledek = []
    for z in zaznamy:
        if z["produkt"] not in CELKY:
            vysledek.append(z)
            continue
        klic = (z["produkt"], z["verze"])
        cast = z["nazev"].rsplit(":", 1)[-1]
        if klic not in celky:
            celky[klic] = {**z, "nazev": CELKY[z["produkt"]], "mista": list(z["mista"]), "casti": [cast]}
            vysledek.append(celky[klic])
        else:
            celky[klic]["mista"] += [m for m in z["mista"] if m not in celky[klic]["mista"]]
            celky[klic]["casti"].append(cast)
    for z in celky.values():
        casti = sorted({c for c in z["casti"] if c.lower() != z["nazev"].lower()})
        if casti:
            z["poznamka"] = (z["poznamka"] + "; " if z["poznamka"] else "") + ", ".join(casti[:6]) + (" …" if len(casti) > 6 else "")
    return vysledek


def odkaz_podpory(z: dict) -> str:
    if z["druh"] == "specifikace":
        return "–"
    if z["podpora"] or not z["verze"]:
        return z["podpora"] or "nejdřív zjistit verzi"
    return f"[ověřit](https://endoflife.date/{z['produkt']})" if z["produkt"] else "ověřit u výrobce"


def bunka(h) -> str:
    return str(h).replace("|", "\\|").replace("\n", " ")


def zapis_aplikace(s: Soupis, slozka: str, nazev: str, poznamka_podpory: str) -> list[dict]:
    os.makedirs(slozka, exist_ok=True)
    zaznamy = serad(list(s.zaznamy.values()))
    with open(os.path.join(slozka, "komponenty.json"), "w", encoding="utf-8") as f:
        json.dump({"aplikace": nazev, "vytvoreno": date.today().isoformat(), "poznamky": s.poznamky, "komponenty": zaznamy}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(slozka, "komponenty.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["druh", "komponenta", "verze", "presnost", "podpora", "pouziti", "odkud", "mist", "kde", "poznamka"])
        for z in zaznamy:
            radek = [z["druh"], z["nazev"], z["verze"], z["presnost"], z["podpora"], z["pouziti"], z["system"], len(z["mista"]), ", ".join(z["mista"][:5]), z["poznamka"]]
            w.writerow(["'" + h if isinstance(h, str) and h.startswith(("=", "+", "-", "@")) else h for h in radek])

    def radky(vyber, sloupce):
        return ["| " + " | ".join(bunka(sl(z)) for sl in sloupce) + " |" for z in vyber]

    misto = lambda z: f"`{z['mista'][0]}`" + a_dalsi(len(z["mista"]) - 1)  # noqa: E731
    verze = lambda z: (z["verze"] or "neznámá") + (" (nepřímo)" if z["presnost"] == "nepřímo" else " (rozsah)" if z["presnost"] == "rozsah" else "")  # noqa: E731
    hlavni = slouc([z for z in zaznamy if je_hlavni(z)])
    r = [f"# Komponenty a verze: {nazev}", "",
         f"Strojový soupis z {cesky(date.today().isoformat())}, celkem {len(zaznamy)} položek. Úplná tabulka je v `komponenty.csv`. "
         "Je to to, co je napsané v repozitáři; na serveru může běžet něco jiného.", "",
         "## Na čem aplikace stojí", "", "| Komponenta | Verze | Podpora | Druh | Kde je to napsané | Poznámka |", "|---|---|---|---|---|---|"]
    r += radky(hlavni[:80], [lambda z: z["nazev"], verze, odkaz_podpory, lambda z: z["druh"], misto, lambda z: z["poznamka"]]) or ["| nic nenalezeno | | | | | |"]
    if poznamka_podpory:
        r += ["", poznamka_podpory]
    k = konflikty(slouc(zaznamy))
    if k:
        r += ["", f"## Stejná věc ve více verzích ({len(k)})", "", "| Komponenta | Verze a kde |", "|---|---|"]
        for n, skupina in k[:25]:
            po_verzich: dict[str, list[str]] = {}
            for z in skupina:
                po_verzich.setdefault(z["verze"], []).extend(z["mista"])
            mimo = {z["verze"] for z in skupina if POM_MIMO in z["poznamka"]}
            r.append(f"| {bunka(n)} | " + "; ".join(f"{v} (`{m[0]}`{a_dalsi(len(m) - 1)}{', mimo hlavní sestavení' if v in mimo else ''})"
                                                     for v, m in list(po_verzich.items())[:6]) + " |")
        if len(k) > 25:
            r.append(f"\nZobrazeno 25 z {len(k)}, zbytek poznáš v `komponenty.csv` podle opakujícího se jména.")
    nezname = [z for z in zaznamy if z["presnost"] == "neznámá" and z["druh"] not in ("sestavení", "vývoj a testy", "vlastní modul")]
    if nezname:
        r += ["", "## Verze v repozitáři není", "", "| Komponenta | Kde | Proč |", "|---|---|---|"]
        r += radky(nezname[:40], [lambda z: z["nazev"], misto, lambda z: z["poznamka"]])
    for nadpis, druhy in (("Knihovny", ("knihovna",)), ("Webové knihovny", ("webová knihovna",)), ("Soubory knihoven přímo v repozitáři", ("binární knihovna",)),
                          ("Obrazy kontejnerů", ("obraz kontejneru",)), ("Vlastní moduly", ("vlastní modul",))):
        vyber = [z for z in zaznamy if z["druh"] in druhy and not je_hlavni(z) and z["presnost"] != "neznámá"]
        if vyber:
            r += ["", f"## {nadpis} ({len(vyber)})", "", "| Komponenta | Verze | Kde | Poznámka |", "|---|---|---|---|"]
            r += radky(vyber[:60], [lambda z: z["nazev"], verze, misto, lambda z: z["poznamka"]])
            if len(vyber) > 60:
                r.append(f"\nZobrazeno 60 z {len(vyber)}, zbytek je v `komponenty.csv`.")
    zbytek = [z for z in zaznamy if z["druh"] in ("sestavení", "vývoj a testy")]
    if zbytek:
        r += ["", f"Nástroje pro sestavení, vývoj a testy ({len(zbytek)}) jsou jen v `komponenty.csv`."]
    if s.poznamky:
        r += ["", "## Poznámky k soupisu", ""] + [f"- {p}" for p in s.poznamky]
    with open(os.path.join(slozka, "komponenty.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")
    return zaznamy


def souhrn(slozka: str) -> int:
    """Komponenty napříč aplikacemi: která verze kde běží a které aplikace stojí na nepodporovaných."""
    aplikace = []
    for a in sorted(os.listdir(slozka)):
        soubor = os.path.join(slozka, a, "komponenty.json")
        if os.path.isfile(soubor):
            with open(soubor, encoding="utf-8") as f:
                aplikace.append((a, json.load(f)["komponenty"]))
    if not aplikace:
        print(f"Ve složce {slozka} není žádný komponenty.json. Nejdřív pusť soupis pro jednotlivé aplikace.", file=sys.stderr)
        return 2
    podle: dict[tuple, dict] = {}
    for a, komponenty in aplikace:
        for z in slouc(komponenty):
            if z["druh"] in ("sestavení", "vývoj a testy", "vlastní modul", "obraz kontejneru"):
                continue
            p = podle.setdefault((z["nazev"].lower(), z["verze"]), {**z, "aplikace": []})
            p["podpora"] = p["podpora"] or z["podpora"]
            if a not in p["aplikace"]:
                p["aplikace"].append(a)
    vse = serad(list(podle.values()))
    with open(os.path.join(slozka, "komponenty-prehled.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["druh", "komponenta", "verze", "podpora", "aplikaci", "ktere"])
        for z in vse:
            w.writerow([z["druh"], z["nazev"], z["verze"], z["podpora"], len(z["aplikace"]), ", ".join(z["aplikace"])])
    r = [f"# Komponenty napříč aplikacemi ({len(aplikace)})", "", f"Stav k {cesky(date.today().isoformat())}. Úplná tabulka je v `komponenty-prehled.csv`.", "",
         "## Technologie, na kterých aplikace stojí", "", "| Komponenta | Verze | Podpora | Aplikací | Které |", "|---|---|---|---|---|"]
    r += [f"| {bunka(z['nazev'])} | {bunka(z['verze'] or 'neznámá')} | {odkaz_podpory(z)} | {len(z['aplikace'])} | {', '.join(z['aplikace'][:8])}"
          + (" …" if len(z["aplikace"]) > 8 else "") + " |" for z in vse if je_hlavni(z) and z["verze"]]
    konec = [z for z in vse if z["podpora"].startswith("skončila")]
    if konec:
        r += ["", "## Bez podpory", "", "Druhý sloupec je jen podezření: jde o cíl překladu nebo nepřímou stopu a na serveru může být novější verze.", "",
              "| Aplikace | Co už podporu nemá | Ověřit verzi na serveru |", "|---|---|---|"]
        for a, _ in aplikace:
            jiste, snad = [], []
            for z in konec:
                if a in z["aplikace"]:
                    (snad if je_jen_cil(z) or z["presnost"] == "nepřímo" else jiste).append(f"{z['nazev']} {z['verze']}")
            if jiste or snad:
                r.append(f"| {a} | {bunka(', '.join(jiste))} | {bunka(', '.join(snad))} |")
    chybi = [z for z in vse if not z["verze"] and je_hlavni(z)]
    if chybi:
        r += ["", "## Verze, které v repozitářích nejsou", "", "| Komponenta | Aplikací | Které | Jak ji zjistit |", "|---|---|---|---|"]
        r += [f"| {bunka(z['nazev'])} | {len(z['aplikace'])} | {', '.join(z['aplikace'][:8])} | {bunka(z['poznamka'].split('verzi řekne: ')[-1] if 'verzi řekne' in z['poznamka'] else z['poznamka'])} |"
              for z in chybi]
    spolecne = sorted((z for z in vse if len(z["aplikace"]) > 1 and not je_hlavni(z)), key=lambda z: (-len(z["aplikace"]), z["nazev"].lower()))
    if spolecne:
        r += ["", "## Knihovny společné více aplikacím", "", "| Komponenta | Verze | Aplikací |", "|---|---|---|"]
        r += [f"| {bunka(z['nazev'])} | {bunka(z['verze'] or 'neznámá')} | {len(z['aplikace'])} |" for z in spolecne[:60]]
    with open(os.path.join(slozka, "komponenty-prehled.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")
    print(f"Hotovo. Aplikací: {len(aplikace)}, různých komponent: {len(vse)}. Výstup: {os.path.join(slozka, 'komponenty-prehled.md')}, komponenty-prehled.csv")
    return 0


def hlavni(zaznamy: list[dict]) -> list[list[str]]:
    """Řádky krátké tabulky pro otisk: [komponenta, verze, podpora, druh, kde]."""
    return [[z["nazev"], z["verze"] or "neznámá", odkaz_podpory(z), z["druh"],
             f"`{z['mista'][0]}`{a_dalsi(len(z['mista']) - 1)}" + (" (mimo hlavní sestavení)" if POM_MIMO in z["poznamka"] else "")]
            for z in slouc([z for z in zaznamy if je_hlavni(z)])]


def zpracuj(koren: str, jen: str, vystup: str, podpora: bool, zdroj: str) -> tuple[list[dict], str]:
    """Společný vstup pro příkazovou řádku i pro otisk.py. Vrátí (komponenty, upozornění k podpoře)."""
    s = soupis(koren, jen)
    chyba = dopln_podporu(list(s.zaznamy.values()), os.path.dirname(os.path.abspath(vystup)), zdroj, podpora)
    upozorneni = (f"Konec podpory se nepodařilo stáhnout ({chyba}). Skript se na {zdroj.split('//')[-1]} nedostal, síť to tu může blokovat. "
                  "Ověř ho na odkazech v tabulce jiným nástrojem (prohlížeč, čtení webové stránky) nebo u výrobce a z paměti ho nepiš.") if chyba else ""
    nazev = (sp.adresa_repozitare(koren)[1] or os.path.basename(os.path.abspath(koren))) + (f" / {jen.strip('/')}" if jen else "")
    return zapis_aplikace(s, vystup, nazev, upozorneni), upozorneni


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("klon", nargs="?", help="složka s kódem")
    p.add_argument("--jen", default="", help="jen podsložka")
    p.add_argument("--vystup", help="kam zapsat výsledek (mimo rozebíraný repozitář)")
    p.add_argument("--podpora", action="store_true", help="zjistit konec podpory na endoflife.date")
    p.add_argument("--zdroj-podpory", default=ZDROJ_PODPORY, help="jiná adresa, např. firemní kopie")
    p.add_argument("--souhrn", metavar="SLOZKA", help="sloučit hotové soupisy ze všech podsložek")
    a = p.parse_args()
    if a.souhrn:
        return souhrn(a.souhrn)
    if not a.klon or not a.vystup:
        p.error("zadej složku s kódem a --vystup, nebo --souhrn")
    if not os.path.isdir(a.klon):
        print(f"Složka {a.klon} neexistuje.", file=sys.stderr)
        return 2
    if os.path.abspath(a.vystup).startswith(os.path.abspath(a.klon) + os.sep):
        print("Výstup nepatří do rozebíraného repozitáře, zvol složku mimo něj.", file=sys.stderr)
        return 2
    zaznamy, upozorneni = zpracuj(a.klon, a.jen, a.vystup, a.podpora, a.zdroj_podpory)
    print(f"Hotovo. Komponent: {len(zaznamy)}, z toho hlavních: {sum(1 for z in zaznamy if je_hlavni(z))}, "
          f"bez verze: {sum(1 for z in zaznamy if z['presnost'] == 'neznámá')}. Přečti {os.path.join(a.vystup, 'komponenty.md')}.")
    if upozorneni:
        print(upozorneni)
    return 0


if __name__ == "__main__":
    sys.exit(main())
