# Ostatní technologie

Obsah: [PHP](#php) · [Webové aplikace v JavaScriptu](#webové-aplikace-v-javascriptu) · [Delphi](#delphi) · [PowerBuilder](#powerbuilder) · [FoxPro](#foxpro) · [Access a Excel](#access-a-excel) · [Lotus Notes](#lotus-notes) · [SAP ABAP](#sap-abap) · [Perl, Python, Ruby](#perl-python-ruby) · [Starý JavaScript a Flash](#starý-javascript-a-flash) · [C a C++](#c-a-c) · [Skripty a ETL](#skripty-a-etl) · [Když zdroj chybí](#když-zdroj-chybí)

## PHP

- **Bez rámce:** každý `.php` soubor dostupný z webu je vstupní bod. Začni společně vkládanými soubory (`include`, `require`): připojení, přihlášení, práva.
- **Nette:** `*Presenter.php`, metody `action*`, `render*`, `handle*` a `createComponent*` (formuláře). Adresy v `RouterFactory`, služby v `.neon`, logika i v šablonách `.latte`.
- **Zend Framework 1:** `application/controllers/*Controller.php`, metody `*Action`. **CodeIgniter:** `application/controllers`. **Symfony, Laravel:** anotace nebo soubory s cestami.
- **Pasti:** `register_globals` (proměnná z adresy se objeví sama od sebe), porovnání `==` s převodem typů, `$_REQUEST` míchající zdroje, `@` potlačující chyby, verze PHP v `composer.json` nebo `.htaccess`.

## Webové aplikace v JavaScriptu

Novější aplikace v Reactu, Vue nebo Next.js mívají logiku rozdělenou mezi prohlížeč, serverové funkce a databázi.

- **Obrazovky:** React Router `<Route path>` nebo `createBrowserRouter`, Vue Router `routes`, v Next.js soubory `app/**/page.tsx` a `pages/**`. Trasa `*` jen přesměrovává.
- **Serverová část:** `app/**/route.ts` a `pages/api/**` v Next.js, `api/*.ts` na Vercelu, `netlify/functions`, `supabase/functions/*/index.ts`, soubory začínající `"use server"` (serverové akce).
- **Supabase:** prohlížeč čte a zapisuje tabulky přímo (`.from('x').select()`), takže o tom, kdo smí co vidět, rozhodují pravidla `CREATE POLICY` v migracích. Přečti je všechna a ke každé tabulce zapiš, kdo ji smí číst a měnit. Funkce volané přes `.rpc()` běží v databázi; když mají `SECURITY DEFINER`, obcházejí pravidla.
- **Pasti:** tajný klíč (`service_role`, `SUPABASE_SERVICE_ROLE_KEY`) v kódu pro prohlížeč, proměnné `NEXT_PUBLIC_*` a `VITE_*` jsou veřejné, tabulka bez zapnutého `ENABLE ROW LEVEL SECURITY` je otevřená každému s veřejným klíčem.

## Delphi

- **Vstupní body:** `.dpr` (program a hlavní formulář), obsluha událostí `TForm1.Button1Click`. Formulář je v `.dfm`: názvy událostí, popisky, a hlavně SQL v `TQuery.SQL.Strings`.
- **Logika** bývá v datových modulech (`TDataModule`) a v událostech datových sad (`BeforePost`, `OnCalcFields`).
- **Pasti:** binární `.dfm` (převede ho nástroj `convert` z Delphi), kód v sekci `initialization`, aliasy BDE nastavené na počítači, `string` je do verze 2007 v kódování Windows a od 2009 v Unicode, komponenty třetích stran bez zdroje.

## PowerBuilder

- Knihovny `.pbl` jsou binární. Bez exportu (`.srw` okna, `.srd` DataWindow, `.sru` objekty, `.srf` funkce) se nedá číst; popros o něj.
- **DataWindow** (`.srd`) nese dotaz, počítané sloupce, validace i vzhled. Je to obvykle nejdůležitější soubor.
- Události oken a `ItemChanged` v DataWindow obsahují pravidla, `.ini` soubory připojení.

## FoxPro

- Formuláře (`.scx`+`.sct`), třídy (`.vcx`+`.vct`) a sestavy (`.frx`+`.frt`) jsou ve skutečnosti tabulky a kód je v jejich textových polích; je potřeba je vyexportovat. Čitelný je jen `.prg`.
- Data v `.dbf`, pravidla a triggery databáze v `.dbc`. Kódování českých dat bývá CP852, Windows-1250 nebo kód bratří Kamenických (CP895).

## Access a Excel

- **Access** (`.mdb`, `.accdb`): tabulky, dotazy, formuláře i kód v jednom souboru. Export přes `SaveAsText` nebo modul po modulu. Dotazy a makra nesou víc logiky než VBA. Zjisti, jestli jsou tabulky místní, nebo připojené k jiné databázi.
- **Excel s makry** (`.xlsm`, `.xls`): kód vytáhne `olevba` z balíku oletools, aniž by se makro spustilo. Nezapomeň na vzorce, skryté listy, pojmenované oblasti a připojení k datům.

## Lotus Notes

- `.nsf` a `.ntf` jsou databáze i aplikace naráz. Popros o export do DXL (XML). Pravidla jsou ve vzorcích `@Formula` u polí, v agentech (LotusScript, plánovaní) a v právech k dokumentům (`Readers`, `Authors`, ACL).

## SAP ABAP

- Vlastní kód firmy začíná na `Z` nebo `Y`. Export přes abapGit dává `.abap` a `.xml`.
- Začni transakcemi, vlastními sestavami a rozšířeními standardu (user exits, BAdI). Varianty a naplánované úlohy jsou v systému, ne v repozitáři.

## Perl, Python, Ruby

- **Perl:** skripty `.cgi` z webu, `.pl` z cronu, moduly `.pm`. Regulární výrazy jsou tu často celé pravidlo, rozepiš je slovy.
- **Python 2:** `if __name__ == '__main__'`, cesty ve Flasku a Djangu (`urls.py`), úlohy Celery. Dělení celých čísel vrací celé číslo.
- **Rails:** `config/routes.rb`, validace a zpětná volání v modelech (`before_save`), úlohy v `lib/tasks` a `config/schedule.rb`.

## Starý JavaScript a Flash

- jQuery a AngularJS 1: validace a výpočty na straně prohlížeče. Porovnej je s tím, co kontroluje server; co je jen v prohlížeči, jde obejít.
- Flex a Flash (`.mxml`, `.as`), Silverlight (`.xaml`, `.xap`): celá aplikace běžela u uživatele, server často jen ukládá. Služby najdeš v `services-config.xml`.

## C a C++

- MFC: nabídky a dialogy v `.rc`, obsluha v `BEGIN_MESSAGE_MAP`. Služby Windows přes `ServiceMain`, démoni přes `main`.
- Pro\*C (`.pc`) má SQL v `EXEC SQL`. Rozhraní CORBA a COM jsou v `.idl`.
- Podmíněný překlad (`#ifdef ZAKAZNIK_X`) znamená víc verzí aplikace v jednom zdroji. Zjisti, které se opravdu sestavují.

## Skripty a ETL

- `.sh`, `.ksh`, `.bat`, `.ps1` drží staré systémy pohromadě: kopírování souborů, volání programů, e-maily při chybě. Pořadí a čas určuje cron nebo Plánovač úloh, obojí mimo repozitář; popros o výpis (`crontab -l`, `schtasks /query /fo LIST /v`).
- Proměnné prostředí z `.profile` nebo z plánovače v repozitáři chybí.
- **Informatica, DataStage, Talend:** pracuj s exportem (XML, `.dsx`, `.item`). Pravidla jsou v transformacích a filtrech, ne v názvech.

## Když zdroj chybí

1. Najdi ho: jiný repozitář, starší větev, záloha, počítač bývalého vývojáře, dodavatel.
2. Vlastní kód firmy jde po souhlasu uživatele dekompilovat: .NET přes ILSpy, Javu přes CFR nebo Vineflower. Názvy proměnných a komentáře budou pryč.
3. U produktů dodavatelů to nedělej, může to zakazovat licence. Popiš, co do součásti vchází a co z ní vychází.
4. Uveď to v kartě aplikace v manažerském shrnutí. Aplikace bez zdroje se nedá opravit, a to mění doporučení.
