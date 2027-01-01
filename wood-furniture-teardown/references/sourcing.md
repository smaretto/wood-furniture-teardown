# Sourcing by country

## Rules

1. Search in the country's language for the exact size: "Holzdübel Buche 8 x 40", "coulisse tiroir 350 mm", "drawer slides 350mm UK".
2. Link only a page that came back in your search or that you opened, sells in that country, and states the size you need. Prefer a retailer's product page, then its category page. Skip marketplace listings unless nothing else exists, since they vanish.
3. Fill `supplier`, `product`, `url` and `checked` (today's date). Add `price` only if you saw it on that page. Many shops hide prices from search: leave it out rather than estimate. Never carry a price across from another country's branch of the same shop.
4. No match: leave `url` out and make `spec` exact enough to search or ask for at a counter.
5. For each item give the dimension that matters: slides by length, load and side clearance; hinges by overlay and bore (35 mm cup); locks by backset; screws by diameter, length and head.

One focused search per item is usually enough. Search the special items first (slides, locks, veneer, bending ply, hinges). Screws, glue and oil can go without links.

## Where to look

A starting list, not a recommendation. Shops close and change, so confirm by searching.

| Country | General | Fittings and tools | Wood |
|---|---|---|---|
| DE | Hornbach, Bauhaus, OBI, toom | Häfele, Hettich dealers, Dictum, Feine Werkzeuge | local Holzhandel, Modulor, Designholz (veneer) |
| AT, CH | Hornbach, Bauhaus, OBI, Jumbo (CH) | Häfele, Opo Oeschger (CH) | local Holzhandel, Frischeis (AT) |
| FR | Leroy Merlin, Castorama, Brico Dépôt | Bricozor, Foussier (trade), Häfele | local scierie, négoce bois |
| UK, IE | Screwfix, B&Q, Wickes, Woodies (IE) | Ironmongery Direct, Axminster, Häfele | local hardwood merchant |
| US | Home Depot, Lowe's | Rockler, Woodcraft, Lee Valley | hardwood dealer, sold by the board foot |
| CA | Home Depot, RONA | Lee Valley, Richelieu | hardwood dealer |
| NL, BE | Gamma, Praxis, Hornbach, Brico (BE) | Häfele, regional ijzerwaren | local houthandel |
| ES, PT, IT | Leroy Merlin, Bricomart/Obramat | local ferretería, ferramenta | local timber yard |
| DK, SE, NO, FI | Bauhaus, Biltema, Byggmax (SE) | Beslag specialists | local trælast, brädgård |
| PL, CZ | Castorama, Leroy Merlin (PL), Hornbach, OBI (CZ) | Häfele | local yard |
| AU, NZ | Bunnings, Mitre 10 | Carbatec, Häfele | local hardwood supplier |
| JP | Cainz, Kohnan | Monotaro, Sugatsune | local mill |

Elsewhere: find the largest DIY chain and one fittings specialist by search.

## Stock sizes to put in `stock`

- **Sheets, Europe:** 2500 x 1250, also 2440 x 1220 and 3000 x 1500. **UK, North America, Australia:** 2440 x 1220 (4 x 8 ft), AU also 2400 x 1200. Baltic birch often 1525 x 1525.
- **Rough hardwood, Europe:** 26/27, 35, 40, 52, 65, 80 mm thick, 120 to 250 wide, 2000 to 3000 long. Plan 4 to 6 mm planing loss.
- **North America:** 4/4 (25), 5/4 (32), 6/4 (38), 8/4 (51), 100 to 250 wide, 2440 to 3050 long.
- **Planed boards (`surfaced: true`):** 18, 20, 21, 27, 28 mm; the thickness given is the finished one.
- If the user has no planer, use surfaced stock and design to its thickness.

Set `meta.units` to `"in"` for the US. The spec itself always stays in mm.

## Wood

Say what the original looks like it is made of and why, with doubt where there is doubt: species from a photo is a guess. Rosewoods (Dalbergia) are CITES-listed: suggest a substitute. For teak, offer a cheaper look-alike such as iroko or afromosia with FSC or equivalent papers, or teak veneer on plywood, which is what most period pieces used.
