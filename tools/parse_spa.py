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
FOLD = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ى': 'ي', 'ک': 'ك', 'ی': 'ي'})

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
    ('اماراتي', 'Emirati'), ('سنغال', 'Senegalese'), ('مال', 'Malian'), ('كامير', 'Cameroonian'), ('اوغند', 'Ugandan'), ('غيني', 'Guinean')]

# Offenses, from the opening clause; first match wins, so the order matters.
OFFENSES = [
    ('Terrorism', ('ارهاب', 'خليه', 'خلية', 'تنظيم', 'داعش', 'القاعده', 'القاعدة', 'خيانه', 'خيانة')),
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
    m = re.search(r'([ء-ي]+)\s*الجنسيه|([ء-ي]+)\s*الجنسية', s)
    if not m:
        return None, None
    word = m.group(1) or m.group(2)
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
    head = re.split(r'\s(?:يوم|وذلك يوم|بتاريخ)\s', clause)[0]
    parts = [p for p in re.split(r'\s*(?:،|,)?\s*و\s*/|\s*/\s*', head)[1:] if p.strip()]
    out, pending = [], []
    for p in parts:
        nat, fem = nation(p)
        name = re.split(r'\s*[-(]', p)[0].strip()
        pending.append(name)
        if nat:
            out += [(n, nat, fem) for n in pending]
            pending = []
    out += [(n, None, None) for n in pending]
    return out


def main():
    seen, rows = set(), []
    for f in sorted(glob.glob(RAW)):
        for it in json.load(open(f))['data']:
            if it['uuid'] in seen:
                continue
            seen.add(it['uuid'])
            text = norm(re.sub(r'<BR>|\s+', ' ', it.get('content') or ''))
            title = norm(it['title'])
            if 'تنفيذ' not in title:
                continue

            # The closing clause, from the last "تم تنفيذ" on.
            k = text.rfind('تم تنفيذ')
            clause = text[k:k + 900] if k >= 0 else ''
            opening = text[:k] if k > 0 else text
            date = datetime.datetime.fromtimestamp(it['published_at'], datetime.timezone.utc).date().isoformat()
            m = re.search(r'(\d{4})\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})\s*م', clause) or re.search(r'(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})\s*م', clause)
            if m:
                g = m.groups()
                y, mo, d = (g[0], g[1], g[2]) if len(g[0]) == 4 else (g[2], g[1], g[0])
                date = '%s-%02d-%02d' % (y, int(mo), int(d))
            region, city = place(clause) if clause else ('', '')
            if not region:
                region, city = place(title + ' ' + text[:300])
            b = BASIS_AT.search(title) or BASIS_AT.search(clause[:200])
            basis = next((v for k2, v in BASES if b and b.group(1) == k2), '')

            # The offense is told between "أقدم" (committed) and the arrest ("تمكنت").
            a = opening.find('اقدم')
            deed = opening[a:a + 700] if a >= 0 else opening[-700:]
            deed = re.split(r'تمكنت|وبفضل|وبعون', deed)[0]
            offense = next((v for v, keys in OFFENSES if any(w in deed for w in keys)), 'Other or not stated')
            if basis.startswith('Qisas'):
                offense = 'Murder'
            method = 'Crucifixion after beheading' if re.search(r'صلب(?:ه|هم|ه)?\s|وصلب', clause) else 'Not stated'
            who = people(clause) or [(None, None, None)]
            for name, nat, fem in who:
                rows.append({'date': date, 'region': region, 'city': city, 'nationality': nat or '', 'sex': 'female' if fem else 'male' if fem is not None else '',
                             'basis': basis, 'offense': offense, 'method': method, 'name_ar': name or '', 'statement': it['uuid'], 'link': LINK + it.get('sharable_link', '').split('spa.gov.sa/')[-1] if it.get('sharable_link') else ''})
    rows.sort(key=lambda r: r['date'])
    with open(OUT, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(len(seen), 'statements,', len(rows), 'people')


main()
