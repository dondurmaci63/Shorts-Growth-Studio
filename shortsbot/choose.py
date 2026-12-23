"""Which scene shows which sentence: the channel's theme, the AI's choice when valid, else the words."""

from __future__ import annotations

import re
import unicodedata

from .pixelkit import number_in

DEVICES = ("phone", "laptop", "watch", "earbuds", "tv", "router", "pc", "console", "camera", "battery",
           "charger", "keyboard", "server", "satellite", "robot", "car", "card")
TECH_VIEWS = ("outside", "board", "battery", "screen", "memory", "signal", "cable", "lens", "motor", "network", "lock")
COMMON_VIEWS = ("number", "compare", "timeline", "zoom")
# view -> the subjects it can draw (the first one is the default)
SUBJECTS = {
    "cell": ("animal", "plant"), "blood": ("flow", "clot", "white"),
    "organ": ("heart", "lung", "brain", "stomach", "eye", "bone", "skin"), "plant": ("tree", "leaf", "flower"),
    "dna": ("dna",), "animal": ("cat", "fish", "bird", "insect", "whale"), "microbe": ("bacteria", "virus"),
    "atom": ("O", "H", "C", "N", "NA", "CL", "FE", "S", "AU", "CA"),
    "molecule": ("water", "co2", "o2", "salt", "rust", "methane", "sugar"), "flask": ("flask", "beaker", "tube"),
    "crystal": ("ice", "salt", "metal", "diamond"), "gas": ("air",), "flame": ("candle", "burner", "wood"),
    "sample": ("nail", "ice", "road"),
    "map": ("route", "empire"), "castle": ("wall",), "ship": ("ship", "overland"), "scroll": ("scroll",),
    "tool": ("pot", "sword", "hammer", "wheel", "cannon", "coin", "crown"),
    "building": ("temple", "pyramid", "bridge", "road"), "crowd": ("soldiers", "workers"),
}
VIEWS = TECH_VIEWS + COMMON_VIEWS + tuple(SUBJECTS)
EVENTS = ("idle", "drop", "water", "heat", "cold", "charge", "tap", "signal", "hack", "slow", "fast", "crack",
          "flow", "grow", "vibrate", "scan", "block", "off")

PROMPT = (
    "- scenes: the pixel-art animation, one scene per sentence of the script, in the same order; the picture must"
    " literally show that sentence. Use at least 4 different views and never the same view twice in a row.\n"
    "  view, by subject (object names the thing shown):\n"
    "  technology: outside (the device in a real place; use it first) / board / battery / screen / memory /"
    " signal / cable / lens / motor / network / lock. object = the device.\n"
    "  " + " / ".join(f"{v} (object: {', '.join(s)})" for v, s in SUBJECTS.items()) + ".\n"
    "  any subject: number (one big number) / compare (two things side by side) / timeline (when it happened) /"
    " zoom (going down to a smaller scale).\n"
    "  event: what happens in that scene; pick the one that literally matches the sentence.\n"
    "  label, label2: names of the part being shown, 1-2 words, max 14 letters, or an empty string."
    " For compare they are the names of the two sides.\n"
    "  time: a time jump such as '2 SECONDS' or '1453' when time matters, else an empty string.\n"
    "  value: only for number (e.g. '80%', '3 BILLION') and compare (e.g. '20|80'), else an empty string."
    " Never invent a number that is not in the script.\n"
)

# ------------------------------------------------------------------ theme of a channel / video
_THEME_WORDS = {
    "tech": r"phone|batter|\bchip|wi-?fi|internet|\bapps?\b|computer|camera|screen|signal|router|software|\bai\b|"
            r"password|\busb\b|server|pixel|telefon|bilgisayar|ekran|sarj|technolog|teknoloji",
    "life": r"\bcells?\b|blood|heart|brain|\bbody\b|plant|\btrees?\b|animal|\bdna\b|\bgenes?\b|bacteri|virus|muscle|"
            r"\bskin\b|\bsleep|\blea(?:f|ves)|hucre|\bkan\b|beyin|vucut|hayvan|bitki|biyoloji|biology",
    "chem": r"atom|molecul|chemi|reaction|\bacid|\bions?\b|crystal|\bgas\b|flame|\brust|\bsalt\b|\bmetal|element|"
            r"oxygen|kimya|molekul|tepkime|\bmelts?\b",
    "history": r"ancient|empire|centur|\bwars?\b|\bking\b|roman|ottoman|castle|histor|\bin 1\d{3}\b|pharaoh|"
               r"medieval|\barmy\b|tarih|imparator|savas|osmanli|\bfetih",
}
_CHANNEL_WORDS = {"life": r"biolog|biyoloji", "chem": r"chemi|kimya", "history": r"histor|tarih",
                  "tech": r"tech|teknoloji|gadget"}


def plain(s: str) -> str:
    """Lower case without accents, so one word list serves Turkish and English."""
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower())
                   if not unicodedata.combining(c)).replace("ı", "i")


def theme_of(text: str, channel: dict | str | None = None) -> str:
    """The channel's own subject when it is clear, else the words of the video."""
    if isinstance(channel, dict):
        channel = f"{channel.get('name', '')} {channel.get('niche', '')}"
    named = [t for t, rx in _CHANNEL_WORDS.items() if re.search(rx, plain(channel or ""))]
    if len(named) == 1:
        return named[0]
    s = plain(text)
    points = {t: len(re.findall(rx, s)) for t, rx in _THEME_WORDS.items()}
    best = max(points, key=points.get)
    return best if points[best] else "tech"


# ------------------------------------------------------------------ words -> technology scenes
_VIEW_WORDS = (
    ("battery", r"batter|charg(?:e|ing)|lithium|\bion|mah\b|akku|bater|pil\b|sarj"),
    ("memory", r"\bram\b|memory|storage|\bssd\b|cache|apps? open|background app|hafiza|speicher|memoria"),
    ("screen", r"screen|display|pixel|touch|glass|oled|ekran|bildschirm|pantalla"),
    ("signal", r"wi-?fi|signal|antenna|radio|5g|4g|bluetooth|tower|gps|network bar|sinyal"),
    ("cable", r"cable|wire|usb|hdmi|fiber|ocean|kablo|kabel"),
    ("lens", r"camera|lens|photo|sensor light|kamera|foto"),
    ("motor", r"speaker|vibrat|sound|microphone|motor|hoparlor"),
    ("lock", r"privacy|secur|password|hack|spy|track|steal|scam|virus|permission|gizli|sifre"),
    ("network", r"\bai\b|chatgpt|gemini|claude|algorithm|cloud|internet|google|server|neural|yapay"),
    ("board", r"chip|processor|cpu|gpu|circuit|electr|transistor|heat|hot|water|islemci"),
)
_EVENT_WORDS = (
    ("water", r"water|wet|rain|liquid|\bsink|toilet|pool|moist|su(?:ya|yun)\b"),
    ("heat", r"heat|hot\b|burn|fire|flame|warm|overheat|temperature|explod|isin|yani"),
    ("cold", r"cold|freez|\bice\b|winter|soguk"),
    ("crack", r"crack|broke|shatter|smash|split|cannon|siege|attack|kiril|kusat"),
    ("drop", r"\bdrop|\bfall|\bfell\b|sink|dus(?:er|tu|unce)"),
    ("charge", r"charg|plug|sarj"),
    ("hack", r"hack|spy|steal|track|scam|virus|bacteria|malware|secretly"),
    ("block", r"block|stop|disable|turn(?:ing)? off|never|can't|cannot|no longer|prevent|close"),
    ("slow", r"slow|lag|wait|drain|old\b|yavas"),
    ("fast", r"fast|speed|quick|instant|boost|rush|hizli"),
    ("grow", r"swell|grow|expand|full|fill|more and more|forms?\b|built|sis(?:er|me)|buyu"),
    ("tap", r"\btap|touch|swipe|press|click|setting"),
    ("vibrate", r"vibrat|buzz|shake"),
    ("scan", r"scan|check|detect|find|hunt"),
    ("signal", r"signal|wi-?fi|bluetooth|5g|gps"),
)
_DEVICE_WORDS = (
    ("laptop", r"laptop|macbook|notebook"), ("keyboard", r"keyboard"), ("watch", r"\bwatch"),
    ("earbuds", r"earbud|airpod|headphone"), ("tv", r"\btv\b|television"), ("router", r"router|wi-?fi"),
    ("console", r"console|playstation|ps5|xbox|controller|game"), ("pc", r"\bpc\b|gpu|computer|windows"),
    ("server", r"server|data ?cent|cloud"), ("satellite", r"satellite|gps|space"), ("car", r"\bcar\b|tesla|vehicle"),
    ("robot", r"robot|\bai\b|chatgpt"), ("camera", r"\bcamera\b"), ("card", r"ssd|sd card|sim card"),
)

# ------------------------------------------------------------------ words -> the other themes (first match wins)
_WORDS = {
    "life": (
        ("dna", "dna", r"\bdna\b|\bgenes?\b|chromosom|genetic|kalitim"),
        ("microbe", "virus", r"virus|viru[sn]"),
        ("microbe", "bacteria", r"bacteri|germ|microbe|bakteri|mikrop|infect"),
        ("blood", "white", r"white (?:blood )?cell|immune|antibod|akyuvar|bagisik"),
        ("blood", "clot", r"platelet|clot|wound|bleed|\bcut\b|yara|kanama|pihti"),
        ("blood", "flow", r"blood|vessel|arter|\bvein|\bkan\b|damar|alyuvar"),
        ("plant", "leaf", r"\blea(?:f|ves)\b|sunlight|photosynth|yaprak|fotosentez"),
        ("plant", "flower", r"flower|pollen|bloom|cicek"),
        ("plant", "tree", r"\broots?\b|trunk|\btrees?\b|\bplants?\b|seed|agac|\bkok|bitki"),
        ("organ", "lung", r"lung|breath|akciger|nefes"), ("organ", "brain", r"brain|neuron|memor|sleep|beyin|uyku"),
        ("organ", "stomach", r"stomach|digest|\bfood\b|\bgut\b|mide|sindir"),
        ("organ", "eye", r"\beyes?\b|vision|\bsee[s ]|\bgoz"), ("organ", "bone", r"\bbones?\b|skeleton|kemik"),
        ("organ", "skin", r"\bskin\b|sweat|\bderi\b|\bcilt"), ("organ", "heart", r"heart|kalp|\bpulse|\bbeat"),
        ("animal", "whale", r"whale|dolphin|balina|yunus"), ("animal", "fish", r"fish|shark|octopus|balik"),
        ("animal", "bird", r"\bbirds?\b|wing|feather|\bkus"),
        ("animal", "insect", r"\bbees?\b|insect|\bants?\b|mosquito|spider|\bari\b|bocek|karinca"),
        ("animal", "cat", r"\bcats?\b|\bdogs?\b|animal|mammal|hayvan|kedi|kopek"),
        ("cell", "plant", r"leaf cell|plant cell|chloroplast"),
        ("cell", "animal", r"\bcells?\b|hucre|membrane|nucleus|mitochond"),
    ),
    "chem": (
        ("molecule", "rust", r"rust forms|iron oxide|pas olus"),
        ("atom", "", r"\bions?\b|charged atom|\batoms?\b|electrons?\b|protons?\b|elektron|iyon"),
        ("flame", "burner", r"flame|\bfire|\bburn|combust|alev|ates\b|yanar"),
        ("flame", "candle", r"candle|\bwax\b|\bmum\b"),
        ("gas", "air", r"\bgas(?:es)?\b|steam|vapou?r|pressure|\bgaz\b|buhar|basinc"),
        ("sample", "road", r"road|\byol"),
        ("crystal", "ice", r"crystal of water|freez|snowflake|ice is|kristal|\bdonar"),
        ("crystal", "diamond", r"diamond|elmas"), ("crystal", "salt", r"salt crystal|tuz kristal"),
        ("crystal", "metal", r"crystal|lattice|solid metal"),
        ("sample", "nail", r"\brust|\biron\b|\bnail|demir|civi|\bpas\b"),
        ("sample", "ice", r"\bice\b|\bbuz\b|melt|erir"),
        ("molecule", "co2", r"carbon dioxide|\bco2\b|karbondioksit"), ("molecule", "methane", r"methane|metan"),
        ("molecule", "sugar", r"sugar|glucose|seker"),
        ("molecule", "water", r"molecul|\bbonds?\b|water|\bh2o\b|molekul|\bbag\b|\bsu\b"),
        ("flask", "", r"react|\bacid|\bbase\b|\bmix|solution|liquid|dissolv|experiment|tepkime|asit|cozelti|karis"),
    ),
    "history": (
        ("timeline", "", r"\b(?:in|since) 1?\d{3}\b|yilinda"),
        ("scroll", "scroll", r"scroll|letter|\bwrote|written|\bbooks?\b|message|\blaws?\b|document|mektup|kitap|yazi"),
        ("ship", "overland", r"(?:ships?|gemi).*(?:over land|dragged|karadan)|karadan.*gemi"),
        ("ship", "ship", r"\bships?\b|fleet|\bsail|harbou?r|\bnavy|voyage|gemi|liman|donanma"),
        ("castle", "wall", r"castle|\bwalls?\b|siege|fortress|\bkale\b|\bsur|kusatma|battle"),
        ("crowd", "workers", r"workers|slaves|builders|isci|kole"),
        ("crowd", "soldiers", r"soldier|\barmy|armies|march|people|asker|\bordu|\bhalk"),
        ("building", "road", r"\broads?\b|\byollar"), ("building", "pyramid", r"pyramid|piramit|pharaoh|firavun"),
        ("building", "bridge", r"bridge|aqueduct|kopru"),
        ("building", "temple", r"temple|palace|cathedral|built|\bbuild|tapinak|saray|insa"),
        ("map", "empire", r"empire grew|conquer|imparatorluk|fethet"),
        ("map", "route", r"\bmap|\bseas?\b|city|empire|border|route|travel|between|harita|sehir|deniz"),
        ("tool", "sword", r"sword|kilic"), ("tool", "cannon", r"cannon|\btop(?:u|lar)"),
        ("tool", "wheel", r"wheel|tekerlek"), ("tool", "hammer", r"hammer|blacksmith|cekic"),
        ("tool", "coin", r"coin|money|gold|\btax|\bpara|altin|vergi"),
        ("tool", "crown", r"crown|\bking|queen|emperor|sultan|\bkral|padisah"),
        ("tool", "pot", r"\bpots?\b|clay|invent|discover|artifact|icat|kesf"),
        ("timeline", "", r"\byears?\b|centur|\b1\d{3}\b|\bago\b|\byil|yuzyil"),
    ),
}
# When a sentence only repeats what is on screen: a closer look at the same subject.
_CLOSER = {"life": (("cell", "animal"), ("zoom", ""), ("dna", "dna")),
           "chem": (("zoom", ""), ("flask", "flask"), ("molecule", "water")),
           "history": (("map", "route"), ("scroll", "scroll"), ("crowd", "soldiers"))}
_SYMBOLS = (("O", r"oxygen|oksijen"), ("H", r"hydrogen|hidrojen"), ("C", r"carbon|karbon"), ("N", r"nitrogen|azot"),
            ("NA", r"sodium|salt|sodyum|\btuz"), ("CL", r"chlorine|klor"), ("FE", r"\biron|rust|demir"),
            ("S", r"sul(?:f|ph)ur|kukurt"), ("AU", r"\bgold|altin"), ("CA", r"calcium|kalsiyum"))


def _match(table, s, default):
    s = plain(s)
    return next((name for name, rx in table if re.search(rx, s)), default)


def _hits(theme: str, s: str) -> list[tuple[str, str]]:
    s = plain(s)
    return [(view, sub) for view, sub, rx in _WORDS[theme] if re.search(rx, s)]


def _subject(view: str, wanted: str, sentence: str, topic: str) -> str:
    """The subject a view draws: the asked one when it knows it, else from the words."""
    known = SUBJECTS.get(view)
    if not known:
        return ""
    for x in known:
        if x.lower() == str(wanted or "").lower():
            return x
    if view == "atom":
        return _match(_SYMBOLS, sentence, _match(_SYMBOLS, topic, "O"))
    for text_ in (sentence, topic):
        for theme in _WORDS:
            sub = next((s for v, s in _hits(theme, text_) if v == view and s), "")
            if sub:
                return sub
    return known[0]


def _from_words(theme: str, i: int, n: int, s: str, topic: str, prev: tuple) -> tuple[str, str]:
    hits = _hits(theme, s)
    if number_in(s) and not hits:
        return "number", ""
    if not hits and i in (0, n - 1):
        hits = _hits(theme, topic)
    for view, sub in hits:
        if (view, sub or _subject(view, "", s, topic)) != prev:
            return view, sub
    for view, sub in _CLOSER[theme][i % 3:] + _CLOSER[theme]:
        if view != prev[0]:
            return view, sub
    return "zoom", ""


def scenes_for(sentences: list[str], planned: list | None = None, topic: str = "",
               theme: str | None = None) -> list[dict]:
    """One clean scene per sentence: the AI's choice where valid, else chosen from the words."""
    planned = [x for x in planned or [] if isinstance(x, dict)]
    theme = theme or theme_of(topic + " " + " ".join(sentences))
    main = _match(_DEVICE_WORDS, topic + " " + " ".join(sentences[:2]), "phone")
    out: list[dict] = []
    n = len(sentences)
    for i, s in enumerate(sentences):
        # the AI may return more or fewer scenes than sentences: spread them over the script
        p = planned[min(len(planned) - 1, i * len(planned) // max(1, n))] if planned else {}
        prev = (out[-1]["view"], out[-1]["device"]) if out else ("", "")
        view = p.get("view") if p.get("view") in VIEWS else ""
        wanted = p.get("device")
        if not view:
            if theme == "tech":
                view = "outside" if i == 0 else _match(_VIEW_WORDS, s, _match(_VIEW_WORDS, topic, "board"))
            else:
                view, wanted = _from_words(theme, i, n, s, topic, prev)
        ev = p.get("event") if p.get("event") in EVENTS else _match(_EVENT_WORDS, s, "idle" if view == "outside" else "flow")
        if view in SUBJECTS:
            dev = _subject(view, wanted, s, topic)
        else:
            dev = wanted if wanted in DEVICES else main if theme == "tech" else ""
        sc = {"view": view, "device": dev, "event": ev,
              **{k: str(p.get(k) or "")[:18] for k in ("label", "label2", "time", "value")}}
        if view == "number" and not re.search(r"\d", sc["value"]):
            sc["value"] = number_in(s)
            if not sc["value"]:
                sc["view"] = "board" if theme == "tech" else "zoom"
        if view == "timeline" and not sc["time"]:
            sc["time"] = number_in(s)
        out.append(sc)
    if theme == "tech" and out and out[0]["view"] != "outside":
        out[0]["view"] = "outside"
    return out
