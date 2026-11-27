"""Is a LinkedIn location inside the client's target countries?

LinkedIn locations look like "Austin, Texas, United States", "London Area, United Kingdom", "Greater London",
"San Francisco Bay Area" or "Bengaluru, Karnataka, India". location_matches() answers True (inside), False
(clearly outside) or None (empty / can't tell - the AI decides from the rest of the profile).
"""

US = {
    "united states", "usa", "u.s.", "us", "america",
    # states + DC
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware", "florida",
    "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana", "maine",
    "maryland", "massachusetts", "michigan", "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada",
    "new hampshire", "new jersey", "new mexico", "new york", "north carolina", "north dakota", "ohio", "oklahoma",
    "oregon", "pennsylvania", "rhode island", "south carolina", "south dakota", "tennessee", "texas", "utah",
    "vermont", "virginia", "washington", "west virginia", "wisconsin", "wyoming", "district of columbia",
    # metro areas LinkedIn shows without a country
    "bay area", "new york city", "los angeles", "chicago", "boston", "seattle", "dallas", "houston", "atlanta",
    "miami", "denver", "phoenix", "philadelphia", "washington dc", "washington d.c.", "austin", "san diego",
    "san francisco", "san jose", "portland", "minneapolis", "detroit", "nashville", "charlotte", "raleigh",
    "salt lake", "las vegas", "orlando", "tampa", "pittsburgh", "st. louis", "kansas city", "baltimore",
    "sacramento", "indianapolis", "columbus", "cleveland", "cincinnati", "new orleans", "dallas-fort worth",
}
UK = {
    "united kingdom", "uk", "u.k.", "great britain", "britain", "england", "scotland", "wales", "northern ireland",
    "london", "manchester", "birmingham", "leeds", "glasgow", "edinburgh", "bristol", "liverpool", "cardiff",
    "belfast", "oxford", "cambridge", "brighton", "nottingham", "sheffield", "newcastle", "reading", "leicester",
    "southampton", "milton keynes", "aberdeen", "york", "bath", "exeter", "norwich", "coventry",
}
ALIASES = {"united states": US, "usa": US, "us": US, "united kingdom": UK, "uk": UK, "great britain": UK}

# Countries that often appear as the last part of a LinkedIn location (to recognise "clearly elsewhere",
# e.g. "London, Ontario, Canada" is NOT the UK even though it contains "london").
COUNTRIES = {
    "india", "pakistan", "bangladesh", "sri lanka", "nepal", "canada", "australia", "new zealand", "ireland",
    "germany", "france", "spain", "italy", "portugal", "netherlands", "belgium", "switzerland", "austria", "sweden",
    "norway", "denmark", "finland", "poland", "romania", "bulgaria", "greece", "turkey", "türkiye", "ukraine",
    "russia", "czechia", "czech republic", "hungary", "serbia", "croatia", "nigeria", "kenya", "south africa",
    "ghana", "egypt", "morocco", "united arab emirates", "uae", "saudi arabia", "qatar", "israel", "jordan",
    "lebanon", "singapore", "malaysia", "indonesia", "philippines", "vietnam", "thailand", "china", "hong kong",
    "taiwan", "japan", "south korea", "korea", "brazil", "mexico", "argentina", "colombia", "chile", "peru",
    "venezuela", "united states", "united kingdom",
}


def _aliases(target: str) -> set[str]:
    t = target.strip().lower()
    return ALIASES.get(t, {t})


def location_matches(location: str, targets: list[str]) -> bool | None:
    loc = (location or "").strip().lower()
    targets = [t for t in targets if t.strip()]
    if not loc or not targets:
        return None
    wanted: set[str] = set()
    for t in targets:
        wanted |= _aliases(t)
    parts = [p.strip() for p in loc.replace(" area", "").replace("greater ", "").split(",") if p.strip()]
    last = parts[-1] if parts else loc
    if last in wanted:
        return True
    if last in COUNTRIES:
        return False  # the country is named and it is not one of ours
    words = f" {loc} "
    if any(f" {a} " in words or f" {a}," in words or loc.startswith(a) for a in wanted if len(a) > 2):
        return True
    return None  # e.g. a city we don't know - let the AI judge
