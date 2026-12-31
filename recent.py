"""물환경 수질측정망 묶음(공공데이터포털 15111319, 월 자료)에서 2016~2025년 연평균을 만든다: python recent.py 묶음파일"""
import collections, io, json, re, sys, zipfile
from pathlib import Path
K = {'bod': 'ITEMBOD', 'cod': 'ITEMCOD', 'tn': 'ITEMTN', 'tp': 'ITEMTP', 'chla': 'ITEMCLOA', 'ss': 'ITEMSS'}
v = collections.defaultdict(list)
with zipfile.ZipFile(sys.argv[1]) as z:
    for y in sorted(n for n in z.namelist() if n.endswith('.zip')):
        with zipfile.ZipFile(io.BytesIO(z.read(y))) as i:
            for f in i.namelist():
                m = re.search(r'(\d{4})_(\d\d)\.geojson$', f)
                for p in json.loads(i.read(f).decode('utf-8-sig'))['features'] if m else ():
                    for k, c in K.items():
                        try:
                            v[p['properties']['PTNO'], int(m[1]), k].append(float(p['properties'].get(c)))
                        except (TypeError, ValueError):
                            pass
out = collections.defaultdict(dict)
for (s, y, k), a in v.items():
    out[f'{s}|{y}'][k] = [sum(a) / len(a), len(a)]
(Path(__file__).parent / 'work/recent.json').write_text(json.dumps(out))
print(len(out))
