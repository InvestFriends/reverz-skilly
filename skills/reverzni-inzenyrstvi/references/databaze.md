# Databáze: kde je v ní logika a co si vyžádat

Obsah: [Co sbírat](#co-sbírat) · [Když definice v repozitáři není](#když-definice-v-repozitáři-není) · [Kde se schovává logika](#kde-se-schovává-logika) · [Kdo čte a kdo zapisuje](#kdo-čte-a-kdo-zapisuje) · [Napojení vedená přes databázi](#napojení-vedená-přes-databázi) · [Pasti](#pasti)

Ve firemních aplikacích bývá v databázi polovina logiky a skoro vždy v ní končí všechna napojení. Data přežijí aplikaci, takže i při vypnutí nebo přepisu je to část, na které záleží nejvíc.

## Co sbírat

- tabulky, klíče, omezení `CHECK`, výchozí hodnoty, počítané sloupce
- pohledy, procedury, funkce, balíky, triggery
- naplánované úlohy uvnitř databáze (Oracle `DBMS_SCHEDULER` a `DBMS_JOB`, SQL Server Agent, MySQL `EVENT`)
- spojení do jiných databází (Oracle `DATABASE LINK`, SQL Server linked server), synonyma
- role a práva: kdo smí do tabulek mimo aplikaci
- číselníky: co znamenají kódy typů a stavů

## Když definice v repozitáři není

Otisk vypíše tabulky a procedury, které kód používá a repozitář je neobsahuje. Popros uživatele (nebo správce databáze) o **export jen struktury, bez dat**:

| Databáze | Příkaz |
|---|---|
| PostgreSQL | `pg_dump --schema-only DB > schema.sql` |
| MySQL, MariaDB | `mysqldump --no-data --routines --triggers --events DB > schema.sql` |
| SQL Server | SSMS → Tasks → Generate Scripts → Schema only, včetně triggerů; úlohy agenta se exportují zvlášť |
| Oracle | `expdp … CONTENT=METADATA_ONLY`, nebo `DBMS_METADATA.GET_DDL`; pro čtení je lepší export DDL ze SQL Developeru |
| DB2 | `db2look -d DB -e -o schema.sql` |

K tomu obsah číselníků (malé tabulky typů a stavů), pokud v nich nejsou osobní údaje. I když definice v repozitáři je, zeptej se, jestli odpovídá provozu: procedury se často opravují přímo v databázi a do gitu se to nedostane.

## Kde se schovává logika

- **Triggery.** Mění data, aniž by o tom kód aplikace věděl. Vypiš všechny a ke každému napiš, co udělá a kdy. Trigger `INSTEAD OF` nad pohledem mění i to, co znamená obyčejný `UPDATE`.
- **Procedury a balíky.** Veřejná část balíku je rozhraní, logika je v těle. Proměnné balíku v Oracle drží stav po celou dobu spojení.
- **Pohledy.** Filtr v pohledu (`WHERE platnost_do IS NULL`) je pravidlo, které nikdo nehledá.
- **Omezení a výchozí hodnoty.** `CHECK (sazba BETWEEN 0 AND 0.25)` je limit zapsaný nejspolehlivějším možným způsobem.
- **Číselníky s platností od–do.** Sazby a limity v čase. Kód jen bere řádek platný k datu; k jakému datu, to je pravidlo.
- **`DECODE` a `CASE` s kódy.** Překlad čísel na význam, často jediné místo, kde je význam napsaný.
- **Sekvence a generátory čísel.** Formát čísla smlouvy nebo faktury bývá závazný i pro okolní systémy.

## Kdo čte a kdo zapisuje

Pro důležité tabulky udělej přehled. Je základem pro rozdělení aplikace i pro odhad dopadu vypnutí:

| Tabulka | Vzniká | Čte | Mění | Maže |
|---|---|---|---|---|
| SMLOUVA | podpis smlouvy (V-012) | skoro vše | změna stavu (V-014), noční uzávěrka (V-051) | nikdo, jen `STAV = 9` |

Sloupec bez zápisu v kódu je podezřelý: buď ho plní trigger, jiná aplikace, nebo už nic.

## Napojení vedená přes databázi

Do společné databáze může zapisovat jiná aplikace a v tomhle repozitáři po ní není ani stopa. Příznaky: tabulka, kterou kód jen čte a nikdo ji neplní; prefixy a schémata, které k aplikaci nepatří; tabulky se jménem `IMP_`, `EXP_`, `STG_`, `INTERFACE`; účet, který má práva jen na pár tabulek. Ověří to dotaz na spojení do databáze, ten musí pustit správce.

## Pasti

- **Dotazy skládané z textu** (`EXECUTE IMMEDIATE`, `sp_executesql`, spojování řetězců v aplikaci): vyhledávání podle jména tabulky je nenajde. Otisk je vypisuje v oddílu „Co se z textu nepozná“.
- **`WHEN OTHERS THEN NULL`** a prázdný `CATCH`: chyba zmizí a data zůstanou napůl.
- **`PRAGMA AUTONOMOUS_TRANSACTION`**: zápis přežije i vrácení hlavní transakce. Typicky logování, občas omylem.
- **Starý zápis spojení** (`FROM a, b WHERE a.id = b.id(+)`): `(+)` je vnější spojení; když se při přepisu ztratí, zmizí řádky.
- **`NOLOCK` a nižší izolace**: sestavy můžou ukazovat nepotvrzená data a lidé jsou na to zvyklí.
- **Prázdný řetězec v Oracle** je `NULL`.
- **Formáty podle nastavení spojení** (`NLS_DATE_FORMAT`, desetinná čárka): stejný kód dává jinde jiný výsledek.
- **Binární součásti**: Oracle Forms (`.fmb`), Reports (`.rdf`), Access (`.mdb`). Z repozitáře je nepřečteš, vyžádej si textový export. Forms mají převod do XML (`frmf2xml`), Access umí `SaveAsText`.
- **SSIS (`.dtsx`)** je XML: dotazy, přeložené sloupce i plánované pořadí kroků jsou v něm čitelné, připojení bývá v konfiguraci vedle.
