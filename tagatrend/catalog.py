"""The trend library: the four notebook terms, more Filipino viral terms, and live listings.

`weekly` and `daily` override the automatic windows (peak month +/- a margin) when a term
needs a hand-picked span, as the notebook did for the original four. `ticker` is the market
symbol; `kind` is slang, meme, fad or news; `live` terms were found rising (tagatrend/discover.py).
"""

CORE = [
    {"slug": "sana_all", "query": "Sana All", "year": 2019,
     "blurb": "“Wish everyone had it”: the envy-joke phrase that exploded in late 2019.",
     "weekly": ("2018-01-01", None), "daily": ("2019-07-01", "2021-06-30")},
    {"slug": "pabebe_girls", "query": "Pabebe Girls", "year": 2015,
     "blurb": "A July 2015 viral clip of teens talking in a babyish “pabebe” voice.",
     "weekly": ("2015-01-01", "2017-12-31"), "daily": ("2015-05-01", "2016-04-30")},
    {"slug": "never_grow_old", "query": "Never Grow Old", "year": 2026,
     "blurb": "A September 2026 spike: sharp rise, one-week peak, fast decay.",
     "weekly": None, "daily": ("2026-07-15", None)},
    {"slug": "fox_silica", "query": "Fox Silica", "year": 2026,
     "blurb": "A one-day July 2026 burst with almost no tail; a test of noise vs. trend.",
     "weekly": None, "daily": ("2026-06-01", None)},
]

EXTRA = [
    {"slug": "jejemon", "query": "Jejemon", "year": 2010,
     "blurb": "The 2010 subculture known for mangled spelling and mixed caps."},
    {"slug": "aldub", "query": "AlDub", "year": 2015,
     "blurb": "Eat Bulaga’s split-screen love team, a 2015 TV-driven phenomenon."},
    {"slug": "pak_ganern", "query": "Pak Ganern", "year": 2016,
     "blurb": "An exclamation of approval that swept 2016 social media."},
    {"slug": "lodi", "query": "Lodi", "year": 2017,
     "blurb": "“Idol” spelled backwards, the face of the 2017 reversal slang wave."},
    {"slug": "petmalu", "query": "Petmalu", "year": 2017,
     "blurb": "“Malupet” (awesome) inverted; rose and fell with Lodi."},
    {"slug": "werpa", "query": "Werpa", "year": 2017,
     "blurb": "“Power” inverted, the third word of the 2017 reversal wave."},
    {"slug": "naol", "query": "Naol", "year": 2020,
     "blurb": "A clipped “sana all” that took over 2020 comment sections."},
    {"slug": "budol", "query": "Budol", "year": 2021,
     "blurb": "Impulse-buy slang that rode the 2020–21 online shopping boom."},
    {"slug": "marites", "query": "Marites", "year": 2021,
     "blurb": "The gossip-monger nickname (“Mare, ano’ng latest?”) that peaked in 2021."},
    {"slug": "dasurv", "query": "Dasurv", "year": 2023,
     "blurb": "“Deserve” in Gen-Z spelling, for wins and karma alike."},
    {"slug": "forda", "query": "Forda", "year": 2022,
     "blurb": "“For the”, as in “forda ferson”: 2022 TikTok gay-lingo crossover."},
    {"slug": "charot", "query": "Charot", "year": 2014,
     "blurb": "A long-running “just kidding” interjection; the evergreen control."},
    {"slug": "what_haffen_vella", "query": "What Haffen Vella", "year": 2025,
     "blurb": "A 2013 TV mispronunciation that resurfaced as a 2025 meme."},
    {"slug": "trentahin", "query": "Trentahin", "year": 2025,
     "blurb": "2025 slang for leaning into the energy of your thirties."},
]

# Added 2026-11-29: more slang, the 2020 lockdown fads and news terms, including ones that fizzled.
MORE = [
    {"slug": "hugot", "query": "Hugot", "year": 2015, "kind": "slang",
     "blurb": "Lines that pull out deep feelings; the 2015–16 hugot-lines craze."},
    {"slug": "edi_wow", "query": "Edi Wow", "year": 2015, "kind": "slang",
     "blurb": "A sarcastic “well, wow” comeback from 2015."},
    {"slug": "omsim", "query": "Omsim", "year": 2017, "kind": "slang",
     "blurb": "“Mismo” (exactly) reversed, another word from the 2017 reversal wave."},
    {"slug": "sakalam", "query": "Sakalam", "year": 2017, "kind": "slang",
     "blurb": "“Malakas” (strong) reversed, from the same 2017 wave."},
    {"slug": "walwal", "query": "Walwal", "year": 2017, "kind": "slang",
     "blurb": "Slang for getting wasted on a night out."},
    {"slug": "mema", "query": "Mema", "year": 2017, "kind": "slang",
     "blurb": "“May masabi lang”: saying something just to say something."},
    {"slug": "shookt", "query": "Shookt", "year": 2017, "kind": "slang",
     "blurb": "“Shocked”, respelled for comment sections."},
    {"slug": "lods", "query": "Lods", "year": 2018, "kind": "slang",
     "blurb": "Short for “lodi” (idol): the clipped form that outlived the reversal wave."},
    {"slug": "mumshie", "query": "Mumshie", "year": 2019, "kind": "slang",
     "blurb": "An affectionate “mom” for friends, big in 2019–20."},
    {"slug": "awit", "query": "Awit", "year": 2019, "kind": "slang",
     "blurb": "A groan of dismay; also the everyday word for “song”, so a meaning test."},
    {"slug": "ghorl", "query": "Ghorl", "year": 2020, "kind": "slang",
     "blurb": "“Girl”, respelled; from 2020 comment sections."},
    {"slug": "sanaol", "query": "Sanaol", "year": 2020, "kind": "slang",
     "blurb": "“Sana all” as one word: the sibling of Sana All and Naol."},
    {"slug": "accla", "query": "Accla", "year": 2021, "kind": "slang",
     "blurb": "Gay-lingo “bakla”, spread on TikTok in 2021–22."},
    {"slug": "lutang", "query": "Lutang", "year": 2021, "kind": "slang",
     "blurb": "“Floating”, spaced out; an older word that turned into a 2021 jab."},
    {"slug": "yarn", "query": "Yarn", "year": 2022, "kind": "slang",
     "blurb": "“Iyan” (that), as in “ganyan ba yarn”; also the knitting word, so a meaning test."},
    {"slug": "ditetch", "query": "Ditetch", "year": 2022, "kind": "slang",
     "blurb": "“Dito” (here), in TikTok spelling."},
    {"slug": "plantita", "query": "Plantita", "year": 2020, "kind": "fad",
     "blurb": "The lockdown plant collector (plantito, plantita): a 2020 hobby boom."},
    {"slug": "dalgona", "query": "Dalgona", "year": 2020, "kind": "fad",
     "blurb": "Whipped coffee in the 2020 lockdown, then Squid Game’s candy in 2021."},
    {"slug": "ube_cheese_pandesal", "query": "Ube Cheese Pandesal", "year": 2020, "kind": "fad",
     "blurb": "The 2020 lockdown bread fad, sold from home kitchens."},
    {"slug": "sushi_bake", "query": "Sushi Bake", "year": 2020, "kind": "fad",
     "blurb": "Another 2020 lockdown food fad from home kitchens."},
    {"slug": "ayuda", "query": "Ayuda", "year": 2020, "kind": "news",
     "blurb": "Government cash aid during the 2020 lockdowns: a news term, not slang."},
    {"slug": "online_sabong", "query": "Online Sabong", "year": 2021, "kind": "news",
     "blurb": "Online cockfight betting: a 2021 boom, then suspended in 2022."},
    {"slug": "kakampink", "query": "Kakampink", "year": 2022, "kind": "news",
     "blurb": "The pink-wearing campaign volunteers of the 2022 election."},
]

# Rising in November 2026 when the rising-searches scan found them. The blurbs come from what
# people searched alongside them (data/processed/<slug>_related.json).
LIVE = [
    {"slug": "esmiringhoy", "query": "Esmiringhoy", "year": 2026, "live": True,
     "blurb": "A November 2026 newcomer, found by the rising-searches scan."},
    {"slug": "peemak", "query": "Peemak", "year": 2026, "live": True,
     "blurb": "A November 2026 newcomer, found by the rising-searches scan."},
    {"slug": "badap", "query": "Badap", "year": 2026, "live": True,
     "blurb": "A November 2026 newcomer, found by the rising-searches scan."},
]

MEMES = {"pabebe_girls", "never_grow_old", "fox_silica", "aldub", "what_haffen_vella"}
TICKERS = {
    "sana_all": "SANA", "pabebe_girls": "PBBE", "never_grow_old": "NGO", "fox_silica": "FOXS",
    "jejemon": "JEJE", "aldub": "ALDB", "pak_ganern": "PAKG", "lodi": "LODI", "petmalu": "PTML",
    "werpa": "WRPA", "naol": "NAOL", "budol": "BUDL", "marites": "MRTS", "dasurv": "DSRV",
    "forda": "FRDA", "charot": "CHRT", "what_haffen_vella": "VELA", "trentahin": "TRNT",
    "hugot": "HUGT", "edi_wow": "EDIW", "omsim": "OMSM", "sakalam": "SKLM", "walwal": "WLWL",
    "mema": "MEMA", "shookt": "SHKT", "lods": "LODS", "mumshie": "MUMS", "awit": "AWIT",
    "ghorl": "GHRL", "sanaol": "SNOL", "accla": "ACCL", "lutang": "LTNG", "yarn": "YARN",
    "ditetch": "DTCH", "plantita": "PLNT", "dalgona": "DLGN", "ube_cheese_pandesal": "UBE",
    "sushi_bake": "SUSH", "ayuda": "AYDA", "online_sabong": "SBNG", "kakampink": "PINK",
    "esmiringhoy": "ESMR", "peemak": "PEEM", "badap": "BDAP",
}

for entry in CORE:
    entry["group"] = "core"
for entry in EXTRA + MORE + LIVE:
    entry["group"] = "extra"

TRENDS = CORE + EXTRA + MORE + LIVE
for entry in TRENDS:
    entry.setdefault("kind", "meme" if entry["slug"] in MEMES else "slang")
    entry.setdefault("live", False)
    entry["ticker"] = TICKERS[entry["slug"]]
BY_SLUG = {entry["slug"]: entry for entry in TRENDS}


# A market symbol for a searched term: up to four letters, the initial and then consonants.
def make_ticker(query):
    letters = [ch for ch in query.upper() if ch.isalpha()]
    if len(letters) <= 4:
        return "".join(letters) or "TERM"
    rest = [ch for ch in letters[1:] if ch not in "AEIOU"]
    return (letters[0] + "".join(rest))[:4] if len(rest) >= 3 else "".join(letters[:4])


# A filesystem-safe slug for a free-text search term.
def slugify(query):
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in query.strip())
    return "_".join(part for part in cleaned.split("_") if part)[:60]
