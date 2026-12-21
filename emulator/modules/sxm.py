import hashlib, io, json, math, os, queue, re, sqlite3, threading, time
import urllib.error, urllib.parse, urllib.request
from datetime import datetime

import handlers as H
from handlers import on

VARIANT = {"VARIANT_DAB": "NO", "VARIANT_ECELL": "NO", "VARIANT_HWTYPE": "B", "VARIANT_MARKET": "NA",
           "VARIANT_MODEL": "VP4", "VARIANT_MODELYEAR": "15", "VARIANT_PRODUCT": "VP4",
           "VARIANT_REVISION": "1", "VARIANT_SDARS": "YES", "VARIANT_TMCPRO": "NO"}


@on("platform", "get_variantinfo")
def platform_variant(dest, args, conn):
    H.B.send("platform", {"get_variantinfo": VARIANT}, conn)


CATS = {"Pop": 1, "Rock": 2, "Hip-Hop/R&B": 3, "Dance/Electronic": 4, "Country": 5,
        "Jazz/Standards": 6, "Classical": 7, "Sports": 8, "Howard Stern": 9, "Comedy": 10,
        "News/Public Radio": 11, "Politics/Issues": 12, "Traffic/Weather": 13, "Ect": 14}

DISCORD_CH = 800

LOCAL_TRAFFIC_CH = {
    # Utah (801-809)
    801: (801, "West Highway T/W", "Traffic/Weather", [("West Highway", "Clear traffic on West Highway")]),
    802: (802, "Airfield T/W", "Traffic/Weather", [("Airfield", "Runway clear, winds NE 8 mph")]),
    803: (803, "Auto Repair T/W", "Traffic/Weather", [("Auto Repair Zone", "Open access near Gas ol' In")]),
    804: (804, "Building Site T/W", "Traffic/Weather", [("Building Site", "Heavy vehicles near site entrance")]),
    805: (805, "Campsite T/W", "Traffic/Weather", [("Campsite", "Dry trails, mild temperatures")]),
    806: (806, "Parking Lot T/W", "Traffic/Weather", [("Parking Lot", "Spaces open, light congestion")]),
    807: (807, "Tourist Area T/W", "Traffic/Weather", [("Tourist Area", "Steady traffic at overlook")]),
    808: (808, "Drift Spots T/W", "Traffic/Weather", [("The brink / hairpins", "Sharp curves — use caution")]),
    809: (809, "Crawl Trails T/W", "Traffic/Weather", [("Mountain / Canyon", "Rough terrain on Crawl Trails")]),
    # West Coast USA (810-815)
    810: (810, "Belasco Highway T/W", "Traffic/Weather", [("Highway 101", "Light congestion near downtown exit")]),
    811: (811, "Belasco Docks T/W", "Traffic/Weather", [("Harbor / Docks", "Container trucks entering pier lane")]),
    812: (812, "Belasco Raceway T/W", "Traffic/Weather", [("Speedway", "Track open — expect paddock traffic")]),
    813: (813, "Chinatown T/W", "Traffic/Weather", [("Downtown", "Busy intersections along Grant Ave")]),
    814: (814, "Refinery T/W", "Traffic/Weather", [("Industrial Loop", "Slow-moving freight vehicles")]),
    815: (815, "Spearleaf T/W", "Traffic/Weather", [("Spearleaf Island", "Bridge clear, light coastal breeze")]),
    # East Coast USA (816-819)
    816: (816, "Firwood Main T/W", "Traffic/Weather", [("Firwood Town", "Clear along Main St")]),
    817: (817, "Firwood Hwy T/W", "Traffic/Weather", [("Route 1", "Moderate traffic near sawmill")]),
    818: (818, "Firwood Wharf T/W", "Traffic/Weather", [("Harbor Road", "Coastal fog clearing")]),
    819: (819, "Sawmill T/W", "Traffic/Weather", [("Lumberyard", "Logging trucks on gravel spur")]),
    # Johnson Valley (820-822)
    820: (820, "JV Highway T/W", "Traffic/Weather", [("Camp Rock Rd", "Clear, gusty desert crosswinds")]),
    821: (821, "JV Lakebed T/W", "Traffic/Weather", [("Dry Lakebed", "Dust advisory near trailheads")]),
    822: (822, "JV Dunes T/W", "Traffic/Weather", [("Baja Trail", "Soft sand and off-road traffic")]),
    # Jungle Rock Island (823-825)
    823: (823, "Jungle Port T/W", "Traffic/Weather", [("Island Port", "Clear, humid tropical breeze")]),
    824: (824, "Jungle Airfield T/W", "Traffic/Weather", [("Airstrip", "Runway clear, winds E 10 mph")]),
    825: (825, "Observatory T/W", "Traffic/Weather", [("Summit Rd", "Narrow climb, wet pavement")]),
    # Small Island (826-827)
    826: (826, "Small Island Pier T/W", "Traffic/Weather", [("Cove Rd", "Clear coastal loop")]),
    827: (827, "Small Island Hwy T/W", "Traffic/Weather", [("Bluff Hwy", "Light traffic, clear visibility")]),
    # Hirochi Raceway (828-830)
    828: (828, "Hirochi Paddock T/W", "Traffic/Weather", [("Pit Lane", "Track day active — 15 mph paddock")]),
    829: (829, "Hirochi Straight T/W", "Traffic/Weather", [("Main Straight", "Dry asphalt, 72F track temp")]),
    830: (830, "Hirochi Figure 8 T/W", "Traffic/Weather", [("Oval / Figure 8", "Caution at crossover")]),
    # Industrial Site (831-833)
    831: (831, "Port Auth T/W", "Traffic/Weather", [("Industrial Loop", "Heavy crane activity near Gate 2")]),
    832: (832, "Dockyard T/W", "Traffic/Weather", [("Freight Way", "Slow trucks on pier approach")]),
    833: (833, "Shipyard T/W", "Traffic/Weather", [("Container Yard", "Clear perimeter road")]),
    # Derby Arenas (834-835)
    834: (834, "Derby Arena T/W", "Traffic/Weather", [("Fairgrounds", "Event traffic near main gate")]),
    835: (835, "Mud Pit T/W", "Traffic/Weather", [("Rodeo Pkwy", "Mud tracked onto outer lane")]),
    # Cliff (836-837)
    836: (836, "Cliffside T/W", "Traffic/Weather", [("Cliffside Dr", "Steep drop-off — use caution")]),
    837: (837, "Gulf Overlook T/W", "Traffic/Weather", [("Scenic Blvd", "Clear skies, coastal wind")]),
    # Italy (838-842)
    838: (838, "Norte T/W", "Traffic/Weather", [("Via Roma", "Light city traffic in Norte")]),
    839: (839, "Citta Vecchia T/W", "Traffic/Weather", [("Corso Italia", "Narrow cobblestone streets")]),
    840: (840, "Castelletto T/W", "Traffic/Weather", [("Strada Statale", "Mountain pass clear")]),
    841: (841, "Fastello T/W", "Traffic/Weather", [("Via Napoli", "Autostrada moving smoothly")]),
    842: (842, "Conca Azzurra T/W", "Traffic/Weather", [("Lungomare", "Coastal traffic near marina")]),
    # ETK Driver Experience Center (843-845)
    843: (843, "ETK Center T/W", "Traffic/Weather", [("Rennbahnstr", "Clear, damp forest curves")]),
    844: (844, "Eifel Pass T/W", "Traffic/Weather", [("Hauptstr", "Light mist in valley")]),
    845: (845, "Nurburg Ring T/W", "Traffic/Weather", [("Ringstrasse", "Touristenfahrten open")]),
    # North Cascades (846-848)
    846: (846, "Cascades Pass T/W", "Traffic/Weather", [("Mountain Pass", "Cold, clear alpine air")]),
    847: (847, "Suiattle Valley T/W", "Traffic/Weather", [("River Rd", "Light snow flurries possible")]),
    848: (848, "Timberline T/W", "Traffic/Weather", [("Alpine Way", "Watch for slick shaded corners")]),
    # Automation Test Track (849-850)
    849: (849, "Kiwi Track T/W", "Traffic/Weather", [("Proving Grounds", "Clear test track surface")]),
    850: (850, "South Loop T/W", "Traffic/Weather", [("Handling Course", "Breezy, dry pavement")]),
    # Gridmap v2 & Smallgrid (851-854)
    851: (851, "Grid Central T/W", "Traffic/Weather", [("Test Grid Way", "All zones open")]),
    852: (852, "Grid Offroad T/W", "Traffic/Weather", [("Suspension Blvd", "Obstacle course clear")]),
    853: (853, "Grid City T/W", "Traffic/Weather", [("Highspeed Loop", "Clear visibility")]),
    854: (854, "SmallGrid T/W", "Traffic/Weather", [("Origin Plaza", "Calibration pad open")]),
}

LOCAL_TRAFFIC_SHORT = {
    801: "West Hwy", 802: "Airfld", 803: "AutoRep", 804: "BldgSite",
    805: "Campsite", 806: "Parking", 807: "Tourist", 808: "Drifts", 809: "Crawls",
    810: "BelHwy", 811: "BelDock", 812: "BelTrack", 813: "ChinTwn", 814: "Refnry", 815: "Sprleaf",
    816: "Firwood", 817: "FirHwy", 818: "FirWharf", 819: "Sawmill",
    820: "JV Hwy", 821: "Lakebed", 822: "JV Dune",
    823: "JglPort", 824: "JglAir", 825: "Obsrvty",
    826: "SmPier", 827: "SmHwy",
    828: "HirPit", 829: "HirStrt", 830: "Fig8",
    831: "PortAuth", 832: "Dockyrd", 833: "Shipyrd",
    834: "DerbyAr", 835: "MudPit",
    836: "CliffDr", 837: "GulfOv",
    838: "Norte", 839: "CittaVc", 840: "Castel", 841: "Fastllo", 842: "ConcaAz",
    843: "ETK Ctr", 844: "Eifel", 845: "NurbRng",
    846: "CascPas", 847: "Suiatle", 848: "Tmbrln",
    849: "KiwiTrk", 850: "SthLoop",
    851: "GridCtr", 852: "GridOff", 853: "GridCty", 854: "SmGrid",
}

LINEUP = [
    (1, "SiriusXM Preview", "Pop", [("SiriusXM", "Channel Guide"), ("SiriusXM", "Free Preview Weekend")]),
    (2, "SiriusXM Hits 1", "Pop", [("Taylor Swift", "Blank Space"), ("Mark Ronson", "Uptown Funk"),
                                   ("Ed Sheeran", "Thinking Out Loud"), ("Maroon 5", "Sugar")]),
    (3, "Venus", "Pop", [("Jason Derulo", "Want To Want Me"), ("Rihanna", "FourFiveSeconds"), ("Ariana Grande", "One Last Time")]),
    (5, "'50s on 5", "Pop", [("Elvis Presley", "Jailhouse Rock"), ("Buddy Holly", "Peggy Sue"), ("Chuck Berry", "Johnny B. Goode")]),
    (6, "'60s on 6", "Pop", [("The Beatles", "Help!"), ("The Supremes", "Stop! In The Name Of Love"), ("The Beach Boys", "Good Vibrations")]),
    (7, "'70s on 7", "Pop", [("Fleetwood Mac", "Dreams"), ("ABBA", "Dancing Queen"), ("Elton John", "Tiny Dancer")]),
    (8, "'80s on 8", "Pop", [("Michael Jackson", "Billie Jean"), ("a-ha", "Take On Me"),
                             ("Madonna", "Like A Virgin"), ("Duran Duran", "Hungry Like The Wolf")]),
    (9, "'90s on 9", "Pop", [("Nirvana", "Smells Like Teen Spirit"), ("TLC", "Waterfalls"), ("Spice Girls", "Wannabe")]),
    (10, "Pop2K", "Pop", [("OutKast", "Hey Ya!"), ("Britney Spears", "Toxic"), ("Kelly Clarkson", "Since U Been Gone")]),
    (15, "The Pulse", "Pop", [("Coldplay", "Viva La Vida"), ("Adele", "Rolling In The Deep"), ("OneRepublic", "Counting Stars")]),
    (16, "The Blend", "Pop", [("Train", "Hey, Soul Sister"), ("Sara Bareilles", "Love Song"), ("Phil Collins", "Easy Lover")]),
    (20, "Elvis Radio", "Rock", [("Elvis Presley", "Suspicious Minds"), ("Elvis Presley", "Burning Love"), ("Elvis Presley", "Hound Dog")]),
    (24, "Radio Margaritaville", "Rock", [("Jimmy Buffett", "Margaritaville"), ("Kenny Chesney", "No Shoes, No Shirt, No Problems")]),
    (25, "Classic Rewind", "Rock", [("Bon Jovi", "Livin' On A Prayer"), ("Def Leppard", "Pour Some Sugar On Me"), ("Journey", "Separate Ways")]),
    (26, "Classic Vinyl", "Rock", [("Led Zeppelin", "Black Dog"), ("The Who", "Baba O'Riley"), ("Lynyrd Skynyrd", "Free Bird")]),
    (27, "Deep Tracks", "Rock", [("Pink Floyd", "Echoes"), ("The Allman Brothers Band", "Whipping Post"), ("Neil Young", "Cortez The Killer")]),
    (32, "The Bridge", "Rock", [("James Taylor", "Fire And Rain"), ("Eagles", "Peaceful Easy Feeling"), ("Jackson Browne", "Running On Empty")]),
    (34, "Lithium", "Rock", [("Pearl Jam", "Alive"), ("Soundgarden", "Black Hole Sun"), ("Stone Temple Pilots", "Plush")]),
    (36, "Alt Nation", "Rock", [("Imagine Dragons", "Shots"), ("Walk The Moon", "Shut Up And Dance"), ("Twenty One Pilots", "Tear In My Heart")]),
    (37, "Octane", "Rock", [("Shinedown", "Cut The Cord"), ("Disturbed", "The Vengeful One"), ("Breaking Benjamin", "Failure")]),
    (39, "Hair Nation", "Rock", [("Motley Crue", "Dr. Feelgood"), ("Poison", "Talk Dirty To Me"), ("Whitesnake", "Here I Go Again")]),
    (40, "Liquid Metal", "Rock", [("Metallica", "Master Of Puppets"), ("Slayer", "Raining Blood"), ("Pantera", "Walk")]),
    (44, "Hip-Hop Nation", "Hip-Hop/R&B", [("Drake", "Energy"), ("Kendrick Lamar", "King Kunta"), ("Big Sean", "Blessings")]),
    (45, "Shade 45", "Hip-Hop/R&B", [("Eminem", "Lose Yourself"), ("50 Cent", "In Da Club"), ("Dr. Dre", "Still D.R.E.")]),
    (46, "The Heat", "Hip-Hop/R&B", [("The Weeknd", "Earned It"), ("Chris Brown", "Ayo"), ("Usher", "I Don't Mind")]),
    (48, "Heart & Soul", "Hip-Hop/R&B", [("Alicia Keys", "No One"), ("John Legend", "All Of Me"), ("Mary J. Blige", "Be Without You")]),
    (51, "BPM", "Dance/Electronic", [("Calvin Harris", "Summer"), ("David Guetta", "Titanium"), ("Avicii", "Wake Me Up")]),
    (52, "Electric Area", "Dance/Electronic", [("Hardwell", "Spaceman"), ("Tiesto", "Red Lights"), ("Armin van Buuren", "Ping Pong")]),
    (56, "The Highway", "Country", [("Luke Bryan", "Kick The Dust Up"), ("Florida Georgia Line", "Sun Daze"),
                                    ("Carrie Underwood", "Smoke Break"), ("Sam Hunt", "Take Your Time")]),
    (58, "Prime Country", "Country", [("George Strait", "Check Yes Or No"), ("Alan Jackson", "Chattahoochee"), ("Brooks & Dunn", "Neon Moon")]),
    (59, "Willie's Roadhouse", "Country", [("Willie Nelson", "On The Road Again"), ("Patsy Cline", "Crazy"), ("Merle Haggard", "Mama Tried")]),
    (60, "Outlaw Country", "Country", [("Johnny Cash", "Folsom Prison Blues"), ("Waylon Jennings", "Luckenbach, Texas"), ("Steve Earle", "Copperhead Road")]),
    (67, "Real Jazz", "Jazz/Standards", [("Miles Davis", "So What"), ("John Coltrane", "Naima"), ("Dave Brubeck", "Take Five")]),
    (71, "Siriusly Sinatra", "Jazz/Standards", [("Frank Sinatra", "Fly Me To The Moon"), ("Tony Bennett", "The Way You Look Tonight"), ("Dean Martin", "That's Amore")]),
    (76, "Symphony Hall", "Classical", [("Beethoven", "Symphony No. 5"), ("Mozart", "Eine kleine Nachtmusik"), ("Dvorak", "New World Symphony")]),
    (80, "ESPN Radio", "Sports", [("Mike & Mike", "NFL Week 6 Preview"), ("SportsCenter", "Top Headlines")]),
    (83, "FOX Sports Radio", "Sports", [("The Herd", "Playoff Picture"), ("Fox Sports Update", "Scores And Highlights")]),
    (88, "SiriusXM NFL Radio", "Sports", [("Movin' The Chains", "Week 6 Breakdown"), ("Opening Drive", "Injury Report")]),
    (89, "MLB Network Radio", "Sports", [("Inside Pitch", "ALCS Game 3"), ("Power Alley", "Postseason Talk")]),
    (94, "Comedy Greats", "Comedy", [("George Carlin", "Stuff"), ("Richard Pryor", "Live On The Sunset Strip")]),
    (96, "Laugh USA", "Comedy", [("Jim Gaffigan", "Hot Pockets"), ("Brian Regan", "Stupid In School")]),
    (99, "Raw Dog Comedy", "Comedy", [("Louis C.K.", "Hilarious"), ("Bill Burr", "Why Do I Do This?")]),
    (100, "Howard 100", "Howard Stern", [("The Howard Stern Show", "Live"), ("Howard 100 News", "Wrap-Up")]),
    (101, "Howard 101", "Howard Stern", [("Howard Stern Show", "Replay"), ("Bad Boy Hour", "Special")]),
    (114, "FOX News Channel", "News/Public Radio", [("FOX News", "America's Newsroom"), ("FOX News", "The Five")]),
    (116, "CNN", "News/Public Radio", [("CNN", "Newsroom"), ("CNN", "The Situation Room")]),
    (124, "POTUS", "Politics/Issues", [("POTUS", "Morning Briefing"), ("POTUS", "Campaign 2016")]),
    (134, "Chicago Traffic/Weather", "Traffic/Weather", [("Traffic & Weather", "Chicago Area Report")]),
    (136, "Detroit Traffic/Weather", "Traffic/Weather", [("Traffic & Weather", "Detroit Area Report")]),
    (138, "New York Traffic/Weather", "Traffic/Weather", [("Traffic & Weather", "New York Area Report")]),
    (DISCORD_CH, "Discord", "Ect", [("Join the Community", "discord.gg/X66nKtjwpW")]),
    *LOCAL_TRAFFIC_CH.values(),
]
CH = {c[0]: c for c in LINEUP}
NUMS = [c[0] for c in LINEUP]
STATIC_CAT = {c[0]: c[2] for c in LINEUP}
STATIC_SONGS = {c[0]: c[3] for c in LINEUP}
STATIC_NAME = {c[0]: c[1] for c in LINEUP}

_persisted_xm = H.B.PERSIST.get("XMFavorites", {}) if H.B is not None else {}
_saved_favs = _persisted_xm.get("allFavorites", [])
_max_fav_id = max([f.get("id", 0) for f in _saved_favs], default=0)

XM = {"channel": DISCORD_CH, "previous": 8,
      "presets": [41, 37, 34, 27, 10, DISCORD_CH, 45, 50, 46, 49, 153, 6],
      "skipped": [], "favorites": _saved_favs, "fav_id": _max_fav_id, "market": 0, "jump_from": None}


def _save_persist_favorites():
    if "XMFavorites" not in H.B.PERSIST:
        H.B.PERSIST["XMFavorites"] = {}
    H.B.PERSIST["XMFavorites"]["allFavorites"] = XM["favorites"]
    try:
        with open(H.B.PERSIST_FILE, "w", encoding="utf-8") as f:
            json.dump(H.B.PERSIST, f, indent=1)
    except Exception as e:
        _log(f"failed to save favs: {e}")


def favorites_publish():
    xm_set("XMFavorites", "allFavorites", XM["favorites"])
    active = []
    for n in NUMS:
        artist, title = now_playing(n)
        for f in XM["favorites"]:
            if (f["favoriteType"] == "song" and f["song"] == title) or (f["favoriteType"] == "artist" and f["artist"] == artist):
                active.append({"channel": n, "artist": artist, "song": title,
                               "isActiveArtist": f["favoriteType"] == "artist", "isActiveSong": f["favoriteType"] == "song"})
                break
    xm_set("XMFavorites", "activeFavorites", active)
    publish_current()
    _save_persist_favorites()


def _add_favorite(kind, args):
    num = int(args.get("newFavorite", XM["channel"]))
    artist, title = now_playing(num if num in CH else XM["channel"])
    if _xmp_fault() or not (title if kind == "song" else artist):
        return
    if not any(f["favoriteType"] == kind and f["song" if kind == "song" else "artist"] == (title if kind == "song" else artist)
               for f in XM["favorites"]):
        XM["fav_id"] += 1
        XM["favorites"].append({"id": XM["fav_id"], "favoriteType": kind, "artist": artist,
                                "song": title if kind == "song" else ""})
    favorites_publish()


@on("XMFavorites", "setFavoriteSong")
def fav_song(dest, args, conn):
    _add_favorite("song", args)


@on("XMFavorites", "setFavoriteArtist")
def fav_artist(dest, args, conn):
    _add_favorite("artist", args)


@on("XMFavorites", "getProperties")
def fav_get_properties(dest, args, conn):
    active = []
    for n in NUMS:
        artist, title = now_playing(n)
        for f in XM["favorites"]:
            if (f["favoriteType"] == "song" and f["song"] == title) or (f["favoriteType"] == "artist" and f["artist"] == artist):
                active.append({"channel": n, "artist": artist, "song": title,
                               "isActiveArtist": f["favoriteType"] == "artist", "isActiveSong": f["favoriteType"] == "song"})
                break
    H.B.send("XMFavorites", {
        "getProperties": {
            "allFavorites": XM["favorites"],
            "activeFavorites": active,
            "favAllowed": {"isArtistAllowed": True, "isSongAllowed": True}
        }
    }, conn)


@on("XMFavorites", "Subscribe")
def fav_subscribe(dest, args, conn):
    favorites_publish()


@on("XMFavorites", "removeFavorite")
def fav_remove(dest, args, conn):
    XM["favorites"] = [f for f in XM["favorites"] if f["id"] != int(args.get("id", 0))]
    favorites_publish()


@on("XMFavorites", "removeAllFavorites")
def fav_remove_all(dest, args, conn):
    XM["favorites"] = []
    favorites_publish()


ESN = "0R7X9C2KQ4"


XMP_ON = os.environ.get("XMPLAYLIST", "1") != "0"
XMP_DEBUG = os.environ.get("XMP_DEBUG") == "1"
XMP_BASE = "https://xmplaylist.com/api"
XMP_UA = "sxm-hmi-emulator/1.0"
XMP_FEED_EVERY = 90
XMP_FEED_PAGES = 1
XMP_STATION_REFRESH = 6 * 3600
XMP_MAX_AGE = 30 * 60
XMP_FAULT_AFTER = 5 * 60
XMP_FAULT = ("xmplaylist.com api fault", "contact olithebest12")
ART_AS_LOGO = True

LIVE = {}
STN_IMG = {}
_DEEPLINK = {}
_BY_DEEPLINK = {}
_LINEUP_LIVE = False
_XMP_INIT_OK = False
_XMP_STATE = {"ok_at": 0.0}
_XMP_WAKE = threading.Event()
_ART = {"ver": 0}
_ART_Q = queue.PriorityQueue()
_ART_SEEN = set()
_ART_N = [0]

_PAGE_HOSTS = ("open.spotify.com", "music.apple.com", "itunes.apple.com", "www.youtube.com", "youtube.com",
               "music.youtube.com", "www.deezer.com", "deezer.com", "tidal.com", "listen.tidal.com", "pandora.com",
               "www.pandora.com", "www.amazon.com", "music.amazon.com", "soundcloud.com", "www.qobuz.com")
_IMG_KEY = re.compile(r"image|img|artwork|album_?art|cover|thumb|icon|logo|pic|small|medium|large", re.I)


def _log(msg):
    try:
        H.B.log("xm", msg)
    except Exception:
        pass
    print(f"[xmplaylist] {msg}", flush=True)


def _xmp_get(path_or_url):
    url = path_or_url if path_or_url.startswith("http") else XMP_BASE + path_or_url
    if urllib.parse.urlparse(url).hostname not in ("xmplaylist.com", "www.xmplaylist.com"):
        raise ValueError(f"refusing foreign url {url}")
    req = urllib.request.Request(url, headers={"User-Agent": XMP_UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def _results(data):
    if isinstance(data, dict):
        r = data.get("results", [])
        return r if isinstance(r, list) else []
    return data if isinstance(data, list) else []


def _find_image(o, hit=False):
    if isinstance(o, str):
        if hit and o.startswith(("http://", "https://")) and urllib.parse.urlparse(o).hostname not in _PAGE_HOSTS:
            return o
        return None
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("links", "link", "channel"):
                continue
            r = _find_image(v, hit or bool(_IMG_KEY.search(str(k))))
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = _find_image(v, hit)
            if r:
                return r
    return None


GENRE_CAT = {"pop": "Pop", "rock": "Rock", "hiphop": "Hip-Hop/R&B", "dance": "Dance/Electronic",
             "country": "Country", "jazz": "Jazz/Standards", "comedy": "Comedy"}


def _cat(name):
    slug = name.strip().lower()
    if slug in GENRE_CAT:
        return GENRE_CAT[slug]
    new = " ".join(w.capitalize() for w in slug.replace("-", " ").split()) or "Other"
    if new not in CATS:
        CATS[new] = max(CATS.values()) + 1
    return new


def _station_category(s, n):
    for k in ("genre", "category", "categories", "genres"):
        v = s.get(k)
        if isinstance(v, list) and v:
            v = v[0]
        if isinstance(v, dict):
            v = v.get("name") or v.get("title")
        if isinstance(v, str) and v.strip():
            return _cat(v.strip())
    return _cat(STATIC_CAT.get(n) or "Other")


ART_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sdars", "channelart")
XMP_ART_DIR = os.path.join(ART_DIR, "xmp")


def _cached_image(url, prio=1):
    if not url or not XMP_ON:
        return None
    h = hashlib.sha1(url.encode()).hexdigest()[:16]
    for ext in (".png", ".jpg"):
        p = os.path.join(XMP_ART_DIR, h + ext)
        if os.path.exists(p):
            return p
    if url not in _ART_SEEN and len(_ART_SEEN) < 20000:
        _ART_SEEN.add(url)
        _ART_N[0] += 1
        _ART_Q.put((prio, _ART_N[0], url))
    return None


def _art_worker():
    os.makedirs(XMP_ART_DIR, exist_ok=True)
    try:
        import PIL.Image
        have_pil = True
    except ImportError:
        have_pil = False
        _log("pillow missing, webp skipped")
    while True:
        _, _, url = _ART_Q.get()
        if not have_pil and urllib.parse.urlparse(url).path.lower().endswith(".webp"):
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": XMP_UA})
            with urllib.request.urlopen(req, timeout=10) as r:
                ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                data = r.read(8_000_000)
            if not ctype.startswith("image/"):
                raise ValueError(f"not an image ({ctype})")
            h = hashlib.sha1(url.encode()).hexdigest()[:16]
            if ctype in ("image/jpeg", "image/jpg"):
                path = os.path.join(XMP_ART_DIR, h + ".jpg")
            else:
                path = os.path.join(XMP_ART_DIR, h + ".png")
                if ctype != "image/png":
                    from PIL import Image
                    buf = io.BytesIO()
                    Image.open(io.BytesIO(data)).convert("RGBA").save(buf, "PNG")
                    data = buf.getvalue()
            tmp = path + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
            _ART["ver"] += 1
        except Exception as e:
            _log(f"art error {e!r}")
        time.sleep(0.05)


def _local_url(path):
    return "file:///" + path.replace("\\", "/")


def _set_lineup(ch, deeplinks, imgs):
    global CH, NUMS, _LINEUP_LIVE, _DEEPLINK, _BY_DEEPLINK
    CH, NUMS = ch, sorted(ch)
    _DEEPLINK = deeplinks
    _BY_DEEPLINK = {d.lower(): n for n, d in deeplinks.items()}
    STN_IMG.clear()
    STN_IMG.update(imgs)
    _LINEUP_LIVE = True
    XM["skipped"] = [n for n in XM["skipped"] if n in CH]
    XM["presets"] = [n if n in CH else 0 for n in XM["presets"]]
    if XM["channel"] not in CH:
        XM["channel"] = 2 if 2 in CH else NUMS[0]
    if XM["previous"] not in CH:
        XM["previous"] = XM["channel"]


def _apply_lineup(ch, deeplinks, imgs):
    _set_lineup(ch, deeplinks, imgs)
    xm_set("XMApp", "availableChannelList", NUMS)
    xm_set("XMApp", "skippedChannelList", XM["skipped"])
    xm_set("XMPresets", "localXMPresetList", presets_payload())
    publish_lineup()
    publish_current()


def _xmp_refresh_stations(publish=True):
    data = _xmp_get("/station")
    items = list(_results(data))
    for _ in range(4):
        nxt = data.get("next") if isinstance(data, dict) else None
        if not nxt:
            break
        data = _xmp_get(nxt)
        items += _results(data)
    if XMP_DEBUG and items:
        _log(f"station keys: {sorted(items[0])}")
    ch, deeplinks, imgs = {}, {}, {}
    for s in items:
        if not isinstance(s, dict):
            continue
        try:
            n = int(s.get("number"))
        except (TypeError, ValueError):
            continue
        if n in ch:
            continue
        name = str(s.get("name") or "").strip() or f"Channel {n}"
        ch[n] = (n, name, _station_category(s, n), STATIC_SONGS.get(n, []))
        dl = str(s.get("deeplink") or "").strip()
        if dl:
            deeplinks[n] = dl
        img = s.get("imageUrl") or _find_image(s)
        if img:
            imgs[n] = img

    ch[DISCORD_CH] = (DISCORD_CH, "Discord", "Ect", [("Join the Community", "discord.gg/X66nKtjwpW")])
    SHORT[DISCORD_CH] = "Disco."
    ch.update(LOCAL_TRAFFIC_CH)
    SHORT.update(LOCAL_TRAFFIC_SHORT)

    if not ch:
        raise ValueError("empty station list")
    (_apply_lineup if publish else _set_lineup)(ch, deeplinks, imgs)
    _log(f"lineup synced: {len(ch)} chans")


def _track_art(item):
    sp = item.get("spotify")
    if isinstance(sp, dict):
        for k in ("albumImageMedium", "albumImageLarge", "albumImageSmall"):
            if isinstance(sp.get(k), str) and sp[k].startswith("http"):
                return sp[k]
    return _find_image(item.get("track"))


def _parse_item(item):
    t = item.get("track")
    if not isinstance(t, dict):
        return None
    title = str(t.get("title") or "").strip()
    if not title:
        return None
    a = t.get("artists")
    if isinstance(a, list):
        artist = ", ".join(str(x.get("name") if isinstance(x, dict) else x) for x in a)
    elif isinstance(a, str):
        artist = a
    else:
        artist = str(t.get("artist") or "")
    art = _track_art(item)
    try:
        played = datetime.fromisoformat(str(item.get("timestamp")).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        played = time.time()
    return artist.strip(), title, art, played


def _item_channel(item):
    c = item.get("channel")
    n = dl = None
    if isinstance(c, dict):
        n, dl = c.get("number"), c.get("deeplink")
    elif isinstance(c, str):
        dl = c
    dl = dl or item.get("channelId") or item.get("channel_id")
    try:
        return int(n)
    except (TypeError, ValueError):
        return _BY_DEEPLINK.get(str(dl).lower()) if dl else None


def _store(num, parsed):
    artist, title, art, played = parsed
    old = LIVE.get(num)
    if old and old[3] > played:
        return
    LIVE[num] = (artist, title, art, played, time.time())
    if art:
        _cached_image(art, prio=0)


def _xmp_refresh_feed():
    url, seen = "/feed", 0
    for _ in range(XMP_FEED_PAGES):
        data = _xmp_get(url)
        items = [i for i in _results(data) if isinstance(i, dict)]
        for item in sorted(items, key=lambda i: str(i.get("timestamp") or ""), reverse=True):
            n, p = _item_channel(item), _parse_item(item)
            if n in CH and p:
                _store(n, p)
                seen += 1
        url = data.get("next") if isinstance(data, dict) else None
        if not url:
            break
    if not seen:
        raise ValueError("empty feed")
    _XMP_STATE["ok_at"] = time.time()


def _xmp_fault():
    return XMP_ON and (not _LINEUP_LIVE or time.time() - _XMP_STATE["ok_at"] > XMP_FAULT_AFTER)


def _xmp_refresh_station(num):
    dl = _DEEPLINK.get(num)
    if not dl:
        return
    data = _xmp_get("/station/" + urllib.parse.quote(dl))
    items = sorted((i for i in _results(data) if isinstance(i, dict)),
                   key=lambda i: str(i.get("timestamp") or ""), reverse=True)
    for item in items:
        p = _parse_item(item)
        if p:
            _store(num, p)
            return


def _xmp_poller():
    next_feed = next_stations = backoff = 0
    if _XMP_INIT_OK:
        next_stations, next_feed = time.time() + XMP_STATION_REFRESH, time.time() + XMP_FEED_EVERY
    last_station_poll = {}
    while True:
        _XMP_WAKE.wait(5)
        _XMP_WAKE.clear()
        now = time.time()
        if now < backoff:
            continue
        try:
            if now >= next_stations:
                _xmp_refresh_stations()
                next_stations = now + XMP_STATION_REFRESH
            if now >= next_feed:
                _xmp_refresh_feed()
                next_feed = now + XMP_FEED_EVERY
            cur = XM["channel"]
            e = LIVE.get(cur)
            if (cur in _DEEPLINK and (not e or now - e[4] > XMP_FEED_EVERY)
                    and now - last_station_poll.get(cur, 0) > XMP_FEED_EVERY):
                last_station_poll[cur] = now
                _xmp_refresh_station(cur)
        except urllib.error.HTTPError as e:
            backoff = now + (180 if e.code == 429 else 60)
        except Exception:
            backoff = now + 60


def now_playing(num):
    if num == DISCORD_CH:
        return "Join the Community", "discord.gg/X66nKtjwpW"
    if num in LOCAL_TRAFFIC_CH:
        return LOCAL_TRAFFIC_CH[num][3][0]
    if _xmp_fault():
        return XMP_FAULT
    e = LIVE.get(num)
    if e and time.time() - e[3] < XMP_MAX_AGE:
        return e[0], e[1]
    songs = CH[num][3] if num in CH else []
    if songs and not _LINEUP_LIVE:
        length = 170 + (num * 37) % 100
        return songs[(int(time.time()) + num * 53) // length % len(songs)]
    return "", ""


def album_art(num):
    if num == DISCORD_CH:
        discord_art_path = os.path.join(ART_DIR, "discord.png")
        if os.path.exists(discord_art_path):
            return discord_art_path
    if num in LOCAL_TRAFFIC_CH:
        return None
    if _xmp_fault():
        return None
    e = LIVE.get(num)
    if e and e[2] and time.time() - e[3] < XMP_MAX_AGE:
        return _cached_image(e[2], prio=0)
    return None


SHORT = {1: "Preview", 2: "Hits 1", 3: "Venus", 5: "50s on 5", 6: "60s on 6", 7: "70s on 7", 8: "80s on 8",
         9: "90s on 9", 10: "Pop2K", 15: "Pulse", 16: "Blend", 20: "Elvis", 24: "Margvlle", 25: "Rewind",
         26: "Vinyl", 27: "DeepTrks", 32: "Bridge", 34: "Lithium", 36: "AltNation", 37: "Octane", 39: "HairNatn",
         40: "LiqMetal", 44: "HipHopNtn", 45: "Shade 45", 46: "The Heat", 48: "HrtSoul", 51: "BPM", 52: "Electric",
         56: "Highway", 58: "PrimeCtry", 59: "Willie's", 60: "Outlaw", 67: "RealJazz", 71: "Sinatra",
         76: "Symphony", 80: "ESPN", 83: "FOXSports", 88: "NFL", 89: "MLB", 94: "ComedyGr", 96: "LaughUSA",
         99: "Raw Dog", 100: "Howard100", 101: "Howard101", 114: "FOX News", 116: "CNN", 124: "POTUS",
         134: "CHI T/W", 136: "DET T/W", 138: "NYC T/W", DISCORD_CH: "Disco.", **LOCAL_TRAFFIC_SHORT}


LOGO_SID = {1: 1, 2: 13, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 30, 15: 26, 16: 155, 20: 18, 24: 91, 25: 49, 26: 46,
            27: 40, 32: 25, 34: 54, 36: 34, 37: 48, 39: 41, 40: 42, 44: 65, 45: 66, 46: 67, 48: 62, 51: 81, 52: 80,
            56: 16, 58: 17, 59: 10, 60: 12, 67: 70, 71: 73, 76: 110, 80: 140, 83: 142, 88: 55, 89: 175, 96: 151,
            99: 150, 100: 33, 101: 36, 114: 122, 116: 134, 124: 130, 134: 148, 136: 148, 138: 148}


def _logo_files():
    try:
        db = sqlite3.connect(os.path.join(ART_DIR, "channelart.db"))
        rows = db.execute("select source, imageId from image_assoc where srcType=0 and imageType=0").fetchall()
        db.close()
    except sqlite3.Error:
        return {}
    files = {sid: os.path.join(ART_DIR, f"I{img:05d}T00.png") for sid, img in rows}
    return {sid: f for sid, f in files.items() if os.path.exists(f)}


LOGOS = _logo_files()


def logo_url(num):
    if num == DISCORD_CH:
        discord_logo_path = os.path.join(ART_DIR, "discord.png")
        if os.path.exists(discord_logo_path):
            return _local_url(discord_logo_path)
    if num in LOCAL_TRAFFIC_CH:
        f = LOGOS.get(148)
        return _local_url(f) if f else "channelart/none.png"
    stock = LOGOS.get(LOGO_SID.get(num)) if (not _LINEUP_LIVE or CH[num][1] == STATIC_NAME.get(num)) else None
    f = _cached_image(STN_IMG.get(num)) or stock
    return _local_url(f) if f else "channelart/none.png"


def _short(num):
    name = CH[num][1]
    if not _LINEUP_LIVE or name == STATIC_NAME.get(num):
        s = SHORT.get(num)
        if s:
            return s
    return name.replace("SiriusXM ", "")[:9]


def station(num, full=False):
    n, name, cat, _ = CH[num]
    artist, title = now_playing(n)
    favs = XM["favorites"]
    art = album_art(n)
    st = {"channelID": n, "sid": 1000 + n, "channelName": name, "shortName": _short(n), "catName": cat,
          "catNum": CATS[cat], "artist": artist, "program": title, "isSubscribed": True,
          "isSongFavorite": bool(title) and any(f["favoriteType"] == "song" and f["song"] == title for f in favs),
          "isArtistFavorite": bool(artist) and any(f["favoriteType"] == "artist" and f["artist"] == artist for f in favs),
          "logoLocation": _local_url(art) if (art and ART_AS_LOGO and n == XM["channel"]) else logo_url(n),
          "albumArt": _local_url(art) if art else ""}
    if full:
        st["info"] = ""
        st["presetNum"] = XM["presets"].index(n) if n in XM["presets"] else 255
    return st


def xm_set(module, key, value, conn=None):
    H.B.mod(module)[key] = value
    H.B.send(module, {key: value}, conn)


def publish_current():
    xm_set("XMApp", "currentStationInfo", station(XM["channel"], True))


def publish_lineup():
    xm_set("XMApp", "stationInfoList", [station(n) for n in NUMS])


def presets_payload():
    return [{"channelID": n or 65535, "text": _short(n) if n in CH else ""} for n in XM["presets"]]


def tune(num):
    if num not in CH or num == XM["channel"]:
        return publish_current()
    XM["previous"], XM["channel"] = XM["channel"], num
    IR.update(fill=0, behind=0, paused=False)
    publish_current()
    ir_publish()
    _XMP_WAKE.set()


def _step(up):
    order = [n for n in NUMS if n not in XM["skipped"] and n != 1]
    if not order:
        return XM["channel"]
    i = order.index(XM["channel"]) if XM["channel"] in order else 0
    return order[(i + (1 if up else -1)) % len(order)]


@on("XMApp", "channelSelect")
def xm_select(dest, args, conn):
    tune(int(args.get("station", XM["channel"])))


@on("XMApp", "tunePreviousChannel")
def xm_prev(dest, args, conn):
    tune(XM["previous"])


@on("XMApp", "seekUpPress")
def xm_seek_up(dest, args, conn):
    tune(_step(True))


@on("XMApp", "seekDownPress")
def xm_seek_down(dest, args, conn):
    tune(_step(False))


@on("XMApp", "presetRecall")
def xm_preset_recall(dest, args, conn):
    p = int(args.get("presetNum", 0))
    if 0 <= p < 12 and XM["presets"][p]:
        tune(XM["presets"][p])


def _preset_step(up):
    filled = [n for n in XM["presets"] if n in CH]
    if filled:
        i = filled.index(XM["channel"]) if XM["channel"] in filled else 0
        tune(filled[(i + (1 if up else -1)) % len(filled)])


@on("XMApp", "presetSeekUp")
def xm_preset_up(dest, args, conn):
    _preset_step(True)


@on("XMApp", "presetSeekDown")
def xm_preset_down(dest, args, conn):
    _preset_step(False)


@on("XMPresets", "presetStore")
def xm_preset_store(dest, args, conn):
    p, ch = int(args.get("presetNum", 0)), int(args.get("channelNum", 65535))
    if 0 <= p < 12:
        XM["presets"][p] = ch if ch in CH else 0
        xm_set("XMPresets", "localXMPresetList", presets_payload())
        publish_current()


def _channel_list(args):
    v = args.get("channelList", [])
    return [int(x) for x in (v if isinstance(v, list) else str(v).strip("[]").split(",") if str(v).strip("[]") else [])]


@on("XMApp", "skipChannel")
def xm_skip(dest, args, conn):
    XM["skipped"] = sorted(set(XM["skipped"]) | set(_channel_list(args)))
    xm_set("XMApp", "skippedChannelList", XM["skipped"])


@on("XMApp", "clearSkipChannel")
def xm_unskip(dest, args, conn):
    XM["skipped"] = [n for n in XM["skipped"] if n not in _channel_list(args)]
    xm_set("XMApp", "skippedChannelList", XM["skipped"])


@on("XMApp", "getFeaturedFavoritesList")
def xm_featured_list(dest, args, conn):
    H.B.emit("XMApp", "featuredFavoritesList", conn)


FEATURED = {1: [2, 8, 26, 56], 2: [80, 88, 89, 83]}


@on("XMApp", "getFeaturedFav")
def xm_featured(dest, args, conn):
    chans = [n for n in FEATURED.get(int(args.get("bandID", 0)), []) if n in CH]
    H.B.send("XMApp", {"featureFavorite": {"list": [{"channelID": n, "name": CH[n][1]} for n in chans]}}, conn)


for _cmd in ("seekRelease", "scanUp", "scanDown", "scanCancel", "setCategoryFilter", "setTimeZoneOffset",
             "requestEnableICSTuning", "requestDisableICSTuning", "enableSmartFavs", "disableSmartFavs",
             "lockChannel", "clearLockChannel"):
    H._pending.append(("XMApp", _cmd, lambda dest, args, conn: None))


MARKETS = [
    # Utah
    {"uniqueID": 1,  "marketID": "UT-WHWY", "marketName": "West Highway",         "channel": 801},
    {"uniqueID": 2,  "marketID": "UT-AIR",  "marketName": "Airfield",             "channel": 802},
    {"uniqueID": 3,  "marketID": "UT-ARZ",  "marketName": "Auto Repair Zone",     "channel": 803},
    {"uniqueID": 4,  "marketID": "UT-BLD",  "marketName": "Building Site",        "channel": 804},
    {"uniqueID": 5,  "marketID": "UT-CMP",  "marketName": "Campsite",             "channel": 805},
    {"uniqueID": 6,  "marketID": "UT-PRK",  "marketName": "Parking Lot",          "channel": 806},
    {"uniqueID": 7,  "marketID": "UT-TRST", "marketName": "Tourist Area",         "channel": 807},
    {"uniqueID": 8,  "marketID": "UT-DRFT", "marketName": "Drift Spots",          "channel": 808},
    {"uniqueID": 9,  "marketID": "UT-CRWL", "marketName": "Crawl Trails",         "channel": 809},
    # West Coast USA
    {"uniqueID": 10, "marketID": "CA-BHWY", "marketName": "Belasco Highway",      "channel": 810},
    {"uniqueID": 11, "marketID": "CA-BDCK", "marketName": "Belasco Docks",        "channel": 811},
    {"uniqueID": 12, "marketID": "CA-BRCW", "marketName": "Belasco Raceway",      "channel": 812},
    {"uniqueID": 13, "marketID": "CA-BCTN", "marketName": "Chinatown",            "channel": 813},
    {"uniqueID": 14, "marketID": "CA-BREF", "marketName": "Belasco Refinery",     "channel": 814},
    {"uniqueID": 15, "marketID": "CA-BSPR", "marketName": "Spearleaf Island",     "channel": 815},
    # East Coast USA
    {"uniqueID": 16, "marketID": "ME-FMWN", "marketName": "Firwood Main St",      "channel": 816},
    {"uniqueID": 17, "marketID": "ME-FHWY", "marketName": "Firwood Highway",      "channel": 817},
    {"uniqueID": 18, "marketID": "ME-FWHF", "marketName": "Firwood Wharf",        "channel": 818},
    {"uniqueID": 19, "marketID": "ME-FSM",  "marketName": "Firwood Sawmill",      "channel": 819},
    # Johnson Valley
    {"uniqueID": 20, "marketID": "CA-JVHW", "marketName": "Johnson Valley Hwy",   "channel": 820},
    {"uniqueID": 21, "marketID": "CA-JVLK", "marketName": "JV Dry Lakebed",       "channel": 821},
    {"uniqueID": 22, "marketID": "CA-JVDN", "marketName": "JV Dunes & Trails",    "channel": 822},
    # Jungle Rock Island
    {"uniqueID": 23, "marketID": "HI-JRPT", "marketName": "Jungle Port",          "channel": 823},
    {"uniqueID": 24, "marketID": "HI-JRAF", "marketName": "Jungle Airfield",      "channel": 824},
    {"uniqueID": 25, "marketID": "HI-JROB", "marketName": "Observatory Ridge",    "channel": 825},
    # Small Island
    {"uniqueID": 26, "marketID": "CA-SIPR", "marketName": "Small Island Pier",    "channel": 826},
    {"uniqueID": 27, "marketID": "CA-SIHW", "marketName": "Small Island Hwy",     "channel": 827},
    # Hirochi Raceway
    {"uniqueID": 28, "marketID": "ME-HRPD", "marketName": "Hirochi Paddock",      "channel": 828},
    {"uniqueID": 29, "marketID": "ME-HRST", "marketName": "Hirochi Straight",     "channel": 829},
    {"uniqueID": 30, "marketID": "ME-HRF8", "marketName": "Hirochi Figure 8",     "channel": 830},
    # Industrial Site
    {"uniqueID": 31, "marketID": "TX-INPA", "marketName": "Port Authority",       "channel": 831},
    {"uniqueID": 32, "marketID": "TX-INDK", "marketName": "Industrial Dockyard",  "channel": 832},
    {"uniqueID": 33, "marketID": "TX-INSY", "marketName": "Industrial Shipyard",  "channel": 833},
    # Derby Arenas
    {"uniqueID": 34, "marketID": "TX-DBAR", "marketName": "Derby Arena",          "channel": 834},
    {"uniqueID": 35, "marketID": "TX-DBMD", "marketName": "Mud Pit & Rodeo",      "channel": 835},
    # Cliff
    {"uniqueID": 36, "marketID": "TX-CLFD", "marketName": "Cliffside Drive",      "channel": 836},
    {"uniqueID": 37, "marketID": "TX-CLOV", "marketName": "Gulf Overlook",        "channel": 837},
    # Italy
    {"uniqueID": 38, "marketID": "IT-NRTE", "marketName": "Norte",                "channel": 838},
    {"uniqueID": 39, "marketID": "IT-CTVC", "marketName": "Citta Vecchia",        "channel": 839},
    {"uniqueID": 40, "marketID": "IT-CSTL", "marketName": "Castelletto",          "channel": 840},
    {"uniqueID": 41, "marketID": "IT-FSTL", "marketName": "Fastello",             "channel": 841},
    {"uniqueID": 42, "marketID": "IT-CNCA", "marketName": "Conca Azzurra",        "channel": 842},
    # ETK Driver Experience Center
    {"uniqueID": 43, "marketID": "DE-ETKC", "marketName": "ETK Center",           "channel": 843},
    {"uniqueID": 44, "marketID": "DE-ETKE", "marketName": "Eifel Pass",           "channel": 844},
    {"uniqueID": 45, "marketID": "DE-ETKR", "marketName": "Nurburg Ring",         "channel": 845},
    # North Cascades
    {"uniqueID": 46, "marketID": "WA-NCPS", "marketName": "Cascades Pass",        "channel": 846},
    {"uniqueID": 47, "marketID": "WA-NCSV", "marketName": "Suiattle Valley",      "channel": 847},
    {"uniqueID": 48, "marketID": "WA-NCTB", "marketName": "Timberline Ridge",     "channel": 848},
    # Automation Test Track
    {"uniqueID": 49, "marketID": "NZ-ATKW", "marketName": "Automation Track",     "channel": 849},
    {"uniqueID": 50, "marketID": "NZ-ATSL", "marketName": "Handling Loop",        "channel": 850},
    # Gridmap v2 & Smallgrid
    {"uniqueID": 51, "marketID": "UT-GMCT", "marketName": "Gridmap Central",      "channel": 851},
    {"uniqueID": 52, "marketID": "UT-GMOF", "marketName": "Gridmap Offroad",      "channel": 852},
    {"uniqueID": 53, "marketID": "UT-GMCY", "marketName": "Gridmap City",         "channel": 853},
    {"uniqueID": 54, "marketID": "UT-SMGD", "marketName": "SmallGrid Origin",     "channel": 854},
]


@on("XMTrafficJump", "selectTrafficMarket")
def tj_select(dest, args, conn):
    XM["market"] = int(args.get("marketID", 0))
    xm_set("XMTrafficJump", "selectedMarket", XM["market"])
    xm_set("XMTrafficJump", "jumpStatus", "JUMP_IDLE")


@on("XMTrafficJump", "clearTrafficMarkets")
def tj_clear(dest, args, conn):
    XM["market"] = 0
    xm_set("XMTrafficJump", "selectedMarket", 0)
    xm_set("XMTrafficJump", "jumpStatus", "JUMP_MARKET_NOT_SELECTED")


@on("XMTrafficJump", "trafficJumpPress")
def tj_press(dest, args, conn):
    m = next((m for m in MARKETS if m["uniqueID"] == XM["market"]), None)
    if not m:
        return H.B.send("XMTrafficJump", {"trafficJumpPress": {"CmdResponse": {"errCode": "eNoMarketSelected"}}}, conn)
    H.B.send("XMTrafficJump", {"trafficJumpPress": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)
    if XM["jump_from"] is None:
        XM["jump_from"] = XM["channel"]
        xm_set("XMTrafficJump", "jumpStatus", "JUMP_IN_PROGRESS")
        tune(m["channel"])
    else:
        tj_cancel(dest, args, conn)


@on("XMTrafficJump", "cancelJump")
def tj_cancel(dest, args, conn):
    H.B.send("XMTrafficJump", {"cancelJump": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)
    if XM["jump_from"] is not None:
        back, XM["jump_from"] = XM["jump_from"], None
        tune(back)
        xm_set("XMTrafficJump", "jumpStatus", "JUMP_COMPLETED")
    xm_set("XMTrafficJump", "jumpStatus", "JUMP_IDLE" if XM["market"] else "JUMP_MARKET_NOT_SELECTED")


LEAGUES = [{"abbrev": "MLB", "name": "Major League Baseball", "contentDescriptor": 1},
           {"abbrev": "NBA", "name": "National Basketball Association", "contentDescriptor": 2},
           {"abbrev": "NFL", "name": "National Football League", "contentDescriptor": 3},
           {"abbrev": "NHL", "name": "National Hockey League", "contentDescriptor": 4}]
TEAMS = {1: [("Detroit", "Tigers"), ("Chicago", "Cubs"), ("New York", "Yankees"), ("Kansas City", "Royals")],
         2: [("Utah", "Jazz"), ("Detroit", "Pistons"), ("Golden State", "Warriors"), ("Cleveland", "Cavaliers")],
         3: [("Detroit", "Lions"), ("Chicago", "Bears"), ("Green Bay", "Packers"), ("New England", "Patriots")],
         4: [("Utah", "Hockey Club"), ("Detroit", "Red Wings"), ("Chicago", "Blackhawks"), ("Boston", "Bruins")]}
GZ = {"favorites": []}


def gz_favorites_payload():
    out = [{"leagueDescriptor": lg, "teamDescriptor": tid, "alertType": at, "teamName": TEAMS[lg][tid][0],
            "teamNick": TEAMS[lg][tid][1]} for lg, tid, at in GZ["favorites"]]
    return {"currentTeamFavorites": out}


@on("XMGameZone", "requestLeagueList")
def gz_leagues(dest, args, conn):
    H.B.send("XMGameZone", {"leagueList": LEAGUES}, conn)


@on("XMGameZone", "requestTeamList")
def gz_teams(dest, args, conn):
    lg = int(args.get("contentDescriptor", 1))
    favs = {(l, t): a for l, t, a in GZ["favorites"]}
    teams = [{"league": lg, "teamID": i, "teamName": c, "teamNick": n, "alertType": favs.get((lg, i), "NONE")}
             for i, (c, n) in enumerate(TEAMS.get(lg, []))]
    H.B.send("XMGameZone", {"teamList": teams}, conn)


GZ_CHANNEL = {1: 89, 2: 80, 3: 88, 4: 83}


def gz_scores():
    out = []
    for lg, tid, _ in GZ["favorites"]:
        home, away = TEAMS[lg][tid], TEAMS[lg][(tid + 1) % len(TEAMS[lg])]
        out.append({"channel": GZ_CHANNEL[lg], "teams": f"{away[1]} at {home[1]}",
                    "scores": f"{(tid * 3 + lg) % 6} - {(tid + 2 * lg) % 5}"})
    return out


def _gz_publish():
    xm_set("XMGameZone", "currentTeamFavorites", gz_favorites_payload())
    xm_set("XMGameZone", "activeScores", gz_scores())


@on("XMGameZone", "setFavoriteTeam")
def gz_add(dest, args, conn):
    key = (int(args["leagueDescriptor"]), int(args["teamDescriptor"]))
    if key[0] in TEAMS and key[1] < len(TEAMS[key[0]]) and key not in [(l, t) for l, t, _ in GZ["favorites"]]:
        GZ["favorites"].append(key + (args.get("alertType", "GAME_SCORE"),))
    _gz_publish()


@on("XMGameZone", "removeFavTeam")
def gz_remove(dest, args, conn):
    key = (int(args["leagueDescriptor"]), int(args["teamDescriptor"]))
    GZ["favorites"] = [f for f in GZ["favorites"] if f[:2] != key]
    _gz_publish()


@on("XMGameZone", "removeAllTeams")
def gz_remove_all(dest, args, conn):
    GZ["favorites"] = []
    _gz_publish()


@on("XMGameZone", "enableGlobalGameAlert")
def gz_game_alert(dest, args, conn):
    xm_set("XMGameZone", "globalGameAlertStatus", {"Status": args.get("Status") in (True, "true")})


@on("XMGameZone", "enableGlobalScoreAlert")
def gz_score_alert(dest, args, conn):
    xm_set("XMGameZone", "globalScoreAlertStatus", {"Status": args.get("Status") in (True, "true")})


# ---------------------------------------------------------------------------
# Travel Link: Fuel Prices (XMFuel) — All 16 Vanilla BeamNG Maps (800+ Block)
# ---------------------------------------------------------------------------
FUEL_TYPES = [
    {"id": 1, "description": "Regular"},
    {"id": 2, "description": "Midgrade"},
    {"id": 3, "description": "Premium"},
    {"id": 4, "description": "Diesel"},
]


def _make_fuel_prices(base_reg, idx=1):
    step = ((idx - 1) % 4) * 0.06
    reg = max(2.49, round(base_reg + step, 2))
    return [
        {"id": 1, "description": "Regular",  "price": f"${reg:.2f}",        "lastUpdate": 0},
        {"id": 2, "description": "Midgrade", "price": f"${reg + 0.30:.2f}", "lastUpdate": 0},
        {"id": 3, "description": "Premium",  "price": f"${reg + 0.60:.2f}", "lastUpdate": 0},
        {"id": 4, "description": "Diesel",   "price": f"${reg + 0.38:.2f}", "lastUpdate": 0},
    ]


MAP_PRICE_BASE = {
    "west_coast_usa":        4.49,
    "east_coast_usa":        3.39,
    "utah":                  3.59,
    "johnson_valley":        4.59,
    "jungle_rock_island":    4.89,
    "small_island":          4.79,
    "hirochi_raceway":       3.45,
    "industrial":            2.99,
    "derby":                 2.95,
    "cliff":                 3.05,
    "italy":                 6.89,
    "driver_training":       6.75,
    "north_cascades":        4.19,
    "snowy_mountain":        4.19,
    "automation_test_track": 5.95,
    "gridmap_v2":            3.59,
    "smallgrid":             3.59,
}

STATION_NAME_MAP = {
    "canyon":   ("Canyon Fuel",         "812 West Highway"),
    "gasolin":  ("Gas ol' In",          "884 Auto Repair Blvd"),
    "apex":     ("Apex Gas Station",    "840 Mountain Pass Rd"),
    "belasco":  ("Belasco Fuel",        "850 Harbor Blvd"),
    "dock":     ("Dockyard Fuel",       "892 Pier Access Rd"),
    "highway":  ("Highway Service",     "820 Coastal Pkwy"),
    "firwood":  ("Firwood Service",     "808 Main St"),
    "town":     ("Town Square Fuel",    "834 Harbor Rd"),
    "service":  ("Service Station",     "860 Highway Access Rd"),
    "pit":      ("Paddock Fuel",        "804 Pit Lane"),
    "garages":  ("Garage Pump",         "816 Garage Row"),
    "port":     ("Port Authority Fuel", "876 Industrial Loop"),
    "norte":    ("Norte Benzina",       "828 Via Roma"),
    "citta":    ("Citta Vecchia Fuel",  "844 Corso Italia"),
    "castel":   ("Castelletto Fuel",    "890 Strada Statale"),
    "etk":      ("ETK Tankstelle",      "814 Rennbahnstrasse"),
    "oasis":    ("Desert Oasis Fuel",   "868 Old Trail Rd"),
    "lagoon":   ("Lagoon Fuel Stop",    "802 Island Loop Rd"),
    "mill":     ("Old Mill Fuel",       "856 Mill Creek Rd"),
}

MAP_STATION_PRESETS = {
    "utah": [
        {"brand": "Canyon Fuel",     "name": "Canyon Fuel",            "address": "812 West Highway",     "city": "Moab",           "state": "UT", "zip": "84532", "phone": "(435)555-0101", "x": 120.0,  "y": 140.0},
        {"brand": "Gas ol' In",      "name": "Gas ol' In Fuel Station","address": "884 Auto Repair Blvd", "city": "Moab",           "state": "UT", "zip": "84532", "phone": "(435)555-0102", "x": 810.0,  "y": 150.0},
        {"brand": "Red Rock Fuels",  "name": "Red Rock Fuel",          "address": "842 Tourist Area Rd",  "city": "Moab",           "state": "UT", "zip": "84532", "phone": "(435)555-0103", "x": 360.0,  "y": 620.0},
        {"brand": "Mesa Outpost",    "name": "Mesa Outpost Fuel",      "address": "896 Canyon Rim Dr",    "city": "Moab",           "state": "UT", "zip": "84532", "phone": "(435)555-0104", "x": 1120.0, "y": 480.0},
    ],
    "west_coast_usa": [
        {"brand": "Belasco Fuel",    "name": "Belasco Service Station","address": "850 Harbor Blvd",      "city": "Belasco City",   "state": "CA", "zip": "94102", "phone": "(415)555-0201", "x": 120.0,  "y": 240.0},
        {"brand": "TurboStop",       "name": "TurboStop Downtown",     "address": "818 Market St",        "city": "Belasco City",   "state": "CA", "zip": "94103", "phone": "(415)555-0202", "x": 640.0,  "y": 510.0},
        {"brand": "Bayshore Oil",    "name": "Bayshore Highway Gas",   "address": "894 Coastal Hwy",      "city": "Belasco City",   "state": "CA", "zip": "94107", "phone": "(415)555-0203", "x": 1280.0, "y": 320.0},
        {"brand": "Golden Gate",     "name": "Golden Gate Fuel",       "address": "836 Grant Ave",        "city": "Belasco City",   "state": "CA", "zip": "94108", "phone": "(415)555-0204", "x": 450.0,  "y": 980.0},
        {"brand": "Belasco Pit",     "name": "Belasco Track Fuel",     "address": "872 Speedway Dr",      "city": "Belasco City",   "state": "CA", "zip": "94124", "phone": "(415)555-0205", "x": 1540.0, "y": 860.0},
    ],
    "east_coast_usa": [
        {"brand": "Firwood Fuel",    "name": "Firwood Service Station","address": "808 Main St",          "city": "Firwood",        "state": "ME", "zip": "04915", "phone": "(207)555-0301", "x": 200.0,  "y": 180.0},
        {"brand": "Pine Tree Gas",   "name": "Pine Tree General Fuel", "address": "846 Route 1",          "city": "Firwood",        "state": "ME", "zip": "04915", "phone": "(207)555-0302", "x": 740.0,  "y": 420.0},
        {"brand": "Sawmill Stop",    "name": "Sawmill Diesel Depot",   "address": "882 Lumberyard Rd",    "city": "Firwood",        "state": "ME", "zip": "04915", "phone": "(207)555-0303", "x": 1150.0, "y": 790.0},
        {"brand": "Harbor Fuel",     "name": "Firwood Wharf Fuel",     "address": "824 Dock St",          "city": "Firwood",        "state": "ME", "zip": "04915", "phone": "(207)555-0304", "x": 380.0,  "y": 1020.0},
    ],
    "johnson_valley": [
        {"brand": "Desert Oasis",    "name": "Johnson Valley Gas",     "address": "868 Old Trail Rd",     "city": "Johnson Valley", "state": "CA", "zip": "92285", "phone": "(760)555-0401", "x": 150.0,  "y": 210.0},
        {"brand": "Mojave Fuel",     "name": "Mojave Highway Stop",    "address": "812 Camp Rock Rd",     "city": "Johnson Valley", "state": "CA", "zip": "92285", "phone": "(760)555-0402", "x": 920.0,  "y": 640.0},
        {"brand": "Dune Depot",      "name": "Baja Outpost Fuel",      "address": "890 Basin Blvd",       "city": "Johnson Valley", "state": "CA", "zip": "92285", "phone": "(760)555-0403", "x": 1480.0, "y": 1120.0},
    ],
    "jungle_rock_island": [
        {"brand": "Lagoon Fuel",     "name": "Jungle Port Fuel",       "address": "802 Harbor Loop",      "city": "Jungle Rock",    "state": "HI", "zip": "96746", "phone": "(808)555-0501", "x": 180.0,  "y": 260.0},
        {"brand": "Tiki Gas",        "name": "Airfield Aviation Fuel", "address": "854 Runway Rd",        "city": "Jungle Rock",    "state": "HI", "zip": "96746", "phone": "(808)555-0502", "x": 860.0,  "y": 530.0},
        {"brand": "Canopy Stop",     "name": "Observatory Ridge Fuel", "address": "898 Summit Trail",     "city": "Jungle Rock",    "state": "HI", "zip": "96746", "phone": "(808)555-0503", "x": 1240.0, "y": 940.0},
    ],
    "small_island": [
        {"brand": "Channel Fuel",    "name": "Island Pier Fuel",       "address": "810 Cove Rd",          "city": "Small Island",   "state": "CA", "zip": "93101", "phone": "(805)555-0601", "x": 140.0,  "y": 160.0},
        {"brand": "Bluff Stop",      "name": "Coastal Highway Gas",    "address": "864 Point Ave",        "city": "Small Island",   "state": "CA", "zip": "93101", "phone": "(805)555-0602", "x": 620.0,  "y": 480.0},
    ],
    "hirochi_raceway": [
        {"brand": "Paddock Fuel",    "name": "Hirochi Pit Lane Fuel",  "address": "804 Pit Lane",         "city": "Poland",         "state": "ME", "zip": "04274", "phone": "(207)555-0701", "x": 110.0,  "y": 120.0},
        {"brand": "Octane Pro",      "name": "Main Straight Race Fuel","address": "848 Raceway Rd",       "city": "Poland",         "state": "ME", "zip": "04274", "phone": "(207)555-0702", "x": 490.0,  "y": 360.0},
        {"brand": "Drift Stop",      "name": "Figure 8 Garage Fuel",   "address": "886 Oval Access Rd",   "city": "Poland",         "state": "ME", "zip": "04274", "phone": "(207)555-0703", "x": 770.0,  "y": 610.0},
    ],
    "industrial": [
        {"brand": "Port Fuel",       "name": "Port Authority Diesel",  "address": "876 Industrial Loop",  "city": "Port Arthur",    "state": "TX", "zip": "77640", "phone": "(409)555-0801", "x": 160.0,  "y": 220.0},
        {"brand": "Refinery Stop",   "name": "Dockyard Express Fuel",  "address": "832 Freight Way",      "city": "Port Arthur",    "state": "TX", "zip": "77640", "phone": "(409)555-0802", "x": 680.0,  "y": 540.0},
        {"brand": "Container Gas",   "name": "Shipyard Pump #3",       "address": "894 Terminal Blvd",    "city": "Port Arthur",    "state": "TX", "zip": "77640", "phone": "(409)555-0803", "x": 1090.0, "y": 820.0},
    ],
    "derby": [
        {"brand": "Arena Fuel",      "name": "Derby Pit Stop",         "address": "822 Fairgrounds Rd",   "city": "Stephenville",   "state": "TX", "zip": "76401", "phone": "(254)555-0901", "x": 130.0,  "y": 190.0},
        {"brand": "Mud Bog Gas",     "name": "Lone Star Fuel Barn",    "address": "878 Rodeo Pkwy",       "city": "Stephenville",   "state": "TX", "zip": "76401", "phone": "(254)555-0902", "x": 540.0,  "y": 460.0},
    ],
    "cliff": [
        {"brand": "Gulf Stop",       "name": "High Island Outpost",    "address": "806 Cliffside Dr",     "city": "High Island",    "state": "TX", "zip": "77623", "phone": "(409)555-1001", "x": 100.0,  "y": 150.0},
        {"brand": "Overlook Fuel",   "name": "Ridge Road Service",     "address": "862 Scenic Blvd",      "city": "High Island",    "state": "TX", "zip": "77623", "phone": "(409)555-1002", "x": 520.0,  "y": 410.0},
    ],
    "italy": [
        {"brand": "Norte Benzina",   "name": "Norte Stazione Fuel",    "address": "828 Via Roma",         "city": "Norte",          "state": "AV", "zip": "83100", "phone": "(0825)555-1101","x": 220.0,  "y": 310.0},
        {"brand": "Citta Vecchia",   "name": "Citta Vecchia Fuel",     "address": "844 Corso Italia",     "city": "Citta Vecchia",  "state": "AV", "zip": "83100", "phone": "(0825)555-1102","x": 940.0,  "y": 720.0},
        {"brand": "Castelletto",     "name": "Castelletto Benzina",    "address": "890 Strada Statale",   "city": "Castelletto",    "state": "AV", "zip": "83100", "phone": "(0825)555-1103","x": 1410.0, "y": 540.0},
        {"brand": "Fastello Fuel",   "name": "Fastello Autostrada",    "address": "816 Via Napoli",       "city": "Fastello",       "state": "AV", "zip": "83100", "phone": "(0825)555-1104","x": 630.0,  "y": 1180.0},
        {"brand": "Conca Azzurra",   "name": "Conca Marina Fuel",      "address": "868 Lungomare",        "city": "Conca Azzurra",  "state": "AV", "zip": "83100", "phone": "(0825)555-1105","x": 1620.0, "y": 1020.0},
    ],
    "driver_training": [
        {"brand": "ETK Tankstelle",  "name": "ETK Experience Fuel",    "address": "814 Rennbahnstrasse",  "city": "Nurburg",        "state": "RP", "zip": "53520", "phone": "(02691)555-1201","x": 120.0, "y": 140.0},
        {"brand": "Eifel Fuels",     "name": "Eifel Trackside Stop",   "address": "858 Hauptstrasse",     "city": "Nurburg",        "state": "RP", "zip": "53520", "phone": "(02691)555-1202","x": 480.0, "y": 390.0},
        {"brand": "Ring Tank",       "name": "Nurburg SuperPlus",      "address": "892 Ringstrasse",      "city": "Nurburg",        "state": "RP", "zip": "53520", "phone": "(02691)555-1203","x": 810.0, "y": 640.0},
    ],
    "north_cascades": [
        {"brand": "Apex Gas",        "name": "Apex Gas Station",       "address": "840 Mountain Pass Rd", "city": "Darrington",     "state": "WA", "zip": "98241", "phone": "(360)555-1301", "x": 160.0,  "y": 240.0},
        {"brand": "Cascade Fuels",   "name": "Cascade Highway Stop",   "address": "874 Suiattle River Rd","city": "Darrington",     "state": "WA", "zip": "98241", "phone": "(360)555-1302", "x": 790.0,  "y": 580.0},
        {"brand": "Glacier Diesel",  "name": "Timberline Fuel Depot",  "address": "818 Alpine Way",       "city": "Darrington",     "state": "WA", "zip": "98241", "phone": "(360)555-1303", "x": 1260.0, "y": 910.0},
    ],
    "automation_test_track": [
        {"brand": "Kiwi Pit",        "name": "Test Track Fuel Bay",    "address": "804 Proving Grounds",  "city": "Test Track",     "state": "NZ", "zip": "7999",  "phone": "(03)555-1401",  "x": 140.0,  "y": 200.0},
        {"brand": "Southern Fuel",   "name": "Handling Course Pump",   "address": "852 South Loop Dr",    "city": "Test Track",     "state": "NZ", "zip": "7999",  "phone": "(03)555-1402",  "x": 720.0,  "y": 490.0},
    ],
    "gridmap_v2": [
        {"brand": "Grid Fuel A",     "name": "Gridmap Central Fuel",   "address": "800 Test Grid Way",    "city": "Test Grounds",   "state": "UT", "zip": "84532", "phone": "(435)555-1501", "x": 100.0,  "y": 100.0},
        {"brand": "Grid Fuel B",     "name": "Offroad Zone Fuel",      "address": "848 Suspension Blvd",  "city": "Test Grounds",   "state": "UT", "zip": "84532", "phone": "(435)555-1502", "x": 650.0,  "y": 420.0},
        {"brand": "Grid Fuel C",     "name": "City Block Fuel",        "address": "896 Highspeed Loop",   "city": "Test Grounds",   "state": "UT", "zip": "84532", "phone": "(435)555-1503", "x": 1150.0, "y": 880.0},
    ],
    "smallgrid": [
        {"brand": "SmallGrid Fuel",  "name": "Calibration Pad Pump",   "address": "800 Origin Plaza",     "city": "Test Grounds",   "state": "UT", "zip": "84532", "phone": "(435)555-1601", "x": 50.0,   "y": 50.0},
        {"brand": "Dyno Stop",       "name": "Telemetry Test Fuel",    "address": "824 Flatbed Dr",       "city": "Test Grounds",   "state": "UT", "zip": "84532", "phone": "(435)555-1602", "x": 300.0,  "y": 250.0},
    ],
}
MAP_STATION_PRESETS["snowy_mountain"] = MAP_STATION_PRESETS["north_cascades"]

FUEL_STATIONS = [
    {
        "stationID": 1,
        "brand": "Canyon Fuel",
        "name": "Canyon Fuel",
        "address": "812 West Highway",
        "phone": "(435)555-0101",
        "city": "Moab",
        "state": "UT",
        "zip": "84532",
        "price": "$3.59",
        "lastUpdate": 0,
        "latitude": 39.4998,
        "longitude": -111.5470,
        "fuelPrices": _make_fuel_prices(3.59, 1),
    },
    {
        "stationID": 2,
        "brand": "Gas ol' In",
        "name": "Gas ol' In Fuel Station",
        "address": "884 Auto Repair Blvd",
        "phone": "(435)555-0102",
        "city": "Moab",
        "state": "UT",
        "zip": "84532",
        "price": "$3.65",
        "lastUpdate": 0,
        "latitude": 39.5035,
        "longitude": -111.5410,
        "fuelPrices": _make_fuel_prices(3.59, 2),
    },
]

FUEL_STATE = {"defaultFuelType": 1, "favoriteStation": 0}


def _clean_station_info(raw_name, idx, city):
    low = str(raw_name).lower()
    for key, (label, addr) in STATION_NAME_MAP.items():
        if key in low:
            return label, addr
    parts = [p for p in str(raw_name).split(".") if p and p not in ("levels", "gasStationPoints", "title", "ui")]
    if parts:
        clean = parts[-1].replace("_", " ").title()
        return clean, f"{800 + (idx * 12)} {city} Rd"
    return f"Fuel Station {idx}", f"{800 + (idx * 12)} {city} Rd"


def _build_preset_stations(map_name, bridge):
    prof = bridge.get_map_profile(map_name)
    base_reg = MAP_PRICE_BASE.get(map_name, 3.59)
    presets = MAP_STATION_PRESETS.get(map_name, MAP_STATION_PRESETS["utah"])
    car_x = float(bridge.STATE.get("pos_x", 0.0))
    car_y = float(bridge.STATE.get("pos_y", 0.0))

    enriched = []
    for idx, st in enumerate(presets, start=1):
        lat, lon = bridge.world_to_latlon(st["x"], st["y"], map_name)
        prices = _make_fuel_prices(base_reg, idx)
        dist_m = math.hypot(float(st["x"]) - car_x, float(st["y"]) - car_y)
        enriched.append((dist_m, {
            "stationID": idx,
            "brand": st["brand"],
            "name": st["name"],
            "address": st["address"],
            "phone": st["phone"],
            "city": st.get("city", prof["city"]),
            "state": st.get("state", prof["state"]),
            "zip": st.get("zip", prof["zip"]),
            "price": prices[0]["price"],
            "lastUpdate": 0,
            "latitude": round(lat, 6),
            "longitude": round(lon, 6),
            "fuelPrices": prices,
        }))
    enriched.sort(key=lambda pair: pair[0])
    return [item for _, item in enriched]


def _live_fuel_stations():
    try:
        import beamng_bridge
    except Exception:
        return FUEL_STATIONS

    map_name = str(beamng_bridge.STATE.get("map_name", "")).lower().strip()
    raw = beamng_bridge.STATE.get("gas_stations", [])
    if not raw:
        return _build_preset_stations(map_name or "utah", beamng_bridge)

    prof = beamng_bridge.get_map_profile(map_name)
    base_reg = MAP_PRICE_BASE.get(map_name, 3.59)
    car_x = float(beamng_bridge.STATE.get("pos_x", 0.0))
    car_y = float(beamng_bridge.STATE.get("pos_y", 0.0))

    enriched = []
    for idx, st in enumerate(raw, start=1):
        lat, lon = beamng_bridge.world_to_latlon(st["x"], st["y"], map_name)
        name, addr = _clean_station_info(st.get("name", ""), idx, prof["city"])
        prices = _make_fuel_prices(base_reg, idx)
        dist_m = math.hypot(float(st["x"]) - car_x, float(st["y"]) - car_y)
        enriched.append((dist_m, {
            "stationID": idx,
            "brand": name,
            "name": name,
            "address": addr,
            "phone": f"({prof['area']})555-{100 + idx:04d}",
            "city": prof["city"],
            "state": prof["state"],
            "zip": prof["zip"],
            "price": prices[0]["price"],
            "lastUpdate": 0,
            "latitude": round(lat, 6),
            "longitude": round(lon, 6),
            "fuelPrices": prices,
        }))

    enriched.sort(key=lambda pair: pair[0])
    return [item for _, item in enriched]


def _fuel_stations_for_type(fuel_id):
    out = []
    for s in _live_fuel_stations():
        price = s["price"]
        last_update = s["lastUpdate"]
        for fp in s["fuelPrices"]:
            if fp["id"] == fuel_id:
                price = fp["price"]
                last_update = fp["lastUpdate"]
                break
        out.append({
            "stationID": s["stationID"],
            "brand": s["brand"],
            "name": s["name"],
            "price": price,
            "lastUpdate": last_update,
            "latitude": s["latitude"],
            "longitude": s["longitude"],
        })
    return out


@on("XMFuel", "getProperties")
def xm_fuel_get_props(dest, args, conn):
    props = args.get("props", []) if isinstance(args, dict) else []
    if isinstance(props, str):
        props = [props]
    for prop in props:
        if prop == "status":
            H.B.send("XMFuel", {"status": "READY"}, conn)
        elif prop == "fuelTypes":
            H.B.send("XMFuel", {"fuelTypes": FUEL_TYPES}, conn)
        elif prop == "defaultFuelType":
            H.B.send("XMFuel", {"defaultFuelType": FUEL_STATE["defaultFuelType"]}, conn)
        elif prop == "favoriteStation":
            H.B.send("XMFuel", {"favoriteStation": {"stationID": FUEL_STATE["favoriteStation"]}}, conn)
        elif prop == "closestStations":
            H.B.send("XMFuel", {"closestStations": _fuel_stations_for_type(FUEL_STATE["defaultFuelType"])}, conn)


@on("XMFuel", "requestDetailedStationInfo")
def fuel_details(dest, args, conn):
    sid = int(args.get("stationID", 1)) if isinstance(args, dict) else 1
    stations = _live_fuel_stations()
    station = next((s for s in stations if s["stationID"] == sid), stations[0])
    H.B.send("XMFuel", {"detailedStationInfo": station}, conn)


@on("XMFuel", "setDefaultFuelType")
def fuel_set_default(dest, args, conn):
    fuel_id = int(args.get("fuelID", 1)) if isinstance(args, dict) else 1
    FUEL_STATE["defaultFuelType"] = fuel_id
    xm_set("XMFuel", "defaultFuelType", fuel_id)
    xm_set("XMFuel", "closestStations", _fuel_stations_for_type(fuel_id))


@on("XMFuel", "setFavoriteStation")
def fuel_set_favorite(dest, args, conn):
    sid = int(args.get("stationID", 0)) if isinstance(args, dict) else 0
    FUEL_STATE["favoriteStation"] = sid
    xm_set("XMFuel", "favoriteStation", {"stationID": sid})


@on("XMFuel", "clearFavoriteStation")
def fuel_clear_favorite(dest, args, conn):
    FUEL_STATE["favoriteStation"] = 0
    xm_set("XMFuel", "favoriteStation", {"stationID": 0})


# ---------------------------------------------------------------------------
# Travel Link: Weather & Ski Info (XMLandWeather) — All Vanilla Maps
# ---------------------------------------------------------------------------
WX_STATIONS = {
    1:  {"locationID": 1,  "name": "Moab / Tourist Area, UT", "stateID": 44, "cond": "Sunny",         "code": 47, "temp": 78, "hi": 84, "lo": 58, "wind": "NE 8 mph",  "hum": "22%"},
    2:  {"locationID": 2,  "name": "Airfield, UT",            "stateID": 44, "cond": "Sunny",         "code": 47, "temp": 80, "hi": 86, "lo": 59, "wind": "E 10 mph",  "hum": "20%"},
    3:  {"locationID": 3,  "name": "Campsite, UT",            "stateID": 44, "cond": "Mostly Sunny",  "code": 48, "temp": 76, "hi": 82, "lo": 55, "wind": "NW 6 mph",  "hum": "25%"},
    4:  {"locationID": 4,  "name": "West Highway, UT",        "stateID": 44, "cond": "Sunny",         "code": 47, "temp": 79, "hi": 85, "lo": 58, "wind": "NE 7 mph",  "hum": "21%"},
    5:  {"locationID": 5,  "name": "Belasco City, CA",        "stateID": 5,  "cond": "Partly Cloudy", "code": 51, "temp": 64, "hi": 69, "lo": 54, "wind": "W 12 mph",  "hum": "68%"},
    6:  {"locationID": 6,  "name": "Johnson Valley, CA",      "stateID": 5,  "cond": "Sunny",         "code": 47, "temp": 94, "hi": 99, "lo": 71, "wind": "SW 14 mph", "hum": "12%"},
    7:  {"locationID": 7,  "name": "Small Island, CA",        "stateID": 5,  "cond": "Mostly Sunny",  "code": 48, "temp": 68, "hi": 72, "lo": 58, "wind": "NW 15 mph", "hum": "62%"},
    8:  {"locationID": 8,  "name": "Firwood, ME",             "stateID": 19, "cond": "Partly Cloudy", "code": 51, "temp": 62, "hi": 67, "lo": 48, "wind": "NE 9 mph",  "hum": "58%"},
    9:  {"locationID": 9,  "name": "Hirochi Raceway, ME",     "stateID": 19, "cond": "Mostly Sunny",  "code": 48, "temp": 65, "hi": 71, "lo": 50, "wind": "N 7 mph",   "hum": "54%"},
    10: {"locationID": 10, "name": "Jungle Rock Island, HI",  "stateID": 11, "cond": "Scattered Shw", "code": 40, "temp": 82, "hi": 86, "lo": 74, "wind": "E 11 mph",  "hum": "78%"},
    11: {"locationID": 11, "name": "Port Arthur, TX",         "stateID": 43, "cond": "Mostly Cloudy", "code": 49, "temp": 85, "hi": 90, "lo": 75, "wind": "SE 13 mph", "hum": "74%"},
    12: {"locationID": 12, "name": "Stephenville, TX",        "stateID": 43, "cond": "Sunny",         "code": 47, "temp": 88, "hi": 93, "lo": 69, "wind": "S 10 mph",  "hum": "45%"},
    13: {"locationID": 13, "name": "High Island, TX",         "stateID": 43, "cond": "Partly Cloudy", "code": 51, "temp": 84, "hi": 88, "lo": 76, "wind": "SE 14 mph", "hum": "72%"},
    14: {"locationID": 14, "name": "Darrington, WA",          "stateID": 47, "cond": "Cloudy",        "code": 45, "temp": 52, "hi": 57, "lo": 41, "wind": "W 8 mph",   "hum": "76%"},
    15: {"locationID": 15, "name": "Norte, IT",               "stateID": 90, "cond": "Sunny",         "code": 47, "temp": 77, "hi": 83, "lo": 63, "wind": "SW 6 mph",  "hum": "48%"},
    16: {"locationID": 16, "name": "Nurburg, DE",             "stateID": 91, "cond": "Overcast",      "code": 45, "temp": 58, "hi": 63, "lo": 47, "wind": "W 11 mph",  "hum": "70%"},
    17: {"locationID": 17, "name": "Automation Track, NZ",    "stateID": 92, "cond": "Mostly Sunny",  "code": 48, "temp": 61, "hi": 66, "lo": 46, "wind": "NW 13 mph", "hum": "55%"},
}

WX_SKI_RESORTS = {
    101: {"locationID": 101, "name": "Brian Head, UT",      "stateID": 44, "status": "Open", "new_snow": "4 in",  "base": "52 in", "lifts": "7 / 7"},
    102: {"locationID": 102, "name": "Eagle Point, UT",     "stateID": 44, "status": "Open", "new_snow": "3 in",  "base": "48 in", "lifts": "5 / 5"},
    103: {"locationID": 103, "name": "North Cascades, WA",  "stateID": 47, "status": "Open", "new_snow": "8 in",  "base": "74 in", "lifts": "6 / 6"},
    104: {"locationID": 104, "name": "Big Bear, CA",        "stateID": 5,  "status": "Open", "new_snow": "2 in",  "base": "36 in", "lifts": "9 / 12"},
    105: {"locationID": 105, "name": "Sugarloaf, ME",       "stateID": 19, "status": "Open", "new_snow": "6 in",  "base": "58 in", "lifts": "10 / 12"},
    106: {"locationID": 106, "name": "Eifel Alpine, DE",    "stateID": 91, "status": "Open", "new_snow": "1 in",  "base": "22 in", "lifts": "3 / 4"},
}

WX_STATE = {"favorite": 0, "station": 1, "ski": 101}


def _wx_forecast_payload(station_id=None):
    sid = station_id or WX_STATE["station"]
    st = WX_STATIONS.get(sid, WX_STATIONS[1])
    t, hi, lo = st["temp"], st["hi"], st["lo"]
    return {
        "location": {
            "locationID": st["locationID"],
            "name": st["name"],
            "isFavorite": "true" if st["locationID"] == WX_STATE["favorite"] else "false",
        },
        "updateTime": "11:10 AM",
        "curCondition": {
            "conditionCode": st["code"],
            "condition": st["cond"],
            "temperature": t,
            "hiTemp": hi,
            "loTemp": lo,
            "forecastDetails": [
                {"description": "Humidity", "value": st["hum"]},
                {"description": "Wind", "value": st["wind"]},
                {"description": "UV Index", "value": "7"},
                {"description": "Chance of Precip", "value": "10%"},
            ],
        },
        "intraday": {
            "threeHour": {"conditionCode": st["code"], "condition": st["cond"], "temperature": t + 2, "precipChance": 5},
            "sixHour":   {"conditionCode": 48,         "condition": "Mostly Sunny", "temperature": hi, "precipChance": 10},
        },
        "fiveDay": [
            {"dayOfWeek": "Sunday",    "conditionCode": st["code"], "condition": st["cond"],      "hiTemp": hi,     "loTemp": lo,     "precipChance": 5},
            {"dayOfWeek": "Monday",    "conditionCode": 48,         "condition": "Mostly Sunny",  "hiTemp": hi + 2, "loTemp": lo + 1, "precipChance": 10},
            {"dayOfWeek": "Tuesday",   "conditionCode": 51,         "condition": "Partly Cloudy", "hiTemp": hi - 2, "loTemp": lo - 1, "precipChance": 15},
            {"dayOfWeek": "Wednesday", "conditionCode": 47,         "condition": "Sunny",         "hiTemp": hi + 1, "loTemp": lo,     "precipChance": 0},
            {"dayOfWeek": "Thursday",  "conditionCode": 47,         "condition": "Sunny",         "hiTemp": hi + 3, "loTemp": lo + 2, "precipChance": 0},
        ],
    }


def _wx_ski_payload(resort_id=None):
    rid = resort_id or WX_STATE["ski"]
    r = WX_SKI_RESORTS.get(rid, WX_SKI_RESORTS[101])
    return {
        "location": {"locationID": r["locationID"], "name": r["name"], "isFavorite": "false"},
        "updateTime": "11:00 AM",
        "conditionCode": 26,
        "condition": "Snow",
        "forecastDetails": [
            {"description": "Operating Status", "value": r["status"]},
            {"description": "New Snow",         "value": r["new_snow"]},
            {"description": "Base Depth",       "value": r["base"]},
            {"description": "Lifts Open",       "value": r["lifts"]},
        ],
    }


@on("XMLandWeather", "getProperties")
def wx_get_props(dest, args, conn):
    props = args.get("props", []) if isinstance(args, dict) else []
    if isinstance(props, str):
        props = [props]
    if "favorite" in props:
        H.B.send("XMLandWeather", {"favorite": {"locationID": WX_STATE["favorite"]}}, conn)


@on("XMLandWeather", "getForecast")
def wx_get_forecast(dest, args, conn):
    H.B.send("XMLandWeather", {"weather": _wx_forecast_payload()}, conn)


@on("XMLandWeather", "setForecastType")
def wx_set_forecast_type(dest, args, conn):
    if isinstance(args, dict):
        t = args.get("type")
        if t == "location" and "stationID" in args:
            WX_STATE["station"] = int(args["stationID"])
        elif t == "favorite" and WX_STATE["favorite"] > 0:
            WX_STATE["station"] = WX_STATE["favorite"]
        elif t == "current":
            WX_STATE["station"] = 1
    H.B.send("XMLandWeather", {"weather": _wx_forecast_payload()}, conn)


@on("XMLandWeather", "getSkiConditions")
def wx_get_ski(dest, args, conn):
    H.B.send("XMLandWeather", {"skiCondition": _wx_ski_payload()}, conn)


@on("XMLandWeather", "setSkiConditionsType")
def wx_set_ski_type(dest, args, conn):
    if isinstance(args, dict) and args.get("type") == "location" and "stationID" in args:
        WX_STATE["ski"] = int(args["stationID"])
    H.B.send("XMLandWeather", {"skiCondition": _wx_ski_payload()}, conn)


@on("XMLandWeather", "setFavorite")
def wx_set_favorite(dest, args, conn):
    WX_STATE["favorite"] = int(args.get("stationID", 0)) if isinstance(args, dict) else 0
    xm_set("XMLandWeather", "favorite", {"locationID": WX_STATE["favorite"]})


@on("XMLandWeather", "getStateList")
def wx_get_states(dest, args, conn):
    is_ski = bool(args.get("skiRequest", False)) if isinstance(args, dict) else False
    src = WX_SKI_RESORTS if is_ski else WX_STATIONS
    counts = {}
    for item in src.values():
        counts[item["stateID"]] = counts.get(item["stateID"], 0) + 1
    lst = [{"stateID": sid, "count": cnt} for sid, cnt in sorted(counts.items())]
    H.B.send("XMLandWeather", {"stateList": {"skiArea": is_ski, "list": lst}}, conn)


@on("XMLandWeather", "getAreasInState")
def wx_get_areas(dest, args, conn):
    state_id = int(args.get("stateID", 44)) if isinstance(args, dict) else 44
    is_ski = bool(args.get("skiRequest", False)) if isinstance(args, dict) else False
    src = WX_SKI_RESORTS if is_ski else WX_STATIONS
    lst = [{"locationID": v["locationID"], "name": v["name"]} for v in src.values() if v["stateID"] == state_id]
    H.B.send("XMLandWeather", {"locationList": {"skiArea": is_ski, "list": lst}}, conn)


# ---------------------------------------------------------------------------
# Travel Link: Movie Listings (XMMovies) — Multi-Map Theaters
# ---------------------------------------------------------------------------
MOVIE_THEATERS = [
    {"id": 1, "active": True, "description": "Tourist Area Drive-In",  "bearing": 45,  "distance": 1.2, "street": "812 Tourist Area Rd", "city": "Moab",           "state": "UT", "zip": "84532", "phone": "(435) 555-0140", "latitude": 39.4998, "longitude": -111.5470},
    {"id": 2, "active": True, "description": "Parking Lot Cinema",     "bearing": 270, "distance": 2.6, "street": "884 Auto Repair Blvd","city": "Moab",           "state": "UT", "zip": "84532", "phone": "(435) 555-0188", "latitude": 39.5030, "longitude": -111.5540},
    {"id": 3, "active": True, "description": "Belasco Grand Theater",  "bearing": 90,  "distance": 0.8, "street": "850 Market St",       "city": "Belasco City",   "state": "CA", "zip": "94102", "phone": "(415) 555-0240", "latitude": 37.7760, "longitude": -122.4180},
    {"id": 4, "active": True, "description": "Firwood Harbor Cinema",  "bearing": 180, "distance": 1.4, "street": "808 Main St",         "city": "Firwood",        "state": "ME", "zip": "04915", "phone": "(207) 555-0340", "latitude": 44.4290, "longitude": -69.0270},
    {"id": 5, "active": True, "description": "Desert Star Drive-In",   "bearing": 315, "distance": 3.1, "street": "868 Camp Rock Rd",    "city": "Johnson Valley", "state": "CA", "zip": "92285", "phone": "(760) 555-0440", "latitude": 34.4520, "longitude": -116.6400},
    {"id": 6, "active": True, "description": "Cinema Norte",           "bearing": 120, "distance": 1.1, "street": "828 Via Roma",        "city": "Norte",          "state": "AV", "zip": "83100", "phone": "(0825) 555-1140","latitude": 40.9800, "longitude": 14.8710},
    {"id": 7, "active": True, "description": "Cascades Alpine Screen", "bearing": 60,  "distance": 1.9, "street": "840 Mountain Pass Rd","city": "Darrington",     "state": "WA", "zip": "98241", "phone": "(360) 555-1340", "latitude": 48.2560, "longitude": -121.6020},
]

MOVIES_CATALOG = [
    {"id": 10, "title": "Dune: Part Two",  "rating": "PG-13", "runtime": 166, "actors": "Timothee Chalamet, Zendaya, Rebecca Ferguson", "synopsis": "Paul Atreides unites with the Fremen on a path of revenge."},
    {"id": 20, "title": "Interstellar",    "rating": "PG-13", "runtime": 169, "actors": "Matthew McConaughey, Anne Hathaway, Jessica Chastain", "synopsis": "A team of explorers travel through a wormhole in space."},
    {"id": 30, "title": "Ford v Ferrari",  "rating": "PG-13", "runtime": 152, "actors": "Matt Damon, Christian Bale", "synopsis": "American car designer Carroll Shelby and driver Ken Miles build a revolutionary race car."},
]

MOVIE_SHOWTIMES = {
    tid: [
        {"movieID": 10, "title": "Dune: Part Two", "showtimes": ["1:00 PM", "4:30 PM", "8:00 PM"]},
        {"movieID": 20, "title": "Interstellar",   "showtimes": ["2:15 PM", "6:00 PM", "9:30 PM"]},
        {"movieID": 30, "title": "Ford v Ferrari", "showtimes": ["12:45 PM", "3:45 PM", "7:15 PM"]},
    ]
    for tid in range(1, 8)
}

MOVIE_STATE = {"favorite": 0}


def _movies_fav_payload():
    if MOVIE_STATE["favorite"] > 0:
        return {"favoriteTheater": {"id": MOVIE_STATE["favorite"]}}
    return {"favoriteTheater": {}}


@on("XMMovies", "getProperties")
def movies_get_props(dest, args, conn):
    props = args.get("props", []) if isinstance(args, dict) else []
    if isinstance(props, str):
        props = [props]
    for p in props:
        if p == "status":
            H.B.send("XMMovies", {"status": "READY"}, conn)
        elif p == "currentLocation":
            H.B.send("XMMovies", {"currentLocation": {"latitude": 39499760, "longitude": -111547025}}, conn)
        elif p == "favoriteTheater":
            H.B.send("XMMovies", _movies_fav_payload(), conn)


@on("XMMovies", "updateClosestTheaters")
def movies_closest_theaters(dest, args, conn):
    H.B.send("XMMovies", {"theaters": MOVIE_THEATERS}, conn)


@on("XMMovies", "updateAvailableMovies")
def movies_available(dest, args, conn):
    H.B.send("XMMovies", {"movies": [{"id": m["id"], "title": m["title"], "rating": m["rating"]} for m in MOVIES_CATALOG]}, conn)


@on("XMMovies", "getMovieListings")
def movies_listings(dest, args, conn):
    tid = int(args.get("id", 1)) if isinstance(args, dict) else 1
    th = next((t for t in MOVIE_THEATERS if t["id"] == tid), MOVIE_THEATERS[0])
    H.B.send("XMMovies", {
        "movieTimes": {
            "theaterID": th["id"],
            "description": th["description"],
            "date": "Today",
            "shows": MOVIE_SHOWTIMES.get(th["id"], []),
        }
    }, conn)


@on("XMMovies", "getTheatersForMovie")
def movies_theaters_for_movie(dest, args, conn):
    H.B.send("XMMovies", {"theatersForMovie": MOVIE_THEATERS}, conn)


@on("XMMovies", "getTheaterInfo")
def movies_theater_info(dest, args, conn):
    tid = int(args.get("id", 1)) if isinstance(args, dict) else 1
    th = next((t for t in MOVIE_THEATERS if t["id"] == tid), MOVIE_THEATERS[0])
    H.B.send("XMMovies", {"theaterInfo": th}, conn)


@on("XMMovies", "getMovieDetails")
def movies_details(dest, args, conn):
    mid = int(args.get("id", 10)) if isinstance(args, dict) else 10
    mv = next((m for m in MOVIES_CATALOG if m["id"] == mid), MOVIES_CATALOG[0])
    H.B.send("XMMovies", {"movieInfo": mv}, conn)


@on("XMMovies", "setFavoriteTheaterID")
def movies_set_fav(dest, args, conn):
    MOVIE_STATE["favorite"] = int(args.get("id", 0)) if isinstance(args, dict) else 0
    H.B.send("XMMovies", _movies_fav_payload(), conn)


@on("XMMovies", "clearFavoriteTheaterID")
def movies_clear_fav(dest, args, conn):
    MOVIE_STATE["favorite"] = 0
    H.B.send("XMMovies", _movies_fav_payload(), conn)


@on("XMMovies", "routeToTheater")
def movies_route(dest, args, conn):
    pass


# ---------------------------------------------------------------------------
# Travel Link: Sports (XMSports)
# ---------------------------------------------------------------------------
SPORTS_STATE = {"favorites": []}

SPORTS_LEAGUES_SCREEN = {
    "screenType": "LIST",
    "sid": 0,
    "lid": 0,
    "leagueAbbrev": "",
    "description": "Sports",
    "listHeader": "Select League",
    "date": "Today",
    "list": [
        {"id": 1, "description": "NFL", "sid": 1, "lid": 1, "leagueAbbrev": "NFL", "isPressable": True, "isFavorite": False},
        {"id": 2, "description": "NBA", "sid": 2, "lid": 2, "leagueAbbrev": "NBA", "isPressable": True, "isFavorite": False},
        {"id": 3, "description": "MLB", "sid": 3, "lid": 3, "leagueAbbrev": "MLB", "isPressable": True, "isFavorite": False},
        {"id": 4, "description": "NHL", "sid": 4, "lid": 4, "leagueAbbrev": "NHL", "isPressable": True, "isFavorite": False},
    ],
}

SPORTS_SCORES_SCREENS = {
    1: {
        "screenType": "SCORE",
        "sid": 1, "lid": 1, "leagueAbbrev": "NFL", "description": "NFL Scores", "listHeader": "NFL", "date": "Today",
        "gameList": [
            {"id": 101, "sid": 1, "lid": 1, "status": "Final", "date": "Today", "winner": "home", "channel": 88,
             "homeTeam": {"id": 10, "description": "Chiefs", "score": "24", "leagueAbbrev": "NFL"},
             "awayTeam": {"id": 11, "description": "49ers", "score": "21", "leagueAbbrev": "NFL"}},
            {"id": 102, "sid": 1, "lid": 1, "status": "Final", "date": "Today", "winner": "away", "channel": 88,
             "homeTeam": {"id": 12, "description": "Bears", "score": "17", "leagueAbbrev": "NFL"},
             "awayTeam": {"id": 13, "description": "Lions", "score": "27", "leagueAbbrev": "NFL"}},
        ],
    },
    2: {
        "screenType": "SCORE",
        "sid": 2, "lid": 2, "leagueAbbrev": "NBA", "description": "NBA Scores", "listHeader": "NBA", "date": "Today",
        "gameList": [
            {"id": 201, "sid": 2, "lid": 2, "status": "4th Qtr", "date": "Today", "winner": "", "channel": 80,
             "homeTeam": {"id": 20, "description": "Jazz", "score": "102", "leagueAbbrev": "NBA"},
             "awayTeam": {"id": 21, "description": "Celtics", "score": "98", "leagueAbbrev": "NBA"}},
        ],
    },
    3: {
        "screenType": "SCORE",
        "sid": 3, "lid": 3, "leagueAbbrev": "MLB", "description": "MLB Scores", "listHeader": "MLB", "date": "Today",
        "gameList": [
            {"id": 301, "sid": 3, "lid": 3, "status": "Final", "date": "Today", "winner": "home", "channel": 89,
             "homeTeam": {"id": 30, "description": "Tigers", "score": "5", "leagueAbbrev": "MLB"},
             "awayTeam": {"id": 31, "description": "Cubs", "score": "3", "leagueAbbrev": "MLB"}},
        ],
    },
    4: {
        "screenType": "SCORE",
        "sid": 4, "lid": 4, "leagueAbbrev": "NHL", "description": "NHL Scores", "listHeader": "NHL", "date": "Today",
        "gameList": [
            {"id": 401, "sid": 4, "lid": 4, "status": "Final", "date": "Today", "winner": "home", "channel": 83,
             "homeTeam": {"id": 40, "description": "Utah HC", "score": "4", "leagueAbbrev": "NHL"},
             "awayTeam": {"id": 41, "description": "Blackhawks", "score": "2", "leagueAbbrev": "NHL"}},
        ],
    },
}


@on("XMSports", "getProperties")
def sports_get_props(dest, args, conn):
    props = args.get("props", []) if isinstance(args, dict) else []
    if isinstance(props, str):
        props = [props]
    for p in props:
        if p == "status":
            H.B.send("XMSports", {"status": "READY"}, conn)
        elif p == "favorites":
            H.B.send("XMSports", {"favorites": {"favorites": SPORTS_STATE["favorites"]}}, conn)
        elif p == "currentScreen":
            H.B.send("XMSports", {"currentScreen": SPORTS_LEAGUES_SCREEN}, conn)


@on("XMSports", "enterSports")
def sports_enter(dest, args, conn):
    H.B.send("XMSports", {"enterSports": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)
    H.B.send("XMSports", {"currentScreen": SPORTS_LEAGUES_SCREEN}, conn)


@on("XMSports", "listButtonPress")
def sports_list_press(dest, args, conn):
    item_id = int(args.get("id", 1)) if isinstance(args, dict) else 1
    H.B.send("XMSports", {"listButtonPress": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)
    screen = SPORTS_SCORES_SCREENS.get(item_id, SPORTS_LEAGUES_SCREEN)
    H.B.send("XMSports", {"currentScreen": screen}, conn)


@on("XMSports", "backPressed")
def sports_back(dest, args, conn):
    H.B.send("XMSports", {"currentScreen": SPORTS_LEAGUES_SCREEN}, conn)


@on("XMSports", "requestLeaderboard")
def sports_leaderboard(dest, args, conn):
    H.B.send("XMSports", {"requestLeaderboard": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)
    H.B.send("XMSports", {
        "currentScreen": {
            "screenType": "TABLE", "date": "Today", "description": "Standings",
            "lid": 1, "sid": 1, "leagueAbbrev": "NFL",
            "headers": ["Team", "W", "L"],
            "rows": [["Chiefs", "10", "2"], ["Lions", "9", "3"], ["49ers", "8", "4"]],
        }
    }, conn)


@on("XMSports", "requestTeamInfo")
def sports_team_info(dest, args, conn):
    H.B.send("XMSports", {"requestTeamInfo": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)


@on("XMSports", "getTeamEventDateList")
def sports_schedule(dest, args, conn):
    H.B.send("XMSports", {"getTeamEventDateList": {"CmdResponse": {"errCode": "eSuccess"}}}, conn)


@on("XMSports", "setFavoriteTeam")
def sports_set_fav(dest, args, conn):
    if isinstance(args, dict):
        SPORTS_STATE["favorites"].append({
            "sportID": int(args.get("sportID", 1)),
            "leagueID": int(args.get("leagueID", 1)),
            "teamID": int(args.get("teamID", 1)),
        })
    H.B.send("XMSports", {"favorites": {"favorites": SPORTS_STATE["favorites"]}}, conn)


@on("XMSports", "removeFavoriteTeam")
def sports_remove_fav(dest, args, conn):
    idx = int(args.get("index", 0)) if isinstance(args, dict) else 0
    if 0 <= idx < len(SPORTS_STATE["favorites"]):
        SPORTS_STATE["favorites"].pop(idx)
    H.B.send("XMSports", {"favorites": {"favorites": SPORTS_STATE["favorites"]}}, conn)


# ---------------------------------------------------------------------------
# Traffic (XMTraffic & Navigation TMC) — All Vanilla Maps
# ---------------------------------------------------------------------------
TRAFFIC_EVENTS = [
    {"eventID": 1,  "road": "Building Site",      "description": "Heavy vehicles entering West Highway near Building Site", "delay": "5 mins", "severity": "Moderate"},
    {"eventID": 2,  "road": "Under the Bridge",   "description": "Crawl trail congestion under bridge",                    "delay": "8 mins", "severity": "Moderate"},
    {"eventID": 3,  "road": "The brink",          "description": "Drift spot caution on tight turns",                      "delay": "5 mins", "severity": "Low"},
    {"eventID": 4,  "road": "Highway 101",        "description": "Belasco downtown commute congestion",                    "delay": "6 mins", "severity": "Moderate"},
    {"eventID": 5,  "road": "Firwood Main St",    "description": "Logging trucks turning near sawmill",                    "delay": "4 mins", "severity": "Low"},
    {"eventID": 6,  "road": "Camp Rock Rd",       "description": "Blowing dust reducing visibility in Johnson Valley",     "delay": "7 mins", "severity": "Moderate"},
    {"eventID": 7,  "road": "Strada Statale",     "description": "Slow tourist traffic approaching Castelletto",           "delay": "5 mins", "severity": "Low"},
    {"eventID": 8,  "road": "Mountain Pass Rd",   "description": "Slick alpine curves near Apex Gas Station",              "delay": "6 mins", "severity": "Moderate"},
    {"eventID": 9,  "road": "Rennbahnstrasse",    "description": "Track event arrivals near ETK Experience Center",        "delay": "4 mins", "severity": "Low"},
    {"eventID": 10, "road": "Industrial Loop",    "description": "Container truck queue at Port Authority Gate 2",         "delay": "9 mins", "severity": "Moderate"},
]

TMC_EIS_EVENTS = [
    "<TEV>1<*><TMC>Heavy vehicles entering roadway<*><STR>Building Site<*><RRD>West Highway<*><GEO>-111.5470 39.4998<*><ICON>1<*><INF>8<*><MIN>5<*>",
    "<TEV>2<*><TMC>Rough trail and slow traffic<*><STR>Under the Bridge<*><RRD>Crawl Trails<*><GEO>-111.5410 39.5035<*><ICON>2<*><INF>8<*><MIN>8<*>",
    "<TEV>3<*><TMC>Steep cliff edge — slow down<*><STR>The brink<*><RRD>Drift Spots<*><GEO>-111.5520 39.4950<*><ICON>3<*><INF>8<*><MIN>5<*>",
    "<TEV>4<*><TMC>Sharp switchbacks ahead<*><STR>The hairpins<*><RRD>Drift Spots<*><GEO>-111.5495 39.4970<*><ICON>3<*><INF>8<*><MIN>4<*>",
    "<TEV>5<*><TMC>Loose rocks on climb<*><STR>Mountain Climb<*><RRD>Crawl Trails<*><GEO>-111.5440 39.5015<*><ICON>2<*><INF>8<*><MIN>10<*>",
    "<TEV>6<*><TMC>Steep descent caution<*><STR>Downhill<*><RRD>Crawl Trails<*><GEO>-111.5460 39.4980<*><ICON>2<*><INF>8<*><MIN>6<*>",
    "<TEV>7<*><TMC>Narrow canyon passage<*><STR>Canyon Climb<*><RRD>Crawl Trails<*><GEO>-111.5485 39.4960<*><ICON>2<*><INF>8<*><MIN>12<*>",
    "<TEV>8<*><TMC>Fuel stop congestion<*><STR>Canyon Fuel<*><RRD>West Highway<*><GEO>-111.5472 39.5001<*><ICON>1<*><INF>8<*><MIN>3<*>",
    "<TEV>9<*><TMC>Moderate commute congestion<*><STR>Market St<*><RRD>Highway 101<*><GEO>-122.4194 37.7749<*><ICON>1<*><INF>8<*><MIN>6<*>",
    "<TEV>10<*><TMC>Logging truck entering lane<*><STR>Sawmill Rd<*><RRD>Route 1<*><GEO>-69.0260 44.4288<*><ICON>2<*><INF>8<*><MIN>4<*>",
    "<TEV>11<*><TMC>Blowing dust advisory<*><STR>Camp Rock Rd<*><RRD>Dry Lakebed<*><GEO>-116.6388 34.4500<*><ICON>3<*><INF>8<*><MIN>7<*>",
    "<TEV>12<*><TMC>Slick alpine curves<*><STR>Apex Gas<*><RRD>Mountain Pass Rd<*><GEO>-121.6015 48.2554<*><ICON>3<*><INF>8<*><MIN>6<*>",
    "<TEV>13<*><TMC>Narrow village street<*><STR>Norte Center<*><RRD>Via Roma<*><GEO>14.8700 40.9797<*><ICON>2<*><INF>8<*><MIN>5<*>",
    "<TEV>14<*><TMC>Track day arrivals<*><STR>ETK Center<*><RRD>Rennbahnstrasse<*><GEO>6.9348 50.3329<*><ICON>1<*><INF>8<*><MIN>4<*>",
]


@on("XMTraffic", "requestTrafficEvents")
def traffic_request(dest, args, conn):
    H.B.send("XMTraffic", {"trafficEvents": TRAFFIC_EVENTS}, conn)


@on("Navigation", "TMC_SetTMCInfoNotification")
def nav_tmc_notify(dest, args, conn):
    tmc_info = int(args.get("tmcInfo", 0)) if isinstance(args, dict) else 0
    update_mode = int(args.get("updateMode", 0)) if isinstance(args, dict) else 0
    H.B.send("Navigation", {
        "TMC_SetTMCInfoNotification": {
            "tmcInfo": tmc_info,
            "updateMode": update_mode,
        }
    }, conn)


@on("Navigation", "Info_GetList")
def nav_info_get_list(dest, args, conn):
    input_eis = args.get("inputEIS", "") if isinstance(args, dict) else ""
    if "<IFT>TMC<*>" not in input_eis:
        return
    if "<RQT>group<*>" in input_eis:
        H.B.send("Navigation", {
            "Info_GetList": {
                "resultCode": 1,
                "respEIS": input_eis,
                "itemList": ["Accidents", "Construction", "Congestion"],
            }
        }, conn)
    elif "<RQT>stations<*>" in input_eis:
        H.B.send("Navigation", {
            "Info_GetList": {
                "resultCode": 1,
                "respEIS": input_eis,
                "itemList": [],
            }
        }, conn)
    elif "<TET>tmcOnRoute<*>" in input_eis:
        H.B.send("Navigation", {
            "Info_GetList": {
                "resultCode": 1,
                "respEIS": input_eis,
                "outputEIS": "<RTH>1<*><MIN>5<*>",
            }
        }, conn)
    else:
        H.B.send("Navigation", {
            "Info_GetList": {
                "resultCode": 1,
                "respEIS": input_eis,
                "itemList": TMC_EIS_EVENTS,
            }
        }, conn)


@on("Navigation", "Info_GetDetails")
def nav_info_get_details(dest, args, conn):
    input_eis = args.get("inputEIS", "") if isinstance(args, dict) else ""
    if "<IFT>TMC<*>" not in input_eis:
        return
    match = next((e for e in TMC_EIS_EVENTS if "<TEV>" in input_eis and input_eis.split("<TEV>")[1].split("<*>")[0] in e), TMC_EIS_EVENTS[0])
    H.B.send("Navigation", {
        "Info_GetDetails": {
            "resultCode": 1,
            "outputEIS": match,
        }
    }, conn)


BUFFER = 44 * 60
IR = {"fill": 0, "behind": 0, "paused": False, "ff": 0}


def ir_publish():
    fill_pct = min(100, IR["fill"] * 100 // BUFFER)
    play_pct = max(0, 100 - IR["behind"] * 100 // BUFFER)
    b = IR["behind"]
    xm_set("XMInstantReplay", "replayBufferStatus", {"fillPct": fill_pct, "playbackPct": play_pct,
                                                     "hours": b // 3600, "minutes": b // 60 % 60, "seconds": b % 60})
    xm_set("XMInstantReplay", "replayPlayStatus", {"pauseStatus": "PAUSE" if IR["paused"] else "PLAY",
                                                   "isLive": b == 0 and not IR["paused"], "fastForwardActive": IR["ff"] > 0,
                                                   "rewindActive": IR["ff"] < 0, "scanActive": False})


def _ir_move(delta):
    IR["behind"] = max(0, min(IR["fill"], IR["behind"] - delta))
    ir_publish()


for _cmd, _fn in {
    "live": lambda a: IR.update(behind=0, paused=False, ff=0),
    "pausePlayRelease": lambda a: IR.update(paused=not IR["paused"]),
    "seekPrevious": lambda a: IR.update(behind=min(IR["fill"], IR["behind"] + 30)),
    "seekForward": lambda a: IR.update(behind=max(0, IR["behind"] - 30)),
    "rewindPress": lambda a: IR.update(ff=1),
    "fastForwardPress": lambda a: IR.update(ff=1),
    "rewindRelease": lambda a: IR.update(ff=0),
    "fastForwardRelease": lambda a: IR.update(ff=0),
    "seekToPosition": lambda a: IR.update(behind=min(IR["fill"], max(0, (100 - int(a.get("percent", 100))) * BUFFER // 100))),
}.items():
    H._pending.append(("XMInstantReplay", _cmd, (lambda f: lambda d, a, c: (f(a), ir_publish()))(_fn)))
for _cmd in ("pausePlayPress", "scanPressed", "setIRMode", "requestPlaylist", "playFromPlaylist"):
    H._pending.append(("XMInstantReplay", _cmd, lambda dest, args, conn: None))


def _sxm_ticker():
    last_songs = {}
    last_lineup = last_cur = 0
    last_ver = _ART["ver"]
    lineup_dirty = False
    while True:
        time.sleep(1)
        try:
            songs = {n: now_playing(n) for n in NUMS}
            ver = _ART["ver"]
            if last_songs:
                cur, t = XM["channel"], time.time()
                song_changed = songs.get(cur) != last_songs.get(cur)
                if song_changed or (ver != last_ver and t - last_cur > 3):
                    last_cur = t
                    publish_current()
                if songs != last_songs or ver != last_ver:
                    lineup_dirty = True
                if lineup_dirty and t - last_lineup > 60:
                    last_lineup, lineup_dirty = t, False
                    publish_lineup()
                    if XM["favorites"]:
                        favorites_publish()
            last_songs, last_ver = songs, ver
            if H.B.mod("Audio").get("audioSource", {}).get("source") == "sat":
                IR["fill"] = min(BUFFER, IR["fill"] + 1)
                if IR["paused"]:
                    IR["behind"] = min(IR["fill"], IR["behind"] + 1)
                elif IR["ff"]:
                    _ir_move(IR["ff"] * 10)
                    continue
                elif IR["behind"] == 0 and IR["fill"] % 5:
                    continue
                ir_publish()
        except Exception as e:
            H.B.log("!!", f"sxm ticker {e!r}")


def init(B):
    try:
        import beamng_bridge
        beamng_bridge.init(B)
    except Exception as e:
        _log(f"beamng_bridge failed to start: {e!r}")

    B.prop_store("VehicleConfig")["destination"] = "2"
    global _XMP_INIT_OK
    if XMP_ON:
        try:
            _xmp_refresh_stations(publish=False)
            _xmp_refresh_feed()
            _XMP_INIT_OK = True
            _log(f"startup ok: {len(NUMS)} chans")
        except Exception as e:
            _log(f"startup failed: {e!r}")
    x = B.mod("XMApp")
    x.update({
        "appStatus": {"appStatus": "READY"},
        "advisoryMsg": {"advisoryMsg": "NO ERROR"},
        "signalStrength": {"signalStrength": 3},
        "ESN": {"ESN": ESN},
        "xmAppVersion": "SXV300 07.01.15",
        "audioSubscriptionStatus": {"subStatus": 1},
        "dataServicesSubscriptionStatus": {s: 1 for s in (
            "channelArtSubStatus", "fuelSubStatus", "graphicalWeatherSubStatus", "landWeatherSubStatus",
            "moviesSubStatus", "securityAlertsSubStatus", "sportsSubStatus", "trafficSubStatus")},
        "dataServicesState": [{"service": s, "state": "READY"} for s in ("fuel", "movies", "sports", "weather")],
        "availableChannelList": NUMS,
        "skippedChannelList": [],
        "lockedChannelList": [],
        "smartFavoritesStatus": {"smartFavoritesStatus": 1},
        "featuredFavoritesList": {"list": [
            {"bandID": 1, "name": "SXM Picks", "longName": "SiriusXM Picks", "verboseName": "SiriusXM Picks",
             "description": "Channels picked for you"},
            {"bandID": 2, "name": "Sports", "longName": "Sports Talk", "verboseName": "Sports Talk & Play-by-Play",
             "description": "Live sports talk"}]},
        "stationInfoList": [station(n) for n in NUMS],
        "currentStationInfo": station(XM["channel"], True),
    })
    B.mod("XMPresets")["localXMPresetList"] = presets_payload()

    active_favs_init = []
    for n in NUMS:
        artist, title = now_playing(n)
        for f in XM["favorites"]:
            if (f["favoriteType"] == "song" and f["song"] == title) or (f["favoriteType"] == "artist" and f["artist"] == artist):
                active_favs_init.append({"channel": n, "artist": artist, "song": title,
                                         "isActiveArtist": f["favoriteType"] == "artist", "isActiveSong": f["favoriteType"] == "song"})
                break

    B.mod("XMFavorites").update({"allFavorites": XM["favorites"], "activeFavorites": active_favs_init,
                                 "favAllowed": {"isArtistAllowed": True, "isSongAllowed": True}})

    B.mod("XMGameZone").update({"globalGameAlertStatus": {"Status": True}, "globalScoreAlertStatus": {"Status": True},
                                "currentTeamFavorites": gz_favorites_payload(), "leagueList": LEAGUES,
                                "activeScores": []})
    B.mod("XMTrafficJump").update({"trafficList": MARKETS, "jumpStatus": "JUMP_MARKET_NOT_SELECTED", "selectedMarket": 0})
    B.mod("XMInstantReplay").update({"replayBufferStatus": {"fillPct": 0, "playbackPct": 100, "hours": 0, "minutes": 0, "seconds": 0},
                                     "replayPlayStatus": {"pauseStatus": "PLAY", "isLive": True, "fastForwardActive": False,
                                                          "rewindActive": False, "scanActive": False},
                                     "numPlaylistItems": 0, "currentOffset": 0})

    B.mod("XMFuel").update({
        "status": "READY",
        "fuelTypes": FUEL_TYPES,
        "defaultFuelType": FUEL_STATE["defaultFuelType"],
        "favoriteStation": {"stationID": FUEL_STATE["favoriteStation"]},
        "closestStations": _fuel_stations_for_type(FUEL_STATE["defaultFuelType"]),
    })
    B.mod("XMLandWeather").update({
        "weather": _wx_forecast_payload(),
        "skiCondition": _wx_ski_payload(),
        "favorite": {"locationID": WX_STATE["favorite"]},
    })
    B.mod("XMMovies").update({
        "status": "READY",
        "currentLocation": {"latitude": 39499760, "longitude": -111547025},
        "theaters": MOVIE_THEATERS,
        "movies": [{"id": m["id"], "title": m["title"], "rating": m["rating"]} for m in MOVIES_CATALOG],
        "favoriteTheater": {},
    })
    B.mod("XMSports").update({
        "status": "READY",
        "currentScreen": SPORTS_LEAGUES_SCREEN,
        "favorites": {"favorites": SPORTS_STATE["favorites"]},
    })
    B.mod("XMTraffic").update({"trafficEvents": TRAFFIC_EVENTS})

    threading.Thread(target=_sxm_ticker, daemon=True).start()
    if XMP_ON:
        threading.Thread(target=_art_worker, daemon=True).start()
        threading.Thread(target=_xmp_poller, daemon=True).start()
        _log("poller started")
    else:
        _log("static data only")
