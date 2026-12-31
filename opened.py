"""2017년부터 오래 연 세종보·공주보 구간이 달라졌나: python opened.py (앞 2013~2016년, 뒤 2018~2022년). 결과는 docs/method.md에 적었다."""
import statistics as st
import effect as e

WIN = (range(2013, 2017), range(2018, 2023), 4)
G = {'연 곳(세종·공주)': ['3012A05', '3012A20', '3012A30', '3012A32'], '닫힌 곳(낙동강 위쪽 네 보)': [s for x in e.UPPER for s in e.WEIRS[x]], '닫힌 곳(강정고령·달성)': e.WEIRS['강정고령보'] + e.WEIRS['달성보'],
     '여닫은 곳(백제·승촌·죽산)': ['3012A40', '3012A42', '5004A10', '5004A20', '5004A30', '5004A35'], '바로 위(부강, 미호강10)': ['3010A20', '3011A97']}

if __name__ == '__main__':
    v = e.load(); known = {s for w in e.WEIRS.values() for s in w} | e.OUT | {s for g in G.values() for s in g}
    for k in ('chla', 'bod', 'tp', 'tn', 'ss'):
        T = e.table(v, k, WIN); pool = sorted(s for s in T if s not in known)
        gap = lambda s: T[s][2] - st.median(T[c][2] for c in sorted((c for c in pool if c != s), key=lambda c: abs(T[c][0] - T[s][0]))[:20])
        c = {s: gap(s) for s in pool}
        for n, ss in G.items():
            x = [gap(s) for s in ss if s in T]
            print(k, n, f'앞뒤만 {e.pct(st.mean(T[s][2] for s in ss if s in T)):+.0f}% 차이 {e.pct(st.mean(x)):+.0f}% 우연 {e.chance(c, [len(x)], st.mean(x), 4000):.2f}')
