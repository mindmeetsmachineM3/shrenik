"""Story engine for the psychological-thriller page.
  1. discover()  : Gemini + Google Search finds ONE source worldwide (public-domain classic, documented historical case, or a real psychological phenomenon).
  2. write()     : Gemini writes an ORIGINAL 3-part Hinglish script from a fact sheet (never copies text).
  3. validate()  : structure, safety words, and a verbatim-overlap check against the fact sheet.
Without Gemini the hand-written LIBRARY is used.  RIGHTS RULES: classic = only public-domain works (author died before 1955), retold in our own words with credit;
case = documented facts, own words, 'kaha jaata hai' for disputed claims; concept = original fiction built on a real phenomenon. Modern copyrighted plots are never retold."""
import json
import os
import re
import sys
import time

MOTIFS = ["corridor", "window", "clock", "mirror", "peephole", "street", "house", "phone", "file", "door", "maze", "stairs", "card", "static", "forest", "tracks"]
SFX = ["none", "hit", "tick", "creak", "rain", "whisper", "knock", "static", "sting", "breath", "ping", "stamp", "glass", "whoosh", "door"]
PALETTES = ["ice", "blood", "sick", "violet", "amber"]
KINDS = ["classic", "case", "concept"]

RISKY = re.compile(r"(?i)(suicide|khudkushi|self[- ]?harm|rape|balaatkaar|molest|sexual|nude|porn|gore|dismember|mutilat|torture|beheaded|child abuse|bachche ko maar|"
                   r"hindu|muslim|christian|sikh|dalit|caste|jaati|religion|dharm|bjp|congress|modi|trump|politic|terror|isis|slur)")

SEEDS = [  # used only as hints when web search is unavailable (title, creator, year, kind)
    ("The Signal-Man", "Charles Dickens", 1866, "classic"), ("The Open Window", "Saki", 1914, "classic"), ("An Occurrence at Owl Creek Bridge", "Ambrose Bierce", 1890, "classic"),
    ("The Horla", "Guy de Maupassant", 1887, "classic"), ("William Wilson", "Edgar Allan Poe", 1839, "classic"), ("The Jolly Corner", "Henry James", 1908, "classic"),
    ("Hungry Stones (Kshudhita Pashan)", "Rabindranath Tagore", 1895, "classic"), ("Ward No. 6", "Anton Chekhov", 1892, "classic"), ("The Black Monk", "Anton Chekhov", 1894, "classic"),
    ("Markheim", "Robert Louis Stevenson", 1885, "classic"), ("The Judge's House", "Bram Stoker", 1891, "classic"), ("The Diary of a Madman", "Nikolai Gogol", 1835, "classic"),
    ("The Dancing Plague of 1518", "Strasbourg", 1518, "case"), ("The Tanganyika laughter epidemic", "Tanganyika", 1962, "case"), ("Phineas Gage", "Vermont", 1848, "case"),
    ("The Mattoon Gasser mass-hysteria scare", "Illinois", 1944, "case"), ("The Rosenhan experiment", "USA", 1973, "case"), ("Mass sleep-walking and the Kalachi village sleeping sickness", "Kazakhstan", 2013, "case"),
    ("Capgras delusion", "psychology", 1923, "concept"), ("Cotard delusion", "psychology", 1880, "concept"), ("Folie a deux (shared delusion)", "psychology", 1877, "concept"),
    ("Sleep paralysis hallucinations", "psychology", 0, "concept"), ("Gaslighting and the 1938 play Gas Light", "psychology", 1938, "concept"), ("The Mandela effect and false memory", "psychology", 0, "concept"),
    ("Fregoli delusion", "psychology", 1927, "concept"), ("Anterograde amnesia", "psychology", 0, "concept"), ("Hypnagogic voices", "psychology", 0, "concept"),
]


def sc(say, motif, text="", sfx="none", i=.5):
    return {"say": say, "motif": motif, "text": text, "sfx": sfx, "intensity": i}


# ------------------------------------------------------------------ hand-written fallback stories (all original wording)
LIBRARY = [
 {"id": "signalman", "title": "The Signal-Man", "kind": "classic", "tag": "CLASSIC · DICKENS · 1866", "palette": "ice",
  "credit": "Retold in our own words from 'The Signal-Man' by Charles Dickens (1866, public domain).",
  "hook": "Ek aawaaz jo har baar maut se pehle sunai deti thi.",
  "hashtags": ["#psychologicalthriller", "#classicstory", "#darkstories", "#mysterystory", "#storytimehindi", "#thrillerreels", "#dickens", "#shortstory"],
  "parts": [
   {"comment_q": "Ek parchhaai jo bhavishya batati hai... aap sunte toh?", "scenes": [
     sc("Railway line ke kinare ek akela signal-man. Raat ka sannata.", "tracks", "1866", "rain", .4),
     sc("Ek musafir upar se pukaarta hai... aur wo darr ke peeche hat jaata hai.", "window", "", "whisper", .5),
     sc("Wo kehta hai: aapki aawaaz bilkul uss jaisi thi, jo mujhe saalon se sataati hai.", "corridor", "", "none", .5),
     sc("Tunnel ke muh par ek parchhaai. Ek haath chehre par, doosra zor se hilta hua.", "street", "EK HAATH CHEHRE PAR", "sting", .7),
     sc("Aur jab bhi wo dikhti hai... kuch bura ho jaata hai.", "clock", "", "tick", .6),
     sc("Pehli baar dikhi, aur ghanton mein tunnel mein train ki bhayanak takkar.", "tracks", "", "hit", .8),
     sc("Aur aaj raat... wo phir wahin khadi hai.", "street", "PHIR WAHIN", "whisper", 1.0)]},
   {"comment_q": "Aapke hisaab se wo parchhaai kiske liye aayi thi?", "scenes": [
     sc("Signal-man ko wo parchhaai dobara dikhi thi.", "tracks", "PART 2", "none", .5),
     sc("Doosri baar dikhi, aur ek train mein ek yuvti ki achanak maut ho gayi.", "window", "", "hit", .7),
     sc("Musafir ne samjhaya: ye sirf aapka dimaag hai, aankhon ka dhokha.", "maze", "", "none", .5),
     sc("Par signal-man ka dukh ye tha ki wo kabhi saaf nahi bolti.", "clock", "", "tick", .6),
     sc("Wo bas chillaati hai: raasta saaf karo! Par kiske liye? Aur kab?", "corridor", "KISKE LIYE?", "whisper", .7),
     sc("Isliye har ghanti par uske kaan khade rehte the.", "clock", "", "tick", .8),
     sc("Agli shaam main pahuncha... tunnel ke paas ek aadmi khada tha. Ek haath chehre par.", "street", "EK HAATH CHEHRE PAR", "sting", 1.0)]},
   {"comment_q": "Kya wo bhavishya dekh raha tha ya sirf dimaag ka khel? Likho!", "scenes": [
     sc("Wo signal-man tha... ya wahi parchhaai? Main ruk gaya.", "street", "", "breath", .8),
     sc("Tabhi neeche se kuch log daude aaye. Ek ghabraya hua driver chilla raha tha.", "tracks", "", "whisper", .7),
     sc("Signal-man ko engine ne takkar maar di thi.", "tracks", "", "hit", 1.0),
     sc("Driver ne bataya: maine chillaakar kaha tha, neeche waale, raasta saaf karo!", "card", "WAHI SHABD", "sting", .7),
     sc("Aur bachne ke liye maine apna haath chehre par rakh liya tha.", "static", "", "static", .8),
     sc("Wahi shabd. Wahi ishaara. Wo sandesh signal-man ke liye hi tha.", "corridor", "", "sting", .9),
     sc("Aapko kya lagta hai: bhavishya ya dimaag ka khel?", "card", "AAPKA KYA KEHNA HAI?", "none", .4)]}]},

 {"id": "dancing1518", "title": "The Dancing Plague", "kind": "case", "tag": "TRUE CASE · STRASBOURG · 1518", "palette": "blood",
  "credit": "Based on documented history of the 1518 dancing plague in Strasbourg (historical records, encyclopedias). Retold in our own words; some details are disputed.",
  "hook": "1518: ek aurat naachti rahi... aur poora shehar uske peeche.",
  "hashtags": ["#truestory", "#historymystery", "#psychologicalthriller", "#darkhistory", "#mysteryfacts", "#storytimehindi", "#thrillerreels", "#1518"],
  "parts": [
   {"comment_q": "Kya sach mein dimaag aisa kar sakta hai? Likho!", "scenes": [
     sc("Julai 1518. Strasbourg. Ek aurat gali mein naachne lagi.", "street", "1518", "none", .5),
     sc("Na koi dhun, na koi sangeet. Wo bas naachti rahi... din bhar.", "clock", "", "tick", .6),
     sc("Raat aayi, wo rukti nahi. Agli subah bhi wahi.", "window", "", "rain", .5),
     sc("Ek hafte mein darjano log uske saath naachne lage.", "street", "", "whisper", .8),
     sc("Wo muskura nahi rahe the. Unki aankhon mein dar tha.", "mirror", "", "sting", .7),
     sc("Aur shehar ke bade afsar ek ajeeb faisla lene wale the.", "door", "", "creak", .7),
     sc("Unhone socha: inhe rokne ke bajaye... naachne diya jaaye.", "card", "NAACHNE DO", "hit", 1.0)]},
   {"comment_q": "Aapke hisaab se afsaron ka faisla sahi tha ya galat?", "scenes": [
     sc("Ek aurat ka naach poore shehar ki bimaari ban gaya tha.", "street", "PART 2", "none", .6),
     sc("Afsar maante the ki ye garam khoon ka rog hai. Ilaaj: naachte raho.", "file", "RECORDED", "stamp", .6),
     sc("Unhone manch banwaya, sangeetkaar bulaye, aur naachne ki jagah di.", "street", "", "whisper", .7),
     sc("Par naach rukne ke bajaye... badhta gaya. Kuch records mein sainkadon logon ka zikr hai.", "street", "", "none", 1.0),
     sc("Thakaan se log gir rahe the. Kuch ki jaan jaane ki bhi khabrein hain.", "stairs", "", "breath", .8),
     sc("Phir sabko ek pahaadi mandir le jaya gaya. Kaha jaata hai, laal joote pehna kar.", "house", "LAAL JOOTE", "sting", .8),
     sc("Aur wahan... ek ajeeb sannata chha gaya.", "forest", "", "whisper", 1.0)]},
   {"comment_q": "Aap kis theory ko maante ho: zeher ya dimaag? Likho!", "scenes": [
     sc("Pahaadi mandir, laal joote, aur ek rok-tok. Dheere dheere naach thama.", "house", "", "none", .7),
     sc("September aate-aate wo mahamari khatam ho gayi.", "clock", "SEPTEMBER 1518", "tick", .5),
     sc("Par wajah? Aaj bhi koi pakka nahi jaanta.", "maze", "", "none", .6),
     sc("Ek theory: ergot. Anaaj ki fafund, jo bhram paida kar sakti hai. Par ye vivaadit hai.", "file", "THEORY 1: ERGOT?", "stamp", .6),
     sc("Doosri: mass psychogenic illness. Jab dar aur tanaav dimaag par kabza kar lete hain.", "maze", "THEORY 2", "none", .7),
     sc("Us saal shehar mein bhookh aur beemari ka dar tha. Shayad shareer ne dimaag ki baat maan li.", "window", "", "rain", .6),
     sc("Aapko kya lagta hai: dimaag itna taaqatwar ho sakta hai?", "card", "DIMAAG KA KHEL?", "none", .4)]}]},

 {"id": "wrongwife", "title": "Ye Riya Nahi Hai", "kind": "concept", "tag": "ORIGINAL STORY · REAL CONDITION", "palette": "violet",
  "credit": "Original fiction inspired by the documented Capgras delusion (first described in 1923). Characters are imaginary.",
  "hook": "Usne kasam khaayi: ye meri biwi nahi hai.",
  "hashtags": ["#psychologicalthriller", "#thrillerstory", "#darkstories", "#mindgames", "#storytimehindi", "#thrillerreels", "#mysterystory", "#originalstory"],
  "parts": [
   {"comment_q": "Aap Aman ki jagah hote toh kya karte? Likho!", "scenes": [
     sc("Accident ke baad Aman ghar laut aaya. Par ghar ki ek cheez galat thi.", "house", "", "rain", .5),
     sc("Uski biwi Riya. Wahi chehra, wahi muskaan. Par Aman ko yakeen tha...", "window", "", "none", .5),
     sc("...ye Riya nahi hai.", "mirror", "YE RIYA NAHI HAI", "sting", .9),
     sc("Wo uski saari aadatein jaanti thi, uske jokes bhi. Par kuch toh alag tha.", "peephole", "", "breath", .6),
     sc("Raat ko Aman ne diary mein likha: Ye koi aur hai. Mujhe saboot chahiye.", "file", "SABOOT", "tick", .6),
     sc("Raat teen baje, kamre ka darwaza dheere se khula.", "door", "", "creak", .8),
     sc("Riya darwaze par khadi thi... haath mein camera liye.", "peephole", "03:00 AM", "knock", 1.0)]},
   {"comment_q": "Diary mein kiske akshar the? Aapka guess?", "scenes": [
     sc("Aman ne bhaagne ki koshish ki. Riya ne bas ek diary aage rakh di.", "door", "PART 2", "none", .6),
     sc("Usme Aman ke hi akshar the. Ek hi line, baar baar: Ye Riya nahi hai.", "file", "", "stamp", .7),
     sc("Aman chillaya: ye jhooth hai! Maine yeh kabhi nahi likha!", "static", "", "static", .8),
     sc("Riya ne phone par ek video chalaya. Aaj subah ka video.", "phone", "VIDEO 06:14 AM", "ping", .6),
     sc("Video mein Aman uth kar poochh raha tha: Aap kaun hain?", "mirror", "", "whisper", .8),
     sc("Phir wahi darr. Aur Riya wahi jawaab de rahi thi: Main tumhari biwi hoon.", "corridor", "", "breath", .7),
     sc("Aur video ke neeche ek number likha tha... jo Aman ko ghoor raha tha.", "card", "DIN 41", "sting", 1.0)]},
   {"comment_q": "Kya aap kisi apne ko roz naye sire se pyaar kar paoge?", "scenes": [
     sc("Din ikktalis. Aman ne screen par number dekha.", "card", "DIN 41", "hit", .8),
     sc("Daaktar ne ek rog ka naam bataya: Capgras. Ek asli, documented sthiti jahan insaan apno ko nakli maan leta hai.", "file", "CAPGRAS · 1923", "stamp", .6),
     sc("Dimaag chehra pehchaan leta hai, par apnepan ka ehsaas nahi jod paata.", "maze", "", "none", .6),
     sc("Aur har raat ki neend ke saath... sab mit jaata hai.", "clock", "", "tick", .7),
     sc("Riya har subah naye sire se apna parichay deti hai.", "window", "", "rain", .5),
     sc("Aaj Aman ne phir poochha: Aap kaun? Aur Riya muskuraayi: Main wahi hoon jo kal bhi thi.", "mirror", "", "breath", .6),
     sc("Kya aap kisi apne ko roz naye sire se pyaar kar paoge?", "card", "ROZ NAYE SIRE SE", "none", .4)]}]},
]


# ------------------------------------------------------------------ Gemini helpers
def _models():
    return [m for m in (os.getenv("PAGE_MODELS") or "gemini-3.6-flash,gemini-3.5-flash,gemini-3.7-flash").split(",") if m]


def _gem(prompt, search=False, temp=.8, total=170):
    """-> (parsed JSON, [source names]).  raises RuntimeError"""
    import requests
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("no GEMINI_API_KEY")
    end, last = time.time() + total, ""
    for m in _models() * (1 if search else 2):                  # web-search calls have a small daily quota: one try per model is enough
        if time.time() > end:
            break
        body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp}}
        if search:
            body["tools"] = [{"google_search": {}}]
        else:
            body["generationConfig"]["responseMimeType"] = "application/json"
        print(f"Gemini: asking {m}{' (web search)' if search else ''} ...", flush=True)
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=75)
            if r.ok:
                c = r.json()["candidates"][0]
                t = "".join(p.get("text", "") for p in c["content"]["parts"])
                t = re.sub(r"^```(?:json)?|```$", "", t.strip(), flags=re.M).strip()
                data = json.loads(t[t.index("{"): t.rindex("}") + 1])
                names = []
                for g in (c.get("groundingMetadata") or {}).get("groundingChunks") or []:
                    w = g.get("web") or {}
                    nm = (w.get("title") or "")[:48]
                    if nm and nm not in names:
                        names.append(nm)
                return data, names
            last = f"{m}: {r.status_code} {r.text[:100]}"
        except Exception as ex:
            last = f"{m}: {str(ex)[:100]}"
        print("Gemini:", last, file=sys.stderr)
        time.sleep(2)
    raise RuntimeError(last or "Gemini failed")


DISCOVER = """Find ONE gripping source for a short 3-part psychological-thriller Instagram story. Search the web worldwide (books, magazines, history/psychology articles).
Kind wanted this time: {kind}
- classic = a short story or novella that is in the PUBLIC DOMAIN (author died before 1955; e.g. on Project Gutenberg / Wikisource). Any country: Poe, Maupassant, Chekhov, Gogol, Tagore, Dickens, Saki, Bierce, Stevenson, Stoker, James and others.
- case = a well-documented historical case or event from reputable sources (Britannica, Smithsonian, history or psychology magazines), at least 40 years old, no private modern individuals.
- concept = a real, documented psychological phenomenon or condition (name, who described it and when) that an original fiction can be built on.
Do NOT pick the plot of a modern copyrighted book, film or series. Avoid anything about suicide, sexual violence, child harm, religion, caste or politics.
Already used (pick something different): {used}
Return ONLY JSON: {{"title":"","creator":"author or place","year":0,"country":"","kind":"{kind}","facts":["10-14 short beats or verified facts, in YOUR OWN WORDS, in order"],"twist":"the ending or revelation in one sentence","sources":["2-4 source names you really used"]}}"""

WRITE = """You are the scriptwriter of an Instagram page for psychological-thriller stories told as 3 Reels (Part 1/3, 2/3, 3/3) in HINGLISH (Hindi grammar, Roman letters, a few English words), narrated by a calm low voice.
SOURCE kind: {kind}   TITLE: {title}   CREATOR: {creator} ({year})
FACT SHEET (the only story material you may use):
{facts}
TWIST / ENDING: {twist}

RIGHTS AND SAFETY (strict):
- classic: retell in your OWN words and structure; never copy sentences; at most 4 consecutive words of the original. case: documented facts only, say "kaha jaata hai" for disputed claims, no invented quotes, no modern private persons.
  concept: write ORIGINAL fiction (invented characters with common first names) built on the real phenomenon; state the real facts correctly.
- Suspense by implication. No gore, no suicide or self-harm, no sexual content, no child harm, no religion, caste, politics or slurs, no real modern crime victims.
STRUCTURE:
- 3 parts. Each part has 6 or 7 scenes. Each scene "say" = ONE short spoken line, 6-16 words. Each part 70-100 spoken words in total.
- Part 1 scene 1 is a HOOK (a disturbing statement or question, within the first 8 words). Parts 1 and 2 END ON A CLIFFHANGER (last scene unsettling, unfinished feeling). Part 2 scene 1 = a recap of 8 words or fewer. Part 3 ends with the twist, then a final scene with ONE engagement question (max 14 words).
- Visual per scene: "motif" one of {motifs}; "sfx" one of {sfx}; "intensity" 0.2-1.0 (fear level); "text" = optional on-screen word(s), UPPERCASE, max 4 words and 24 characters (a date, a place, a key word).
- Think of what the viewer SEES: tracks/tunnel, window, clock, mirror, peephole, street with a figure, house, phone chat, case file, door, maze (mind), stairs, title card, static, forest.
Return ONLY JSON:
{{"title":"short Hinglish or English title","tag":"UPPERCASE label max 34 chars such as CLASSIC · POE · 1843 or TRUE CASE · 1518 or ORIGINAL STORY","hook":"one caption line, max 14 words","palette":"one of {palettes}",
 "hashtags":["8 relevant low-competition tags starting with #"],
 "parts":[{{"scenes":[{{"say":"","text":"","motif":"","sfx":"","intensity":0.5}}],"comment_q":"an easy question for the comments, max 12 words"}}]}}"""


def discover(kind, used):
    d, names = _gem(DISCOVER.format(kind=kind, used="; ".join(used[-40:]) or "none"), search=True, temp=.7)
    if not d.get("facts") or len(d["facts"]) < 6:
        raise RuntimeError("discovery returned too few facts")
    d["kind"] = kind
    d["sources"] = names or [str(s)[:48] for s in d.get("sources", [])][:4]
    return d


def _ngrams(text, n=7):
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def deva_share(s):
    letters = re.findall(r"[A-Za-zऀ-ॿ]", s)
    return sum(1 for c in letters if "ऀ" <= c <= "ॿ") / len(letters) if letters else 0.0


def validate(s, facts_text=""):
    parts = s.get("parts") or []
    if len(parts) != 3:
        raise ValueError("need exactly 3 parts")
    grams = _ngrams(facts_text) if facts_text else set()
    for pi, p in enumerate(parts):
        sc_ = p.get("scenes") or []
        if not 5 <= len(sc_) <= 8:
            raise ValueError(f"part {pi + 1}: need 6-7 scenes")
        words = 0
        for x in sc_:
            x["say"] = re.sub(r"\s+", " ", str(x.get("say", ""))).strip()
            n = len(x["say"].split())
            if not 4 <= n <= 22:
                raise ValueError(f"part {pi + 1}: a line has {n} words (4-22)")
            if deva_share(x["say"]) > .05:
                raise ValueError("Hinglish must be in Roman letters")
            words += n
            x["motif"] = x.get("motif") if x.get("motif") in MOTIFS else "corridor"
            x["sfx"] = x.get("sfx") if x.get("sfx") in SFX else "none"
            try:
                x["intensity"] = max(.1, min(1.0, float(x.get("intensity", .5))))
            except Exception:
                x["intensity"] = .5
            t = re.sub(r"\s+", " ", str(x.get("text") or "")).strip().upper()
            x["text"] = t[:24] if len(t.split()) <= 5 else ""
            if grams and _ngrams(x["say"]) & grams:
                raise ValueError("a line copies the fact sheet verbatim; rewrite in your own words")
        if not 55 <= words <= 125:
            raise ValueError(f"part {pi + 1}: {words} spoken words (need 70-100)")
        p["comment_q"] = str(p.get("comment_q") or "Aapko kya lagta hai? Comment mein likho!")[:120]
    blob = json.dumps(s, ensure_ascii=False)
    m = RISKY.search(blob)
    if m:
        raise ValueError(f'forbidden word "{m.group(0)}"')
    s["title"] = str(s.get("title") or "Dark Story")[:50]
    s["tag"] = str(s.get("tag") or "ORIGINAL STORY").upper()[:36]
    s["hook"] = str(s.get("hook") or "Ek kahani jo aapko raat bhar jagaye rakhegi.")[:140]
    s["palette"] = s.get("palette") if s.get("palette") in PALETTES else "ice"
    s["hashtags"] = [h if h.startswith("#") else "#" + h for h in s.get("hashtags", []) if isinstance(h, str)][:8] or ["#psychologicalthriller"]
    return s


def write(disc):
    facts = "\n".join("- " + f for f in disc["facts"])
    p = WRITE.format(kind=disc["kind"], title=disc["title"], creator=disc.get("creator", ""), year=disc.get("year", ""), facts=facts, twist=disc.get("twist", ""),
                     motifs=", ".join(MOTIFS), sfx=", ".join(SFX), palettes=", ".join(PALETTES))
    fb, last = "", None
    for k in range(3):
        try:
            data, _ = _gem(p + fb, search=False, temp=.85)
            return validate(data, facts + " " + disc.get("twist", ""))
        except Exception as ex:
            last = ex
            fb = f"\n\nYour previous reply was rejected: {ex}. Fix exactly that and return ONLY valid JSON."
            print(f"script rejected ({ex}); retry {k + 1}/3", file=sys.stderr)
    raise RuntimeError(f"script not usable: {last}")


def credit_for(disc):
    k, t, c, y = disc["kind"], disc["title"], disc.get("creator", ""), disc.get("year", "")
    src = ", ".join(disc.get("sources", [])[:3])
    if k == "classic":
        return f"Retold in our own words from '{t}' by {c} ({y}, public domain)."
    if k == "case":
        return f"Based on documented history ({src or 'historical records'}). Retold in our own words; some details are disputed."
    return f"Original fiction inspired by a real documented phenomenon: {t}. Characters are imaginary."


def make_story(state, rng, use_ai=True):
    """-> (story dict, how).  Rotates classic -> case -> concept; never repeats a title."""
    used = state.setdefault("used", [])
    n = state.get("count", 0)
    kind = KINDS[n % 3]
    why = ""
    if use_ai and os.getenv("GEMINI_API_KEY"):
        try:
            try:
                disc = discover(kind, used)
                how = f"web research: {disc['title']}"
            except Exception as ex:                                   # search down (often the daily web-search quota): pick a safe fallback
                print("discovery failed, using the seed list:", str(ex)[:150], file=sys.stderr)
                if kind == "case":                                    # a historical case needs checked facts: without search use a verified built-in case, else original fiction
                    lib = [x for x in LIBRARY if x["kind"] == "case" and x["id"] not in used and x["title"] not in used]
                    if lib:
                        s = json.loads(json.dumps(lib[0]))
                        s["source_title"] = s["title"]
                        return s, "built-in verified case (web search unavailable)"
                    kind = "concept"
                seeds = [x for x in SEEDS if x[3] == kind and x[0] not in used] or [x for x in SEEDS if x[3] == kind]
                t, c, y, _ = rng.choice(seeds)
                disc = {"title": t, "creator": c, "year": y, "kind": kind, "twist": "the ending as in the well-known source",
                        "facts": [f"Use only what you reliably know about '{t}' ({c}, {y}); keep every detail accurate and stay general where unsure."] * 6, "sources": []}
                how = f"seed list: {t}"
            s = write(disc)
            s.update(id=f"{time.strftime('%Y%m%d')}_{re.sub(r'[^a-z0-9]+', '', disc['title'].lower())[:18]}", kind=kind, credit=credit_for(disc), source_title=disc["title"])
            return s, how
        except Exception as ex:
            why = str(ex)[:160]
            print("AI story failed, using the built-in library:", ex, file=sys.stderr)
    pool = [x for x in LIBRARY if x["id"] not in used and x["title"] not in used] or LIBRARY
    s = json.loads(json.dumps(pool[0]))
    s["source_title"] = s["title"]
    return s, "built-in library (" + (why or "no GEMINI_API_KEY") + ")"


# ------------------------------------------------------------------ captions
def caption(s, part, handle=""):
    n = part
    head = s["hook"] if n == 1 else (f"{s['title']} · Part {n}/3")
    lines = [head, "", f"🎬 Part {n}/3 · {s['title']}"]
    if n == 1:
        lines += ["", "Part 2 aur Part 3 isi page par aaj hi aayenge. Follow karo taaki miss na ho 🔔"]
    elif n == 2:
        lines += ["", "Part 1 miss ho gaya? Page ki pehli reel dekho. Part 3 aaj hi aayega 🔔"]
    else:
        lines += ["", "Kahani khatam. Kal ek naya psychological thriller 🔔"]
    lines += ["", s["credit"], "(Kahani ka roop badla gaya hai; ye sirf manoranjan ke liye hai.)", "", s["parts"][n - 1]["comment_q"], "", " ".join(s["hashtags"][:8])]
    return "\n".join(lines)[:2150]


def first_comment(s, part):
    q = s["parts"][part - 1]["comment_q"]
    tail = {1: "Part 2 aaj hi aayega, follow karo 🔔", 2: "Part 3 jald hi aa raha hai 🔔", 3: "Kal ka thriller miss mat karna, follow karo 🔔"}[part]
    return f"{q} 👇\n{tail}"
