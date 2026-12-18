# reverz-skilly

Skill pro AI agenta, který rozebere staré firemní aplikace přímo ze zdrojového kódu na GitHubu: co dělají, podle jakých pravidel, s čím jsou propojené a co s nimi dál. Funguje v Claude, Claude Code, GitHub Copilotu a dalších agentech, kteří umějí skilly. Výstupy píše česky.

**Podívej se na ukázku výsledku** na veřejné aplikaci JPetStore:

- [karta aplikace](ukazky/jpetstore/karta-aplikace.md): manažerské shrnutí, funkce, rizika a 17 obchodních pravidel, každé s odkazem na konkrétní řádky kódu
- [architektura](ukazky/jpetstore/architektura.md) a [technologické otázky](ukazky/jpetstore/technologie.md): plná verze, jaká se dělá před přepisem

## Co umí

Před každou analýzou aplikace i portfolia se **zeptá, jak podrobná má být**: u aplikace základní, standardní, nebo úplná, u portfolia jen přehled, základní karty, nebo kombinace s podrobnějším rozborem vybraných aplikací.

| Řekni agentovi | Dostaneš |
|---|---|
| „Udělej inventuru všech repozitářů v organizaci FIRMA.“ | tabulku všech repozitářů s technologií a datem poslední skutečné změny, seznam pravděpodobných kopií |
| „Zreverzuj aplikaci FIRMA/evidence-smluv.“ | kartu aplikace: manažerské shrnutí, funkce, data, napojení, pravidla, rizika, otázky na lidi |
| „Jak je evidence smluv postavená a co v ní na čem závisí?“ | architekturu: nasaditelné části, moduly s diagramem, kruhové závislosti, u COBOLu kdo který program volá |
| „Na jakých verzích evidence smluv stojí?“ | soupis komponent s verzemi, místem v kódu a koncem podpory; zvlášť verze, které se musí zjistit na serveru |
| „Srovnej technologie všech našich starých aplikací.“ | tabulku odpovědí na stejné otázky a dotazník podle toho, koho se ptát |
| „Jak se ve FIRMA/provize počítá provize obchodníka?“ | odpověď s odkazy do kódu |
| „Budeme evidenci smluv přepisovat, připrav podklady.“ | zadání pro přepis s testovacími případy, architekturu a všech 50 technologických otázek |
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

1. **Otisk.** Skript během vteřin projde kód a vypíše vstupní body, tabulky, napojení, místa plná podmínek a co v repozitáři chybí. Zároveň udělá soupis komponent s verzemi a mapu modulů.
2. **Čtení.** Agent prochází vstupní body jeden po druhém od vstupu až k datům a odškrtává si je. Na konci je vidět, kolik jich opravdu přečetl.
3. **Pravidla a odpovědi.** Každé pravidlo i technologická odpověď má důkaz a štítek *ověřeno*, *odvozeno* nebo *neznámé*. Co z kódu poznat nejde, zůstane jako otázka s tím, koho se zeptat.
4. **Kontrola.** Druhý skript ověří, že odkazy někam vedou, že do textu neproteklo heslo a které soubory plné podmínek rozbor necituje.

## Konec podpory

Verze se čtou z kódu a nastavení. Konec podpory se zjišťuje na [endoflife.date](https://endoflife.date), kam odejdou jen názvy veřejných produktů, třeba `spring-framework`. Kdo to nechce, vynechá přepínač `--podpora` nebo nastaví vlastní kopii přes `--zdroj-podpory`.

## Bezpečnost

Agent podle skillu z repozitářů jen čte, rozebíranou aplikaci nespouští, hodnoty hesel ani osobní údaje neopisuje a bezpečnostní díry popisuje v samostatném souboru. Jsou to pokyny pro agenta, ne technická pojistka, takže mu dej účet, který má jen čtecí práva.

**Tenhle repozitář je veřejný.** Výstupy z firemních aplikací do něj neukládej. Složky `klony/` a `reverz/`, kam skill pracuje, jsou proto v `.gitignore`.

## Omezení

- Z kódu nejde poznat, jestli aplikaci někdo používá ani jak je důležitá. Na to jsou přístupové logy a lidé.
- Verze v repozitáři není verze na serveru. Projekt může být psaný pro Javu 8 a běžet na jedenáctce; skript takové případy označí a řekne, jak verzi zjistit.
- Vrstvy a moduly v mapě jsou odhad podle složek a jmen. Volání přes reflexi, databázi nebo nastavení v ní být nemusí.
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
├── references/         příručky: architektura, technologické otázky, obchodní pravidla, Java, .NET, databáze, mainframe, ostatní, GitHub
├── assets/             šablony: karta aplikace, architektura, technologie, přehled aplikací, zadání pro přepis, dopad vypnutí, stav práce
└── scripts/            skripty v tabulce níže
ukazky/jpetstore/       ukázková karta aplikace, architektura a odpovědi na technologické otázky
```

Skripty jdou použít i samostatně, každý vypíše nápovědu s `--help`:

| Skript | K čemu je |
|---|---|
| `inventura.py` | přehled všech repozitářů v organizaci |
| `otisk.py` | všechny podklady k jedné aplikaci najednou; volá i tři následující |
| `komponenty.py` | soupis komponent a verzí, s `--souhrn` napříč aplikacemi |
| `architektura.py` | nasaditelné části, moduly a závislosti |
| `otazky.py` | stopy k technologickým otázkám, stav odpovědí, se `--souhrn` srovnání aplikací a dotazník |
| `over_dukazy.py` | kontrola, že odkazy v hotových dokumentech vedou tam, kam mají |

## Licence

Autor: Jan Mach (JohnyM). Skill je zdarma pod [licencí MIT](LICENSE): smíš ho používat, upravovat i šířit, i komerčně, jen zachovej uvedení autora a text licence.

Pokud ti skill ušetřil práci a chceš autora podpořit, můžeš si ho koupit na [Agensi](https://www.agensi.io/skills/reverz-skills).
