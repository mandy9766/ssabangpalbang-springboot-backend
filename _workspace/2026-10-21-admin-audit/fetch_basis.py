from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import urlopen
from urllib.parse import urlencode, unquote
import json
import threading
import time

ROOT = Path(__file__).parent
RAW = ROOT / 'raw'
env_path = Path('C:/Users/SSAFY/Desktop/SBPBP/SsabangPalbang/infra/.env.local')
env = {}
for line in env_path.read_text(encoding='utf-8-sig').splitlines():
    if '=' in line and not line.lstrip().startswith('#'):
        k, v = line.split('=', 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
key = unquote(env['PUBLIC_DATA_SERVICE_KEY'])
apartments = json.loads((RAW / 'gangnam-apartment-list.json').read_text(encoding='utf-8'))['response']['body']['items']
lock = threading.Lock()
last_start = 0.0

def fetch(item):
    global last_start
    code = item['kaptCode']
    dest = RAW / 'basis' / (code + '.json')
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        return code, 'cached'
    for attempt in range(2):
        with lock:
            time.sleep(max(0, .12 - (time.monotonic() - last_start)))
            last_start = time.monotonic()
        url = 'https://apis.data.go.kr/1613000/AptBasisInfoServiceV5/getAphusBassInfoV5?' + urlencode({'serviceKey': key, 'kaptCode': code})
        try:
            with urlopen(url, timeout=20) as response:
                data = json.loads(response.read())
            if data.get('response', {}).get('body', {}).get('item'):
                dest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
                return code, 'ok'
            return code, 'no_item'
        except Exception as error:
            error_type = type(error).__name__
    return code, error_type

results = []
with ThreadPoolExecutor(max_workers=4) as pool:
    for future in as_completed([pool.submit(fetch, item) for item in apartments]):
        results.append(future.result())
        if len(results) % 50 == 0:
            print('processed', len(results), flush=True)
(ROOT / 'basis-fetch-status.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print('complete', len(results), 'failures', [r for r in results if r[1] not in ('ok', 'cached')], flush=True)
