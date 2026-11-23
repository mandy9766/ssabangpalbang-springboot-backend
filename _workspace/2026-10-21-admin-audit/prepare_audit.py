from pathlib import Path
import base64
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
listing = json.loads((ROOT / 'raw/gangnam-apartment-list.json').read_text(encoding='utf-8'))['response']['body']['items']
trades = [{c.tag: (c.text or '').strip() for c in item} for item in ET.parse(ROOT / 'raw/gangnam-trades-202606.xml').findall('.//item')]

def row(values):
    return '\t'.join(base64.b64encode(str(v if v is not None else '').encode()).decode() for v in values)

valid = {}
missing = []
for index, item in enumerate(listing, 1):
    file = ROOT / 'raw/basis' / (item['kaptCode'] + '.json')
    basis = json.loads(file.read_text(encoding='utf-8'))['response']['body']['item'] if file.exists() else {}
    if basis.get('kaptCode') != item['kaptCode'] or not basis.get('doroJuso') and not basis.get('kaptAddr'):
        missing.append({'requestedCode': item['kaptCode'], 'name': item['kaptName'], 'status': 'invalid_empty_item' if file.exists() else 'not_obtained'})
        continue
    valid[str(index)] = {**basis, **item}

for dest, include_missing_names in [(ROOT, False), (ROOT / 'coverage-check', True)]:
    dest.mkdir(exist_ok=True)
    apartments = []
    for index, item in enumerate(listing, 1):
        basis = valid.get(str(index))
        if not basis and not include_missing_names:
            continue
        address = (basis.get('doroJuso') or basis.get('kaptAddr') or '') if basis else ''
        apartments.append(row([index, item['kaptName'], address, item['as3'], item['bjdCode'], item['bjdCode'][:5]]))
    (dest / 'apartments.tsv').write_text('\n'.join(apartments), encoding='utf-8')
    fields = ['sggCd','umdCd','umdNm','aptNm','aptSeq','aptDong','roadNm','roadNmBonbun','roadNmBubun']
    (dest / 'trades.tsv').write_text('\n'.join(row([i] + [trade.get(f, '') for f in fields]) for i, trade in enumerate(trades)), encoding='utf-8')

(ROOT / 'apartment-meta.json').write_text(json.dumps(valid, ensure_ascii=False, indent=2), encoding='utf-8')
(ROOT / 'trade-meta.json').write_text(json.dumps(trades, ensure_ascii=False, indent=2), encoding='utf-8')
(ROOT / 'basis-missing.json').write_text(json.dumps(missing, ensure_ascii=False, indent=2), encoding='utf-8')
print('listed=',len(listing),'valid_basis=',len(valid),'missing_basis=',len(missing),'trade_rows=',len(trades),'unique_aptSeq=',len({t['aptSeq'] for t in trades}))
