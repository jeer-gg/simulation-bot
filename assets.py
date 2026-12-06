"""Optional, bounded Poly Haven CC0 asset download; procedural fallback on failure."""
import json, pathlib, urllib.request, urllib.parse, hashlib
ROOT=pathlib.Path('assets'); ROOT.mkdir(exist_ok=True)
def get(url,limit):
    req=urllib.request.Request(url,headers={'User-Agent':'MarbleWorldSimulationBot/3.0'})
    with urllib.request.urlopen(req,timeout=15) as r:
        data=r.read(limit+1)
    if len(data)>limit: raise ValueError('asset exceeds limit')
    return data

def fetch():
    dest=ROOT/'studio.hdr'
    if dest.exists() and dest.stat().st_size>100: return
    try:
        meta=json.loads(get('https://api.polyhaven.com/files/studio_small_03',2_000_000))
        entry=meta['hdri']['1k']['hdr']; url=entry['url']; u=urllib.parse.urlparse(url)
        if u.scheme!='https' or u.hostname!='dl.polyhaven.org': raise ValueError('unexpected asset host')
        data=get(url,12_000_000)
        if not data.startswith((b'#?RADIANCE',b'#?RGBE')): raise ValueError('invalid HDR')
        if entry.get('md5') and hashlib.md5(data).hexdigest()!=entry['md5']: raise ValueError('asset checksum mismatch')
        dest.write_bytes(data)
        (ROOT/'source.json').write_text(json.dumps({'asset':'studio_small_03','url':url,'sha256':hashlib.sha256(data).hexdigest(),'license':'CC0','credit':'Powered by Poly Haven'},indent=2))
        print('Powered by Poly Haven — https://polyhaven.com/')
    except Exception as e: print('HDR unavailable; using procedural studio lights:',e)
if __name__=='__main__': fetch()
