# GitHub: přístup, vyhledávání a historie

Obsah: [Jak se k repozitářům dostat](#jak-se-k-repozitářům-dostat) · [Klonování](#klonování) · [Co stáhnout kromě kódu](#co-stáhnout-kromě-kódu) · [Hledání napříč repozitáři](#hledání-napříč-repozitáři) · [Historie jako zdroj](#historie-jako-zdroj) · [Trvalé odkazy](#trvalé-odkazy) · [Limity](#limity)

## Jak se k repozitářům dostat

Vezmi první cestu, která v prostředí funguje. Stačí čtení.

| Prostředí | Jak |
|---|---|
| Terminál s `gh` (Claude Code, Copilot CLI, vlastní počítač) | `gh auth status`, potom `gh repo list FIRMA --limit 1000` a `git clone` |
| Aplikace Claude | nástroj pro výpis repozitářů (`list_repos`) a pro připojení repozitáře (`add_repo`), klonuj podle jeho pokynu |
| Konektor nebo MCP server GitHubu | výpis a čtení přes něj; když jde klonovat, klonuj |
| Firemní GitHub Enterprise Server | `gh auth login --hostname github.firma.cz`; skripty mají `--host github.firma.cz` |
| Přístup není, uživatel má ZIP nebo složku | skripty fungují i bez gitu, jen chybí historie a odkazy na verzi |

Přihlášení nikdy nedělej za uživatele a token po něm nechtěj do zprávy.

**Inventura bez výpisu organizace.** V některých prostředích (třeba v aplikaci Claude) `gh api` vidí jen repozitáře připojené k relaci a výpis organizace odmítne. Pak:

1. Vypiš repozitáře nástrojem, který je k dispozici, a ulož výsledek jako JSON nebo text s `vlastnik/repo` na řádek.
2. `python3 -I <skill>/scripts/inventura.py --seznam repozitare.json --vystup reverz` udělá základní tabulku.
3. Podrobnosti doplníš z klonů: naklonuj je a pusť `--slozka klony`.

## Klonování

```bash
# jedna aplikace k rozboru: celá historie
git clone https://github.com/FIRMA/APLIKACE klony/APLIKACE

# inventura desítek repozitářů: historie a názvy souborů bez obsahu, rychlé a malé
git clone --filter=blob:none --no-checkout https://github.com/FIRMA/APLIKACE klony/APLIKACE

# hledání napříč všemi: jen poslední verze, ale s obsahem
git clone --depth 1 https://github.com/FIRMA/APLIKACE klony/APLIKACE
```

- **Mělký klon** (`--depth 1`) nemá historii: otisk pak nezná autory, roky ani nejčastěji měněné soubory a `git log -S` nic nenajde. Když na historii záleží, dotáhni ji: `git -C klony/APLIKACE fetch --unshallow`. Je to stahování do tvého klonu, repozitář na serveru se nemění.
- **Podmoduly** (`.gitmodules`) jsou další repozitáře; bez nich část kódu chybí. Nestahuj je naslepo, nejdřív se podívej, kam míří.
- **Git LFS**: když otisk hlásí soubory v LFS, v klonu je jen zástupný text. `git lfs pull` je dotáhne.
- **Kódování**: české zdrojáky bývají ve Windows-1250, starší v CP852, skripty ze SQL Serveru v UTF-16. Otisk to pozná a vypíše. Na čtení jednoho souboru: `iconv -f CP1250 -t UTF-8 soubor`.

## Co stáhnout kromě kódu

U starých aplikací bývá polovina vědomostí mimo zdrojáky:

```bash
git clone https://github.com/FIRMA/APLIKACE.wiki.git klony/APLIKACE.wiki      # wiki je samostatný repozitář
gh issue list -R FIRMA/APLIKACE --state all --limit 500 --json number,title,state,createdAt,labels
gh pr list    -R FIRMA/APLIKACE --state merged --limit 300 --json number,title,mergedAt,author
gh release list -R FIRMA/APLIKACE --limit 30
gh api 'repos/FIRMA/APLIKACE/deployments?per_page=20' --jq '.[] | [.created_at,.environment,.ref] | @tsv'
gh api 'repos/FIRMA/APLIKACE/branches?per_page=100' --jq '.[].name'
```

**Seznam závislostí od GitHubu.** Když je v repozitáři zapnutý graf závislostí, umí GitHub vydat seznam balíčků ve formátu SPDX a upozornění na známé chyby. Hodí se na srovnání s `komponenty.md`: najde i nepřímé závislosti, ale nevidí knihovny uložené jako soubory, servery, databáze ani mainframe.

```bash
gh api repos/FIRMA/APLIKACE/dependency-graph/sbom > reverz/APLIKACE/sbom.json
gh api 'repos/FIRMA/APLIKACE/dependabot/alerts?state=open&per_page=100' --jq '.[] | [.security_advisory.severity,.dependency.package.name,.security_advisory.summary] | @tsv'
```

U soukromých repozitářů bývá graf závislostí vypnutý ([dokumentace](https://docs.github.com/en/rest/dependency-graph/sboms)) a upozornění Dependabotu vidí jen ten, kdo na ně má právo. Odmítnutí proto neznamená, že je všechno v pořádku. Zapínat je v cizích repozitářích nepatří k rozboru, je to na vlastníkovi.

Nasazení, vydání a větve typu `prod` nebo `release/*` napoví, co běží v provozu. `CODEOWNERS` a popis repozitáře napoví, komu patří.

## Hledání napříč repozitáři

Na otázku „kdo tuhle službu, tabulku nebo server používá“ hledej v lokálních klonech:

```bash
rg -n -i --hidden -g '!.git' 'SRVDB01|crm\.zakaznik|/api/smlouvy' klony/
rg -n -i -E windows-1250 'zákazník' klony/          # slova s diakritikou v souborech ve Windows-1250
```

Ve slovech bez diakritiky na kódování nezáleží. CP852 ripgrep neumí, soubor nejdřív převeď přes `iconv`.

**Vyhledávání na GitHubu** (`gh search code`, pole na webu) je dobré na rychlé nakouknutí, ale negativní výsledek z něj nic nedokazuje. Podle [dokumentace](https://docs.github.com/en/search-github/searching-on-github/searching-code) neprohledává:

- archivované repozitáře,
- repozitáře, kde se rok nic nedělo a neobjevily se ve výsledcích hledání,
- jiné větve než hlavní,
- soubory nad 384 KB, a tam bývají velké balíky PL/SQL a generované konfigurace.

Nové vyhledávání na webu navíc [vynechává](https://docs.github.com/en/search-github/github-code-search/about-github-code-search) soubory, které nejsou v UTF-8, tedy právě staré české zdrojáky.

Co hledat, když zjišťuješ vazby: jméno serveru a databáze, názvy tabulek i se schématem, cesty služeb, názvy front, jméno balíčku nebo knihovny, sdílené složky, názvy souborů, které aplikace vytváří. Zkus i části názvů, adresy se v kódu často skládají.

## Historie jako zdroj

Zpráva commitu je často jediné místo, kde stojí *proč*:

```bash
git -C KLON log -S '0.0275' --date=short --format='%h %ad %an %s'       # kdy se konstanta objevila nebo zmizela
git -C KLON log -L 120,140:src/Sleva.java                               # vývoj konkrétních řádků
git -C KLON blame -w -C src/Sleva.java                                  # kdo a kdy, bez změn mezer a přesunů
git -C KLON log --all --oneline -i -E --grep='hotfix|výjimka|dočasn'     # dočasná řešení, která zůstala
```

- Číslo požadavku ve zprávě (`CRM-1234`) zapiš k pravidlu, dá se podle něj dohledat zadání.
- Po převodu ze SVN nebo TFS začíná historie jedním velkým commitem. Autor převodu není autor kódu.
- Soubory s mnoha změnami jsou buď srdce aplikace, nebo její nejkřehčí místo.

## Trvalé odkazy

Odkaz na větev se časem rozjede s textem. Vždy používej celý otisk commitu a řádky:

`https://github.com/FIRMA/APLIKACE/blob/<sha>/cesta/Soubor.java#L142-L167`

Otisk commitu je v `otisk.md`. Mezery v cestě se píšou jako `%20`. V pracovních poznámkách stačí `cesta/Soubor.java:142-167`, kontrolní skript zná oba zápisy.

## Limity

- Běžný účet má 5 000 požadavků API za hodinu, inventura spotřebuje zhruba dva na repozitář. Skript při vyčerpání limitu počká nebo skončí a příště naváže.
- Vyhledávání kódu přes API má jen 10 požadavků za minutu.
- Když GitHub odmítne přístup (403, 404 u soukromého repozitáře), neopakuj to. Řekni uživateli, který repozitář chybí a že ho musí zpřístupnit.
