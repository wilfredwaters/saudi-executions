# Build data.js for the page from data/*.csv.
#
#   executions.csv  one row per person executed (tools/parse_spa.py; SPA statements)
#   alqst_2019.csv  ALQST's named list for 2019, used for any year SPA rows lack
#   annual.csv      yearly totals: Amnesty 1985-2015, NGO totals since
#   deathrow.csv    death-row cases known to ESOHR (no official total exists)
#   demands.csv     protests and appeals, drawn as arcs to the Royal Court
#   children.csv    people executed for offenses when they were children
#   moments.csv     plain-language captions for key moments, with sources
#   amnesty_nationality.csv  Amnesty's 1985-May 2008 count of foreigners executed, by nationality
#
# Each person becomes a short array of indexes into lookup lists (see FIELDS),
# so 3,000 people stay small.
import sys
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
OUT = os.path.join(HERE, '..', 'data.js')
FIELDS = ['region', 'city', 'nationality', 'sex', 'basis', 'offense', 'method', 'child', 'source']
ROYAL_COURT = {'name': 'Al-Yamamah Palace, Riyadh: the Royal Court', 'lat': 24.6654, 'lon': 46.6406}

# Where each region's and city's dots go: the city itself, or the region's capital.
PLACES = {
    'Riyadh': (24.7136, 46.6753), 'Makkah': (21.4225, 39.8262), 'Madinah': (24.4686, 39.6142), 'Eastern Province': (26.4207, 50.0888),
    'Qassim': (26.3260, 43.9750), 'Asir': (18.2164, 42.5053), 'Tabuk': (28.3838, 36.5550), 'Hail': (27.5114, 41.7208),
    'Northern Borders': (30.9753, 41.0381), 'Jazan': (16.8892, 42.5511), 'Najran': (17.5656, 44.2289), 'Al-Baha': (20.0129, 41.4677),
    'Al-Jouf': (29.9697, 40.2064),
    'Jeddah': (21.5433, 39.1728), 'Mecca': (21.4225, 39.8262), 'Taif': (21.2703, 40.4158), 'Medina': (24.4686, 39.6142),
    'Yanbu': (24.0890, 38.0637), 'Dammam': (26.4207, 50.0888), 'Qatif': (26.5654, 49.9964), 'Al-Ahsa': (25.3833, 49.5867),
    'Khobar': (26.2794, 50.2083), 'Jubail': (27.0046, 49.6460), 'Hafr al-Batin': (28.4328, 45.9708), 'Buraidah': (26.3260, 43.9750),
    'Unaizah': (26.0843, 43.9935), 'Ar Rass': (25.8694, 43.4973), 'Abha': (18.2164, 42.5053), 'Khamis Mushait': (18.3000, 42.7333),
    'Bisha': (19.9861, 42.5958), 'Arar': (30.9753, 41.0381), 'Rafha': (29.6264, 43.4931), 'Sakaka': (29.9697, 40.2064),
    'Qurayyat': (31.3317, 37.3428), 'Al-Kharj': (24.1554, 47.3346), 'Dawadmi': (24.5075, 44.3922), 'Majmaah': (25.9039, 45.3456),
    'Zulfi': (26.2994, 44.8156), 'Wadi ad-Dawasir': (20.4607, 44.7802), 'Sharurah': (17.4833, 47.1167), 'Samtah': (16.5964, 42.9447),
    'Al-Qunfudhah': (19.1264, 41.0789), 'Al-Lith': (20.1500, 40.2667), 'Rabigh': (22.7986, 39.0349), 'AlUla': (26.6085, 37.9232),
    'Al-Wajh': (26.2283, 36.4636), 'Tayma': (27.6333, 38.5500)}

# ALQST's place spellings, to the names above.
ALQST_PLACE = {
    'jeddah': ('Makkah', 'Jeddah'), 'riyadh': ('Riyadh', ''), 'tabuk': ('Tabuk', ''), 'al jowf': ('Al-Jouf', ''), 'al jouf': ('Al-Jouf', ''),
    'medina': ('Madinah', 'Medina'), 'almadinah': ('Madinah', 'Medina'), 'dammam': ('Eastern Province', 'Dammam'), 'mecca': ('Makkah', 'Mecca'),
    'hafar al batin': ('Eastern Province', 'Hafr al-Batin'), 'najran': ('Najran', ''), 'njran': ('Najran', ''), 'abha': ('Asir', 'Abha'),
    'al qassim': ('Qassim', ''), 'al qassem': ('Qassim', ''), 'jazan': ('Jazan', ''), 'assir': ('Asir', ''), 'aseer': ('Asir', ''),
    'albaha': ('Al-Baha', ''), 'al baha': ('Al-Baha', ''), 'jubail': ('Eastern Province', 'Jubail'), 'al ahsa': ('Eastern Province', 'Al-Ahsa'),
    'al taif': ('Makkah', 'Taif'), 'al qatif': ('Eastern Province', 'Qatif')}
ALQST_OFFENSE = {'drug trafficking': 'Drugs', 'murder': 'Murder', 'rape': 'Rape or sexual assault'}
ALQST_URL = 'https://www.alqst.org/en/saudi-executions-2019'


def read(name):
    path = os.path.join(DATA, name)
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []


def alqst_rows():
    # ALQST 2019: English columns, ALQST's own place and offense words.
    out = []
    for r in read('alqst_2019.csv'):
        region, city = ALQST_PLACE.get(r['place'].strip().lower(), ('', ''))
        off = r['reason'].strip().lower()
        offense = 'Terrorism' if 'terror' in off else ALQST_OFFENSE.get(off, 'Other or not stated')
        out.append({'date': r['date'], 'region': region, 'city': city, 'nationality': r['nationality'].strip().title().replace('Philippines', 'Filipino').replace('Chad', 'Chadian'),
                    'sex': '', 'basis': '', 'offense': offense, 'method': 'Not stated', 'name': r['name_en'], 'link': ALQST_URL, 'source': 'ALQST'})
    return out


def main():
    spa = read('executions.csv')
    for r in spa:
        r['source'] = 'SPA'
    years = {r['date'][:4] for r in spa}
    people = spa + [r for r in alqst_rows() if r['date'][:4] not in years]

    # Child at the time of the offense: named by an NGO or the UN, matched by date (and region where known).
    kids = read('children.csv')
    for r in people:
        r['child'] = 'Not known'
    for k in kids:
        # Matched by date and a distinctive part of the Arabic name; unmatched ones stay unshown.
        same = [r for r in people if r['date'] == k['date'] and k['match_ar'] and k['match_ar'] in (r.get('name_ar') or '')]
        if len(same) > 1:
            print('child match not unique:', k['name'], len(same))
        if same:
            same[0]['child'] = 'Child at the time, per NGOs'
            same[0]['kid'] = k['name']

    # Lookup lists, most common first, so the legend lists them that way.
    lists = {}
    for f in FIELDS:
        counts = {}
        for r in people:
            counts[r[f] or 'Not stated'] = counts.get(r[f] or 'Not stated', 0) + 1
        lists[f] = sorted(counts, key=lambda k: -counts[k])
    rows = []
    for r in sorted(people, key=lambda r: r['date']):
        rows.append([r['date']] + [lists[f].index(r[f] or 'Not stated') for f in FIELDS] + [r.get('name_ar') or r.get('name', ''), r.get('link', ''), r.get('kid', '')])

    data = {'fields': FIELDS, 'lists': lists, 'rows': rows,
            'places': {k: list(v) for k, v in PLACES.items()}, 'court': ROYAL_COURT,
            'annual': read('annual.csv'), 'deathrow': read('deathrow.csv'), 'demands': demands(), 'children': kids, 'moments': read('moments.csv'),
            'amnestyNat': read('amnesty_nationality.csv')}
    with open(OUT, 'w') as fh:
        fh.write('window.DATA = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('data.js:', len(rows), 'people,', len(data['demands']), 'demands, years', min(r[0] for r in rows)[:4], 'to', max(r[0] for r in rows)[:4])



# A joint statement is one row in demands.csv. It becomes one arc per signatory, from each
# group's headquarters (signatories.csv) to the group that sent it (the row's own place), then
# one arc, the lead row, from the sender to the Royal Court. The sender signs too: its own
# signatory row draws no arc of its own. "placed" says how sure the place is: city (its
# headquarters), office (an office it lists, no head office named), country (the capital of
# the country it is registered or works in), none (not found: no arc, listed in the text).
JOINT_PREFIX = 'Human Rights Watch and '
PLACED = {'city', 'office', 'country', 'none'}


def demands():
    rows, signers = read('demands.csv'), read('signatories.csv')
    by_date = {}
    for s in signers:
        if s['placed'] not in PLACED:
            sys.exit('signatories.csv: unknown placed value ' + s['placed'])
        by_date.setdefault(s['statement'], []).append(s)
    out = []
    for r in rows:
        group = by_date.get(r['date']) if r['who'].startswith(JOINT_PREFIX) else None
        if not group:
            out.append(r)
            continue
        missing = [s['org'] for s in group if s['placed'] == 'none']
        lead = JOINT_PREFIX[:-len(' and ')]
        joint = dict(joint=r['date'], signers=str(len(group)), unplaced='; '.join(missing), to=lead)
        for s in group:
            if s['placed'] == 'none' or s['org'] == lead:
                continue
            out.append(dict(r, who=s['org'], place=s['place'], lat=s['lat'], lon=s['lon'], placed=s['placed'],
                            to_lat=r['lat'], to_lon=r['lon'], **joint))
        out.append(dict(r, lead='1', **joint))
    used = {r['joint'] for r in out if r.get('joint')}
    if used != set(by_date):
        sys.exit('signatories.csv: statements with no matching row in demands.csv: ' + ', '.join(sorted(set(by_date) - used)))
    return out


main()
