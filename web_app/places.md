# Washington Square places

Run `import-places` again after updating [sample_places.json](sample_places.json).
It replaces the current catalog. Previously shared walks keep their old names and prices.

Pins are approximate, in latitude then longitude order. The links below are useful
for checking a pin before moving it. Mapcarta maps use [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

| ID | Place or address | What the estimate covers |
| --- | --- | --- |
| arch | [Washington Square Arch](https://en.wikipedia.org/wiki/Washington_Square_Arch) | Photo stop at the north end |
| fountain | [Washington Square Fountain](https://mapcarta.com/W959929617) | Pause in the plaza, even if the water is off |
| garibaldi | [Garibaldi Monument](https://mapcarta.com/N8881531828) | Short stop east of the fountain |
| minetta | [Minetta Green](https://mapcarta.com/26799996) | Short park break |
| father-demo | [Father Demo Square](https://mapcarta.com/26799994) | Sit in the plaza near Bleecker Street |
| bookstore | [Three Lives & Company](https://mapcarta.com/N11120945208), 154 W 10th St | Browse the shelves |
| library | [Jefferson Market Library](https://mapcarta.com/25031828) | Short library visit |
| mercer-books | [Mercer Street Books & Records](https://mercerstreetbooks.com/), [206 Mercer St](https://www.whereorg.com/mercer-street-books-records-12173421) | Browse used books and records |
| cafe | [Caffè Reggio](https://www.caffereggio.com/location/), [119 MacDougal St](https://mapcarta.com/N3506087030) | Coffee break |
| joe | [Joe Coffee](https://joecoffeecompany.com/pages/west-village), [141 Waverly Pl](https://maps.roadtrippers.com/us/new-york-ny/food-drink/joe-coffee-company-waverly-new-york-ny--0) | Coffee break |
| think | [Think Coffee](https://thinkcoffee.com/pages/locations-catering), [248 Mercer St](https://maps.roadtrippers.com/us/new-york-ny/food-drink/think-coffee) | Coffee break |
| porto-rico | [Porto Rico Importing Co.](https://www.portorico.com/), [201 Bleecker St](https://combusinesscenter.com/ny/new-york/porto-rico-importing-co) | Takeaway coffee |
| garden | [Jefferson Market Garden](https://mapcarta.com/W239988120) | View from the sidewalk, since [access is seasonal](https://www.jeffersonmarketgarden.org/) |
| judson | [Judson Memorial Church](https://en.wikipedia.org/wiki/Judson_Memorial_Church) | Look at the facade from the sidewalk |
| stonewall | [Stonewall Inn](https://mapcarta.com/W249664005) | Exterior history stop |
| hess | [Hess Triangle](https://mapcarta.com/W1308390918) | Find the small mosaic in the sidewalk |

Coffee budgets allow for one drink per stop. These are planning estimates in cents.
Browsing books is free and buying a book is optional. Visit times exclude the walk
from the last stop. Check opening hours separately before going inside.

## Export and check a CSV

From the repository root, install the [web dependencies](README.md) and run
the commands below. The exporter reads the JSON catalog directly. It does
not need MongoDB or a running web server.

    python -m web_app.export_places places.csv
    python -m web_app.export_places free.csv --free-only
    python -m web_app.export_places coffee.csv --category coffee

For the bundled catalog, expect 16, 12 and 4 data rows respectively, plus
one header row per file. Open `coffee.csv` and check that **Caffè Reggio**
has separate latitude and longitude columns, a cost of **7.50** in USD
and a visit time of **15** minutes. The file preserves catalog order and
uses UTF-8 with a byte order mark for Excel.

Use `--catalog path/to/places.json` for another catalog. Categories ignore
case. Combining `--category coffee --free-only` on the bundled data should
report no matches and create no file. Use a new filename for each run.
An existing file is never replaced.

### Run the CSV tests

    python -m unittest web_app.tests.test_export_places -v

The tests use a temporary four-place catalog. They read the generated
files back to check column order, quoting, accents, filters and cost units.
They also check formula-like text, invalid input and overwrite protection.
