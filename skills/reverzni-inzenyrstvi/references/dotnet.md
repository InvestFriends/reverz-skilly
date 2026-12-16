# .NET Framework, VB.NET, VB6 a Classic ASP

Obsah: [.NET](#net) · [VB6](#vb6) · [Classic ASP](#classic-asp)

## .NET

### Kde začít

1. `.sln` a projekty: `OutputType` řekne, jestli jde o web, službu, okenní nebo konzolovou aplikaci. `ProjectReference` ukáže vrstvy, `HintPath` mířící mimo `packages/` ukáže vlastní knihovny bez zdroje.
2. `web.config` a `app.config`: připojení k databázi, `appSettings` (limity a přepínače), `<authorization>` a `<location path>` (kdo kam smí), `<system.serviceModel>` (služby WCF).
3. Transformace `Web.Release.config`, `Web.<Prostředí>.config`: rozdíly mezi prostředími, včetně těch zapomenutých.

### Vstupní body

| Typ | Kde |
|---|---|
| WebForms | každá `.aspx`; `Page_Load` a obsluha událostí v `.aspx.cs`/`.vb`, události v tabulkách `OnRowCommand`, `OnItemDataBound` |
| AJAX ve WebForms | statické metody s `[WebMethod]` přímo ve stránce, obslužné `.ashx` |
| MVC a Web API | veřejné metody v `*Controller`, adresy v `RouteConfig`, oblasti v `Areas/`, filtry ve `FilterConfig` |
| ASMX a WCF | `[WebMethod]`; `[OperationContract]` v rozhraní, adresy a zabezpečení v konfiguraci; služba hostovaná mimo IIS přes `ServiceHost` |
| Služby Windows | `ServiceBase.OnStart`, časovače, Topshelf |
| Konzolové programy | `Main()`; spouští je obvykle Plánovač úloh Windows, který v repozitáři není |
| WinForms a WPF | `Program.Main`, formuláře, obsluha napojená v `InitializeComponent` (soubor `.Designer`) |
| Celá aplikace | `Global.asax`, moduly a handlery ve `web.config` |
| Integrace a dávky | SSIS `.dtsx`, BizTalk `.odx` a mapy `.btm`, Hangfire, Quartz |

### Kde se schovává logika

- **Přímo ve stránce `.aspx`**: `SqlDataSource` s celým dotazem, `Visible='<%# … %>'` jako kontrola práv, `RangeValidator` s limity, regulární výrazy ve validátorech.
- **Typované datasety**: SQL leží v `.xsd` (TableAdapters), výpočty v `DataColumn.Expression`.
- **Uložené procedury**: u aplikací nad SQL Serverem jich bývá většina logiky. Volají se přes `CommandText`, `.dbml` nebo `.edmx`.
- **`Session` a `ViewState`**: skrytý stav mezi stránkami. Vypiš klíče `Session["…"]`, ukážou průběh celého procesu.
- **Soubory `.resx`**: texty hlášek, tedy seznam kontrol.
- **Sestavy**: Crystal `.rpt` je binární, vzorce v něm z repozitáře nepřečteš; popros o export. SSRS `.rdl` je čitelné XML i s dotazy.

### Pasti

- **Vygenerovaný kód** (`.Designer.cs`, `Reference.cs`) nečti jako logiku, ale `Reference.cs` prozradí, kterou službu aplikace volá.
- **`Math.Round` zaokrouhluje polovinu k sudé číslici**, SQL Server od nuly. Stejný výpočet ve stránce a v proceduře se tak může lišit.
- **`catch { }`** znamená „pokračuj“. Patří k pravidlu jako skutečné chování.
- **VB.NET s `Option Strict Off`** potichu převádí typy; porovnání textu může záviset na `Option Compare Text`.
- **Kontrola práv na dvou místech**: ve `web.config` a v kódu. Uveď obě a řekni, která platí.

## VB6

**Soubory:** `.vbp` projekt (verze, knihovny COM, startovní objekt), `.frm` formulář i s kódem, `.frx` jeho binární část, `.bas` modul, `.cls` třída, `.ctl` ovládací prvek, `.res` prostředky. České texty bývají ve Windows-1250.

**Vstupní body:** `Sub Main()` nebo startovní formulář z `.vbp`, obsluha událostí (`cmdUlozit_Click`, `Form_Load`, `Timer1_Timer`), veřejné třídy v projektu typu ActiveX DLL, které volají jiné programy.

**Kde se schovává logika:** v obsluze tlačítek. Vlastnosti prvků (`MaxLength`, `Enabled`, `Tag`) jsou zapsané v horní části `.frm` a nesou část pravidel.

**Pasti:**

- `On Error Resume Next`: po chybě se pokračuje dalším řádkem se starou hodnotou v proměnné.
- Parametry se předávají odkazem, pokud není uvedeno `ByVal`; volaná funkce může změnit proměnnou volajícího.
- `CreateObject("…")` je závislost, kterou najdeš jen v textu, ne v seznamu odkazů.
- Nastavení bývá v registru (`GetSetting`, `SaveSetting`) a v `.ini` u uživatele.
- `Null` se šíří výrazem: cokoli plus `Null` je `Null`, a podmínka s ním neplatí.
- `Round` a `CInt` zaokrouhlují k sudé, `Format` běžným způsobem.

## Classic ASP

**Vstupní body:** každý `.asp` soubor dostupný z webu, `global.asa` (`Application_OnStart`, `Session_OnStart`).

**Jak číst:** začni vloženými soubory (`<!--#include file="…"-->`). Připojení, kontrola přihlášení a společné funkce bývají v nich a vkládají se do každé stránky. Stránka, které chybí vložený soubor s kontrolou přihlášení, je přístupná komukoli; to je nález do rizik.

**Pasti:**

- `Request("x")` bere hodnotu z adresy, formuláře i cookies, první nalezenou.
- SQL skládané z textu: kromě bezpečnostního rizika to znamená, že seznam tabulek z vyhledávání není úplný.
- `Session` a `Application` drží stav; hledej všechna místa, která klíč zapisují.
- Logika je i v komponentách COM volaných přes `Server.CreateObject`, jejichž zdroj v repozitáři být nemusí.
