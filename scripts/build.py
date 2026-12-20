"""Build two equivalent domain sets from public lists. Python 3.10+."""
import argparse, hashlib, json, re, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'cn': 'felixonmars/dnsmasq-china-list/master/accelerated-domains.china.conf',
    'direct': 'Loyalsoldier/surge-rules/release/direct.txt',
    'meta': 'MetaCubeX/meta-rules-dat/meta/geo/geosite/cn.list',
    'dust': 'DustinWin/ruleset_geodata/mihomo-ruleset/cn.list',
}
# Shared global services and overseas apps are not mainland-wide rules.
GLOBAL = set("""github.com githubusercontent.com github.io githubassets.com google.com googleapis.com
gstatic.com googleusercontent.com googlevideo.com youtube.com ytimg.com youtu.be
telegram.org telegram.me t.me openai.com chatgpt.com anthropic.com claude.ai oaiusercontent.com
epicgames.com steampowered.com steamcommunity.com steamstatic.com steamusercontent.com xbox.com
paypal.com wise.com binance.com okx.com coinbase.com bybit.com kraken.com
interactivebrokers.com futunn.com ibkr.com longbridge.com schwab.com moomoo.com
cloudflare.com cloudflare-dns.com cloudflare.net cloudfront.net amazonaws.com fastly.net
akamaized.net akamai.net akamaihd.net akadns.net edgesuite.net azureedge.net
azure.com live.com microsoft.com office.com""".split())
PROTECT = set('bochk.com cmbwinglungbank.com futustatic.com lbkrs.com hstong.com itiger.com tigerbrokers.com laohu8.com github.com githubusercontent.com chatgpt.com openai.com anthropic.com claude.ai google.com youtube.com googlevideo.com telegram.org t.me binance.com okx.com coinbase.com bybit.com paypal.com wise.com interactivebrokers.com futunn.com ibkr.com longbridge.com schwab.com moomoo.com'.split())
LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')
def parents(h):
    parts=h.split('.')
    return ['.'.join(parts[i:]) for i in range(len(parts))]

def load(key):
    url='https://raw.githubusercontent.com/'+SOURCES[key]
    if args.local:
        data=(args.local/key).read_bytes()
    else:
        with urllib.request.urlopen(url,timeout=40) as r:
            data=r.read(8000001)
    if not 500000<len(data)<=8000000:
        raise ValueError(key)
    rules=set()
    for raw in data.decode('utf-8-sig').splitlines():
        line=raw.strip().lower()
        if not line or line.startswith('#'):continue
        if key=='cn':
            if not line.startswith('server=/'):raise ValueError(key)
            h=line.split('/')[1]
            suffix=True
        else:
            mark='.' if key=='direct' else '+.'
            suffix=line.startswith(mark)
            h=line.removeprefix(mark)
        if len(h)>253 or not all(LABEL.fullmatch(x) for x in h.split('.')):continue
        if '.' not in h and h not in {'cn','xn--fiqs8s','xn--fiqz9s'}:continue
        if h.split('.')[-1].isdigit() or h in GLOBAL or PROTECT.intersection(parents(h)):continue
        rules.add((h,suffix))
    if not 90000<len(rules)<150000:raise ValueError(key)
    return rules,dict(url=url,sha256=hashlib.sha256(data).hexdigest(),accepted=len(rules))

def build():
    with ThreadPoolExecutor(4) as pool:
        inputs=dict(zip(SOURCES,pool.map(load,SOURCES)))
    merged=set.union(*(s for s,_ in inputs.values()))
    suffixes={h for h,s in merged if s}
    keep=sorted((h,s) for h,s in merged if not suffixes.intersection(parents(h)[1:]) and (s or h not in suffixes))
    suffixes={h for h,s in keep if s}
    exact={h for h,s in keep if not s}
    def hit(h):return h in exact or bool(suffixes.intersection(parents(h)))
    for h in 'www.example.cn www.baidu.com www.qq.com www.jd.com www.bilibili.com www.taobao.com www.douyin.com www.163.com www.xiaohongshu.com www.alipay.com'.split():
        if not hit(h):raise ValueError(h)
    for h in GLOBAL|{'raw.githubusercontent.com','www.google.com','store.steampowered.com','store.epicgames.com','www.youtube.com','example.com','example.org','example.net','www.example.ms','www.cloudflare.com'}:
        if hit(h):raise ValueError(h)
    print('total',len(keep),'suffix',len(suffixes),'exact',len(exact))
    if not 90000<len(keep)<150000:raise ValueError('size')
    out={}
    for fmt,mark in [('Surge','.'),('Mihomo','+.')]:
        path=ROOT/'rule'/fmt/'China.list'
        lines=[(mark if s else '')+h for h,s in keep]
        if path.exists() and not args.local:
            diff=set(path.read_text().splitlines())^set(lines)
            if len(diff)>3000:raise ValueError('Large change requires review')
        out[path]='\n'.join(lines)+'\n'
    out[ROOT/'sources.json']=json.dumps({k:v for k,(_,v) in inputs.items()},indent=2)+'\n'
    for p,content in out.items():p.write_text(content)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--local',type=Path)
    args=parser.parse_args()
    build()
