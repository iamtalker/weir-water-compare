"""보가 들어선 구간의 수질 변화를, 앞서 비슷하던 다른 하천의 변화와 견준다. 셈법은 docs/method.md에 먼저 적었다. 내장 기능만 쓴다.

    python effect.py     # work/old.json, work/recent.json (fetch.py, recent.py로 만든다)
"""
import collections, json, math, random, statistics as st
from pathlib import Path

H = Path(__file__).parent; W = H / 'work'
WEIRS = {'강천보': ['1007A20'], '여주보': ['1007A25'], '이포보': ['1007A40', '1007A60'], '상주보': ['2007A20'], '낙단보': ['2007A30'], '구미보': ['2009A10', '2009A20'],
         '칠곡보': ['2011A10', '2011A20'], '강정고령보': ['2011A30', '2011A40'], '달성보': ['2011A60', '2014A10', '2014A20'], '합천창녕보': ['2014A30', '2014A60'], '창녕함안보': ['2017A10', '2020A10'],
         '세종보': ['3012A05'], '공주보': ['3012A20', '3012A30'], '백제보': ['3012A40'], '승촌보': ['5004A10'], '죽산보': ['5004A20', '5004A30']}
RIVER = {'한강': ['강천보', '여주보', '이포보'], '낙동강': ['상주보', '낙단보', '구미보', '칠곡보', '강정고령보', '달성보', '합천창녕보', '창녕함안보'], '금강': ['세종보', '공주보', '백제보'], '영산강': ['승촌보', '죽산보']}
UPPER = ['상주보', '낙단보', '구미보', '칠곡보']
# 견줄 곳으로 쓰지 않는 본류: 경계, 보 아래쪽, 2012년에 생긴 대표지점
OUT = {'2007A10', '1007A75', '2020A35', '2020A45', '2020A60', '2022A10', '2022A35', '3012A53', '3012A60', '3012A70', '3012A80', '3014A10', '3014A30', '5001A40', '5001A70', '5001A80', '5004A40', '5008A10',
       '1007A27', '2007A25', '2009A05', '2009A30', '2011A25', '2011A55', '2014A25', '2014A50', '2014A70', '2017A60', '2020A32', '3012A32', '3012A42', '5004A35'}
REAL = (range(2000, 2010), range(2013, 2023), 8)
FAKE = (range(2000, 2005), range(2005, 2010), 4)
NEAR = 20


def load():
    v = collections.defaultdict(dict)
    for key, d in json.loads((W / 'recent.json').read_text()).items():
        s, y = key.split('|')
        for k, (m, n) in d.items():
            if n >= 9 and m > 0:
                v[s, k][int(y)] = m
    for f in ('old.json', 'more.json'):
        if (W / f).exists():
            for r in json.loads((W / f).read_text('utf-8')):
                for c, x in r.items():
                    if c.startswith('IEM_') and x not in (None, '') and float(x) > 0:
                        v[r['WQMN_CODE'], c[4:].lower()][int(r['YEAR'])] = float(x)
    return v


def mean(v, s, k, years, need):
    a = [math.log(v[s, k][y]) for y in years if y in v.get((s, k), {})]
    return sum(a) / len(a) if len(a) >= need else None


def table(v, k, win):
    """{지점: (앞, 앞 기간 안의 변화, 앞뒤 변화)}. 가짜 시험에서는 앞 기간 안의 변화를 쓰지 않는다."""
    a, b, need = win; out = {}
    for s in {s for s, i in v if i == k}:
        p, q = mean(v, s, k, a, need), mean(v, s, k, b, need)
        t = 0
        if win is REAL:
            x, y = mean(v, s, k, range(2000, 2005), 3), mean(v, s, k, range(2005, 2010), 3)
            t = None if None in (x, y) else y - x
        if None not in (p, q, t):
            out[s] = p, t, q - p
    return out


def gaps(v, k, win, near=NEAR):
    """(보 구간 지점마다의 차이, 견줄 곳마다의 차이, 지점마다 (자기 변화, 견줄 곳의 변화))"""
    T = table(v, k, win); mine = {s for w in WEIRS.values() for s in w}
    pool = sorted(s for s in T if s not in mine and s not in OUT)
    g, both = {}, {}
    for s in [*sorted(mine & set(T)), *pool]:
        near_ = sorted((math.hypot(T[s][0] - T[c][0], T[s][1] - T[c][1]), c) for c in pool if c != s)[:near]
        m = st.median(T[c][2] for _, c in near_)
        g[s] = T[s][2] - m; both[s] = T[s][2], m
    return {s: g[s] for s in g if s in mine}, {s: g[s] for s in pool}, both


def by_weir(g):
    return {w: st.mean(g[s] for s in ss if s in g) for w, ss in WEIRS.items() if any(s in g for s in ss)}


def boot(x, n=4000):
    r = random.Random(1); x = list(x)
    m = sorted(sum(r.choices(x, k=len(x))) / len(x) for _ in range(n))
    return m[int(n * .025)], m[int(n * .975)]


def chance(c, blocks, target, n=20000):
    """견줄 곳에서 이웃한(번호가 이어진) 지점을 blocks의 크기대로 뽑아 평균 낸 것이 target만큼(양쪽) 벌어지는 비율. 견줄 곳의 가운데는 빼고 본다."""
    r = random.Random(2); ks = sorted(c); mid = st.mean(c.values()); hit = 0; blocks = [b for b in blocks if b]
    for _ in range(n):
        x = []
        for b in blocks:
            i = r.randrange(len(ks) - b + 1); x += [c[s] - mid for s in ks[i:i + b]]
        hit += abs(sum(x) / len(x)) >= abs(target)
    return hit / n


pct = lambda x: 100 * (math.exp(x) - 1)

if __name__ == '__main__':
    v = load(); R = {}
    for k in ('bod', 'tp', 'cod', 'tn', 'cloa', 'ss', 'toc'):
        for name, win in (('진짜', REAL), ('가짜', FAKE)):
            g, c, both = gaps(v, k, win); w = by_weir(g)
            if len(w) < 10:
                print(k, name, '모자람', len(w)); continue
            m = st.mean(w.values()); lo, hi = boot(w.values())
            size = [sum(s in g for x in ws for s in WEIRS[x]) for ws in RIVER.values()]
            res = {'n': len(g), 'weirs': len(w), 'pool': len(c), 'own': pct(st.mean(both[s][0] for s in g)), 'ctrl': pct(st.mean(both[s][1] for s in g)), 'gap': pct(m), 'lo': pct(lo), 'hi': pct(hi),
                   'chance': chance(c, size, m), 'pool_mean': pct(st.mean(c.values())),
                   'river': {r: pct(st.mean(w[x] for x in ws if x in w)) for r, ws in RIVER.items() if any(x in w for x in ws)},
                   'drop': {r: pct(st.mean(z for x, z in w.items() if x not in ws)) for r, ws in RIVER.items()}, 'weir': {x: round(pct(z), 1) for x, z in w.items()}}
            u = [g[s] for x in UPPER for s in WEIRS[x] if s in g]
            if u:
                res['upper'] = pct(st.mean(u)); res['upper_n'] = len(u); res['upper_chance'] = chance(c, [len(u)], st.mean(u))
            R[f'{k} {name}'] = res
            print(f"{k} {name}: 지점 {res['n']} 보 {len(w)} 후보 {len(c)} | 앞뒤만 {res['own']:+.0f}% 견줄 곳 {res['ctrl']:+.0f}% | 차이 {res['gap']:+.1f}% ({res['lo']:+.1f}~{res['hi']:+.1f}) 우연 {res['chance']:.3f} | 위쪽 네 보 {res.get('upper', 0):+.0f}% 우연 {res.get('upper_chance', 9):.3f}")
            print('    강', {a: round(b) for a, b in res['river'].items()}, '빼면', {a: round(b) for a, b in res['drop'].items()})
            if name == '진짜': print('    보', res['weir'])
    (H / 'data').mkdir(exist_ok=True); (H / 'data/result.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), 'utf-8')
