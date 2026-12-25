"""Build two equivalent domain sets from public lists. Python 3.10+."""
import audit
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
LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')
def parents(h):
    parts=h.split('.')
    return ['.'.join(parts[i:]) for i in range(len(parts))]

def valid(host):
    return '.' in host and len(host)<=253 and all(LABEL.fullmatch(x) for x in host.split('.'))


def exclusions():
    exact, trees = set(), set()
    for line in (ROOT/'exclude.txt').read_text().splitlines():
        line=line.strip().lower()
        if not line or line.startswith('#'):
            continue
        host=line.removeprefix('=')
        if not valid(host):
            raise ValueError('Bad exclusion: '+line)
        (exact if line.startswith('=') else trees).add(host)
    if not trees or not exact:
        raise ValueError('Incomplete exclude.txt')
    return exact, trees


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
        if h.split('.')[-1].isdigit():continue
        rules.add((h,suffix))
    if not 90000<len(rules)<150000:raise ValueError(key)
    return rules,dict(url=url,sha256=hashlib.sha256(data).hexdigest(),accepted=len(rules))

def build():
    with ThreadPoolExecutor(4) as pool:
        inputs=dict(zip(SOURCES,pool.map(load,SOURCES)))
    groups=audit.business(args.business, valid)
    roots, trees=exclusions()
    report=['## China domain update', '', '| List | Total | Added | Removed |', '| --- | ---: | ---: | ---: |']
    errors=[]
    path=ROOT/'source-index.txt'
    old=audit.read_index(path, json.loads((ROOT/'sources.json').read_text()))
    index=audit.provenance(inputs)
    for key,(rows,_) in inputs.items():
        audit.changes(key, old[key], set(map(audit.encode,rows)),report,errors)
    exact_business={}
    suffix_business={}
    for name, rules in groups.items():
        for host, subtree in rules:
            (suffix_business if subtree else exact_business)[host]=name
    merged=set()
    blocked=set()
    excluded=set()
    for h, suffix in set.union(*(s for s,_ in inputs.values())):
        chain=parents(h)
        owner=exact_business.get(h) or next((suffix_business[d] for d in chain if d in suffix_business),None)
        if owner:
            blocked.add(owner+' '+h)
        elif h in roots or trees.intersection(chain):
            excluded.add(h)
        else:
            merged.add((h,suffix))
    suffixes={h for h,s in merged if s}
    keep=sorted((h,s) for h,s in merged if not suffixes.intersection(parents(h)[1:]) and (s or h not in suffixes))
    suffixes={h for h,s in keep if s}
    exact={h for h,s in keep if not s}
    def hit(h):return h in exact or bool(suffixes.intersection(parents(h)))
    for h in 'www.example.cn www.baidu.com www.qq.com www.jd.com www.bilibili.com www.taobao.com www.douyin.com www.163.com www.xiaohongshu.com www.alipay.com'.split():
        if not hit(h):raise ValueError(h)
    for h in roots|trees|{'raw.githubusercontent.com','www.google.com','store.steampowered.com','store.epicgames.com','www.youtube.com','example.com','example.org','example.net','www.example.ms','www.cloudflare.com'}:
        if hit(h):raise ValueError(h)
    print('total',len(keep),'suffix',len(suffixes),'exact',len(exact))
    if not 90000<len(keep)<150000:raise ValueError('size')
    reviewed=set((ROOT/'reviewed-overlaps.txt').read_text().splitlines())
    overlaps=set()
    for h in exact_business.keys() | suffix_business.keys():
        for parent in suffixes.intersection(parents(h)):
            overlaps.add(h+' covered by .'+parent)
            if h+' '+parent not in reviewed:
                errors.append('Business parent conflict: '+parent)
    out={path:audit.serialize(index)}
    for fmt,mark in [('Surge','.'),('Mihomo','+.')]:
        path=ROOT/'rule'/fmt/'China.list'
        lines=[(mark if s else '')+h for h,s in keep]
        plus,minus=audit.changes(fmt,set(path.read_text().splitlines()),set(lines),report,errors)
        if fmt=='Surge':
            added,removed=plus,minus
        out[path]='\n'.join(lines)+'\n'
    audit.section(report,'Business exclusions',blocked)
    audit.section(report,'Static exclusions',excluded)
    audit.section(report,'Parent overlaps, keep business rules first',overlaps)
    audit.section(report,'New single-source or regional entries',
                  (h+' '+','.join(sorted(index[h])) for h in added
                   if len(index[h])==1 or h.endswith(('.hk','.tw','.mo'))))
    audit.section(report,'Added',added)
    audit.section(report,'Removed',removed)
    audit.summary(report, errors)
    out[ROOT/'sources.json']=json.dumps({k:v for k,(_,v) in inputs.items()},indent=2)+'\n'
    for p,content in out.items():p.write_text(content)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--local',type=Path)
    parser.add_argument('--business',type=Path,default=ROOT/'business'/'lists')
    args=parser.parse_args()
    build()
