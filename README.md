# reverz-skilly

Skill pro AI agenta, který rozebere staré firemní aplikace přímo ze zdrojového kódu na GitHubu: co dělají, podle jakých pravidel, s čím jsou propojené a co s nimi dál. Funguje v Claude, Claude Code, GitHub Copilotu a dalších agentech, kteří umějí skilly. Výstupy píše česky.

**[Podívej se na ukázku výsledku](ukazky/jpetstore/pasport.md):** rozbor veřejné aplikace JPetStore. Obsahuje 17 pravidel, každé s odkazem na konkrétní řádky kódu, a mezi nimi čtyři místa, kde se aplikace chová jinak, než by člověk čekal.

## Co umí

| Řekni agentovi | Dostaneš |
|---|---|
| „Udělej inventuru všech repozitářů v organizaci FIRMA.“ | tabulku všech repozitářů s technologií a datem poslední skutečné změny, seznam pravděpodobných kopií |
| „Zreverzuj aplikaci FIRMA/evidence-smluv.“ | pasport aplikace: stručné shrnutí pro vedení, funkce, data, napojení, pravidla, rizika, otázky na lidi |
| „Jak se ve FIRMA/provize počítá provize obchodníka?“ | odpověď s odkazy do kódu |
| „Budeme evidenci smluv přepisovat, připrav podklady.“ | zadání pro přepis s testovacími případy |
| „Co se stane, když evidenci smluv vypneme?“ | kdo na ní stojí, co se z kódu poznat nedá a jak ji bezpečně odpojit |

U větší hromady aplikací začni jednou pilotní. Odsouhlas si na ní podobu výstupu a teprve pak pokračuj dál.

## Instalace

**Claude Code**

```
/plugin marketplace add InvestFriends/reverz-skilly
/plugin install reverzni-inzenyrstvi@reverz-skilly
```

**GitHub Copilot a další agenti** (GitHub CLI 2.90 nebo novější, příkaz je zatím ve zkušební verzi)

```
gh skill install InvestFriends/reverz-skilly reverzni-inzenyrstvi --scope user
```

Bez dalšího nastavení se skill nainstaluje pro Copilot. Pro jiného agenta přidej třeba `--agent claude-code` nebo `--agent cursor`.

**Aplikace Claude**

Zabal složku `skills/reverzni-inzenyrstvi` do ZIPu a nahraj ji podle [návodu na vlastní skilly](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

## Co je potřeba

- čtecí přístup k repozitářům, které se mají rozebírat
- `git` a Python 3.9 nebo novější, žádné další knihovny
- pro inventuru celé organizace přihlášené [GitHub CLI](https://cli.github.com); bez něj se dá použít složka s naklonovanými repozitáři

## Jak to pracuje

1. **Otisk.** Skript během pár vteřin projde kód a vypíše technologie, vstupní body, tabulky, napojení, místa plná podmínek a co v repozitáři chybí.
2. **Čtení.** Agent prochází vstupní body jeden po druhém od vstupu až k datům a odškrtává si je. Na konci je vidět, kolik jich opravdu přečetl.
3. **Pravidla.** Každé má odkaz na řádky v kódu, příklad a štítek *ověřeno*, *odvozeno* nebo *neznámé*.
4. **Kontrola.** Druhý skript ověří, že odkazy někam vedou, že do textu neproteklo heslo a které soubory plné podmínek rozbor necituje.

## Bezpečnost

Agent podle skillu z repozitářů jen čte, rozebíranou aplikaci nespouští, hodnoty hesel ani osobní údaje neopisuje a bezpečnostní díry popisuje v samostatném souboru. Jsou to pokyny pro agenta, ne technická pojistka, takže mu dej účet, který má jen čtecí práva.

**Tenhle repozitář je veřejný.** Výstupy z firemních aplikací do něj neukládej. Složky `klony/` a `reverz/`, kam skill pracuje, jsou proto v `.gitignore`.

## Omezení

- Z kódu nejde poznat, jestli aplikaci někdo používá ani jak je důležitá. Na to jsou přístupové logy a lidé.
- Otisk hledá podle vzorů v textu. Co aplikace skládá až za běhu, najde jen částečně a upozorní na to.
- Binární soubory (Crystal Reports, Oracle Forms, PowerBuilder, Access) je potřeba nejdřív vyexportovat.
- Celý postup prošel na [JPetStore](https://github.com/mybatis/jpetstore-6) (Java). Skripty jsou vyzkoušené i na [eShopModernizing](https://github.com/dotnet-architecture/eShopModernizing) (.NET) a [CardDemo](https://github.com/aws-samples/aws-mainframe-modernization-carddemo) (COBOL). Ostatní technologie mají příručku, ale na velké skutečné aplikaci se zatím nezkoušely.

## Co použít na samotný přepis

Skill končí u podkladů. Na ně se dá navázat hotovými nástroji:

- **[GitHub Copilot modernization](https://learn.microsoft.com/en-us/azure/developer/github-copilot-app-modernization/overview)** povyšuje aplikace v Javě, .NET a C++; ty v Javě a .NET umí i převést do Azure. Bere si i vlastní skilly ze složky `.github/skills/`.
- **[code-modernization](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-modernization)** od Anthropicu pro Claude Code přepisuje aplikaci po částech a porovnává výsledky staré a nové verze.

## Co je uvnitř

```
skills/reverzni-inzenyrstvi/
├── SKILL.md            postup, podle kterého agent pracuje
├── references/         příručky: Java, .NET, databáze, mainframe, ostatní, GitHub, obchodní pravidla
├── assets/             šablony: pasport, přehled aplikací, zadání pro přepis, dopad vypnutí, stav práce
└── scripts/            inventura.py, otisk.py, over_dukazy.py
ukazky/jpetstore/       ukázkový pasport
```

Skripty jdou použít i samostatně, každý vypíše nápovědu s `--help`.
