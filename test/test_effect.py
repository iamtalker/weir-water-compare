"""셈법이 심어 둔 효과를 되찾는지 가짜 자료로 시험하고, 페이지와 README의 수가 data/result.json과 같은지 본다."""
import collections, json, math, pathlib, random, re, statistics as st, sys, unittest
H = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(H))
import effect as e


def world(eff, seed=5):
    """전국이 해마다 3%씩 좋아지고, 보 구간은 2012년 뒤 eff만큼 달라지는 가짜 세상"""
    g, v = random.Random(seed), collections.defaultdict(dict)
    def fill(s, base, x=0):
        for y in range(1997, 2026):
            v[s, 'bod'][y] = math.exp(math.log(base) - .03 * (y - 1997) + g.gauss(0, .1) + (x if y > 2012 else 0))
    for w in e.WEIRS.values():
        for s in w: fill(s, g.uniform(1, 5), eff)
    for i in range(200): fill(f'9{i:03d}A10', g.uniform(.7, 8))
    return v


class Method(unittest.TestCase):
    def gap(self, eff, win):
        return st.mean(e.by_weir(e.gaps(world(eff), 'bod', win)[0]).values())
    def test_finds(self): self.assertAlmostEqual(self.gap(.4, e.REAL), .4, delta=.06)
    def test_none(self): self.assertLess(abs(self.gap(0, e.REAL)), .06)
    def test_fake(self): self.assertLess(abs(self.gap(.4, e.FAKE)), .06)
    def test_sites(self):
        s = [x for w in e.WEIRS.values() for x in w]
        self.assertEqual((len(e.WEIRS), len(s), len(set(s))), (16, 26, 26)); self.assertFalse(set(s) & e.OUT)
        self.assertEqual(sorted(x for r in e.RIVER.values() for x in r), sorted(e.WEIRS))


class Page(unittest.TestCase):
    R = json.loads((H / 'data/result.json').read_text('utf-8'))
    page = (H / 'index.html').read_text('utf-8'); readme = (H / 'README.md').read_text('utf-8')

    def has(self, s, *t):
        for x in t: self.assertTrue(s in x, s)

    def test_numbers(self):
        R, S, r = self.R, self.R['sets'], lambda x: f'{abs(x):.0f}'
        z = lambda x: f'{x:+.0f}'.replace('+0', '0').replace('-0', '0')
        self.assertEqual((R['bod_better'], R['tp_better']), (11, 16))
        self.has(f'{r(S["bod main"]["upper"][0])}% 높아', self.page, self.readme)
        other = [S[k] for k in S if k.startswith('bod ') and k not in ('bod main', 'bod fake')]; self.assertEqual(len(other), 7)
        self.has(f'위쪽 네 보는 {z(min(o["upper"][0] for o in other))}~{z(max(o["upper"][0] for o in other))}%, 나머지 열두 보는 {z(min(o["rest"][0] for o in other))}~{z(max(o["rest"][0] for o in other))}%', self.page, self.readme)
        self.assertTrue(all(o['rest'][3] > .05 and o['upper'][3] < .02 for o in other)); self.assertEqual(S['bod main']['upper'][3], 0)
        self.has(f'위쪽 네 보의 차이는 {z(S["bod fake"]["upper"][0])}%', self.page)
        self.has(f'<b>{r(R["tp_all"][0])}%</b> 줄었지만, 비슷한 다른 하천도 <b>{r(R["tp_all"][1])}%</b>', self.page)
        a = S['tp same4']['all']; self.has(f'(차이 {r(S["tp main"]["all"][0])}%)', self.page)
        self.has(f'{r(a[0])}%({r(a[1])}% 줄어듦~{r(a[2])}% 늘어남)', self.page); self.assertTrue(a[1] < 0 < a[2])
        self.has(f'BOD는 {z(R["bod_spread"][0])}~{z(R["bod_spread"][1])}%, 총인은 {z(R["tp_spread"][0])}~{z(R["tp_spread"][1])}%', self.page)
        self.has(f'전국 {S["bod main"]["pool"]}곳', self.page)

    def test_after(self):
        """'2025년까지 그대로', '열세 해째'의 근거: 2013년부터 위쪽 네 보는 늘 50%를 넘고 나머지는 25% 아래"""
        y = [r for r in self.R['years'] if r[0] >= 2013]; self.assertEqual(len(y), 13)
        self.assertTrue(all(r[1] > 50 and r[2] < 25 for r in y))

        w, hi = self.R['weirs']['bod'], self.R['bod_spread'][1]; self.assertTrue(all(w[x][2] > hi for x in e.UPPER)); self.assertTrue(all(w[x][2] < hi for x in w if x not in e.UPPER))
        q = {r[0]: r[1] for r in self.R['years']}; self.has(f"2009년에 이미 {q[2009]}%", self.page); self.has(f"2013년에 {q[2013]}%", self.page); self.has(f"1997년({q[1997]}%)과 2000년({q[2000]}%)", self.page); self.assertTrue(all(27 < q[y] < 33 for y in (2010, 2011, 2012)))

    def test_twin(self):
        for a, x, b, y in self.R['twin']: self.has(f'{a} {x:.1f}와 {b} {y:.1f}', self.page); self.assertLess(abs(x / y - 1), .15)

    def test_data_line(self):
        d = json.loads(re.search(r'const R=(.*?);\n', self.page)[1]); self.assertEqual(d['years'], self.R['years']); self.assertEqual(len(d['weirs']), 16)
        for n, _, *x in d['weirs']: self.assertEqual(x, [round(a) for a in self.R['weirs']['bod'][n] + self.R['weirs']['tp'][n]])

    def test_path(self):
        for n, *x in self.R['path']:
            if f'<tr><td>{n}' in self.page: self.has(f'<td>{x[0]:.1f}</td><td>{x[1]:.1f}</td>', re.search(rf'<tr><td>{n}.*?</tr>', self.page)[0])


if __name__ == '__main__':
    unittest.main()
