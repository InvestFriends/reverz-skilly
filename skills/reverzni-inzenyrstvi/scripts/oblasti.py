#!/usr/bin/env python3
"""Oblasti: rozdělení vstupních bodů velké aplikace na části, které se dají přečíst celé.

  python3 -I oblasti.py reverz/APLIKACE --navrh      # podklad pro rozdělení: typy, složky a slova v názvech bodů
  python3 -I oblasti.py reverz/APLIKACE              # rozdělí body podle oblasti.csv, zapíše oblasti.md a podklady pro čtení
  python3 -I oblasti.py reverz/APLIKACE --stav       # co je v které oblasti hotové; počty bere ze souborů, ne z hlášení

Oblasti určuje člověk, skript jen počítá. Do reverz/APLIKACE/oblasti.csv (oddělovač středník) napiš řádek na oblast:

  klic;nazev;vzor
  prodej;Prodej a obchodní partneři;Order|Quot|Price|Discount
  sklad;Sklad a dodávky;InOut|Inventory|Movement|Locator

Vzor je regulární výraz bez ohledu na velikost písmen. Hledá se nejdřív v názvu bodu, a teprve když podle názvu
nesedí žádná oblast, v cestě k souboru; platí první oblast, která sedí. Bod, který má sloupec "oblast" ve
vstupni-body.csv už vyplněný, se nemění (ruční zařazení má přednost), dokud nepřidáš --znovu.

Výstup:
  oblasti.md                     přehled oblastí s počty; ukaž ho uživateli, než se začne číst
  oblasti/<klic>_vstupy.csv      body oblasti, které ještě nejsou přečtené
  oblasti/_zadani.md             společné zadání pro pomocné agenty (ze šablony assets/zadani-oblasti.md)
  oblasti/_tmp/<klic>/           odkladiště pomocných souborů agenta

Výsledky oblastí pak spojí slouc_oblasti.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne as sp  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SABLONA = os.path.join(SKILL, "assets", "zadani-oblasti.md")
KROK_RADY = 1000        # oblast 1 čísluje od P-1001, oblast 2 od P-2001; řada po stovce nestačila
MOC_BODU, MALO_BODU = 120, 5
PRAVIDLO = re.compile(r"^#{2,6}\s+\**P-(\d+)\b", re.M)
CHOVANI = re.compile(r"^\|\s*\**K-(\d+)\b", re.M)
SLOVO_V_NAZVU = re.compile(r"[A-Z]?[a-zá-ž]{3,}|[A-Z]{3,}(?![a-z])")
OBECNA_SLOVA = set("get set the and for impl base abstract default main test util utils helper common java servlet process action controller service "
                   "manager handler factory import export create update delete model data info list view form page".split())


def nacti_oblasti(slozka: str) -> list[dict]:
    """[{klic, nazev, vzor, rada}] z oblasti.csv v pořadí, v jakém jsou zapsané."""
    cesta = os.path.join(slozka, "oblasti.csv")
    if not os.path.exists(cesta):
        return []
    oblasti, videne = [], set()
    with open(cesta, encoding="utf-8-sig", newline="") as f:
        for cislo, r in enumerate(csv.DictReader(f, delimiter=";"), 2):
            klic = (r.get("klic") or "").strip()
            if not klic:
                continue
            if not re.fullmatch(r"[a-z0-9][a-z0-9_\-]*", klic):
                raise SystemExit(f"oblasti.csv, řádek {cislo}: klíč „{klic}“ smí mít jen malá písmena bez háčků, číslice, podtržítko a pomlčku (je z něj jméno souboru).")
            if klic in videne:
                raise SystemExit(f"oblasti.csv, řádek {cislo}: klíč „{klic}“ je tam dvakrát.")
            videne.add(klic)
            vzor = (r.get("vzor") or "").strip()
            try:
                vyraz = re.compile(vzor, re.I) if vzor else None
            except re.error as e:
                raise SystemExit(f"oblasti.csv, řádek {cislo}: vzor „{vzor}“ není platný regulární výraz ({e}).")
            oblasti.append({"klic": klic, "nazev": (r.get("nazev") or klic).strip(), "vzor": vyraz, "rada": (len(oblasti) + 1) * KROK_RADY + 1})
    return oblasti


def nejvyssi_cisla(slozka: str) -> tuple[int, int]:
    """Nejvyšší P a K, která už jsou v kartě a v pravidla.md mimo části vložené slučováním."""
    nejvys_p = nejvys_k = 0
    for jmeno in ("pravidla.md", "karta-aplikace.md"):
        cesta = os.path.join(slozka, jmeno)
        if os.path.exists(cesta):
            with open(cesta, encoding="utf-8-sig") as f:
                text = re.sub(r"<!-- oblast:([\w\-]+) -->[\s\S]*?<!-- /oblast:\1 -->", "", f.read())
            nejvys_p = max([nejvys_p] + [int(x) for x in PRAVIDLO.findall(text)])
            nejvys_k = max([nejvys_k] + [int(x) for x in CHOVANI.findall(text)])
    return nejvys_p, nejvys_k


def otevreny(radek: dict) -> bool:
    return sp.rozloz_stav(radek["stav"])[0] in ("nečteno", "zběžně", "")


def navrh(slozka: str, body: list[dict]) -> int:
    typy = Counter(b["typ"] for b in body)
    slozky = Counter("/".join(b["soubor"].split("/")[:2]) if "/" in b["soubor"] else "(kořen)" for b in body)
    slova = Counter()
    for b in body:
        zaklad = b["nazev"].rsplit(".", 1)[0] if re.search(r"\.\w{1,5}$", b["nazev"]) else b["nazev"]
        slova.update({s.lower() for s in SLOVO_V_NAZVU.findall(zaklad)} - OBECNA_SLOVA)
    r = ["# Podklad pro rozdělení na oblasti", "",
         f"Vstupních bodů: {len(body)}, z toho zatím nepřečtených {sum(1 for b in body if otevreny(b))}. Oblasti navrhni podle toho, co aplikace dělá pro uživatele "
         "(prodej, sklad, účetnictví, správa), ne podle technických vrstev. Dobrá oblast má 20 až 100 bodů; víc se nevejde do jednoho soustředěného čtení.", "",
         "Zapiš je do `oblasti.csv` (sloupce `klic;nazev;vzor`) a pusť `oblasti.py` bez přepínače. Co vzory nezařadí, skript vypíše.", "",
         "## Body podle typu", "", "| Typ | Bodů |", "|---|---|"] + [f"| {t} | {n} |" for t, n in typy.most_common()]
    r += ["", "## Body podle složky", "", "| Složka | Bodů |", "|---|---|"] + [f"| `{s}` | {n} |" for s, n in slozky.most_common(40)]
    r += ["", "## Nejčastější slova v názvech bodů", "", "Slovo, které se opakuje, bývá jméno agendy. Počet říká, v kolika bodech je.", "",
          ", ".join(f"{s} ({n})" for s, n in slova.most_common(120) if n >= 3) or "Žádné slovo se neopakuje aspoň třikrát."]
    with open(os.path.join(slozka, "oblasti-navrh.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")
    print(f"Podklad je v {os.path.join(slozka, 'oblasti-navrh.md')}. Bodů: {len(body)}, typů: {len(typy)}, složek: {len(slozky)}.")
    print("Navrhni 6 až 15 oblastí, zapiš je do oblasti.csv (klic;nazev;vzor) a pusť oblasti.py znovu bez --navrh.")
    return 0


def zadani(slozka: str, oblasti: list[dict], pocty: dict[str, int], repo: str) -> str:
    otisk = {}
    if os.path.exists(os.path.join(slozka, "otisk.json")):
        with open(os.path.join(slozka, "otisk.json"), encoding="utf-8") as f:
            otisk = json.load(f)
    historie = otisk.get("historie") or {}
    klon = os.path.abspath(repo) if repo else otisk.get("koren", "")
    sha = (sp.git_text(klon, "rev-parse", "HEAD") if klon and os.path.isdir(klon) else "") or historie.get("sha", "")
    adresa = (sp.adresa_repozitare(klon)[0] if klon and os.path.isdir(klon) else "") or historie.get("adresa", "")
    nejvys_p, nejvys_k = nejvyssi_cisla(slozka)
    hotova = (f"P-01 až P-{nejvys_p:02d}" + (f" a chování K-01 až K-{nejvys_k:02d}" if nejvys_k else "") + f" v `{os.path.abspath(slozka)}/pravidla.md` nebo v kartě. "
              "Přečti je a neopakuj; smíš na ně odkázat číslem." if nejvys_p else "zatím žádná.")
    tabulka = ["| Klíč | Oblast | Bodů k přečtení | Pravidla od | Chování od |", "|---|---|---|---|---|"]
    tabulka += [f"| `{o['klic']}` | {o['nazev']} | {pocty.get(o['klic'], 0)} | P-{o['rada']} | K-{o['rada']} |" for o in oblasti]
    with open(SABLONA, encoding="utf-8") as f:
        text = f.read()
    hodnoty = {"APLIKACE": historie.get("repozitar") or os.path.basename(os.path.abspath(slozka)), "KLON": klon or "(doplň cestu ke klonu)",
               "SHA": sha or "(doplň commit)", "ODKAZ": f"{adresa}/blob/{sha}/" if adresa and sha else "(doplň adresu repozitáře a commit)/",
               "VYSTUP": os.path.abspath(slozka), "SKILL": SKILL, "HOTOVA_PRAVIDLA": hotova, "TABULKA_OBLASTI": "\n".join(tabulka)}
    for klic, hodnota in hodnoty.items():
        text = text.replace("{{" + klic + "}}", hodnota)
    return text


def rozdel(slozka: str, body: list[dict], oblasti: list[dict], znovu: bool, repo: str) -> int:
    klice = {o["klic"] for o in oblasti}
    zarazeno = 0
    for b in body:
        if b["oblast"] and not znovu and b["oblast"] in klice:
            continue
        if b["oblast"] and b["oblast"] not in klice and not znovu:
            print(f"Pozor: {b['id']} má oblast „{b['oblast']}“, která v oblasti.csv není; nechávám ji.", file=sys.stderr)
            continue
        # název bodu říká o agendě víc než cesta: teprve když podle něj nesedí žádná oblast, zkusí se cesta k souboru
        nova = next((o["klic"] for o in oblasti if o["vzor"] and o["vzor"].search(b["nazev"])), "") or \
            next((o["klic"] for o in oblasti if o["vzor"] and o["vzor"].search(b["soubor"])), "")
        if nova != b["oblast"]:
            b["oblast"], zarazeno = nova, zarazeno + 1
    sp.zapis_vstupy(os.path.join(slozka, "vstupni-body.csv"), body)

    os.makedirs(os.path.join(slozka, "oblasti", "_tmp"), exist_ok=True)
    k_precteni = {}
    for o in oblasti:
        moje = [b for b in body if b["oblast"] == o["klic"]]
        otevrene = [b for b in moje if otevreny(b)]
        k_precteni[o["klic"]] = len(otevrene)
        os.makedirs(os.path.join(slozka, "oblasti", "_tmp", o["klic"]), exist_ok=True)
        with open(os.path.join(slozka, "oblasti", f"{o['klic']}_vstupy.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["id", "typ", "nazev", "soubor", "radek", "poznamka", "stav"])
            w.writerows([b[s] for s in ("id", "typ", "nazev", "soubor", "radek", "poznamka", "stav")] for b in otevrene)
        o["bodu"], o["stavy"] = len(moje), Counter(sp.rozloz_stav(b["stav"])[0] or "neplatný" for b in moje)
    with open(os.path.join(slozka, "oblasti", "_zadani.md"), "w", encoding="utf-8") as f:
        f.write(zadani(slozka, oblasti, k_precteni, repo))

    nezarazene = [b for b in body if not b["oblast"]]
    otevrene_mimo = [b for b in nezarazene if otevreny(b)]
    r = ["# Oblasti", "",
         f"Vstupních bodů {len(body)}, v oblastech {len(body) - len(nezarazene)}, nezařazených {len(nezarazene)} (z toho {len(otevrene_mimo)} ještě nepřečtených). "
         "Každá oblast se čte celá, než se začne další. Číselná řada je první číslo pravidel a chování, které oblast při čtení používá; při sloučení se čísla převedou na jednu řadu.", "",
         "| Klíč | Oblast | Bodů | K přečtení | Přečteno | Zběžně | Vynecháno | Mrtvé | Číselná řada |", "|---|---|---|---|---|---|---|---|---|"]
    for o in oblasti:
        s = o["stavy"]
        r.append(f"| `{o['klic']}` | {o['nazev']} | {o['bodu']} | {k_precteni[o['klic']]} | {s['přečteno'] or ''} | {s['zběžně'] or ''} | {s['vynecháno'] or ''} | {s['mrtvé'] or ''} | P-{o['rada']}, K-{o['rada']} |")
    varovani = [f"oblast `{o['klic']}` má {k_precteni[o['klic']]} bodů k přečtení; nad {MOC_BODU} ji rozděl, jedno čtení tolik neunese" for o in oblasti if k_precteni[o["klic"]] > MOC_BODU]
    varovani += [f"oblast `{o['klic']}` je malá (bodů: {o['bodu']}); zvaž sloučení s příbuznou" for o in oblasti if 0 < o["bodu"] < MALO_BODU]
    varovani += [f"oblast `{o['klic']}` nemá žádný bod; vzor nic nenašel" for o in oblasti if not o["bodu"]]
    if varovani:
        r += ["", "## K úpravě", ""] + [f"- {v}" for v in varovani]
    if nezarazene:
        r += ["", f"## Nezařazené body ({len(nezarazene)})", "",
              "Doplň vzor v `oblasti.csv`, nebo oblast napiš přímo do sloupce `oblast` ve `vstupni-body.csv`. Bod, který do žádné oblasti nepatří, potřebuje stav s důvodem.", "",
              "| Bod | Typ | Název | Soubor | Stav |", "|---|---|---|---|---|"]
        r += [f"| {b['id']} | {b['typ']} | {b['nazev']} | `{b['soubor']}` | {b['stav']} |" for b in (otevrene_mimo + [b for b in nezarazene if not otevreny(b)])[:60]]
        if len(nezarazene) > 60:
            r.append(f"\nZobrazeno 60 z {len(nezarazene)}, zbytek je ve `vstupni-body.csv`.")
    with open(os.path.join(slozka, "oblasti.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")
    print(f"Oblastí: {len(oblasti)}. Bodů v oblastech: {len(body) - len(nezarazene)} z {len(body)}, nově zařazeno {zarazeno}, k přečtení {sum(k_precteni.values())}.")
    if otevrene_mimo:
        print(f"Nezařazených a nepřečtených bodů: {len(otevrene_mimo)}, třeba " + ", ".join(f"{b['id']} {b['nazev']}" for b in otevrene_mimo[:6]) + ". Dokud nějaké zbývají, není rozdělení hotové.")
    for v in varovani:
        print("Pozor: " + v + ".")
    print(f"Přehled je v {os.path.join(slozka, 'oblasti.md')}, společné zadání v {os.path.join(slozka, 'oblasti', '_zadani.md')}. Přehled ukaž uživateli, než se začne číst.")
    return 0


def stav(slozka: str, body: list[dict], oblasti: list[dict]) -> int:
    print("Oblast            bodů  otevřených  soubor pravidel            pravidel  chování  stavů v hlášení")
    hotovych = 0
    for o in oblasti:
        moje = [b for b in body if b["oblast"] == o["klic"]]
        otevrenych = sum(1 for b in moje if otevreny(b))
        vystup, hlaseni = os.path.join(slozka, "oblasti", o["klic"] + ".md"), os.path.join(slozka, "oblasti", o["klic"] + "_stav.csv")
        pravidel = chovani = "-"
        if os.path.exists(vystup):
            with open(vystup, encoding="utf-8-sig") as f:
                text = f.read()
            pravidel, chovani = len(set(PRAVIDLO.findall(text))), len(set(CHOVANI.findall(text)))
        stavu = "-"
        if os.path.exists(hlaseni):
            with open(hlaseni, encoding="utf-8-sig", newline="") as f:
                stavu = sum(1 for r in csv.DictReader(f, delimiter=";") if (r.get("id") or "").strip())
        hotovych += os.path.exists(vystup) and os.path.exists(hlaseni)
        print(f"{o['klic'][:16]:16} {len(moje):5} {otevrenych:11}  {(o['klic'] + '.md' if os.path.exists(vystup) else 'chybí'):26} {pravidel!s:>8} {chovani!s:>8}  {stavu!s:>8}")
    nezarazene = sum(1 for b in body if not b["oblast"] and otevreny(b))
    print(f"Oblastí s výstupem: {hotovych} z {len(oblasti)}. Nezařazených nepřečtených bodů: {nezarazene}. Celkem: {sp.pokryti(body)['veta']}")
    print("Sloupec otevřených se změní až po sloučení (slouc_oblasti.py), do té doby jsou stavy jen v hlášeních oblastí.")
    return 0


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("slozka", help="složka aplikace v reverz/ (je v ní vstupni-body.csv)")
    p.add_argument("--navrh", action="store_true", help="jen podklad pro rozdělení (oblasti-navrh.md)")
    p.add_argument("--stav", action="store_true", help="co je v které oblasti hotové")
    p.add_argument("--znovu", action="store_true", help="zařadit znovu i body, které už oblast mají")
    p.add_argument("--repo", default="", help="klon aplikace; když chybí, vezme se cesta a commit z otisk.json")
    a = p.parse_args()
    cesta = os.path.join(a.slozka, "vstupni-body.csv")
    if not os.path.exists(cesta):
        print(f"Ve složce {a.slozka} není vstupni-body.csv. Nejdřív pusť otisk.py.", file=sys.stderr)
        return 2
    body = sp.nacti_vstupy(cesta)
    if sp.dopln_cisla(body):  # řádky připsané ručně; bez čísla by se k nim nedal přenést stav
        sp.zapis_vstupy(cesta, body)
    if a.navrh:
        return navrh(a.slozka, body)
    oblasti = nacti_oblasti(a.slozka)
    if not oblasti:
        print(f"Chybí {os.path.join(a.slozka, 'oblasti.csv')} (sloupce klic;nazev;vzor). Podklad pro něj udělá: oblasti.py {a.slozka} --navrh", file=sys.stderr)
        return 2
    return stav(a.slozka, body, oblasti) if a.stav else rozdel(a.slozka, body, oblasti, a.znovu, a.repo)


if __name__ == "__main__":
    sys.exit(main())
