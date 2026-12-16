# Mainframe a AS/400: COBOL, JCL, CICS, IMS, DB2, PL/I, RPG

Obsah: [Kde začít](#kde-začít) · [Vstupní body](#vstupní-body) · [Jak číst COBOL](#jak-číst-cobol) · [Data](#data) · [Kde se schovává logika](#kde-se-schovává-logika) · [Pasti](#pasti) · [AS/400 (IBM i)](#as400-ibm-i)

## Kde začít

Dvě části, které spolu sdílejí data: **dávky** (JCL spouští programy v pořadí) a **obrazovky** (transakce CICS nebo IMS). Nejdřív si udělej seznam obojího a ke každé položce program, který spouští. Pořadí dávek určuje plánovač (Control-M, CA-7, TWS) a ten v repozitáři obvykle není; patří do „co chybí“.

## Vstupní body

| Co | Kde |
|---|---|
| Dávka | `//JMENO JOB`, kroky `EXEC PGM=` a `EXEC PROC=`; procedury v knihovně PROCLIB |
| Program pod DB2 | `EXEC PGM=IKJEFT01` (i `IKJEFT1B`) a uvnitř `RUN PROGRAM(XYZ)` |
| Program pod IMS | `EXEC PGM=DFSRRC00,PARM='BMP,XYZ,…'` |
| Transakce CICS | `DEFINE TRANSACTION(CC00) … PROGRAM(COSGN00C)` v CSD |
| Obrazovka | mapy BMS: `DFHMSD`, `DFHMDI`, `DFHMDF`; popisky polí jsou nejlepší slovníček, jaký najdeš |
| Zprávy | programy s `CALL 'MQGET'`, spouštění přes trigger monitor |

Přechody mezi obrazovkami: `EXEC CICS XCTL` a `LINK`, `RETURN TRANSID(…)`. Cíl bývá v proměnné (`XCTL PROGRAM(CDEMO-TO-PROGRAM)`); dohledej všechna místa, která ji plní.

## Jak číst COBOL

- Pevný formát: sloupce 1–6 číslování, 7 značka (`*` je komentář), 8–72 kód. **Co je za sloupcem 72, překladač ignoruje**, i když to vypadá jako kód.
- `DATA DIVISION` si přečti první. Úrovně 88 pojmenovávají hodnoty (`88 UCET-AKTIVNI VALUE 'A'`) a jsou hotovým číselníkem stavů.
- `PROCEDURE DIVISION` začni hlavním odstavcem a jdi po `PERFORM`. `PERFORM A THRU B` provede i všechno mezi nimi.
- Odstavce na sebe navazují: když nekončí skokem, pokračuje se do dalšího. `GO TO` na konec odstavce je běžný způsob předčasného ukončení.
- `COPY … REPLACING` mění text copybooku; stejný copybook tak znamená v každém programu něco jiného.
- `CALL 'PROGRAM'` je pevné volání, `CALL WS-PROGRAM` volá podle hodnoty proměnné.

## Data

| Zápis | Význam |
|---|---|
| `PIC X(10)` | text, doplněný mezerami |
| `PIC 9(5)` | číslo uložené po číslicích |
| `PIC S9(7)V99 COMP-3` | 7 míst a 2 desetinná, zabalené do 5 bajtů; desetinná čárka v datech není |
| `COMP`, `BINARY` | dvojkové číslo |
| `REDEFINES` | totéž místo v paměti čtené jinak; který výklad platí, určuje typ záznamu |
| `OCCURS … DEPENDING ON` | pole s proměnnou délkou |

Soubory spoj takhle: logické jméno v `SELECT … ASSIGN TO DDNAME`, `DD` v JCL dá `DDNAME` skutečný dataset, popis záznamu je copybook. V CICS se soubor čte přes `DATASET(…)` a jméno bývá v konstantě. Tabulky DB2 popisují copybooky DCLGEN, databáze IMS popisy DBD a PSB.

## Kde se schovává logika

- **Třídicí kroky.** `INCLUDE COND`, `OMIT`, `SUM FIELDS` a `OUTREC` v řídicích kartách DFSORT filtrují, sčítají a přetvářejí záznamy. Bez nich je popis dávky neúplný.
- **Řídicí karty a parametry** (`SYSIN DD *`, `PARM=`): data uzávěrky, limity, kódy poboček.
- **Podmínky kroků** (`COND=`, `IF … THEN`): co se přeskočí, když předchozí krok skončí s chybou. `COND=(4,LT)` znamená krok **přeskočit**, když je 4 menší než návratový kód.
- **Obnovení po pádu**: odkud se dávka pouští znovu a co se stane s už zpracovanými záznamy.
- **`EVALUATE TRUE`** a dlouhé řetězy `IF`: rozhodovací tabulka přepsaná do kódu. V kartě aplikace z ní udělej zpátky tabulku.
- **Assembler a uživatelské výstupy** (user exits): krátké, ale bývá v nich zaokrouhlení, data nebo práva.

## Pasti

- **Bez `ROUNDED` se výsledek usekne**, nezaokrouhlí. U úroků je to rozdíl, který si někdo všimne.
- **`MOVE` do kratšího pole tiše zahodí** přední číslice u čísel a konec u textu.
- **Poslední skupina na konci souboru.** Dávky, které sčítají po účtech, zapisují předchozí účet, až když narazí na další. Zkontroluj, jestli se po konci souboru zapíše i ten poslední. Větev `ELSE` uvnitř `PERFORM UNTIL KONEC = 'Y'` na to nestačí, protože smyčka skončí dřív, než se k ní dostane.
- **`ON SIZE ERROR` chybí**: při přetečení program pokračuje s ořezanou hodnotou.
- **EBCDIC**: znaky jsou kódované jinak a písmena se řadí před číslice. Soubory s `COMP-3` nejde převést jako text.
- **`FILLER`** může nést data, která čte jiný program přes `REDEFINES`.
- **Program bez odkazu nemusí být mrtvý**: může ho spouštět plánovač, jiný systém nebo operátor ručně.
- **Jméno souboru a `PROGRAM-ID` se můžou lišit**, rozhoduje jméno ve spustitelné knihovně.

## AS/400 (IBM i)

- **RPG**: starší verze mají vestavěný cyklus, který čte záznam po záznamu bez viditelné smyčky. Ukazatele `*IN01` až `*IN99` jsou přepínače; ke každému zapiš, kde se nastavuje.
- **CL programy** (`.clp`, `.clle`): obdoba JCL, spouštějí ostatní a nastavují prostředí (`OVRDBF` přesměruje soubor jinam).
- **DDS**: fyzické soubory `.pf` jsou tabulky, logické `.lf` pohledy s řazením a výběrem (`S`/`O` jsou pravidla), `.dspf` obrazovky, `.prtf` tisky.
- **Datové fronty a datové oblasti**: předávání mezi programy, které ve zdrojáku vypadá jako obyčejné volání.
- Plánované úlohy (`WRKJOBSCDE`) v repozitáři nejsou, vyžádej si výpis.
