"""물환경정보시스템(water.nier.go.kr)의 수질측정망 자료조회에서 1997~2016년 연평균을 work/old/에 받아 work/old.json으로 묶는다.

화면의 '검색' 단추와 같은 순서다. 조회문은 서버가 준 것을 그대로 돌려보낸다. 가입이 필요 없다.
한 번에 60곳, 4년씩 하나가 끝나면 다음을 보낸다. 받은 것은 남겨 두므로 다시 실행하면 이어서 받는다.
한 번 실행에 50초 안에서 멈춘다. '끝'이 나올 때까지 되풀이한다.
"""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

W = Path(__file__).parent / 'work'
U = 'https://water.nier.go.kr/web/'
WINS = [(2013, 2016), (2009, 2012), (2005, 2008), (2001, 2004), (1997, 2000)]  # 1996년까지는 고를 수는 있어도 값이 오지 않는다
ITEMS = ['IEM_BOD', 'IEM_COD', 'IEM_TN', 'IEM_TP', 'IEM_CHLA', 'IEM_SS']


def post(path, d):
    q = urllib.request.Request(U + path, urllib.parse.urlencode(d, doseq=True).encode(), {'User-Agent': 'Mozilla/5.0', 'Referer': U + 'waterMeasure?pMENU_NO=2'})
    return json.loads(urllib.request.urlopen(q, timeout=100).read())


if __name__ == '__main__':
    t0 = time.time(); (W / 'old').mkdir(parents=True, exist_ok=True)
    j = post('stationPop/listJson', {'ATTR_1': 'A', 'ATTR_2': '', 'ATTR_3': 'S001', 'ATTR_4': '', 'ATTR_7': ''}); L = j['list_2']
    (W / 'list.json').write_text(json.dumps(j, ensure_ascii=False), 'utf-8')
    st = {r['CODE']: r['WQMN_NM'] for r in L if re.fullmatch(r'\d{4}[A-Z]\d\d', r['CODE'])}


    want = sorted(st)
    qs = post('stationPop/listJson2', {'ATTR_1': 'A', 'ATTR_2': '', 'ATTR_3': 'S001', 'ATTR_4': '', 'ATTR_5': ','.join(ITEMS) + ',', 'ATTR_7': 'YEAR', 'querySn': 11, 'stationIdList': '', 'queryTp': 'autoMe2'})['query']
    todo = [(w, i) for w in WINS for i in range(0, len(want), 60) if not (W / f'old/{w[0]}_{i}.json').exists()]
    print(len(st), '곳 가운데', len(want), '남은 요청', len(todo), qs[:140])
    for w, i in todo:
        if time.time() - t0 > 45:
            print('이어서 받을 것'); sys.exit()
        c = want[i:i + 60]
        r = post('waterMeasure/toastList', {'dFielNm': '수질측정망', 'pMENU_NO': 2, 'type_date': 11, 'ATTR_2': w[0], 'ATTR_3': w[1], 'ATTR_7': 'YEAR', 'querySn': 11, 'gubun': 'Search2', 'befor': 11,
                                            'query': qs, 'code': 'S001', 'station_code': ','.join(c) + ',', 'serchRadio': 'A', 'station_codes': c, 'station_iem': ITEMS, 'pageSize': 10})['list']
        (W / f'old/{w[0]}_{i}.json').write_text(json.dumps(r, ensure_ascii=False), 'utf-8')
        print(w, i, len(r), round(time.time() - t0)); time.sleep(.4)
    rows = [r for f in sorted((W / 'old').glob('*.json')) for r in json.loads(f.read_text('utf-8'))]
    (W / 'old.json').write_text(json.dumps(rows, ensure_ascii=False), 'utf-8'); print('끝', len(rows))
