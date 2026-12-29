"""Weekly check of the official sources behind the bidding guides of www.tendersgo.com.

It reads the list of sources from the website, opens every link and compares it with the week before.
It never changes a rule or a time limit. A link that fails two checks in a row is listed in guide-check.json, and the website
hides it until it works again. The check reports what a person has to read again:
  gone      the page does not exist any more, or a deep link now leads to the start page
  figure    a time limit that a guide states is no longer on the official page
  file      an official document was replaced
  edition   a Country Commercial Guide was published again
Sites that refuse automatic visits or do not answer are counted as unread. That alone is no reason for a report.
Results: guide-check.json (summary, shown on the website), guide-state.json (memory), guide-report.md (open points).
"""
import concurrent.futures as cf, datetime as dt, hashlib, html, json, os, re, ssl, sys, time, urllib.error, urllib.parse, urllib.request
LIST=os.environ.get('GUIDE_LIST','https://www.tendersgo.com/guide-sources.json')
SITE='https://www.tendersgo.com'
AGENT='Mozilla/5.0 (compatible; TendersGo-SourceCheck/1.0; +https://www.tendersgo.com/how-we-check-our-guides)'
PAUSE=float(os.environ.get('GUIDE_PAUSE','2')); WAIT=float(os.environ.get('GUIDE_WAIT','30')); LIMIT=30_000_000
TODAY=os.environ.get('GUIDE_TODAY') or dt.datetime.now(dt.timezone.utc).date().isoformat()
# Time limits that the guides state, with a part of the address of the page that has to show them.
FIGURES={
 'gao.gov/legal/bid-protests/faqs':['10 days','100 days'],
 'ecfr.gov/current/title-4/chapter-I/subchapter-B/part-21':['10 days'],
 'citt-tcce.gc.ca/en/procurement-inquiries/file-complaint':['10 working days'],
 'laws-lois.justice.gc.ca/eng/regulations/sor-93-602':['10 working days'],
 'legislation.gov.uk/ukpga/2023/54/section/54':['25 days','30 days','35 days'],
 'legislation.gov.uk/ukpga/2023/54/section/51':['8 working days','eight working days'],
 'finance.gov.au/government/procurement/commonwealth-procurement-rules/additional-rules':['25 days'],
 'tid.gov.hk/en/aboutus/boards_and_committees/review_body':['10 working days'],
 'procure.gov.ky/period-of-solicitation':['15 business days'],
 'competition.gov.az/en/page/home/dovlet-satinalmalari':['20 (twenty) banking days','15 (fifteen) banking days'],
 'wto.org/english/docs_e/legal_e/rev-gpr-94_01_e.htm':['40 days','10 days'],
 'eur-lex.europa.eu/eli/dir/2014/24':['35 days','30 days'],
 'eur-lex.europa.eu/eli/dir/1989/665':['10 calendar days'],
}
def load(name,empty):
    try:
        with open(name,encoding='utf-8') as f:return json.load(f)
    except FileNotFoundError:return empty
def quote(u):
    p=urllib.parse.urlsplit(u)
    host=p.hostname.encode('idna').decode()+(f':{p.port}' if p.port else '')
    return urllib.parse.urlunsplit((p.scheme,host,urllib.parse.quote(p.path,safe="/%:@!$&'()*+,;=~"),urllib.parse.quote(p.query,safe="=&%:@!$'()*+,;/?~[]"),''))
# Certificates are checked. Only the additional rules for the form of a certificate are left out, which many authorities do not meet.
TLS=ssl.create_default_context();TLS.verify_flags&=~ssl.VERIFY_X509_STRICT
def get(u):
    """(state, final address, type, body). States: ok, gone, name, unread."""
    q=urllib.request.Request(quote(u),headers={'User-Agent':AGENT,'Accept':'text/html,application/pdf,*/*;q=0.8','Accept-Language':'en;q=0.9,*;q=0.5'})
    try:
        with urllib.request.urlopen(q,timeout=WAIT,context=TLS if u.startswith('https') else None) as r:
            body=r.read(LIMIT+1)
            if len(body)>LIMIT:body=b''
            # 202 and similar answers are a check for robots and not the page.
            return ('ok' if r.status==200 else 'unread'),r.geturl(),(r.headers.get_content_type() or ''),body
    except urllib.error.HTTPError as e:
        return ('gone' if e.code in(404,410) else 'unread'),u,str(e.code),b''
    except urllib.error.URLError as e:
        # The name of the site does not exist. One failure can be a fault of the network, so it counts from the second week on.
        return ('name' if 'Name or service not known' in str(e.reason) or 'No address associated' in str(e.reason) else 'unread'),u,type(e.reason).__name__,b''
    except Exception as e:return 'unread',u,type(e).__name__,b''
def words(b):
    t=b.decode('utf-8','replace');t=re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>',' ',t)
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
def start(u):p=urllib.parse.urlsplit(u);return p.path.strip('/').lower() in('','en','fr','es','index.html','home') and not p.query
def look(u):
    s,end,kind,body=get(u)
    if s in('gone','name'):time.sleep(PAUSE*5);s,end,kind,body=get(u)
    o={'s':s,'k':kind}
    if s!='ok':return o
    # A deep link that ends on the start page has lost its content.
    if not start(u) and start(end) and '#' not in u:o['s']='gone';o['k']='leads to the start page';return o
    if body[:5]==b'%PDF-':o['h']=hashlib.sha256(body).hexdigest()[:16];return o
    text=words(body)
    if len(text)<400:return o  # Page is built by a script: only the link can be checked.
    want=next((v for k,v in FIGURES.items() if k in u),[])
    if want:o['f']=[w for w in want if w.lower() in text.lower()]
    if 'trade.gov/country-commercial-guides' in u:
        m=re.search(r'last published(?: date)?\s*:?\s*(\d{4}-\d\d-\d\d)',text,re.I)
        if m:o['d']=m[1]
    return o
def group(urls):
    out={}
    for i,u in enumerate(urls):
        if i:time.sleep(PAUSE)
        out[u]=look(u)
    return out
def main():
    old=load('guide-state.json',{'at':'','s':{},'open':[]})
    if os.environ.get('GUIDE_FORCE')!='1' and old['at'] and (dt.date.fromisoformat(TODAY)-dt.date.fromisoformat(old['at'])).days<5:print('Checked on',old['at']);return
    for n in range(4):
        s,_,_,body=get(LIST+f'?t={int(time.time())}')
        try:data=json.loads(body);break
        except ValueError:time.sleep(PAUSE*10)
    else:sys.exit('The website did not return the list of sources: '+s)
    src={x['u']:x for x in data['sources']}
    if data['guides']<200 or len(src)<100:sys.exit(f"List too short: {data['guides']} guides, {len(src)} sources")
    hosts={}
    for u in src:hosts.setdefault(urllib.parse.urlsplit(u).hostname,[]).append(u)
    new={}
    with cf.ThreadPoolExecutor(12) as ex:
        for r in ex.map(group,sorted(hosts.values(),key=len,reverse=True)):new.update(r)
    ok=[u for u in new if new[u]['s']=='ok']
    # When most sites are silent, the network of this run is the fault. Nothing is stored, and the next run tries again.
    if len(ok)<len(src)*0.4:sys.exit(f'Only {len(ok)} of {len(src)} sources answered. This run is not used.')
    # Points stay open until the guides were read again after that day. Closing the issue on GitHub also settles them.
    closed=os.environ.get('GUIDE_CLOSED')=='1'
    keep=[p for p in old['open'] if p['u'] in src and p['t']!='gone' and p['day']>data['read'] and not closed]
    quiet=set(old.get('quiet',[]))|({p['u'] for p in old['open'] if p['t']=='gone'} if closed else set())
    found=[];hidden=[]
    add=lambda u,t,x:found.append({'u':u,'t':t,'x':x,'day':TODAY})
    state={}
    for u,o in new.items():
        b=old['s'].get(u,{});c={k:b[k] for k in('h','f','d','miss') if k in b}
        if o['s']=='ok':
            c.pop('miss',None);quiet.discard(u)
            if 'h' in o:
                if b.get('h') and b['h']!=o['h']:add(u,'file','The official document was replaced.')
                c['h']=o['h']
            if 'f' in o:
                lost=[w for w in b.get('f',[]) if w not in o['f']]
                if lost:add(u,'figure','No longer on the page: '+', '.join(lost)+'.')
                c['f']=o['f']
            if 'd' in o:
                if b.get('d') and b['d']!=o['d']:add(u,'edition',f"New edition of {o['d']}, before {b['d']}.")
                c['d']=o['d']
        elif o['s'] in('gone','name'):
            c['miss']=b.get('miss',0)+1
            if c['miss']>1:hidden.append(u)
            # A hidden link needs a person only when a guide depends on it.
            if (c['miss']==1 and o['s']=='gone' or c['miss']>1 and src[u].get('k')) and u not in quiet:add(u,'gone','The website does not exist any more.' if o['s']=='name' else 'The page does not exist any more.' if o['k'] in('404','410') else 'The link now leads to the start page.')
        c['s']=o['s'];state[u]=c
    seen={(p['u'],p['t']) for p in found};todo=found+[p for p in keep if (p['u'],p['t']) not in seen]
    order={'figure':0,'gone':1,'file':2,'edition':3};todo.sort(key=lambda p:(order[p['t']],p['u']))
    count=lambda s:sum(1 for o in new.values() if o['s'] in s)
    json.dump({'at':TODAY,'guides':data['guides'],'sources':len(src),'answered':len(ok),'unread':count(('unread','name')),'open':len(todo),'gone':sorted(hidden)},open('guide-check.json','w'))
    json.dump({'at':TODAY,'s':dict(sorted(state.items())),'open':todo,'quiet':sorted(quiet)},open('guide-state.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
    title={'figure':'Time limits to read again','gone':'Links that stopped working','file':'Official documents that were replaced','edition':'Country guides with a new edition'}
    act={'figure':'Read the official page and correct the guide. The website still shows the old value.','gone':'The website hides a link after two failed checks in a row. Find the new address when a portal or a law is on this list. Nothing to do for the others.','file':'Compare the new document with the guide.','edition':'Compare the new edition with the guide.'}
    L=[]
    if todo:
        L=[f'Check of {TODAY}: {len(ok)} of {len(src)} official sources of {data["guides"]} guides answered. {len(todo)} need attention. No guide was changed automatically.','']
        for t in title:
            part=[p for p in todo if p['t']==t]
            if not part:continue
            L+=[f'### {title[t]} ({len(part)})',act[t],'']
            for p in part:
                x=src[p['u']];g=x['p'];L.append(f"- [{x['n']}]({p['u']}): {p['x']} Found on {p['day']}. Guides: "+', '.join(f'[{a.rsplit("/",1)[1]}]({SITE}{a})' for a in g[:5])+(f' and {len(g)-5} more' if len(g)>5 else ''))
            L.append('')
        L.append('Close this issue when everything is settled. The next check reports only new points.')
    open('guide-report.md','w',encoding='utf-8').write('\n'.join(L))
    print(f'{len(ok)} answered, {count(("gone",))} gone, {count(("unread","name"))} unread, {len(todo)} open points')
    for u,o in new.items():
        if o['s']!='ok':print(o['s'],o['k'],u)
if __name__=='__main__':main()
