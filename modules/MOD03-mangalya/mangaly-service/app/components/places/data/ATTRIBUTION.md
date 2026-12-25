# Place data attribution

`places.tsv` is derived from **GeoNames** (https://www.geonames.org), used under
the **Creative Commons Attribution 4.0 International** licence
(https://creativecommons.org/licenses/by/4.0/).

Changes made: selected columns only (name, ASCII name, up to six ASCII alternate
names, first-level region, country, latitude and longitude rounded to four
decimals, IANA time zone, population); India from `cities5000`, other countries
from `cities15000`. Rebuild with `scripts/build_places.py`.

`villages.tsv.gz` is derived from the **All India Pincode Directory** of India
Post, Government of India, published on data.gov.in under the **Government Open
Data License - India** (https://www.data.gov.in/government-open-data-license-india).
It was taken from the npm package `india-pincode` 2.5.9 (MIT), which repackages
that directory without naming it; the columns and office names are the directory's.

Changes made: office suffixes (B.O, S.O, H.O) removed, coordinates checked
against the PIN code and district and replaced by their middle point where wrong
or missing, places already in `places.tsv` left out. Rebuild with
`scripts/build_villages.py`.

The place picker in Mangaly shows "Places: GeoNames (CC BY 4.0), India Post (GODL-India)" beneath the
search results, which satisfies the attribution requirement.

Places found live (`live.py`) are © OpenStreetMap contributors, ODbL 1.0
(https://www.openstreetmap.org/copyright); the search list credits them.
