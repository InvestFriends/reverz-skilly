#!/usr/bin/env python3
"""Sloučení oblastí: z výstupů jednotlivých oblastí jedna řada pravidel a jeden seznam vstupních bodů.

  python3 -I slouc_oblasti.py reverz/APLIKACE               # oblasti/<klic>.md do pravidla.md, stavy do vstupni-body.csv
  python3 -I slouc_oblasti.py reverz/APLIKACE --nanecisto   # jen vypíše, co by udělal

Co dělá:
  - přečísluje pravidla (P) a chování k posouzení (K) všech oblastí do jedné souvislé řady za čísla, která už v kartě
    a v pravidla.md jsou. Mění jen nadpisy pravidel, řádky tabulky chování a odkazy na ně; text příkladů, kód a adresy
    nechává být, protože „projekt P-100“ v příkladu je údaj, ne odkaz
  - vloží oblasti do pravidla.md mezi značky, takže opakované sloučení starou podobu nahradí a nic nezdvojí
  - přenese stavy z oblasti/<klic>_stav.csv do vstupni-body.csv a připíše body, které se při čtení našly navíc
  - počty bere ze souborů, ne z hlášení agentů, a vypíše, co potřebuje ruční pohled: odkazy na čísla jiné oblasti,
    zjištění dvou oblastí nad stejnými řádky kódu, neplatné stavy a body, ke kterým oblast stav nedodala

Pořadí oblastí je podle oblasti.csv. Zpráva je v oblasti/slouceni.md. Potom pusť over_dukazy.py na pravidla.md a ostatní výstupy.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oblasti as ob  # noqa: E402
import over_dukazy as od  # noqa: E402
import spolecne as sp  # noqa: E402

CISLO = re.compile(r"\b([PK])-(\d{2,})\b")
CHRANENE = re.compile(r"`[^`\n]*`|\]\([^)\n]*\)")  # kód a cíle odkazů se nepřepisují
PRIKLAD = re.compile(r"^\s*(?:[-*]\s*)?\**Příklad\b", re.I)
VIZ = re.compile(r"\b[Vv]iz\b[^.;()\n]*")  # „viz K-12, K-13“ až do konce věty
DEFINICE = {"P": re.compile(r"^#{2,6}\s+\**P-(\d+)\b"), "K": re.compile(r"^\|\s*\**K-(\d+)\b")}
BLOK = "<!-- oblast:{} -->"
KONEC = "<!-- /oblast:{} -->"
VSECHNY_BLOKY = re.compile(r"<!-- oblast:([\w\-]+) -->[\s\S]*?<!-- /oblast:\1 -->\n*")


def bez_plotu(radky: list[str]):
    """(index, řádek, je uvnitř bloku kódu)"""
    v_kodu = False
    for i, radek in enumerate(radky):
        if radek.lstrip().startswith("```"):
            v_kodu = not v_kodu
            yield i, radek, True
        else:
            yield i, radek, v_kodu


class Oblast:
    def __init__(self, klic: str, nazev: str, cesta: str):
        self.klic, self.nazev, self.cesta = klic, nazev, cesta
        with open(cesta, encoding="utf-8-sig") as f:
            self.radky = f.read().splitlines()
        self.definice = {"P": [], "K": []}       # stará čísla v pořadí, jak jdou v souboru
        self.zdvojene: list[str] = []
        self.polozky: list[dict] = []            # pravidla a chování s místy v kódu, pro hledání duplicit
        polozka = None
        for i, radek, v_kodu in bez_plotu(self.radky):
            if v_kodu:
                continue
            druh = next((d for d, vzor in DEFINICE.items() if vzor.match(radek)), None)
            if druh:
                cislo = int(DEFINICE[druh].match(radek).group(1))
                if cislo in self.definice[druh]:
                    self.zdvojene.append(f"{druh}-{cislo} (řádek {i + 1})")
                self.definice[druh].append(cislo)
                polozka = {"druh": druh, "stare": cislo, "radek": i + 1, "mista": []}
                self.polozky.append(polozka)
            elif re.match(r"#{1,6}\s", radek):
                polozka = None
            if polozka:
                for o in od.odkazy(radek):
                    if o["od"]:
                        polozka["mista"].append((o["cesta"].rsplit("/", 1)[-1] if "/" not in o["cesta"] else o["cesta"], int(o["od"]), int(o["do"] or o["od"])))
                if druh == "K":
                    polozka = None  # chování je jeden řádek tabulky


def vynatek(radek: str, druh: str) -> str:
    """Čitelný začátek pravidla nebo chování do zprávy: bez čísla, štítku a odkazů."""
    text = (re.split(r"(?<!\\)\|", radek) + ["", "", ""])[2] if druh == "K" else re.sub(r"^#+\s*\**P-\d+\**\s*|\s*\[[^\]]*\]\s*$", "", radek)
    return " ".join(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).split())[:70]


def nacti_oblasti(slozka: str, poradi: str) -> list[Oblast]:
    zname = {o["klic"]: o["nazev"] for o in ob.nacti_oblasti(slozka)}
    adresar = os.path.join(slozka, "oblasti")
    soubory = sorted(f[:-3] for f in os.listdir(adresar) if f.endswith(".md") and not f.startswith("_") and f != "slouceni.md") if os.path.isdir(adresar) else []
    klice = [k.strip() for k in poradi.split(",") if k.strip()] if poradi else [k for k in zname if k in soubory] + [k for k in soubory if k not in zname]
    chybi = [k for k in klice if k not in soubory]
    if chybi:
        raise SystemExit(f"Ve složce {adresar} chybí výstup oblasti: {', '.join(chybi)}.")
    return [Oblast(k, zname.get(k, k), os.path.join(adresar, k + ".md")) for k in klice]


def prepis(oblast: Oblast, mapy: dict[str, dict], vlastnik: dict, nejvyssi: dict[str, int], hlaseni: dict) -> list[str]:
    """Řádky oblasti s novými čísly."""
    moje = mapy[oblast.klic]

    def nove(m: re.Match) -> str:
        druh, cislo = m.group(1), int(m.group(2))
        if cislo in moje[druh]:
            return f"{druh}-{moje[druh][cislo]:02d}"
        cizi = [k for k in vlastnik[druh].get(cislo, []) if k != oblast.klic]
        if len(cizi) == 1:
            hlaseni["mezi"].append(f"{oblast.klic}: {m.group(0)} patří oblasti {cizi[0]}, přepsáno na {druh}-{mapy[cizi[0]][druh][cislo]:02d}")
            return f"{druh}-{mapy[cizi[0]][druh][cislo]:02d}"
        if len(cizi) > 1:
            hlaseni["nejasne"].append(f"{oblast.klic}: {m.group(0)} mají ve své řadě oblasti {', '.join(cizi)}; ponecháno, oprav ručně")
        elif cislo > nejvyssi[druh]:
            hlaseni["nejasne"].append(f"{oblast.klic}: {m.group(0)} nikdo nedefinuje; ponecháno, oprav ručně")
        return m.group(0)

    def usek(text: str, v_prikladu: bool) -> str:
        if not v_prikladu:
            return CISLO.sub(nove, text)
        # V příkladu bývá číslo vymyšlený údaj („projekt P-100“). Za odkaz se bere jen za slovem „viz“, nebo když je
        # z široké řady oblasti (od tisíce výš), kde se s údajem splést nedá.
        def opatrne(m: re.Match) -> str:
            if int(m.group(2)) >= ob.KROK_RADY:
                return nove(m)
            if int(m.group(2)) in moje[m.group(1)] or vlastnik[m.group(1)].get(int(m.group(2))):
                hlaseni["priklady"].append(f"{oblast.klic}: {m.group(0)} v příkladu zůstalo beze změny; je-li to odkaz, oprav ho ručně")
            return m.group(0)

        casti, konec = [], 0
        for m in VIZ.finditer(text):
            casti += [CISLO.sub(opatrne, text[konec:m.start()]), CISLO.sub(nove, m.group(0))]
            konec = m.end()
        return "".join(casti) + CISLO.sub(opatrne, text[konec:])

    vysledek = []
    for _, radek, v_kodu in bez_plotu(oblast.radky):
        if v_kodu or not CISLO.search(radek):
            vysledek.append(radek)
            continue
        priklad = bool(PRIKLAD.match(radek))
        casti, konec = [], 0
        for m in CHRANENE.finditer(radek):
            casti += [usek(radek[konec:m.start()], priklad), m.group(0)]
            konec = m.end()
        vysledek.append("".join(casti) + usek(radek[konec:], priklad))
    return vysledek


def duplicity(oblasti: list[Oblast], mapy: dict) -> dict[str, list[str]]:
    """Dvojice zjištění z různých oblastí, která citují stejné řádky kódu. Sloučit je musí člověk."""
    podle_souboru = defaultdict(list)
    for o in oblasti:
        for p in o.polozky:
            for cesta, zac, kon in p["mista"]:
                podle_souboru[cesta, p["druh"]].append((zac, kon, o.klic, p))
    nalez = {"K": {}, "P": {}}
    for (cesta, druh), mista in podle_souboru.items():
        mista.sort(key=lambda x: (x[0], x[1]))
        for i, (z1, k1, o1, p1) in enumerate(mista):
            for z2, k2, o2, p2 in mista[i + 1:]:
                if z2 > k1:
                    break
                spolecne = min(k1, k2) - z2 + 1
                if o1 != o2 and spolecne * 2 >= min(k1 - z1, k2 - z2) + 1:
                    a, b = f"{druh}-{mapy[o1][druh][p1['stare']]:02d}", f"{druh}-{mapy[o2][druh][p2['stare']]:02d}"
                    rozsah_radku = f"{z2}-{min(k1, k2)}" if min(k1, k2) > z2 else str(z2)
                    nalez[druh].setdefault((a, b), f"{a} ({o1}) a {b} ({o2}), `{cesta}:{rozsah_radku}`: „{p1['nadpis']}“ a „{p2['nadpis']}“")
    return {d: list(v.values()) for d, v in nalez.items()}


def sluc_stavy(slozka: str, oblasti: list[Oblast], body: list[dict], hlaseni: dict) -> dict[str, Counter]:
    """Přenese stavy oblastí do seznamu bodů. Vrátí počty stavů po oblastech."""
    podle_id = {b["id"]: b for b in body}
    nejvyssi = max([sp.cislo_bodu(b["id"]) for b in body] + [0])
    pocty = {}
    for o in oblasti:
        pocty[o.klic] = Counter()
        cesta = os.path.join(slozka, "oblasti", o.klic + "_stav.csv")
        if not os.path.exists(cesta):
            hlaseni["stavy"].append(f"{o.klic}: chybí {o.klic}_stav.csv, stavy bodů se nezměnily")
            continue
        popisy = {}  # body, které oblast dostala navíc v seznamu (id, typ, nazev, soubor)
        seznam = os.path.join(slozka, "oblasti", o.klic + "_vstupy.csv")
        if os.path.exists(seznam):
            with open(seznam, encoding="utf-8-sig", newline="") as f:
                popisy = {(r.get("id") or "").strip(): r for r in csv.DictReader(f, delimiter=";")}
        with open(cesta, encoding="utf-8-sig", newline="") as f:
            radky = [{k: (v or "").strip() for k, v in r.items() if isinstance(k, str)} for r in csv.DictReader(f, delimiter=";")]
        hlasene = set()
        for r in radky:
            oznaceni, stav = r.get("id", ""), r.get("stav", "")
            if not oznaceni:
                continue
            chyba = sp.chyba_stavu(stav)
            zaklad, duvod = sp.rozloz_stav(stav)
            if chyba or zaklad == "nečteno":
                hlaseni["stavy"].append(f"{o.klic}: {oznaceni}: {chyba or 'stav „nečteno“ není výsledek čtení'}; bod zůstal, jak byl")
                continue
            cisty = zaklad + (f": {duvod}" if duvod else "")
            pocty[o.klic][zaklad] += 1
            hlasene.add(oznaceni)
            if oznaceni in podle_id:
                podle_id[oznaceni]["stav"] = cisty
                podle_id[oznaceni]["oblast"] = podle_id[oznaceni]["oblast"] or o.klic
                continue
            popis = {**popisy.get(oznaceni, {}), **{k: v for k, v in r.items() if v}}
            if not (popis.get("nazev") and popis.get("soubor")):
                hlaseni["stavy"].append(f"{o.klic}: {oznaceni} v seznamu bodů není a chybí u něj název nebo soubor; nepřidáno")
                pocty[o.klic][zaklad] -= 1
                continue
            stejny = next((b for b in body if b["nazev"] == popis["nazev"] and b["soubor"] == popis["soubor"] and b["typ"] == popis.get("typ", b["typ"])), None)
            if stejny:  # sloučení se pouští podruhé, bod už přidaný je
                stejny["stav"], stejny["oblast"] = cisty, stejny["oblast"] or o.klic
                hlasene.add(stejny["id"])
                continue
            nejvyssi += 1
            novy = {**{s: "" for s in sp.SLOUPCE_VSTUPU}, "id": f"V-{nejvyssi:03d}", "typ": popis.get("typ") or "doplněno při čtení", "nazev": popis["nazev"],
                    "soubor": popis["soubor"], "radek": popis.get("radek") or "1", "poznamka": f"doplněno při čtení oblasti {o.klic}", "stav": cisty, "oblast": o.klic}
            body.append(novy)
            hlasene.add(novy["id"])
            hlaseni["nove"].append(f"{o.klic}: {oznaceni} → {novy['id']} {novy['typ']} {novy['nazev']}")
        bez = [b["id"] for b in body if b["oblast"] == o.klic and b["id"] not in hlasene and ob.otevreny(b)]
        if bez:
            hlaseni["stavy"].append(f"{o.klic}: body oblasti, ke kterým výsledek nepřišel ({len(bez)}): " + ", ".join(bez[:12]) + (" …" if len(bez) > 12 else ""))
    return pocty


def rozsah(cisla: list[int], druh: str) -> str:
    if not cisla:
        return "–"
    return f"{druh}-{min(cisla):02d}" + (f" až {druh}-{max(cisla):02d}" if len(cisla) > 1 else "")


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("slozka", help="složka aplikace v reverz/ (je v ní vstupni-body.csv a podsložka oblasti)")
    p.add_argument("--nanecisto", action="store_true", help="nic nezapisovat, jen vypsat, co by se stalo")
    p.add_argument("--poradi", default="", help="klíče oblastí oddělené čárkou, když má být pořadí jiné než v oblasti.csv")
    a = p.parse_args()
    oblasti = nacti_oblasti(a.slozka, a.poradi)
    if not oblasti:
        print(f"Ve složce {os.path.join(a.slozka, 'oblasti')} není žádný výstup oblasti (<klic>.md).", file=sys.stderr)
        return 2
    zdvojene = [f"{o.klic}: {', '.join(o.zdvojene)}" for o in oblasti if o.zdvojene]
    if zdvojene:
        print("Stejné číslo je v jedné oblasti dvakrát, nejdřív to oprav:\n- " + "\n- ".join(zdvojene), file=sys.stderr)
        return 1

    cil = os.path.join(a.slozka, "pravidla.md")
    puvodni = ""
    if os.path.exists(cil):
        with open(cil, encoding="utf-8-sig") as f:
            puvodni = f.read()
    bez_bloku = VSECHNY_BLOKY.sub("", puvodni)
    stare_nadpisy = {od.holy_nadpis(r) for r in bez_bloku.splitlines() if DEFINICE["P"].match(r)}
    for o in oblasti:  # oblast vložená kdysi ručně by se sloučením zdvojila
        nadpisy = [od.holy_nadpis(o.radky[p["radek"] - 1]) for p in o.polozky if p["druh"] == "P"]  # porovnání bez čísel a štítků
        if nadpisy and sum(1 for n in nadpisy if n in stare_nadpisy) * 2 > len(nadpisy):
            print(f"Pravidla oblasti {o.klic} už v pravidla.md jsou, a ne mezi značkami tohoto skriptu (vložil je někdo ručně). "
                  "Odstraň je odtamtud, nebo oblast ze sloučení vynech přes --poradi.", file=sys.stderr)
            return 1
    nejvyssi = dict(zip("PK", ob.nejvyssi_cisla(a.slozka)))
    hlaseni = defaultdict(list)
    mapy, vlastnik, dalsi = {}, {"P": defaultdict(list), "K": defaultdict(list)}, dict(nejvyssi)
    for o in oblasti:
        mapy[o.klic] = {"P": {}, "K": {}}
        for druh in "PK":
            for cislo in o.definice[druh]:
                dalsi[druh] += 1
                mapy[o.klic][druh][cislo] = dalsi[druh]
                vlastnik[druh][cislo].append(o.klic)
            prekryv = [c for c in o.definice[druh] if c <= nejvyssi[druh]]
            if prekryv:
                hlaseni["nejasne"].append(f"{o.klic}: čísluje {druh} od {min(o.definice[druh])}, tedy v rozsahu pravidel, která už existují; "
                                          f"zmínky jako {druh}-{prekryv[0]:02d} se berou jako odkazy uvnitř oblasti")
    bloky = []
    for o in oblasti:
        radky = prepis(o, mapy, vlastnik, nejvyssi, hlaseni)
        for p in o.polozky:  # do zprávy už s novými čísly
            p["nadpis"] = vynatek(radky[p["radek"] - 1], p["druh"])
        if not any(re.match(r"#{1,2}\s", r) for r in radky[:5]):
            radky = [f"## {o.nazev}", ""] + radky
        bloky.append(BLOK.format(o.klic) + "\n" + "\n".join(radky).strip() + "\n" + KONEC.format(o.klic) + "\n")
    dvojice = duplicity(oblasti, mapy)

    body = sp.nacti_vstupy(os.path.join(a.slozka, "vstupni-body.csv"))
    stavy = sluc_stavy(a.slozka, oblasti, body, hlaseni)

    celkem_p, celkem_k = sum(len(o.definice["P"]) for o in oblasti), sum(len(o.definice["K"]) for o in oblasti)
    r = ["# Sloučení oblastí", "",
         f"Sloučeno {date.today().day}. {date.today().month}. {date.today().year}. Oblastí {len(oblasti)}, pravidel {celkem_p}, chování k posouzení {celkem_k}. "
         + (f"Čísla navazují za P-{nejvyssi['P']:02d}" + (f" a K-{nejvyssi['K']:02d}" if nejvyssi["K"] else "") if nejvyssi["P"] else "Čísluje se od P-01 a K-01")
         + "; počty jsou ze souborů oblastí, ne z hlášení.", "",
         "| Oblast | Pravidel | Nová čísla | Chování | Nová čísla | Přečteno | Zběžně | Vynecháno | Mrtvé |", "|---|---|---|---|---|---|---|---|---|"]
    for o in oblasti:
        s = stavy[o.klic]
        r.append(f"| `{o.klic}` {o.nazev} | {len(o.definice['P'])} | {rozsah(list(mapy[o.klic]['P'].values()), 'P')} | {len(o.definice['K'])} | "
                 f"{rozsah(list(mapy[o.klic]['K'].values()), 'K')} | {s['přečteno'] or ''} | {s['zběžně'] or ''} | {s['vynecháno'] or ''} | {s['mrtvé'] or ''} |")
    r += ["", f"Vstupní body po sloučení: {sp.pokryti(body)['veta']}"]
    oddily = [("Stavy, které se nepodařilo přenést", hlaseni["stavy"], "Oprav v souboru oblasti a sluč znovu, nebo stav zapiš do `vstupni-body.csv` ručně."),
              ("Odkazy, které skript nedokázal přepsat", hlaseni["nejasne"], "Číslo v textu zůstalo původní. Najdi, co mělo znamenat, a oprav ho v `pravidla.md`."),
              ("Chování k posouzení nad stejnými řádky kódu", dvojice["K"], "Dvě oblasti nejspíš našly totéž. Nech jedno, druhé zruš a na první odkaž; nezávislý nález dvou čtení je přitom dobrá zpráva o jeho spolehlivosti."),
              ("Pravidla nad stejnými řádky kódu", dvojice["P"], "Může jít o totéž pravidlo viděné ze dvou oblastí, nebo o dvě stránky téhož kódu. Porovnej a případně sluč."),
              ("Čísla v příkladech, která mohou být odkazy", hlaseni["priklady"], "Číslo z úzké řady se v příkladu nepřepisuje, protože tam bývá jako vymyšlený údaj. Odkaz v příkladu piš za slovo „viz“ a oblasti čísluj od tisíce, pak se přepíše sám."),
              ("Odkazy mezi oblastmi, přepsané na nová čísla", hlaseni["mezi"], "Jen pro kontrolu."),
              ("Body doplněné při čtení", hlaseni["nove"], "Přibyly do `vstupni-body.csv`.")]
    for nadpis, polozky, co_s_tim in oddily:
        if polozky:
            r += ["", f"## {nadpis} ({len(polozky)})", "", co_s_tim, ""] + [f"- {x}" for x in polozky[:80]] + ([f"- … a dalších {len(polozky) - 80}"] if len(polozky) > 80 else [])
    r += ["", "## Co dál", "",
          "1. Projdi oddíly výše; duplicity a nepřepsané odkazy oprav přímo v `pravidla.md`.",
          "2. Nejzávažnějších pět až deset zjištění ověř v kódu vlastníma očima, než je pošleš dál.",
          "3. Pusť `over_dukazy.py` na `pravidla.md`, kartu a ostatní výstupy s `--vstupy`; u úplné analýzy i s `--uplna`."]
    zprava = "\n".join(r) + "\n"

    print(f"Oblastí: {len(oblasti)}, pravidel {celkem_p} (P-{nejvyssi['P'] + 1:02d} až P-{nejvyssi['P'] + celkem_p:02d}), chování {celkem_k}"
          + (f" (K-{nejvyssi['K'] + 1:02d} až K-{nejvyssi['K'] + celkem_k:02d})" if celkem_k else "") + ".")
    print(f"K ručnímu pohledu: nepřenesené stavy {len(hlaseni['stavy'])}, nepřepsané odkazy {len(hlaseni['nejasne']) + len(hlaseni['priklady'])}, "
          f"možné duplicity chování {len(dvojice['K'])} a pravidel {len(dvojice['P'])}, bodů doplněno {len(hlaseni['nove'])}.")
    print(f"Vstupní body: {sp.pokryti(body)['veta']}")
    if a.nanecisto:
        print("\nNanečisto, nic se nezapsalo. Zpráva by vypadala takhle:\n")
        print(zprava)
        return 0
    if puvodni and VSECHNY_BLOKY.search(puvodni):
        zacatek = VSECHNY_BLOKY.search(puvodni).start()
        novy = bez_bloku[:zacatek].rstrip("\n") + "\n\n" + "\n".join(bloky) + ("\n" + bez_bloku[zacatek:].lstrip("\n") if bez_bloku[zacatek:].strip() else "")
    elif puvodni:
        novy = puvodni.rstrip("\n") + "\n\n" + "\n".join(bloky)
    else:
        novy = (f"# Obchodní pravidla: {os.path.basename(os.path.abspath(a.slozka))}\n\nPravidla jsou seskupená po oblastech. "
                "Čísla P (pravidla) a K (chování k posouzení) jsou v celém dokumentu jedinečná.\n\n" + "\n".join(bloky))
    with open(cil, "w", encoding="utf-8") as f:
        f.write(novy)
    sp.zapis_vstupy(os.path.join(a.slozka, "vstupni-body.csv"), body)
    with open(os.path.join(a.slozka, "oblasti", "slouceni.md"), "w", encoding="utf-8") as f:
        f.write(zprava)
    print(f"Zapsáno: {cil}, vstupni-body.csv a zpráva {os.path.join(a.slozka, 'oblasti', 'slouceni.md')}. Teď pusť over_dukazy.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
