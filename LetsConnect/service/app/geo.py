# [IMP-B, owner 2026-09-30] Places a person types, turned into coordinates.
#
# "ameerpet" typed into Businesses search used to become a text chip that
# matched almost nothing; posts carried a location string but no lat/lng, so
# "near you" and radius could not measure them. This is a small gazetteer of
# the Hyderabad localities members actually use (centroids, about 0.5 km
# accurate — plenty for "within 5 km"). `resolve_place()` finds a known
# locality inside any text, spelling-tolerant ("Kukatpalli", "L.B. Nagar",
# "hitec city"). It is data, not a vendor: when LetsConnect serves another city,
# add its localities here or swap `resolve_place` for a geocoding adapter.
# Traces to: FR15 (radius filter), FR18/FR19 (location fit)
from __future__ import annotations

from dataclasses import dataclass

from app.text_fold import fold


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lng: float


_PLACES: list[tuple[str, float, float, tuple[str, ...]]] = [
    ("Kukatpally", 17.4948, 78.3996, ("kphb",)),
    ("Ameerpet", 17.4375, 78.4483, ()),
    ("Madhapur", 17.4483, 78.3915, ()),
    ("Hitech City", 17.4435, 78.3772, ("hitec city", "hi-tech city", "hitex")),
    ("Dilsukhnagar", 17.3688, 78.5247, ("dilsuk nagar", "dsnr")),
    ("Himayatnagar", 17.4020, 78.4840, ("himayat nagar",)),
    ("Secunderabad", 17.4399, 78.4983, ("secundrabad",)),
    ("Gachibowli", 17.4401, 78.3489, ()),
    ("Banjara Hills", 17.4156, 78.4347, ()),
    ("Jubilee Hills", 17.4325, 78.4073, ()),
    ("Uppal", 17.4056, 78.5591, ()),
    ("LB Nagar", 17.3457, 78.5522, ("l b nagar", "lbnagar")),
    ("Miyapur", 17.4968, 78.3614, ()),
    ("Begumpet", 17.4447, 78.4676, ()),
    ("Charminar", 17.3616, 78.4747, ("old city",)),
    ("Kondapur", 17.4622, 78.3568, ()),
    ("Abids", 17.3900, 78.4750, ()),
    ("Koti", 17.3850, 78.4867, ()),
    ("Nampally", 17.3890, 78.4690, ()),
    ("Mehdipatnam", 17.3950, 78.4400, ()),
    ("Tarnaka", 17.4270, 78.5400, ()),
    ("Malakpet", 17.3720, 78.5050, ()),
    ("Kothapet", 17.3680, 78.5430, ()),
    ("Attapur", 17.3700, 78.4300, ()),
    ("Manikonda", 17.4050, 78.3860, ()),
    ("Nizampet", 17.5150, 78.3860, ()),
    ("Kompally", 17.5360, 78.4850, ()),
    ("ECIL", 17.4700, 78.5700, ("a s rao nagar",)),
    ("Somajiguda", 17.4240, 78.4580, ()),
    ("Panjagutta", 17.4260, 78.4510, ("punjagutta",)),
    ("Shamshabad", 17.2500, 78.4000, ()),
    ("Chanda Nagar", 17.4930, 78.3280, ("chandanagar",)),
    ("Bachupally", 17.5420, 78.3850, ()),
    ("Sainikpuri", 17.4900, 78.5500, ()),
    # Cities around the world (city centres), so posts anywhere get a distance
    # without calling an outside service.
    ("New York", 40.7128, -74.0060, ("nyc", "new york city", "manhattan", )),
    ("Brooklyn", 40.6782, -73.9442, ()),
    ("Los Angeles", 34.0522, -118.2437, ()),
    ("Chicago", 41.8781, -87.6298, ()),
    ("Houston", 29.7604, -95.3698, ()),
    ("Dallas", 32.7767, -96.7970, ()),
    ("Austin", 30.2672, -97.7431, ()),
    ("San Francisco", 37.7749, -122.4194, ()),
    ("San Jose", 37.3382, -121.8863, ()),
    ("Seattle", 47.6062, -122.3321, ()),
    ("Boston", 42.3601, -71.0589, ()),
    ("Atlanta", 33.7490, -84.3880, ()),
    ("Miami", 25.7617, -80.1918, ()),
    ("Denver", 39.7392, -104.9903, ()),
    ("Toronto", 43.6532, -79.3832, ()),
    ("Vancouver", 49.2827, -123.1207, ()),
    ("Montreal", 45.5017, -73.5673, ()),
    ("Mexico City", 19.4326, -99.1332, ("ciudad de mexico", )),
    ("Bogota", 4.7110, -74.0721, ()),
    ("Lima", -12.0464, -77.0428, ()),
    ("Santiago", -33.4489, -70.6693, ()),
    ("Buenos Aires", -34.6037, -58.3816, ()),
    ("Sao Paulo", -23.5505, -46.6333, ()),
    ("Rio de Janeiro", -22.9068, -43.1729, ()),
    ("London", 51.5074, -0.1278, ()),
    ("Manchester", 53.4808, -2.2426, ()),
    ("Birmingham", 52.4862, -1.8904, ()),
    ("Edinburgh", 55.9533, -3.1883, ()),
    ("Dublin", 53.3498, -6.2603, ()),
    ("Paris", 48.8566, 2.3522, ()),
    ("Lyon", 45.7640, 4.8357, ()),
    ("Berlin", 52.5200, 13.4050, ()),
    ("Munich", 48.1351, 11.5820, ("munchen", )),
    ("Hamburg", 53.5511, 9.9937, ()),
    ("Frankfurt", 50.1109, 8.6821, ()),
    ("Amsterdam", 52.3676, 4.9041, ()),
    ("Rotterdam", 51.9244, 4.4777, ()),
    ("Brussels", 50.8503, 4.3517, ()),
    ("Zurich", 47.3769, 8.5417, ()),
    ("Geneva", 46.2044, 6.1432, ()),
    ("Vienna", 48.2082, 16.3738, ()),
    ("Madrid", 40.4168, -3.7038, ()),
    ("Barcelona", 41.3874, 2.1686, ()),
    ("Lisbon", 38.7223, -9.1393, ("lisboa", )),
    ("Porto", 41.1579, -8.6291, ()),
    ("Rome", 41.9028, 12.4964, ()),
    ("Milan", 45.4642, 9.1900, ()),
    ("Athens", 37.9838, 23.7275, ()),
    ("Warsaw", 52.2297, 21.0122, ()),
    ("Krakow", 50.0647, 19.9450, ()),
    ("Prague", 50.0755, 14.4378, ()),
    ("Budapest", 47.4979, 19.0402, ()),
    ("Bucharest", 44.4268, 26.1025, ()),
    ("Stockholm", 59.3293, 18.0686, ()),
    ("Copenhagen", 55.6761, 12.5683, ()),
    ("Oslo", 59.9139, 10.7522, ()),
    ("Helsinki", 60.1699, 24.9384, ()),
    ("Istanbul", 41.0082, 28.9784, ()),
    ("Dubai", 25.2048, 55.2708, ()),
    ("Abu Dhabi", 24.4539, 54.3773, ()),
    ("Sharjah", 25.3463, 55.4209, ()),
    ("Riyadh", 24.7136, 46.6753, ()),
    ("Jeddah", 21.4858, 39.1925, ()),
    ("Doha", 25.2854, 51.5310, ()),
    ("Kuwait City", 29.3759, 47.9774, ()),
    ("Muscat", 23.5880, 58.3829, ()),
    ("Cairo", 30.0444, 31.2357, ()),
    ("Casablanca", 33.5731, -7.5898, ()),
    ("Lagos", 6.5244, 3.3792, ()),
    ("Abuja", 9.0765, 7.3986, ()),
    ("Accra", 5.6037, -0.1870, ()),
    ("Nairobi", -1.2921, 36.8219, ()),
    ("Mombasa", -4.0435, 39.6682, ()),
    ("Kampala", 0.3476, 32.5825, ()),
    ("Johannesburg", -26.2041, 28.0473, ()),
    ("Cape Town", -33.9249, 18.4241, ()),
    ("Durban", -29.8587, 31.0218, ()),
    ("Mumbai", 19.0760, 72.8777, ("bombay", )),
    ("Pune", 18.5204, 73.8567, ()),
    ("Delhi", 28.6139, 77.2090, ("new delhi", )),
    ("Gurugram", 28.4595, 77.0266, ("gurgaon", )),
    ("Noida", 28.5355, 77.3910, ()),
    ("Bengaluru", 12.9716, 77.5946, ("bangalore", )),
    ("Chennai", 13.0827, 80.2707, ("madras", )),
    ("Kolkata", 22.5726, 88.3639, ("calcutta", )),
    ("Ahmedabad", 23.0225, 72.5714, ()),
    ("Jaipur", 26.9124, 75.7873, ()),
    ("Kochi", 9.9312, 76.2673, ("cochin", )),
    ("Visakhapatnam", 17.6868, 83.2185, ("vizag", )),
    ("Vijayawada", 16.5062, 80.6480, ()),
    ("Dhaka", 23.8103, 90.4125, ()),
    ("Colombo", 6.9271, 79.8612, ()),
    ("Kathmandu", 27.7172, 85.3240, ()),
    ("Karachi", 24.8607, 67.0011, ()),
    ("Lahore", 31.5204, 74.3587, ()),
    ("Singapore", 1.3521, 103.8198, ()),
    ("Kuala Lumpur", 3.1390, 101.6869, ()),
    ("Penang", 5.4141, 100.3288, ()),
    ("Jakarta", -6.2088, 106.8456, ()),
    ("Manila", 14.5995, 120.9842, ()),
    ("Cebu", 10.3157, 123.8854, ()),
    ("Bangkok", 13.7563, 100.5018, ()),
    ("Ho Chi Minh City", 10.8231, 106.6297, ("saigon", )),
    ("Hanoi", 21.0278, 105.8342, ()),
    ("Hong Kong", 22.3193, 114.1694, ()),
    ("Taipei", 25.0330, 121.5654, ()),
    ("Seoul", 37.5665, 126.9780, ()),
    ("Tokyo", 35.6762, 139.6503, ()),
    ("Osaka", 34.6937, 135.5023, ()),
    ("Sydney", -33.8688, 151.2093, ()),
    ("Melbourne", -37.8136, 144.9631, ()),
    ("Brisbane", -27.4698, 153.0251, ()),
    ("Perth", -31.9523, 115.8613, ()),
    ("Auckland", -36.8509, 174.7645, ()),
    ("Wellington", -41.2866, 174.7756, ()),
    ("Hyderabad", 17.3850, 78.4867, ()),
]

# folded name -> Place; longer names first so "banjara hills" beats "hills"
_INDEX: list[tuple[str, Place]] = sorted(
    [(fold(n), Place(name, lat, lng)) for name, lat, lng, alts in _PLACES for n in (name, *alts)],
    key=lambda kv: -len(kv[0]),
)


def resolve_place(text: str | None) -> Place | None:
    """The known locality named in `text` (whole words), else None."""
    f = f" {fold(text)} "
    if not f.strip():
        return None
    for key, place in _INDEX:
        if f" {key} " in f:
            return place
    return None


def place_words(text: str | None) -> set[str]:
    """Folded words of the place found in `text` (to take them out of a text query)."""
    place = resolve_place(text)
    if place is None:
        return set()
    for key, p in _INDEX:
        if p == place and f" {key} " in f" {fold(text)} ":
            return set(key.split())
    return set()


def nearest_place(lat: float, lng: float, max_km: float = 40.0) -> tuple[Place, float] | None:
    """[Backend A, 2026-09-30] The known locality nearest to a position (the
    browser's "use my current location"), with its distance, or None beyond
    `max_km`. Equirectangular distance: accurate to metres at city scale."""
    import math

    best: tuple[Place, float] | None = None
    for name, plat, plng, _alts in _PLACES:
        x = math.radians(plng - lng) * math.cos(math.radians((plat + lat) / 2))
        y = math.radians(plat - lat)
        d = 6371.0 * math.hypot(x, y)
        if d <= max_km and (best is None or d < best[1]):
            best = (Place(name, plat, plng), d)
    return best


def nearby_places(lat: float, lng: float, max_km: float = 25.0, limit: int = 6) -> list[tuple[Place, float]]:
    """[Start flow 2026-10, decision 6] The known localities within `max_km`
    of a position, nearest first. Empty outside every city the gazetteer
    knows, so a screen offers area chips only when they really are nearby
    (never a Hyderabad list to someone in Kakinada or Delhi)."""
    import math

    found: list[tuple[Place, float]] = []
    for name, plat, plng, _alts in _PLACES:
        x = math.radians(plng - lng) * math.cos(math.radians((plat + lat) / 2))
        y = math.radians(plat - lat)
        d = 6371.0 * math.hypot(x, y)
        if d <= max_km:
            found.append((Place(name, plat, plng), d))
    found.sort(key=lambda pd: pd[1])
    return found[:limit]
