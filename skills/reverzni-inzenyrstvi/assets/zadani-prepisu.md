<!-- Poznámky v těchto značkách jsou návod, do hotového zadání nepatří. Vychází z ověřeného pasportu, nic nového se tu nevymýšlí. -->
# {Název aplikace}: zadání pro přepis

Vychází z [pasportu](pasport.md), verze `{větev}` @ `{sha}`. Popisuje, **co** má nová aplikace umět, ne jak ji naprogramovat.

## Rozsah

| | |
|---|---|
| **Přenést beze změny** | {oblasti} |
| **Přenést jinak** | {oblast: co se mění a kdo to rozhodl} |
| **Nepřenášet** | {oblast: proč; mrtvý kód, nepoužívané funkce; potvrdil kdo a kdy} |
| **Není rozhodnuto** | {otázky O-xx} |

## Požadavky

<!-- Jeden požadavek na jedno ověřené pravidlo. Odvozená a neznámá pravidla sem nepatří, dokud je někdo nepotvrdí; ta jdou do oddílu „Není rozhodnuto“. -->

### Z-01 {Požadavek jednou větou}
- Vychází z: P-{xx}
- Potvrdil: {jméno a datum, nebo „zatím nikdo“}

| Vstup | Očekávaný výsledek | Proč tenhle případ |
|---|---|---|
| | | běžný případ |
| | | přesně na hranici |
| | | chybějící údaj |

## Chování, které se musí zachovat přesně

<!-- Zaokrouhlení, pořadí výpočtů, řazení, formáty čísel dokladů, práce s datem. Viz references/pravidla.md, oddíl o rozdílech mezi platformami. -->

| Co | Jak to dělá stará aplikace | Na co pozor v nové technologii |
|---|---|---|
| | | |

## Data k převodu

| Ze staré tabulky | Do čeho | Převod | Co s vadnými daty |
|---|---|---|---|
| | | | |

Rozsah historie: {kolik let a proč}. Povinná archivace: {co a podle čeho}.

## Napojení, která musí běžet dál

| # | Protistrana | Dá se změnit? | Kdo za ni odpovídá | Jak se přepne |
|---|---|---|---|---|
| | | | | |

## Jak poznáme, že nová aplikace počítá správně

<!-- Porovnání staré a nové na stejných vstupech je spolehlivější než testy vymyšlené podle zadání. -->

1. Stejné vstupy pustit do obou aplikací a výsledky porovnat: {které dávky, sestavy, období}.
2. Každý rozdíl buď opravit, nebo zapsat, kdo ho přijal a proč.
3. Souběžný provoz: {jak dlouho, kdo porovnává}.

## Postup

<!-- Po částech, které jdou nasadit samostatně, pokud to vazby dovolí. U každé části co po ní přestane dělat stará aplikace. -->

| Krok | Co se převezme | Na čem závisí | Jak se vrátit zpátky |
|---|---|---|---|
| | | | |
