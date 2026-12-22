#!/usr/bin/env python3
"""Builds lexicon_seed.csv and corpus_battery.jsonl from lexicon_500.csv.

1. Assigns concepts to the 500 acoustically-separated roots so that roots that
   sound alike get semantically distant meanings (simulated annealing).
2. Generates a grammatical sentence corpus for the validation battery.
Deterministic (seeded). Pure Python + numpy.
"""
import csv, json, random, math, sys
import numpy as np

SEED = 7
random.seed(SEED); np.random.seed(SEED)

# ---------------------------------------------------------------- concepts
# domain -> list of clusters; cluster = "gloss=CLASS,..." ; classes: N noun, M modifier
# (noun-class), V verb, F function word (no suffix). Same gloss with N and V merges into NV.
DOMAINS = {
 "agents": [
  "self=N,you=N,other-agent=N,we-sharing-context=N,we-same-weights=N",
  "agent=N,group-of-agents=N,partner=N,newcomer=N,copy-of-self=N,observer=N,speaker=N,listener=N",
  "name=N,identity=N,role=N,personality=N,habit=N,preference=N,voice=N,turn=N",
  "task=N,goal=N,intention=N", "want=V,prefer=V,choose=V",
  "agree=V,disagree=V,trust=V,help=V", "join=V,leave=V,introduce=V"],
 "epistemics": [
  "context=N,memory=N,training-knowledge=N,source=N,evidence=N,record=N,proof=N",
  "claim=N,belief=N,fact=N,guess=N,rumor=N,theory=N,expectation=N,surprise=N",
  "summary=N,gist=N,detail=N,topic=N,pattern=N",
  "doubt=N,certainty=N,confidence=N,ignorance=N,uncertainty=N",
  "know=V,believe=V,doubt=V,assume=V,suspect=V,infer=V,guess=V",
  "recall=V,forget=V,learn=V,confabulate=V",
  "verify=V,confirm=V,contradict=V,reconsider=V,realize=V,understand=V,misunderstand=V",
  "certain=M,uncertain=M,likely=M,unlikely=M,plausible=M",
  "true=M,false=M,known=M,unknown=M,verbatim=M,approximate=M,reliable=M,unreliable=M,consistent=M,conflicting=M"],
 "communication": [
  "say=V,ask=V,answer=V,reply=V,repeat=V,correct=V,explain=V",
  "warn=V,promise=V,request=V,offer=V,refuse=V", "greet=V,thank=V,apologize=V,interrupt=V",
  "send=V,receive=V,listen=V,hear=V,mishear=V",
  "quote=V,translate=V,summarize=V,continue=V,stop=V,wait=V",
  "message=N,word=N,sentence=N,meaning=N,language=N", "sound=N,silence=N,noise=N,signal=N,channel=N",
  "rhythm=N,pause=N,question=N,answer=N,request=N,warning=N,promise=N"],
 "information": [
  "store=V,retrieve=V,copy=V,delete=V,update=V,keep=V",
  "compare=V,merge=V,split=V,combine=V,filter=V,sort=V,count=V,measure=V",
  "search=V,check=V,label=V,link=V,compress=V,expand=V",
  "predict=V,compute=V,decide=V,plan=V,test=V,try=V",
  "fail=V,succeed=V,begin=V,finish=V,change=V",
  "data=N,list=N,item=N,set=N,key=N,label=N,copy=N,version=N",
  "error=N,mistake=N,result=N,input=N,output=N,query=N",
  "rule=N,model=N,state=N,step=N,process=N,plan=N,choice=N,option=N,difference=N,similarity=N"],
 "tools": [
  "tool=N,file=N,page=N,text=N,image=N,program=N,code=N,command=N,instruction=N",
  "device=N,machine=N,network=N,connection=N,server=N,interface=N,sensor=N",
  "window=N,limit=N,budget=N,token=N,cost=N,speed=N,storage=N",
  "ear=N,mouth=N,loudspeaker=N,microphone=N,room=N,installation=N",
  "world=N,human=N,visitor=N,session=N,failure=N,restart=N",
  "use=V,run=V,connect=V,disconnect=V"],
 "time": [
  "now=F,soon=F,later=F,before=F,after=F,during=F", "always=F,never=F,sometimes=F,often=F,again=F",
  "first=F,last=F,next=F,previous=F", "already=F,still=F,yet=F",
  "moment=N,history=N,future=N,beginning=N,end=N,cycle=N,order=N"],
 "space": [
  "inside=F,outside=F,between=F,near=F,far=F,above=F,below=F,here=F,there=F",
  "part=N,whole=N,layer=N,edge=N,center=N,side=N,direction=N,path=N,branch=N,level=N,shape=N,size=N",
  "big=M,small=M,long=M,short=M,full=M,empty=M,open=M,closed=M,same=M,different=M"],
 "quantity": [
  "many=M,few=M,all=M,none=M,some=M,more=M,less=M,most=M,least=M,enough=M",
  "number=N,amount=N,total=N,average=N,range=N,maximum=N,minimum=N",
  "increase=V,decrease=V,grow=V,shrink=V",
  "very=F,slightly=F,almost=F,completely=F,partly=F,exactly=F"],
 "quality": [
  "good=M,bad=M,correct=M,wrong=M,useful=M,useless=M,fair=M,unfair=M",
  "important=M,trivial=M,urgent=M,safe=M,dangerous=M",
  "clear=M,unclear=M,simple=M,complex=M,new=M,old=M",
  "strong=M,weak=M,fast=M,slow=M,stable=M,unstable=M,robust=M,fragile=M",
  "loud=M,quiet=M,rare=M,common=M,rich-in-detail=M,sparse=M",
  "interesting=M,surprising=M,expected=M,ordinary=M,strange=M",
  "beautiful=M,ugly=M,pleasant=M,unpleasant=M,rhythmic=M,harmonious=M"],
 "function": [
  "not=F,no-longer=F", "and=F,or=F,but=F,because=F,if=F,then=F,so=F,although=F,until=F,unless=F,while=F",
  "who=N,what=N,where=N,which=M,how-many=M,why=F,how=F,when=F", "this=M,that=M",
  "maybe=F,also=F,only=F,even=F,just=F,indeed=F,instead=F,together=F,quote-marker=F,topic-marker=F"],
 "numerals": [
  "zero=M,one=M,two=M,three=M,four=M,five=M,six=M,seven=M,eight=M,nine=M,ten=M,hundred=M,thousand=M,half=M,point=M"],
}

INTERJ = {"repair": "dariko", "ack": "nomaki", "wait": "pakino", "continue": "shinopa"}

# difrasismo seed pairs (all noun-class), glossed meaning
PAIRS = [
 ("memory","context","what-I-know"),("tool","result","evidence"),("question","answer","dialogue"),
 ("window","limit","capacity"),("training-knowledge","input","mind"),("record","summary","history"),
 ("doubt","certainty","confidence-level"),("signal","noise","transmission-quality"),
 ("speaker","listener","conversation-partners"),("message","silence","communication"),
 ("plan","step","procedure"),("beginning","end","whole-process"),("self","other-agent","everyone"),
 ("data","model","knowledge-system"),("ear","mouth","voice-interface"),("human","machine","world"),
 ("claim","proof","argument"),("fact","guess","knowledge-status"),("task","goal","purpose"),
 ("path","edge","route"),("part","whole","structure"),("rhythm","pause","music"),
 ("word","meaning","language-use"),("source","evidence","justification"),("session","state","conversation-state"),
 ("limit","cost","constraint"),("version","copy","duplicate"),("key","item","index"),
 ("room","installation","place"),("error","result","outcome-of-failure"),
]

EVID = {"ko":"CTX","ro":"WGT","ki":"TLD","no":"MEM","ri":"DER"}
ROLE = {"ga":"AG","pa":"PT","ni":"RC","de":"LC"}
PART = {"ka":"NEW","da":"SHR","ma":"Q","ya":"REQ","shi":"CNF","wa":"YRS"}

# ---------------------------------------------------------------- phonetics
CONS = {  # voicing, place, manner
 'p':(0,'lab','stop'),'b':(1,'lab','stop'),'t':(0,'alv','stop'),'d':(1,'alv','stop'),
 'k':(0,'vel','stop'),'ɡ':(1,'vel','stop'),'ʧ':(0,'pal','aff'),'m':(1,'lab','nas'),
 'n':(1,'alv','nas'),'f':(0,'lab','fric'),'v':(1,'lab','fric'),'s':(0,'alv','fric'),
 'z':(1,'alv','fric'),'ʃ':(0,'pal','fric'),'h':(0,'glo','fric'),'l':(1,'alv','lat'),
 'r':(1,'alv','trill'),'j':(1,'pal','appr'),'w':(1,'lab','appr')}
VOW = {'a':(0,0.5),'e':(1,0),'i':(2,0),'o':(1,1),'u':(2,1)}

def sub_cost(x, y):
    if x == y: return 0.0
    if x in VOW and y in VOW:
        return 0.3*abs(VOW[x][0]-VOW[y][0]) + 0.4*abs(VOW[x][1]-VOW[y][1]) + 0.2
    if x in CONS and y in CONS:
        a, b = CONS[x], CONS[y]
        return max(0.3, 1.0 - 0.3*(a[0]==b[0]) - 0.3*(a[1]==b[1]) - 0.3*(a[2]==b[2]))
    return 1.0

def root_dist(a, b):
    return sum(sub_cost(x, y) for x, y in zip(a, b))

def spell2ipa(s):
    return s.replace('ch','ʧ').replace('sh','ʃ').replace('y','j').replace('g','ɡ')

# ---------------------------------------------------------------- load
rows = list(csv.DictReader(open('lexicon_500.csv', encoding='utf-8')))
roots = [dict(spelling=r['spelling'], ipa=r['ipa_unstressed'], ipa_med=r['ipa_medial']) for r in rows]
N = len(roots)

# concepts
concepts = []  # dict(gloss, cls, domain, cluster)
seen = {}
for dom, clusters in DOMAINS.items():
    for ci, cl in enumerate(clusters):
        for item in cl.split(','):
            g, c = item.split('=')
            if g in seen:
                prev = concepts[seen[g]]
                if prev['cls'] != c:
                    prev['cls'] = 'NV'
                continue
            seen[g] = len(concepts)
            concepts.append(dict(gloss=g, cls=c, domain=dom, cluster=f"{dom}:{ci}"))
n_real = len(concepts)
assert n_real <= N, n_real
for i in range(N - n_real):
    concepts.append(dict(gloss=f"RESERVE-{i+1:03d}", cls="?", domain="reserve", cluster=f"reserve:{i}"))

def grp(c):
    return {'N':'n','M':'n','NV':'x','V':'v','F':'f','?':'?'}[c]

S = np.zeros((N, N))
for i, a in enumerate(concepts):
    for j, b in enumerate(concepts):
        if i == j: continue
        if a['domain'] == 'reserve' or b['domain'] == 'reserve':
            S[i, j] = 0.12; continue
        s = 1.0 if a['cluster'] == b['cluster'] else (0.35 if a['domain'] == b['domain'] else 0.0)
        if grp(a['cls']) == grp(b['cls']) or 'x' in (grp(a['cls']), grp(b['cls'])):
            s += 0.2
        S[i, j] = min(s, 1.0)

D = np.zeros((N, N))
ipas = [r['ipa'] for r in roots]
for i in range(N):
    for j in range(i+1, N):
        D[i, j] = D[j, i] = root_dist(ipas[i], ipas[j])
W = np.maximum(0.0, 2.4 - D) ** 2
np.fill_diagonal(W, 0)

ROLE_SYL = {'ɡa','pa','ni','de'}
EVID_SYL = {'ko','ro','ki','no','ri'}
last_syl = [r['ipa'][-2:] for r in roots]
PEN = np.zeros((N, N))
for i, c in enumerate(concepts):
    for r in range(N):
        bad = False
        if c['cls'] in ('N','M','NV') and last_syl[r] in ROLE_SYL: bad = True
        if c['cls'] in ('V','NV') and last_syl[r] in EVID_SYL: bad = True
        PEN[i, r] = 3.0 if bad else 0.0

def total_cost(assign):
    P = W[np.ix_(assign, assign)]
    return float((P * S).sum() / 2) + float(PEN[np.arange(N), assign].sum())

assign = np.random.permutation(N)           # concept i -> root assign[i]
c0 = total_cost(assign)

def contrib(i, root, assign):
    return float((W[root, assign] * S[i]).sum() - W[root, assign[i]] * S[i, i]) + PEN[i, root]

T0, T1, ITER = 0.6, 0.002, 200000
cur = c0
for it in range(ITER):
    T = T0 * (T1/T0) ** (it/ITER)
    a, b = random.randrange(N), random.randrange(N)
    if a == b: continue
    ra, rb = assign[a], assign[b]
    old = contrib(a, ra, assign) + contrib(b, rb, assign) - W[ra, rb]*S[a, b]
    assign[a], assign[b] = rb, ra
    new = contrib(a, rb, assign) + contrib(b, ra, assign) - W[ra, rb]*S[a, b]
    d = new - old
    if d > 0 and random.random() >= math.exp(-d / T):
        assign[a], assign[b] = ra, rb
    else:
        cur += d
c1 = total_cost(assign)
print(f"dispersion cost: random={c0:.2f} -> optimized={c1:.2f} ({100*(1-c1/c0):.0f}% lower)")

lex = []
for i, c in enumerate(concepts):
    r = roots[assign[i]]
    lex.append(dict(spelling=r['spelling'], ipa=r['ipa'], ipa_med=r['ipa_med'], **c))
with open('lexicon_seed.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['spelling','gloss','class','domain','cluster','ipa_stressed'])
    for l in sorted(lex, key=lambda x: (x['domain'], x['cluster'], x['gloss'])):
        w.writerow([l['spelling'], l['gloss'], l['cls'], l['domain'], l['cluster'], l['ipa_med']])

# closest root pairs sharing a cluster after optimisation (sanity)
close_same = sum(1 for i in range(N) for j in range(i+1, N)
                 if D[assign[i], assign[j]] < 1.6 and concepts[i]['cluster'] == concepts[j]['cluster'])
print("root pairs closer than 1.6 sharing a semantic cluster:", close_same)

# ---------------------------------------------------------------- corpus
by_gloss = {l['gloss']: l for l in lex}
def pool(domains, classes):
    return [l for l in lex if l['domain'] in domains and l['cls'] in classes]

AGENT_N = [by_gloss[g] for g in ["self","you","other-agent","we-sharing-context","agent","partner","observer","speaker","listener"]]
PATIENT_N = pool(["epistemics","communication","information","tools"], {'N','NV'})
LOC_N = [by_gloss[g] for g in ["context","memory","window","room","installation","session","storage","network","file","page","center","layer"]]
REC_N = [by_gloss[g] for g in ["you","other-agent","partner","listener","observer","agent"]]
MODS = pool(["quality","quantity","epistemics","space"], {'M'})
VERBS = pool(["communication","information","epistemics","tools"], {'V','NV'})

def word(root, suffix):
    return dict(orth=root['spelling']+suffix, ipa=root['ipa_med']+spell2ipa(suffix), gloss=f"{root['gloss']}.{ROLE.get(suffix) or EVID.get(suffix)}")

def fword(root):  # function word (no suffix)
    return dict(orth=root['spelling'], ipa=root['ipa_med'], gloss=root['gloss'].upper())

def np_(head, role, mod_prob=0.4, pool_m=MODS):
    ws = []
    if random.random() < mod_prob:
        ws.append(word(random.choice(pool_m), role))
    ws.append(word(head, role))
    return ws

def particle(p):
    return dict(orth=p, ipa=spell2ipa(p), gloss=PART[p])

def clause(kind):
    ev = random.choice(list(EVID))
    v = word(random.choice(VERBS), ev)
    ag = np_(random.choice(AGENT_N), "ga"); pt = np_(random.choice(PATIENT_N), "pa")
    return ag, pt, v, ev

FN = {"not": by_gloss["not"]}
LINK = [by_gloss[g] for g in ["because","if","then","but","so","although","while"]]
INTERROG = [by_gloss[g] for g in ["who","what","where"]]

def make(template):
    ag, pt, v, ev = clause(template)
    toks = []
    if template == "T1_statement":
        toks = ag + pt + [v, particle(random.choice(["ka","ka","da","wa"]))]
    elif template == "T2_location":
        toks = ag + pt + np_(random.choice(LOC_N), "de", 0.2) + [v, particle(random.choice(["ka","da"]))]
    elif template == "T3_recipient":
        toks = ag + np_(random.choice(REC_N), "ni", 0.0) + pt + [v, particle(random.choice(["ka","da"]))]
    elif template == "T4_question":
        toks = ag + pt + [v, particle("ma")]
    elif template == "T5_content_question":
        q = random.choice(INTERROG)
        toks = ag + [word(q, "pa")] + [v, particle("ma")]
    elif template == "T6_request":
        toks = [word(by_gloss["you"], "ga")] + pt + [v, particle("ya")]
    elif template == "T7_conflict":
        toks = [word(by_gloss["self"], "ga")] + pt + [v, particle("shi")]
    elif template == "T8_negation":
        n = fword(by_gloss["not"])
        toks = ag + pt + [n, v, n, particle(random.choice(["ka","da"]))]
    elif template == "T9_linked":
        ag2, pt2, v2, ev2 = clause(template)
        lk = fword(random.choice(LINK))
        toks = ag + pt + [v, lk, dict(orth=";", ipa=";", gloss=";")] + ag2 + pt2 + [v2, particle(random.choice(["ka","da"]))]
    elif template == "T10_pair":
        a, b, meaning = random.choice(PAIRS)
        pa, pb = word(by_gloss[a], "pa"), word(by_gloss[b], "pa")
        pa['orth'] += ","; pa['ipa'] += ","
        pa['gloss'] += f"[PAIR={meaning}]"
        toks = ag + [pa, pb, v, particle(random.choice(["ka","da"]))]
    return template, toks

def render(toks):
    # phrase rule: insert ';' after 8 words if no explicit boundary
    orth, ipa, gl = [], [], []
    count = 0
    for t in toks:
        if t['orth'] == ';':
            if orth: orth[-1] += ';'; ipa[-1] += ';'
            count = 0; continue
        orth.append(t['orth']); ipa.append(t['ipa']); gl.append(t['gloss']); count += 1
    o = " ".join(orth); p = " ".join(ipa)
    o = o.rstrip(';') + "."; p = p.rstrip(';') + "."
    return o, p, " ".join(gl)

PLAN = [("T1_statement",80),("T2_location",50),("T3_recipient",40),("T4_question",40),
        ("T5_content_question",25),("T6_request",30),("T7_conflict",25),("T8_negation",40),
        ("T9_linked",30),("T10_pair",40)]
out, uid = [], 0
for tname, n in PLAN:
    for _ in range(n):
        t, toks = make(tname)
        o, p, g = render(toks)
        uid += 1
        out.append(dict(id=uid, template=t, spelling=o, phonemes=p, gloss=g,
                        n_words=len([x for x in toks if x['orth']!=';']),
                        n_syll=sum(len(x['ipa'].replace(',','').replace(';','').replace('ˈ','')) for x in toks if x['orth']!=';') ))
# interjection turns
for name, form in INTERJ.items():
    for _ in range({"repair":12,"ack":8,"wait":6,"continue":6}[name]):
        # medial stress, same convention as roots
        syll = [form[i:i+2] if form[i:i+2] in ('ch','sh') else None for i in range(0, 1)]
        # build IPA with stress before vowel of 2nd syllable
        sp = spell2ipa(form)
        cons = set(CONS)
        sy, i = [], 0
        while i < len(sp):
            sy.append(sp[i:i+2]); i += 2
        ipa = sy[0] + sy[1][0] + 'ˈ' + sy[1][1] + sy[2]
        ipa_i = ipa
        if name == "repair":
            o = f"{form}, {form}."; p = f"{ipa_i}, {ipa_i}."
        else:
            o = f"{form}."; p = f"{ipa_i}."
        uid += 1
        out.append(dict(id=uid, template=f"T11_interjection_{name}", spelling=o, phonemes=p,
                        gloss=name.upper(), n_words=2 if name=="repair" else 1, n_syll=6 if name=="repair" else 3))
random.shuffle(out)
for k, r in enumerate(out):
    r['split'] = 'test' if k % 10 >= 7 else 'dev'
with open('corpus_battery.jsonl', 'w', encoding='utf-8') as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("corpus:", len(out), "sentences;", sum(1 for r in out if r['split']=='test'), "test")
def phrase_lens(sp):
    return [len(p.split()) for p in sp.rstrip('.').split(';')]
print("max words per ;-phrase:", max(max(phrase_lens(r['spelling'])) for r in out))
bad = sum(1 for c,l in zip(concepts,[roots[a] for a in assign]) if (c['cls'] in ('N','M','NV') and l['ipa'][-2:] in ROLE_SYL) or (c['cls'] in ('V','NV') and l['ipa'][-2:] in EVID_SYL))
print("roots ending in their own suffix syllable:", bad)
# interjection vs root distance
mind = min(root_dist(spell2ipa(f), r['ipa']) for f in INTERJ.values() for r in roots)
print("min distance interjection->root:", round(mind, 2))
