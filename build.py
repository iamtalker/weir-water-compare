"""페이지에 쓰는 수를 모두 여기서 센다: python build.py → data/result.json, index.html의 자료 줄"""
import json, math, re, statistics as st
import effect as e

A, B = range(2000, 2010), range(2013, 2023)
SETS = {'main': (e.REAL, 20, None), 'near10': (e.REAL, 10, None), 'near40': (e.REAL, 40, None), 'pre5': ((range(2005, 2010), B, 4), 20, None), 'post1': ((A, range(2013, 2018), 4), 20, None),
        'post3': ((A, range(2021, 2026), 4), 20, None), 'same4': (e.REAL, 20, ('10', '20', '30', '50')), 'nakdong': (e.REAL, 20, ('20',)), 'fake': (e.FAKE, 20, None)}
PATH = [('2003A50', '예천1'), ('2007A10', '영순'), ('2007A20', '상주1'), ('2007A30', '상주2'), ('2009A10', '상주3'), ('2009A20', '산곡'), ('2011A10', '강정'), ('2011A20', '구미')]
mine = {s for w in e.WEIRS.values() for s in w}
r2 = lambda x: round(e.pct(x), 2)


def one(v, k, win, near, basin):
    u = v if not basin else {q: d for q, d in v.items() if q[0][:2] in basin or q[0] in mine}
    g, c, both = e.gaps(u, k, win, near); w = e.by_weir(g); up = [w[x] for x in e.UPPER]; rest = [z for x, z in w.items() if x not in e.UPPER]
    size = [sum(s in g for x in ws for s in e.WEIRS[x]) for ws in e.RIVER.values()]; n = [len([s for x in e.UPPER for s in e.WEIRS[x] if s in g])]
    size2 = [sum(s in g for x in ws for s in e.WEIRS[x] if x not in e.UPPER) for ws in e.RIVER.values()]
    f = lambda x, z: [r2(st.mean(x)), *map(r2, e.boot(x, 2000)), round(e.chance(c, z, st.mean(x), 5000), 4)]
    return {'all': f(list(w.values()), size), 'upper': f(up, n), 'rest': f(rest, size2), 'pool': len(c)}, w, c, both


if __name__ == '__main__':
    v = e.load(); R = {'sets': {}}; W = {}
    items = [k for k in ('bod', 'tp', 'cod', 'tn', 'chla', 'ss') if len(e.table(v, k, e.REAL)) > 200 and sum(s in mine for s in e.table(v, k, e.REAL)) >= 20]
    for k in items:
        for name, (win, near, basin) in SETS.items():
            if name not in ('main', 'fake') and k not in ('bod', 'tp', 'cod', 'chla'): continue
            res, w, c, both = one(v, k, win, near, basin); R['sets'][f'{k} {name}'] = res
            if name == 'main':
                W[k] = {x: [r2(st.mean(both[s][i] for s in ss)) for i in (0, 1)] + [r2(w[x])] for x, ss in e.WEIRS.items()}
                q = sorted(c.values()); R[f'{k}_spread'] = [r2(q[int(len(q) * .1)]), r2(q[int(len(q) * .9)])]
                R[f'{k}_better'] = sum(z[0] < 0 for z in W[k].values())
    R['weirs'] = W
    for k in W:
        for g, ws in (('all', list(e.WEIRS)), ('upper', e.UPPER), ('rest', [x for x in e.WEIRS if x not in e.UPPER])):
            R[f'{k}_{g}'] = [r2(st.mean(math.log(1 + W[k][x][i] / 100) for x in ws)) for i in (0, 1)]
    # 해마다 비슷한 하천에 견준 BOD의 차이
    T = e.table(v, 'bod', e.REAL); pool = [s for s in T if s not in mine and s not in e.OUT]; years = {}
    dev = lambda s, y: math.log(v[s, 'bod'][y]) - T[s][0] if y in v[s, 'bod'] else None
    for y in range(1997, 2026):
        d = {}
        for s in mine:
            c = sorted(pool, key=lambda c: math.hypot(T[s][0] - T[c][0], T[s][1] - T[c][1]))[:20]
            z = [x for q in c if (x := dev(q, y)) is not None]
            if dev(s, y) is not None and len(z) >= 10: d[s] = dev(s, y) - st.median(z)
        w = e.by_weir(d); years[y] = [y, round(e.pct(st.mean(w[x] for x in e.UPPER if x in w))), round(e.pct(st.mean(z for x, z in w.items() if x not in e.UPPER)))]
    R['years'] = list(years.values())
    m = lambda s, k, ys: round(st.mean(v[s, k][y] for y in ys if y in v[s, k]), 2) if sum(y in v.get((s, k), {}) for y in ys) >= 5 else None
    R['path'] = [[n, *[m(s, k, ys) for k in ('bod', 'chla') for ys in (A, B)]] for s, n in PATH]
    # 위쪽 네 보 구간의 COD를 바로 위 세 지점(영순, 안동4, 예천1)과 견준 비율
    up = [s for x in e.UPPER for s in e.WEIRS[x]]; ref = ['2007A10', '2003A40', '2003A50']
    g = lambda ss, ys: math.exp(st.mean(math.log(v[s, 'cod'][y]) for s in ss for y in ys if y in v[s, 'cod']))
    R['cod_ref'] = [round(g(up, ys) / g(ref, ys), 3) for ys in (A, range(2013, 2016), range(2016, 2019), range(2019, 2023), range(2023, 2026))]
    # 다른 기관이 잰 보 대표지점과 이웃한 옛 지점의 BOD(2013~2022년 평균)
    R['twin'] = [[x, m(s, 'bod', B), y, m(t, 'bod', B)] for x, s, y, t in (('낙단', '2009A05', '상주2', '2007A30'), ('선산', '2009A30', '산곡', '2009A20'))]
    (e.H / 'data').mkdir(exist_ok=True); (e.H / 'data/result.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), 'utf-8')
    h = e.H / 'index.html'
    if h.exists():
        page = {'years': R['years'], 'weirs': [[x, r, *W['bod'][x], *W['tp'][x]] for r, ws in e.RIVER.items() for x in ws]}
        page['weirs'] = [[a if isinstance(a, str) else round(a) for a in w] for w in page['weirs']]
        h.write_text(re.sub(r'const R=.*?;\n', lambda _: 'const R=' + json.dumps(page, ensure_ascii=False, separators=(',', ':')) + ';\n', h.read_text('utf-8'), count=1), 'utf-8', newline='\n')
