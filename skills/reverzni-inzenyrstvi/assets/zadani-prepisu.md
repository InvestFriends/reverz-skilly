<!-- Poznámky v těchto značkách jsou návod, do hotového zadání nepatří. Vychází z ověřené karty aplikace, nic nového se tu nevymýšlí. -->
# Zadání přepracování aplikace: {Název aplikace}

| Manažerské shrnutí | |
|---|---|
| **Cíl** | {proč se aplikace přepracovává a co se tím získá} |
| **Rozsah** | {hlavní oblasti} |
| **Hlavní rizika** | |
| **Potřebná rozhodnutí** | {O-xx a kdo rozhoduje} |
| **Podklad** | [karta aplikace](karta-aplikace.md), commit `{sha}` |

Dokument stanoví požadované chování nové aplikace, nikoli způsob realizace.

## 1. Rozsah

| | |
|---|---|
| **Přenést beze změny** | {oblasti} |
| **Přenést jinak** | {oblast: co se mění a kdo to rozhodl} |
| **Nepřenášet** | {oblast: proč; mrtvý kód, nepoužívané funkce; potvrdil kdo a kdy} |
| **Není rozhodnuto** | {otázky O-xx} |

## 2. Požadavky

<!-- Jeden požadavek na jedno ověřené pravidlo. Odvozená a neznámá pravidla sem nepatří, dokud je někdo nepotvrdí; ta jdou do oddílu „Není rozhodnuto“. -->

### Z-01 {Požadavek jednou větou}
- Vychází z: P-{xx}
- Potvrdil: {jméno a datum, nebo „zatím nikdo“}

| Vstup | Očekávaný výsledek | Účel případu |
|---|---|---|
| | | běžný případ |
| | | přesně na hranici |
| | | chybějící údaj |

## 3. Chování k přesnému zachování

<!-- Zaokrouhlení, pořadí výpočtů, řazení, formáty čísel dokladů, práce s datem. Viz references/pravidla.md, oddíl o rozdílech mezi platformami. -->

| Oblast | Současné chování | Riziko při přechodu |
|---|---|---|
| | | |

## 4. Migrace dat

| Zdrojová tabulka | Cíl | Převod | Nakládání s vadnými daty |
|---|---|---|---|
| | | | |

Rozsah historie: {kolik let a proč}. Povinná archivace: {co a podle čeho}.

## 5. Zachovávané integrace

| # | Protistrana | Možnost změny | Odpovědná osoba | Způsob přepnutí |
|---|---|---|---|---|
| | | | | |

## 6. Ověření shody a akceptace

<!-- Porovnání staré a nové na stejných vstupech je spolehlivější než testy vymyšlené podle zadání. -->

1. Stejné vstupy pustit do obou aplikací a výsledky porovnat: {které dávky, sestavy, období}.
2. Každý rozdíl buď opravit, nebo zapsat, kdo ho přijal a proč.
3. Souběžný provoz: {jak dlouho, kdo porovnává}.

## 7. Postup realizace

<!-- Po částech, které jdou nasadit samostatně, pokud to vazby dovolí. U každé části co po ní přestane dělat stará aplikace. -->

| Krok | Přebíraná oblast | Závislosti | Způsob návratu |
|---|---|---|---|
| | | | |
