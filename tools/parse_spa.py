# Turn the harvested SPA statements (raw/spa/) into one row per person executed:
# data/executions.csv. Only facts are kept: date, place, nationality, sex,
# legal basis, offense, method, and a link to the statement.
#
# Each statement ends with the clause that carries out the sentence, e.g.
#   وتم تنفيذ حكم القتل تعزيرًا بالجاني/ X (سعودي الجنسية) يوم ... بمنطقة مكة المكرمة
# That clause names only the executed (the opening also names victims), so
# people, nationality and place are read from it.
#   python3 tools/parse_spa.py
import csv, datetime, glob, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'raw', 'spa', '*.json')
OUT = os.path.join(HERE, '..', 'data', 'executions.csv')
LINK = 'https://www.spa.gov.sa/'

# Diacritics and letter variants that the statements use interchangeably.
HARAKAT = re.compile('[ً-ْـ]')
FOLD = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ى': 'ي', 'ک': 'ك', 'ی': 'ي', '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4',
                      '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9'})

# Regions (المناطق), then cities the older statements name instead.
REGIONS = {
    'الرياض': 'Riyadh', 'مكة المكرمة': 'Makkah', 'مكه المكرمه': 'Makkah', 'المدينة المنورة': 'Madinah', 'المدينه المنوره': 'Madinah',
    'الشرقية': 'Eastern Province', 'الشرقيه': 'Eastern Province', 'القصيم': 'Qassim', 'عسير': 'Asir', 'تبوك': 'Tabuk', 'حائل': 'Hail',
    'الحدود الشمالية': 'Northern Borders', 'الحدود الشماليه': 'Northern Borders', 'جازان': 'Jazan', 'جيزان': 'Jazan', 'نجران': 'Najran',
    'الباحة': 'Al-Baha', 'الباحه': 'Al-Baha', 'الجوف': 'Al-Jouf'}
CITIES = {
    'جدة': ('Jeddah', 'Makkah'), 'جده': ('Jeddah', 'Makkah'), 'مكة': ('Mecca', 'Makkah'), 'مكه': ('Mecca', 'Makkah'), 'الطائف': ('Taif', 'Makkah'),
    'المدينة': ('Medina', 'Madinah'), 'ينبع': ('Yanbu', 'Madinah'), 'الدمام': ('Dammam', 'Eastern Province'), 'القطيف': ('Qatif', 'Eastern Province'),
    'الاحساء': ('Al-Ahsa', 'Eastern Province'), 'الخبر': ('Khobar', 'Eastern Province'), 'الجبيل': ('Jubail', 'Eastern Province'),
    'حفر الباطن': ('Hafr al-Batin', 'Eastern Province'), 'بريدة': ('Buraidah', 'Qassim'), 'بريده': ('Buraidah', 'Qassim'), 'عنيزة': ('Unaizah', 'Qassim'),
    'الرس': ('Ar Rass', 'Qassim'), 'ابها': ('Abha', 'Asir'), 'خميس مشيط': ('Khamis Mushait', 'Asir'), 'بيشة': ('Bisha', 'Asir'),
    'عرعر': ('Arar', 'Northern Borders'), 'رفحاء': ('Rafha', 'Northern Borders'), 'سكاكا': ('Sakaka', 'Al-Jouf'), 'القريات': ('Qurayyat', 'Al-Jouf'),
    'الخرج': ('Al-Kharj', 'Riyadh'), 'الدوادمي': ('Dawadmi', 'Riyadh'), 'المجمعة': ('Majmaah', 'Riyadh'), 'الزلفي': ('Zulfi', 'Riyadh'),
    'وادي الدواسر': ('Wadi ad-Dawasir', 'Riyadh'), 'شرورة': ('Sharurah', 'Najran'), 'صامطة': ('Samtah', 'Jazan'), 'القنفذة': ('Al-Qunfudhah', 'Makkah'),
    'الليث': ('Al-Lith', 'Makkah'), 'رابغ': ('Rabigh', 'Makkah'), 'العلا': ('AlUla', 'Madinah'), 'الوجه': ('Al-Wajh', 'Tabuk'), 'تيماء': ('Tayma', 'Tabuk')}

# Nationality adjectives, by stem; the ending changes with sex and number.
NATIONS = [
    ('سعود', 'Saudi'), ('يمن', 'Yemeni'), ('باكستان', 'Pakistani'), ('مصر', 'Egyptian'), ('سوري', 'Syrian'), ('اردن', 'Jordanian'),
    ('اثيوب', 'Ethiopian'), ('نيجير', 'Nigerian'), ('سودان', 'Sudanese'), ('صومال', 'Somali'), ('تشاد', 'Chadian'), ('هند', 'Indian'),
    ('افغان', 'Afghan'), ('ايران', 'Iranian'), ('عراق', 'Iraqi'), ('فلسطين', 'Palestinian'), ('لبنان', 'Lebanese'), ('بنجلاديش', 'Bangladeshi'),
    ('بنغلاديش', 'Bangladeshi'), ('سريلانك', 'Sri Lankan'), ('فلبين', 'Filipino'), ('اندونيس', 'Indonesian'), ('ارتير', 'Eritrean'),
    ('اريتر', 'Eritrean'), ('كويت', 'Kuwaiti'), ('بحرين', 'Bahraini'), ('تركي', 'Turkish'), ('مغرب', 'Moroccan'), ('تونس', 'Tunisian'),
    ('جزائر', 'Algerian'), ('ليب', 'Libyan'), ('موريتان', 'Mauritanian'), ('غان', 'Ghanaian'), ('كيني', 'Kenyan'), ('نيبال', 'Nepali'),
    ('تايلند', 'Thai'), ('بورم', 'Burmese'), ('ميانمار', 'Burmese'), ('صين', 'Chinese'), ('قطر', 'Qatari'), ('عمان', 'Omani'),
    ('اماراتي', 'Emirati'), ('سنغال', 'Senegalese'), ('مال', 'Malian'), ('كامير', 'Cameroonian'), ('اوغند', 'Ugandan'), ('غيني', 'Guinean'),
    # Spelling variants and typos seen in the statements.
    ('يماني', 'Yemeni'), ('سواداني', 'Sudanese'), ('نيجري', 'Nigerian'), ('باكتسان', 'Pakistani'), ('برماو', 'Burmese'),
    ('سيرلانك', 'Sri Lankan'), ('سيريلانك', 'Sri Lankan'), ('لانكي', 'Sri Lankan'), ('اندنوس', 'Indonesian'),
    ('جيبوت', 'Djiboutian'), ('امريك', 'American'), ('بنين', 'Beninese')]

# Offenses, from the opening clause; first match wins, so the order matters.
OFFENSES = [
    ('Terrorism', ('ارهاب', ' خليه', ' خلية', 'تنظيم', 'داعش', 'القاعده', 'القاعدة', 'خيانه', 'خيانة')),
    ('Drugs', ('مخدر', 'حشيش', 'امفيتامين', 'هيروين', 'كوكايين', 'كبتاجون', 'الكبتاجون', 'حبوب', 'افيون', 'مسكر')),
    ('Murder', ('قتل', 'قتله', 'طعن', 'اطلاق النار', 'خنق')),
    ('Rape or sexual assault', ('اغتصاب', 'الفاحشه', 'الفاحشة', 'هتك', 'التحرش')),
    ('Kidnapping', ('خطف', 'اختطاف')),
    ('Armed robbery', ('سطو', 'سلب', 'السرقه', 'السرقة', 'الحرابه', 'الحرابة')),
    ('Witchcraft', ('سحر', 'شعوذه', 'شعوذة')),
    ('Adultery', ('الزنا',)),
    ('Apostasy', ('ردة', 'رده', 'الردة')),
]
# Legal basis: the word right after "حكم القتل" ("القتل قصاصا", "القتل حدا", "القتل تعزيرا").
BASES = [('قصاص', 'Qisas (retribution)'), ('حد', 'Hadd (fixed by scripture)'), ('تعزير', "Ta'zir (judge's discretion)")]
BASIS_AT = re.compile(r'القتل\s*["«]?\s*(قصاص|حد|تعزير)')


def norm(s):
    return HARAKAT.sub('', s).translate(FOLD)


def nation(s):
    # The adjective right before الجنسية, e.g. "سعودي الجنسية" or "اثيوبيي الجنسية".
    m = re.search(r'([\u0621-\u064a]+)\s*(?:-\s*)?الجن[\u0621-\u064a]{0,2}سي[هة]', s)   # also the typo الجنيسية
    if not m:
        return None, None
    word = m.group(1)
    # "من الجنسية اليمنية": the adjective follows instead.
    after = re.match(r'\s*([\u0621-\u064a]+)', s[m.end():]) if word == 'من' else None
    if after:
        word = after.group(1)
    female = word.endswith('ه') or word.endswith('ة')
    for stem, name in NATIONS:
        if stem in word:
            return name, female
    return 'Other: ' + word, female


def place(clause):
    # "بمنطقة X" names a region; "بمحافظة X" or "ب X" a city.
    m = re.search(r'(?:بمنطقه|بمنطقة|في منطقه|في منطقة)\s+([ء-ي ]{2,25})', clause)
    if m:
        for k, v in REGIONS.items():
            if m.group(1).startswith(norm(k)):
                return v, ''
    for k, (city, region) in CITIES.items():
        if re.search(r'(?:ب|في |بمحافظه |بمحافظة |بمدينه |بمدينة )' + norm(k), clause):
            return region, city
    for k, v in REGIONS.items():
        if norm(k) in clause:
            return v, ''
    return '', ''


def people(clause):
    # Split "بالجناة / A (x الجنسية)، و/ B (y الجنسية)" into names, each with a
    # nationality; a plural nationality after the last name covers them all.
    # The names end where the date begins; older clauses with no date end at the
    # weekday, the place or the Ministry's closing words.
    # Inline numbering ("1- A 2- B") and brackets ("(A وB)") mark names, like slashes.
    clause = re.sub(r'(?:^|\s)\d{1,2}\s*[-.)/]\s*(?=[\u0621-\u064a])', ' / ', clause)
    clause = re.sub(r'(الجاني\S*|الجنا[هة])\s*\(', r'\1 / ', clause).replace(')', ' ')
    head = re.split(r'\s(?:اليوم|يوم|وذلك|بتاريخ|الموافق|الاحد|الاثنين|الثلاثاء|الاربعاء|الخميس|الجمعه|السبت)(?=[\s،,])|\d|ووزار|\sبمنطق|\sبمحافظ|\sفي محافظ|\sبمدين|//', clause)[0]
    # The names start after "بالجاني(ين)", "بالجناة", "بحق" or "في الجاني": mark the first with a slash.
    m = re.search(r'(?:الجاني[^\s/]*|الجنا[هة]|بحق|بقتل)\s*:?', head)
    if not m and '/' not in head:
        return []
    head = head[m.end():] if m else head
    if m and not head.strip().startswith('/'):
        head = '/ ' + head
    parts = [p for p in re.split(r'\s*(?:،|,)?\s*و\s*/|\s*/\s*|\s*[،,]\s*و(?=[\u0621-\u064a])|\s*[،,]\s*(?=[\u0621-\u064a]+\s+[\u0621-\u064a]+\s+[\u0621-\u064a]+)', head)[1:] if p.strip()]
    out, pending = [], []
    for p in parts:
        nat, fem = nation(p)
        name = re.split(r'\s*[-–—(•،,]', p)[0].strip()
        if NAT_ONLY.match(name) or not name or 'المذكور' in name:   # "X / سعودي الجنسية /": the part is X's nationality
            name = ''
        # Two names joined by "و" with no slash: "A بن B وC بن D".
        # Names joined by "و" with no slash: "A بن B وC بن D وE بن F".
        words, found, start = name.split(), [], 0
        for i in range(3, len(words) - 2):
            if words[i].startswith('و') and i - start >= 3 and len(words) >= 6:
                found.append(' '.join(words[start:i])); start = i
        if found:
            found.append(' '.join(words[start:]))
            pending += [found[0]] + [f[1:].strip() if f.startswith('و') else f for f in found[1:]]
        elif name:
            pending.append(name)
        if nat:
            out += [(n, nat, fem) for n in pending]
            pending = []
    nat, fem = nation(head)
    out += [(n, nat, fem) for n in pending]
    return out


COUNTS = [('ثلاث', 3), ('اربع', 4), ('خمس', 5), ('ست', 6), ('سبع', 7), ('ثماني', 8), ('ثمان', 8), ('تسع', 9), ('عشر', 10)]


def headcount(s):
    # The number of people a statement says it concerns: a dual ("الجانيين") is two,
    # "ثلاثة جناة" three, "(5) من الجناة" five. 1 when it says nothing.
    m = re.search(r'(\d{1,3})\s*\)?\s*(?:من\s+)?(?:الجنا[هة]|جنا[هة]|مدانين|مواطنين)', s)
    if m:
        return int(m.group(1))
    m = re.search(r'(ثلاث|اربع|خمس|ست|سبع|ثماني|ثمان|تسع|عشر)[هة]?\s+(?:من\s+)?(?:الجنا[هة]|جنا[هة]|مدانين)', s)
    if m:
        return dict(COUNTS)[m.group(1)]
    return 2 if re.search(r'الجانيين|جانيين|الجانيتين|جانيتين|مهربين|اثنين من|بيانان|مواطنين اقدما|بالمذكورين اثنين', s) else 1


def clean(n):
    # Trim a name's tail: its nationality, "اليوم" (today), "يحمل جواز ..." (carrying a passport).
    # Not "علي": it is also the name Ali.
    if not n:
        return n
    n = re.sub(r'\s*[\u0621-\u064a]+\s*الجن\S*سي[هة].*$|\s+يحمل\s.*$', '', n)
    n = re.sub(r'^(?:المدعو|الجندي بمرور \S+)\s+', '', n)   # "المدعو X" (one named X), a job title
    return re.sub(r'\s+اليوم$', '', n).strip(' \u200f\u200e') or n


def called(opening):
    # Terrorism statements name the person once, early: "المدعو/ X" ("the one called X").
    m = re.search(r'المدعو\s*/?\s*([\u0621-\u064a][\u0621-\u064a ]{5,70}?)\s*(?:[-–—(،,.]|$)', opening)
    if not m:
        return []
    nat, fem = nation(opening[m.end(1):m.end(1) + 40])
    return [(m.group(1).strip(), nat, fem)]


def actors(opening):
    # The people in "أقدم / A (x الجنسية) و/ B ... على ...": the clause before
    # "على" (on), so victims named after it are left out.
    # The "أقدم" that names people ("أقدم كل من / X"), not the one in the summary line.
    m = re.search(r'اقدم(?:\s+كل من)?\s*:?\s*/', opening)
    a = m.start() if m else opening.find('اقدم')
    if a < 0:
        return []
    # "على" (on) after the nationality, or before the deed; "علي" alone is also the name Ali.
    seg = opening[a:a + 1200]
    m = re.search(r'الجن\S*سي[هة]\s*[-–—)•،,]*\s*علي\s', seg) or re.search(r'\sعلي\s(?=(?:\S+\s){0,2}(?:ارتكاب|قتل|تهريب|ترويج|الاعتداء|اعتداء|خطف|اختطاف|سرق|سلب|اغتصاب|اطلاق|طعن|الانضمام|تمويل|حيازة|جلب|اقتحام|تكوين|السطو|استدراج|خنق|ضرب|حرق|دهس))', seg)
    seg = seg[:m.end()] if m else re.split(r'\sعلي\s', seg)[0]
    # No slash at all ("أقدم A, وB على"): the names start right after "أقدم".
    if '/' not in seg and not re.search(r'الجاني|الجنا[هة]|بحق', seg):
        bare = re.sub(r'\s+علي\s*$', '', re.sub(r'^اقدم(?:\s+كل من)?\s*:?\s*', '', seg))
        if len(bare.split()) >= 2 and not re.match(r'علي[هة]|ما\s', bare):   # a name, not "عليه المتهمون ..."
            seg = 'اقدم / ' + bare
    return people(seg)


ADDITION = re.compile(r'\s*/?\s*اضاف[هة]\s+(\S+).*$')       # "/ إضافة أولى": a statement's next part
PART_ORDER = ['اولي', 'ثانيه', 'ثانية', 'ثالثه', 'ثالثة', 'رابعه', 'رابعة', 'خامسه', 'خامسة', 'سادسه', 'سادسة']
NUMBERED = re.compile(r'(?:^|\s)(\d{1,3})\s*(?:[.\-)]|•)\s*([\u0621-\u064a][\u0621-\u064a ]{5,70}?)\s*(?:[.،,(\-]|(?=\s\d)|$)')
NAT_ONLY = re.compile(r'^[\u0621-\u064a]+\s*الجن[\u0621-\u064a]{0,2}سي[هة]$')   # a nationality, not a name
JUNK = re.compile(r'^(?:اليوم|الجاني|الجانيه|الجناه|الجانيين|كل من)\W*$|انتهي|(?:^|\s)(?:المنطق\S*|باب|كسر|الفاحش\S*|امراة|امرأة|ملابس\S*|تهديد|السلاح|يفعل|الغرف\S*|بتجريد|منزل\S*|سيارة|بالاعتداء|بقتل\S*|اطلاق|صدق|الحكم|الورث\S*|محكم\S*|القضاء|مطالبت\S*|القاصرين|المرا[هة]|اسمه|الحقيقي\S*|الامر|السامي|رقم|شقيقت\S*|وفق|مدين[هة]|بمدين[هة])(?:\s|$)|^(?:مقيم|الاول|المدع\S*)$|^\W*$|تحذر|الجنسي[هة]$')   # parse debris, not names
DEATH = re.compile(r'القتل|الاعدام|بقتل|بقتله|بقتلهم|رجم|حد الحرابه|حد الحرابة|الحكم عليهم بالقتل')


def bundles():
    # Join each statement with its additions ("/ إضافة أولى", "... ثانية"),
    # matched by day and title, in order.
    items = {}
    for f in sorted(glob.glob(RAW)):
        for it in json.load(open(f))['data']:
            items[it['uuid']] = it
    groups = {}
    for it in items.values():
        title = norm(it['title'])
        m = ADDITION.search(title)
        stem = ADDITION.sub('', title).strip(' /')
        day = datetime.datetime.fromtimestamp(it['published_at'], datetime.timezone.utc).date().isoformat()
        part = next((i + 1 for i, w in enumerate(PART_ORDER) if m and m.group(1).startswith(w)), 0 if not m else 9)
        groups.setdefault((day, stem[-60:]), []).append((part, it))
    # Same-day statements can share a title: each main item starts its own
    # bundle, and an addition joins the latest main item published before it.
    # Additions published before any main item join the first one.
    bundled = []
    for parts in groups.values():
        parts.sort(key=lambda x: x[1]['published_at'])
        mains = [x for x in parts if x[0] == 0] or parts[:1]
        own = {id(x[1]): [x] for x in mains}
        for x in parts:
            if any(x is m for m in mains):
                continue
            before = [m for m in mains if m[1]['published_at'] <= x[1]['published_at']]
            own[id((before or mains)[-1 if before else 0][1])].append(x)
        bundled += own.values()
    for parts in bundled:
        parts.sort(key=lambda x: (x[0], x[1]['published_at']))
        day = datetime.datetime.fromtimestamp(parts[0][1]['published_at'], datetime.timezone.utc).date().isoformat()
        # A tatweel used as a bullet ("ـ name.") would vanish in norm(): mark it first.
        yield day, parts[0][1], ' '.join(norm(re.sub(r'(^|[\s:])\u0640+\s', r'\1 • ', re.sub(r'<BR>|<br>|\s+', ' ', it.get('content') or ''))) for _, it in parts)


CONVICTED = re.compile(r'ادان[هة](?:\s+كل من)?\s*/\s*(.{4,3000}?)\s*بارتكاب')
BULLET = re.compile(r'•\s*([\u0621-\u064a][\u0621-\u064a ]{5,70}?)\s*[.،,]')


def listed(text):
    # The lists in mass execution statements, as (name, nationality, female):
    #   2019: "13. سعيد ..."   2016: "ـ عادل ... ."   2022: "إدانة/ X - يمني الجنسية - بارتكاب"
    out, want = [], 1
    for m in NUMBERED.finditer(text):
        if int(m.group(1)) == want:
            # Its own nationality, if the entry gives one: "47 • X - سعودي الجنسية."
            nat, fem = nation(text[m.end(2):m.end(2) + 40])
            out.append((m.group(2).strip(), nat, fem))
            want += 1
    if len(out) >= 3:
        return out
    out = []
    for m in CONVICTED.finditer(text):
        out += people('/ ' + m.group(1))
    if len(out) >= 3:
        return out
    out = [(m.group(1).strip(), None, None) for m in BULLET.finditer(text)]
    out = [o for o in out if not NAT_ONLY.match(o[0]) and not JUNK.search(o[0])]   # "• سعودي الجنسية •" is not a name
    return out if len(out) >= 3 else []


def main():
    rows, n, seen = [], 0, set()
    for day, it, text in bundles():
        title = norm(it['title'])
        # The Interior Ministry's own statements: "عام / ..." titles, without a quoted speaker (" : ").
        speaker = re.sub(r'وزار[هة] الداخلي[هة]\s*:', '', title.split('/', 1)[-1][:40])   # the Ministry itself may head its title
        if not re.match(r'\s*عام\s*/', title) or ' : ' in speaker or ': ' in speaker:
            continue
        # Older titles: "وزارة الداخلية تنفذ ...", the typo "تنفيد", or a bare "بيان".
        if not re.search(r'تنفيذ|تنفيد|تنفذ|بيان|القتل|قصاص|اقام[هة] (?:حد|الحدود)|انفاذ', title):
            continue

        # The closing clause, from the last "تم تنفيذ" on. Only death sentences count:
        # "تنفيذ حكم" also announces amputations and floggings.
        k = max(text.rfind('تم تنفيذ'), text.rfind('تم انفاذ'), text.rfind('نفذ ما تقرر'), text.rfind('ونفذ حكم'))
        clause = text[k:k + 900] if k >= 0 else ''
        if k < 0 and not re.search(r'تنفيذ|تنفيد|تنفذ|اقام|انفاذ', title):
            continue
        opening = text[:k] if k > 0 else text
        if not DEATH.search(title + ' ' + text[max(0, k - 700):k] + clause):   # the sentence is often just before the clause
            continue
        n += 1
        date = day
        m = re.search(r'(\d{4})\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})\s*م', clause) or re.search(r'(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})\s*م', clause)
        if m:
            g = m.groups()
            y, mo, d = (g[0], g[1], g[2]) if len(g[0]) == 4 else (g[2], g[1], g[0])
            if 1 <= int(mo) <= 12 and 1 <= int(d) <= 31:
                date = '%s-%02d-%02d' % (y, int(mo), int(d))

        # Place: one named in the closing clause; a list of regions means several.
        region, city = place(clause) if clause else ('', '')
        named = {v for k2, v in REGIONS.items() if norm(k2) in clause[:500]}
        if re.search(r'(?:في كل من|في كلا من)\s*مناطق', text[:900]) or len(named) >= 3:
            region, city = 'Several regions', ''
        if not region:
            region, city = place(title + ' ' + text[:300])
        b = BASIS_AT.search(title) or BASIS_AT.search(clause[:200])
        basis = next((v for k2, v in BASES if b and b.group(1) == k2), '')

        # The offense is told between "أقدم" (committed) and the arrest ("تمكنت").
        # Statements without "أقدم" tell it after the arrest: "تم القبض على X اثر قيامه بتهريب ...".
        a = opening.find('اقدم')
        if a >= 0:
            deed = re.split(r'تمكنت|وبفضل|وبعون', opening[a:a + 700])[0]
        else:
            b = opening.find('القبض')
            deed = re.split(r'اسفر|انتهي التحقيق|وباحالت', opening[b:b + 900])[0] if b >= 0 else ''
        offense = next((v for v, keys in OFFENSES if any(w in deed for w in keys)), 'Other or not stated')
        if offense.startswith('Other'):
            # Mass statements list the charges after the verse ("نصه"): terrorism or drugs only,
            # since "قتل" there is the sentence, not the crime.
            body = opening[max(0, opening.find('نصه')):]
            offense = next((v for v, keys in OFFENSES[:2] if any(w in body for w in keys)), offense)
        if basis.startswith('Qisas'):
            offense = 'Murder'

        # People: a numbered list, else the closing clause, else the opening.
        names = listed(text)
        if names:
            nat, fem = nation(text)
            if re.search(r'جميعهم من الجنسيه السعوديه|جميعهم من الجنسية السعودية|جميعهم سعوديو', text):
                nat, fem = 'Saudi', False
            who = [(x, n or nat, f if n else fem) for x, n, f in names]
        else:
            who = people(clause) or actors(opening) or called(opening) or [(None, None, None)]

        # Crucifixion (the body displayed after execution), from the sentence's own words:
        # "القتل والصلب", "بقتله وصلبه", "بصلبهما", "ثم صلبه". Not the Quran verse ("يصلبوا")
        # or a surname ("الصلبي"). "مع صلب الأخير منهما": only the last of the two named.
        crucified, whole = set(), False
        for cm in re.finditer(r'[^.]{0,300}(?:القتل والصلب|وصلبه|وصلبهما|وصلبهم|بصلبه|بصلبهما|بصلبهم|ثم صلبه|صلبه بعد|قتل وصلب|مع صلب)[^.]{0,40}', text):
            if 'مع صلب' in cm.group(0) and 'الاخير' in cm.group(0):
                near = re.findall(r'/\s*([\u0621-\u064a ]{5,60}?)(?=\s*(?:و\s*/|مع|$))', cm.group(0))
                crucified |= {x.split()[0] + ' ' + x.split()[-1] for x in near[-1:] if x.split()}
            else:
                whole = True
        whole = whole and not crucified
        # Two statements in one item ("بيانان"): each has its own closing clause.
        ends = [m.start() for m in re.finditer(r'(?:تم تنفيذ|ونفذ)\s+(?:حكم\s+)?(?:القتل|القصاص)', text)]
        if len(ends) >= 2 and not names:
            both, seen_n = [], set()
            for e in ends:
                for w in people(text[e:e + 900]):
                    if w[0] and w[0] not in seen_n:
                        seen_n.add(w[0]); both.append(w)
            if len(both) > len([w for w in who if w[0]]):
                who = both
        # A name runs to its nationality at most: "X فلبينيي الجنسية علي" is X.
        who = [(clean(n), a, b) for n, a, b in who]
        # Drop debris; a statement with no clean name still counts one person.
        who = [w for w in who if not (w[0] and (JUNK.search(w[0]) or len(w[0].split()) > 12))] or [(None, who[0][1] if who else None, who[0][2] if who else None)]
        # The statement's own headcount ("بالجانيين", "ثلاثة جناة") wins when fewer names were read:
        # the rest count as people whose names were not read.
        want = headcount(title + ' ' + clause[:200])
        if want > len(who):
            who += [(None, who[-1][1], who[-1][2])] * (want - len(who))
        # A nationality missing from the closing clause is often given where the
        # name first appears ("أقدم/ X -سعودي الجنسية- على ...").
        def fill(name, nat, fem):
            if nat or not name or len(name.split()) < 2:
                return name, nat, fem
            # Up to the deed ("على ..."), so a victim's nationality is never taken: a plural
            # after the last of several names ("و/ B - بحرينيي الجنسية -") covers them all.
            at = text.find(' '.join(name.split()[:2]))
            if at < 0:
                return name, nat, fem
            end = at + len(name)
            near = text[at:end] + re.split(r'\sعلي\s', text[end:end + 160])[0]
            return (name,) + nation(near)
        who = [fill(*w) for w in who]
        # "جميعهم من الجنسية اليمنية" ("all of them Yemeni") covers any still blank.
        m = re.search(r'(?:جميعهم|كلهم)\s+([^،.]{0,40}الجن[\u0621-\u064a]{0,2}سي[هة](?:\s+[\u0621-\u064a]+)?)', text)
        if m and len(who) > 1:
            allnat = nation(m.group(1))
            who = [w if w[1] else (w[0],) + allnat for w in who]
        who = [(None if w[0] and JUNK.search(w[0]) else w[0], w[1], w[2]) for w in who]   # debris left: a person, unnamed
        for name, nat, fem in who:
            # The same person announced twice (a re-issued statement) counts once.
            if name and (date, name) in seen:
                continue
            seen.add((date, name))
            key = name.split()[0] + ' ' + name.split()[-1] if name and name.split() else ''
            method = 'Crucified after execution, as sentenced' if whole or key in crucified else 'Not stated'
            rows.append({'date': date, 'region': region, 'city': city, 'nationality': nat or '', 'sex': 'female' if fem else 'male' if fem is not None else '',
                         'basis': basis, 'offense': offense, 'method': method, 'name_ar': name or '', 'statement': it['uuid'], 'link': LINK + it['uuid']})
    rows.sort(key=lambda r: r['date'])
    with open(OUT, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(n, 'execution statements,', len(rows), 'people')


main()
