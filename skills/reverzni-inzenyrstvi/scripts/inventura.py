#!/usr/bin/env python3
"""Inventura repozitářů: co v organizaci leží, z čeho to je, kdy na to naposledy někdo sáhl.

Tři zdroje (stačí jeden):
  --org FIRMA         všechny repozitáře organizace přes `gh api` (jen čtení)
  --seznam SOUBOR     vybrané repozitáře: text s "vlastnik/repo" na řádek, nebo JSON se seznamem
  --slozka SLOZKA     už naklonované repozitáře na disku; nepotřebuje API

Příklady:
  python3 -I inventura.py --org FIRMA --vystup reverz
  python3 -I inventura.py --org FIRMA --host github.firma.cz --vystup reverz
  python3 -I inventura.py --slozka klony --vystup reverz

Výstup: inventura.csv (pro Excel: středník, UTF-8), inventura.md (souhrn), inventura.json (vše).
Opakované spuštění znovu nečte repozitáře, které se od minula nezměnily.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne as sp  # noqa: E402

SLOUPCE = [
    "repozitar", "popis", "hlavni_jazyk", "jazyky", "technologie", "souboru_kodu", "velikost_mb", "vytvoreno",
    "posledni_commit", "posledni_vecna_zmena", "mesicu_bez_zmeny", "aktivita", "commitu", "autoru",
    "hlavni_vetev", "archivovano", "fork", "viditelnost", "readme", "testy", "ci", "binarnich_knihoven",
    "poznamky", "adresa",
    # vyplní lidé nebo agent po rozhovoru s nimi; z kódu se to poznat nedá
    "vlastnik", "dulezitost", "rozhodnuti",
]


class ApiChyba(Exception):
    def __init__(self, stav: int, zprava: str):
        super().__init__(zprava)
        self.stav = stav


class GitHub:
    """Tenká obálka nad `gh api`: přihlášení, proxy i firemní server řeší gh samo."""

    def __init__(self, host: str | None):
        self.host = host
        self.zamek = threading.Lock()
        self.cekat_do = 0.0

    def get(self, cesta: str):
        prikaz = ["gh", "api", "--method", "GET", "-H", "Accept: application/vnd.github+json", cesta]
        if self.host:
            prikaz[2:2] = ["--hostname", self.host]
        for pokus in range(5):
            prodleva = self.cekat_do - time.time()
            if prodleva > 0:
                time.sleep(prodleva)
            beh = subprocess.run(prikaz, capture_output=True, timeout=120)
            if beh.returncode == 0:
                return json.loads(beh.stdout or b"null")
            zprava = " ".join(beh.stderr.decode("utf-8", "replace").split())
            shoda = re.search(r"HTTP (\d{3})", zprava)
            stav = int(shoda.group(1)) if shoda else 0
            if stav in (403, 429) and "rate limit" in zprava.lower():
                with self.zamek:
                    self.cekat_do = max(self.cekat_do, time.time() + self._prodleva(pokus))
                continue
            if stav >= 500 or stav == 0 and "timeout" in zprava.lower():
                time.sleep(2 * (pokus + 1))
                continue
            raise ApiChyba(stav, zprava.removeprefix("gh: ")[:200] or "gh skončilo chybou")
        raise ApiChyba(429, "GitHub opakovaně odmítl požadavek kvůli limitu; spusť znovu později, hotové se přeskočí")

    def _prodleva(self, pokus: int) -> float:
        """Hodinový limit vyčerpaný: čekat do obnovy (nejvýš 15 min). Jinak krátkodobá brzda: od minuty výš."""
        try:
            beh = subprocess.run(["gh", "api", *(["--hostname", self.host] if self.host else []), "rate_limit"],
                                 capture_output=True, timeout=30)
            jadro = json.loads(beh.stdout)["resources"]["core"]
            if jadro["remaining"] == 0:
                cekani = jadro["reset"] - time.time() + 2
                if cekani > 900:
                    cas = datetime.fromtimestamp(jadro["reset"]).strftime("%H:%M")
                    raise ApiChyba(429, f"Hodinový limit GitHubu je vyčerpaný do {cas}; spusť znovu potom, hotové se přeskočí")
                return max(cekani, 5)
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
            pass
        return 60 * (pokus + 1)


# ---------------------------------------------------------------- rozbor stromu souborů


def rozbor_stromu(soubory: list[tuple[str, int, str]]) -> dict:
    """soubory: (cesta, velikost, otisk obsahu). Vrací údaje, které jdou poznat bez čtení obsahu."""
    jazyky: Counter = Counter()
    kodu = testu = knihoven = 0
    otisky: set[str] = set()
    poznamky = []
    cesty = [cesta for cesta, _, _ in soubory]
    mala = {cesta.lower() for cesta in cesty}
    for cesta, velikost, otisk in soubory:
        ext = sp.pripona(cesta)
        if ext in sp.BINARNI_KNIHOVNY:
            knihoven += 1
        if sp.je_cizi(cesta) or sp.je_generovany(cesta):
            continue
        jazyk = sp.KOD.get(ext)
        if not jazyk:
            continue
        kodu += 1
        jazyky[jazyk] += velikost
        if sp.TESTY.search(cesta):
            testu += 1
        if velikost > 200 and otisk:
            otisky.add(otisk)
    if ".gitmodules" in mala:
        poznamky.append("má podmoduly (část kódu je v jiných repozitářích)")
    if soubory and not kodu:
        poznamky.append("bez zdrojového kódu")
    klice = sum(1 for cesta in cesty if sp.pripona(cesta) in sp.SOUBORY_KLICU and not sp.je_cizi(cesta))
    if klice:
        poznamky.append(f"soubory s klíči nebo certifikáty: {klice}")
    celkem = sum(jazyky.values()) or 1
    return {
        "hlavni_jazyk": jazyky.most_common(1)[0][0] if jazyky else "",
        "jazyky": ", ".join(f"{j} {round(100 * v / celkem)} %" for j, v in jazyky.most_common(4) if v / celkem >= 0.02),
        "technologie": ", ".join(sp.technologie(cesty)),
        "souboru_kodu": kodu,
        "testy": testu,
        "binarnich_knihoven": knihoven,
        "readme": "ano" if any(re.match(r"(?:docs/|\.github/)?readme(?:\.|$)", c) for c in mala) else "ne",
        "ci": "ano" if any(re.match(r"\.github/workflows/|jenkinsfile|azure-pipelines|\.gitlab-ci|\.travis|\.circleci/", c)
                           for c in mala) else "ne",
        "poznamky": poznamky,
        "_otisky": sorted(otisky),
    }


def doplnit_casy(zaznam: dict, commity: list[tuple[str, str, str]], cela_historie: bool) -> None:
    """commity: (datum ISO, autor, zpráva) od nejnovějšího."""
    if not commity:
        zaznam["aktivita"] = "prázdná"
        return
    zaznam["posledni_commit"] = commity[0][0][:10]
    vecny = next((datum for datum, autor, zprava in commity if sp.je_vecna_zmena(autor, zprava)), "")
    if any("git-svn-id:" in zprava or "git-tfs-id:" in zprava for _, _, zprava in commity):
        zaznam["poznamky"].append("převedeno z SVN/TFS")
    if not vecny:
        zaznam["aktivita"] = "jen roboti"
        zaznam["poznamky"].append("celá historie jsou jen strojové změny" if cela_historie else
                                  f"posledních {len(commity)} commitů je strojových, věcná změna je starší než {commity[-1][0][:10]}")
        return
    zaznam["posledni_vecna_zmena"] = vecny[:10]
    dny = (datetime.now(timezone.utc) - datetime.fromisoformat(vecny.replace("Z", "+00:00"))).days
    mesicu = max(0, round(dny / 30.4))
    zaznam["mesicu_bez_zmeny"] = mesicu
    zaznam["aktivita"] = "živá" if mesicu < 12 else "usíná" if mesicu <= 36 else "spí"


# ---------------------------------------------------------------- zdroje


def prazdny(nazev: str) -> dict:
    zaznam = {s: "" for s in SLOUPCE}
    zaznam.update(repozitar=nazev, poznamky=[], aktivita="neznámá")
    return zaznam


def z_metadat(m: dict) -> dict:
    z = prazdny(m.get("full_name") or m.get("nameWithOwner") or m.get("repozitar") or "")
    ano = lambda klic: "" if m.get(klic) is None else ("ano" if m[klic] else "ne")  # noqa: E731
    z.update(
        popis=(m.get("description") or "").strip(), adresa=m.get("html_url") or m.get("url") or "",
        hlavni_jazyk=m.get("language") or "", hlavni_vetev=m.get("default_branch") or "",
        velikost_mb=round(m["size"] / 1024, 1) if isinstance(m.get("size"), (int, float)) else "",
        vytvoreno=(m.get("created_at") or "")[:10], posledni_commit=(m.get("pushed_at") or "")[:10],
        archivovano=ano("archived"), fork=ano("fork"),
        viditelnost=m.get("visibility") or ("private" if m.get("private") else "public" if m.get("private") is False else ""),
        _pushed=m.get("pushed_at") or "",
    )
    return z


def detail_z_api(gh: GitHub, zaznam: dict) -> dict:
    repo, vetev = zaznam["repozitar"], quote(zaznam["hlavni_vetev"] or "HEAD", safe="")
    commity: list[tuple[str, str, str]] = []
    cela_historie = False
    for strana in (1, 2, 3):  # víc stran jen tehdy, když na předchozích byli samí roboti
        try:
            davka = gh.get(f"repos/{repo}/commits?per_page=100&sha={vetev}&page={strana}")
        except ApiChyba as chyba:
            if chyba.stav != 409:  # 409 = prázdný repozitář
                raise
            davka = []
        commity += [((c["commit"].get("committer") or {}).get("date") or "", " ".join(filter(None, [
            (c.get("author") or {}).get("login"), (c["commit"].get("author") or {}).get("name")])), c["commit"]["message"])
            for c in davka]
        cela_historie = len(davka) < 100
        if cela_historie or any(sp.je_vecna_zmena(autor, zprava) for _, autor, zprava in commity):
            break
    if commity:
        strom = gh.get(f"repos/{repo}/git/trees/{vetev}?recursive=1")
        zaznam.update(rozbor_stromu([(u["path"], u.get("size") or 0, u["sha"]) for u in strom["tree"] if u["type"] == "blob"]))
        if strom.get("truncated"):
            zaznam["poznamky"].append("GitHub vrátil jen část stromu souborů, čísla jsou dolní odhad")
        zaznam["commitu"] = len(commity) if cela_historie else f"{len(commity)}+"
        if cela_historie:
            zaznam["autoru"] = len({autor for _, autor, _ in commity})
    doplnit_casy(zaznam, [c for c in commity if c[0]], cela_historie)
    zaznam["_uplny"] = True
    return zaznam


def z_klonu(cesta: str) -> dict:
    adresa, nazev = sp.adresa_repozitare(cesta)
    z = prazdny(nazev or os.path.basename(os.path.abspath(cesta)))
    z["adresa"] = adresa
    z["hlavni_vetev"] = sp.git_text(cesta, "rev-parse", "--abbrev-ref", "HEAD")
    soubory = []
    # v klonu bez obsahu souborů (--filter=blob:none) by dotaz na velikost stahoval každý soubor zvlášť
    castecny = bool(sp.git_text(cesta, "config", "--get", "remote.origin.partialclonefilter"))
    for radek in (sp.git(cesta, "ls-tree", "-r", *([] if castecny else ["-l"]), "-z", "HEAD") or b"").split(b"\0"):
        if radek:
            hlavicka, jmeno = radek.split(b"\t", 1)
            udaje = hlavicka.split()
            if udaje[1] == b"blob":
                soubory.append((jmeno.decode("utf-8", "replace"), 1000 if castecny else int(udaje[3]), udaje[2].decode()))
    z.update(rozbor_stromu(soubory))
    z["velikost_mb"] = "" if castecny else round(sum(v for _, v, _ in soubory) / 1048576, 1)
    if castecny:
        z["poznamky"].append("klon bez obsahu souborů: podíly jazyků jsou podle počtu souborů")
    vypis = sp.git_text(cesta, "log", "-n", "500", "--format=%cI%x1f%an <%ae>%x1f%B%x1e", "HEAD")
    commity = [tuple(c.strip("\n").split("\x1f", 2)) for c in vypis.split("\x1e") if c.count("\x1f") >= 2]
    z["commitu"] = int(sp.git_text(cesta, "rev-list", "--count", "HEAD") or 0)
    doplnit_casy(z, commity, z["commitu"] <= len(commity))
    z["autoru"] = len(sp.git_text(cesta, "shortlog", "-sn", "HEAD").splitlines())
    prvni = sp.git_text(cesta, "log", "--max-parents=0", "--format=%cI", "HEAD").splitlines()
    z["vytvoreno"] = min(prvni)[:10] if prvni else ""
    if sp.git_text(cesta, "rev-parse", "--is-shallow-repository") == "true":
        z["poznamky"].append("mělký klon: historie není úplná")
        z["commitu"] = z["autoru"] = z["vytvoreno"] = ""
    z["_uplny"] = True
    return z


def nacti_seznam(soubor: str) -> list[dict]:
    with open(soubor, encoding="utf-8-sig") as f:
        text = f.read()
    if text.lstrip()[:1] in "[{":
        data = json.loads(text)
        data = data.get("repos", data.get("items", [])) if isinstance(data, dict) else data
        return [d if isinstance(d, dict) else {"full_name": d} for d in data]
    nazvy = []
    for radek in text.splitlines():
        shoda = re.search(r"([\w.\-]+/[\w.\-]+?)(?:\.git)?/?\s*$", radek.split("#")[0].strip())
        if shoda:
            nazvy.append({"full_name": shoda.group(1)})
    return nazvy


def seznam_organizace(gh: GitHub, org: str) -> list[dict]:
    zaklad, vysledek, strana = f"orgs/{org}/repos?type=all&", [], 1
    while True:
        try:
            davka = gh.get(f"{zaklad}per_page=100&page={strana}")
        except ApiChyba as chyba:
            if chyba.stav == 404 and zaklad.startswith("orgs/"):
                zaklad = f"users/{org}/repos?type=all&"
                continue
            raise
        vysledek += davka
        if len(davka) < 100:
            return vysledek
        strana += 1


# ---------------------------------------------------------------- podobné repozitáře


def podobne(zaznamy: list[dict]) -> list[tuple[str, str, int, int]]:
    """Dvojice s velkým podílem doslova stejných souborů kódu: kopie, odnože, sdílený základ."""
    kde = defaultdict(list)
    for i, z in enumerate(zaznamy):
        for otisk in z.get("_otisky", []):
            kde[otisk].append(i)
    spolecnych: Counter = Counter()
    for mista in kde.values():
        if 2 <= len(mista) <= 30:
            for a in range(len(mista)):
                for b in range(a + 1, len(mista)):
                    spolecnych[mista[a], mista[b]] += 1
    vysledek = []
    for (a, b), pocet in spolecnych.items():
        mensi = min(len(zaznamy[a]["_otisky"]), len(zaznamy[b]["_otisky"]))
        if pocet >= 5 and pocet / mensi >= 0.3:
            vysledek.append((zaznamy[a]["repozitar"], zaznamy[b]["repozitar"], pocet, round(100 * pocet / mensi)))
    return sorted(vysledek, key=lambda p: (-p[3], -p[2]))


# ---------------------------------------------------------------- výstup


def zapis(zaznamy: list[dict], slozka: str, bez_detailu: list[str]) -> None:
    os.makedirs(slozka, exist_ok=True)
    poradi = {"živá": 0, "usíná": 1, "spí": 2, "jen roboti": 3, "neznámá": 4, "prázdná": 5}
    zaznamy.sort(key=lambda z: (poradi.get(z["aktivita"], 9), z["repozitar"].lower()))
    with open(os.path.join(slozka, "inventura.json"), "w", encoding="utf-8") as f:
        json.dump(zaznamy, f, ensure_ascii=False, indent=1)
    cil = os.path.join(slozka, "inventura.csv")
    rucni = {}
    if os.path.exists(cil):  # ručně vyplněné sloupce se při opakování nesmí ztratit
        with open(cil, encoding="utf-8-sig", newline="") as f:
            for radek in csv.DictReader(f, delimiter=";"):
                rucni[radek.get("repozitar")] = {s: radek.get(s) or "" for s in ("vlastnik", "dulezitost", "rozhodnuti")}
    with open(cil, "w", encoding="utf-8-sig", newline="") as f:
        pisar = csv.writer(f, delimiter=";")
        pisar.writerow(SLOUPCE)
        for z in zaznamy:
            radek = {**z, **{k: v for k, v in rucni.get(z["repozitar"], {}).items() if v}}
            hodnoty = ["; ".join(radek[s]) if isinstance(radek.get(s), list) else radek.get(s, "") for s in SLOUPCE]
            # buňka začínající = + - @ by se v Excelu spustila jako vzorec
            pisar.writerow(["'" + h if isinstance(h, str) and h.startswith(("=", "+", "-", "@")) else h for h in hodnoty])

    r = [f"# Inventura repozitářů ({len(zaznamy)})", "",
         f"Stav k {datetime.now().strftime('%d. %m. %Y')}. Úplná tabulka je v `inventura.csv`.", "",
         "Aktivita se počítá z poslední věcné změny (bez robotů a hromadných úprav README). "
         "Říká, kdy někdo měnil kód, ne jestli aplikaci někdo používá.", "", "## Podle aktivity", "",
         "| Aktivita | Repozitářů |", "|---|---|"]
    popis = {"živá": "živá (změna do 12 měsíců)", "usíná": "usíná (12 až 36 měsíců)", "spí": "spí (přes 36 měsíců)",
             "jen roboti": "jen roboti (automatické aktualizace, člověk nic)",
             "neznámá": "neznámá (detail se nepodařilo načíst)", "prázdná": "prázdná"}
    for klic, pocet in sorted(Counter(z["aktivita"] for z in zaznamy).items(), key=lambda p: poradi.get(p[0], 9)):
        r.append(f"| {popis.get(klic, klic)} | {pocet} |")
    r += ["", "## Podle technologie", "", "| Technologie | Repozitářů |", "|---|---|"]
    tech = Counter(t for z in zaznamy for t in filter(None, str(z["technologie"]).split(", ")))
    r += [f"| {t} | {p} |" for t, p in tech.most_common(40)] or ["| (neznámé) | |"]
    r += ["", "## Repozitáře", "", "| Repozitář | Hlavní jazyk | Souborů kódu | Poslední věcná změna | Aktivita | Archiv | Poznámky |",
          "|---|---|---|---|---|---|---|"]
    for z in zaznamy[:300]:
        r.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            f"[{z['repozitar']}]({z['adresa']})" if z["adresa"] else z["repozitar"], z["hlavni_jazyk"], z["souboru_kodu"],
            z["posledni_vecna_zmena"] or (f"před {z['posledni_commit']}" if z["posledni_commit"] else ""), z["aktivita"],
            z["archivovano"], "; ".join(z["poznamky"]).replace("|", "/")))
    if len(zaznamy) > 300:
        r.append(f"\nDalších {len(zaznamy) - 300} je v `inventura.csv`.")
    dvojice = podobne(zaznamy)
    if dvojice:
        r += ["", "## Pravděpodobné kopie a odnože", "",
              "Podíl doslova stejných souborů kódu vůči menšímu z dvojice. Rozebírej je společně: stačí jeden celý a u druhého rozdíly.",
              "", "| Repozitář | Repozitář | Stejných souborů | Podíl |", "|---|---|---|---|"]
        r += [f"| {a} | {b} | {p} | {d} % |" for a, b, p, d in dvojice[:40]]
    if bez_detailu:
        r += ["", "## Nepodařilo se načíst", ""] + [f"- {b}" for b in bez_detailu[:100]]
    with open(os.path.join(slozka, "inventura.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")


def main() -> int:
    sp.priprav_konzoli()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    zdroj = p.add_mutually_exclusive_group(required=True)
    zdroj.add_argument("--org", help="organizace (nebo uživatel) na GitHubu")
    zdroj.add_argument("--seznam", help="soubor se seznamem repozitářů")
    zdroj.add_argument("--slozka", help="složka s naklonovanými repozitáři")
    p.add_argument("--host", help="firemní GitHub Enterprise Server, např. github.firma.cz")
    p.add_argument("--vystup", default="reverz", help="kam zapsat výsledek (výchozí: reverz)")
    p.add_argument("--limit", type=int, default=0, help="jen prvních N repozitářů (na zkoušku)")
    a = p.parse_args()

    bez_detailu: list[str] = []
    if a.slozka:
        klony = []
        for koren, slozky, _ in os.walk(a.slozka):
            if ".git" in slozky or os.path.isfile(os.path.join(koren, ".git")):
                klony.append(koren)
                slozky[:] = []
            elif os.path.relpath(koren, a.slozka).count(os.sep) >= 3:
                slozky[:] = []
        klony = sorted(klony)[: a.limit or None]
        if not klony:
            print(f"Ve složce {a.slozka} není žádný naklonovaný repozitář.", file=sys.stderr)
            return 2
        zaznamy = []
        for i, klon in enumerate(klony, 1):
            print(f"[{i}/{len(klony)}] {klon}", file=sys.stderr)
            zaznamy.append(z_klonu(klon))
    else:
        if not shutil.which("gh"):
            print("Chybí příkaz gh. Nainstaluj GitHub CLI, nebo repozitáře naklonuj a použij --slozka.", file=sys.stderr)
            return 2
        gh = GitHub(a.host)
        try:
            metadata = seznam_organizace(gh, a.org) if a.org else nacti_seznam(a.seznam)
        except ApiChyba as chyba:
            print(f"Seznam repozitářů se nepodařilo načíst: {chyba}\n"
                  "Náhradní cesta: vypiš repozitáře nástrojem, který je v této relaci k dispozici, ulož je do souboru "
                  "a použij --seznam; nebo je naklonuj a použij --slozka.", file=sys.stderr)
            return 2
        metadata = metadata[: a.limit or None]
        hotove = {}
        minule = os.path.join(a.vystup, "inventura.json")
        if os.path.exists(minule):
            with open(minule, encoding="utf-8") as f:
                hotove = {z["repozitar"]: z for z in json.load(f) if z.get("_uplny")}
        print(f"Repozitářů: {len(metadata)}", file=sys.stderr)
        stav = {"hotovo": 0, "odmitnuto": 0, "uspech": 0}
        zamek = threading.Lock()

        def zpracuj(m: dict) -> dict:
            nazev = m.get("full_name") or m.get("nameWithOwner") or ""
            zaznam = z_metadat(m)
            stare = hotove.get(nazev)
            if stare and stare.get("_pushed") and stare["_pushed"] == zaznam["_pushed"]:
                return stare
            if stav["odmitnuto"] >= 3 and not stav["uspech"]:
                bez_detailu.append(f"{nazev}: přístup přes API tu není, údaje jen ze seznamu")
                return zaznam  # API tu zjevně není; neptej se na stovky dalších
            try:
                if "default_branch" not in m:
                    zaznam = z_metadat(gh.get(f"repos/{nazev}"))
                zaznam = detail_z_api(gh, zaznam)
                stav["uspech"] += 1
            except ApiChyba as chyba:
                if chyba.stav in (401, 403):
                    stav["odmitnuto"] += 1
                bez_detailu.append(f"{nazev}: {str(chyba)[:160]}")
            with zamek:
                stav["hotovo"] += 1
                if stav["hotovo"] % 25 == 0:
                    print(f"  {stav['hotovo']}/{len(metadata)}", file=sys.stderr)
            return zaznam

        with ThreadPoolExecutor(max_workers=4) as bazen:
            zaznamy = list(bazen.map(zpracuj, metadata))

    zapis(zaznamy, a.vystup, bez_detailu)
    pocty = Counter(z["aktivita"] for z in zaznamy)
    print(f"Hotovo. Repozitářů: {len(zaznamy)} ({', '.join(f'{k} {v}' for k, v in pocty.items())}). "
          f"Výstup: {os.path.join(a.vystup, 'inventura.md')}, inventura.csv, inventura.json")
    if bez_detailu:
        print(f"Bez detailu zůstalo {len(bez_detailu)}; důvody jsou na konci inventura.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
