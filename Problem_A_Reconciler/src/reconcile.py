#!/usr/bin/env python3
"""Candidate retrieval, shared features, and dependency-light offline inference."""
import collections
import csv
import datetime
import heapq
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import unicodedata
from dataclasses import dataclass

from rapidfuzz import fuzz, process

VERSION = 2
ALIASES = {
    'intl': 'international', 'int': 'international', 'inds': 'industries',
    'ind': 'industries', 'bros': 'brothers', 'corp': 'corporation',
    'inc': 'incorporated', 'ltd': 'limited', 'pvt': 'private',
    'mfg': 'manufacturing', 'co': 'company',
    'ent': 'enterprises', 'engg': 'engineering', 'elec': 'electronics',
    'tech': 'technologies', 'infra': 'infrastructure', 'pharma': 'pharmaceuticals',
    'aktiengesellschaft': 'ag', 'lttd': 'limited',
}
LEGAL = set('limited private pte plc llc llp lp incorporated corporation company gmbh ag bv nv sa sarl sas kk fze fzco psc ltda p k'.split())
CITY_ALIASES = {
    'sin':'singapore', 'nyc':'new york', 'new york city':'new york',
    'chi':'chicago','dal':'dallas','hou':'houston','lax':'los angeles',
    'lon':'london','man':'manchester','bir':'birmingham','lee':'leeds',
    'gla':'glasgow','edi':'edinburgh','muc':'munchen','munich':'munchen',
    'ham':'hamburg','ber':'berlin','cgn':'koln','cologne':'koln',
    'dus':'dusseldorf','fra':'frankfurt','par':'paris','lyo':'lyon',
    'mar':'marseille','tou':'toulouse','nan':'nantes','ams':'amsterdam',
    'rot':'rotterdam','ein':'eindhoven','utr':'utrecht','hag':'the hague',
    'tok':'tokyo','osa':'osaka','nag':'nagoya','yok':'yokohama',
    'fuk':'fukuoka','sao':'sao paulo','rio':'rio de janeiro',
    'cur':'curitiba','bel':'belo horizonte','por':'porto alegre',
    'dub':'dubai','dxb':'dubai','abu':'abu dhabi','auh':'abu dhabi',
    'sha':'sharjah','shj':'sharjah','ajm':'ajman','rak':'ras al khaimah',
    'mum':'mumbai','bom':'mumbai','del':'delhi','new delhi':'delhi',
    'blr':'bengaluru','bangalore':'bengaluru','ben':'bengaluru',
    'che':'chennai','madras':'chennai','ahm':'ahmedabad','amd':'ahmedabad',
    'jai':'jaipur','pun':'pune','hyd':'hyderabad','kol':'kolkata',
    'ind':'indore','sur':'surat','lil':'lille','atl':'atlanta','bos':'boston',
    'sea':'seattle','den':'denver','she':'sheffield','bri':'bristol','stu':'stuttgart',
    'han':'hannover','hanover':'hannover','sap':'sapporo','rec':'recife','bra':'brasilia',
}
MONTHS = {s.lower():i for i,s in enumerate(['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']) if s}


def preprocessing_config():
    return {'version':VERSION,'name_aliases':ALIASES,'legal_tokens':sorted(LEGAL),
            'city_aliases':CITY_ALIASES,'unicode_policy':'NFKD, casefold, accent removal, Latin alphanumeric tokens',
            'date_policy':'Preserve all valid day/month interpretations; year-only is partial; invalid full dates have no day evidence'}


def clean(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))
    s = re.sub(r'\b(?:[a-z]\.){2,}', lambda m: m[0].replace('.', ''), s)
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s.replace('&', ' and ')).split())


def dates(s):
    """Return year and all valid month/day readings; never guess slash order."""
    s = s.strip()
    if not s:
        return 0, frozenset()
    if re.fullmatch(r'\d{4}', s):
        return int(s), frozenset()
    readings = set()
    year = 0
    iso = re.fullmatch(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', s)
    slash = re.fullmatch(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', s)
    word = re.fullmatch(r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', s)
    options = []
    if iso:
        year, m, d = map(int, iso.groups()); options = [(m,d)]
    elif slash:
        a,b,year = map(int, slash.groups()); options = [(a,b),(b,a)]
    elif word:
        d,month,y = word.groups(); year = int(y); options = [(MONTHS.get(month[:3].lower(),0),int(d))]
    else:
        years = re.findall(r'\b(?:18|19|20)\d{2}\b', s)
        year = int(years[0]) if years else 0
    for m,d in options:
        try:
            datetime.date(year,m,d); readings.add((m,d))
        except ValueError:
            pass
    return year, frozenset(readings)


@dataclass(slots=True)
class Record:
    rid: str
    name: str
    core: str
    compact: str
    tokens: frozenset
    first: str
    suffix: str
    country: str
    city: str
    address: str
    number: str
    year: int
    days: frozenset
    ref: str


def normalize(row):
    raw_name = clean(row.get('name','')).replace('kabushiki kaisha','kk')
    raw_name = re.sub(r'\bo s\b','overseas',raw_name)
    tokens = [ALIASES.get(t,t) for t in raw_name.split()]
    name = ' '.join(tokens)
    suffix = []
    while tokens and tokens[-1] in LEGAL:
        suffix.append(tokens.pop())
    core = ' '.join(tokens)
    city_raw=row.get('city',''); address_raw=row.get('address_line','')
    if re.search(r'\d',city_raw) and ',' in city_raw:
        if not address_raw: address_raw=city_raw
        city_raw=city_raw.rsplit(',',1)[-1]
    if not city_raw and ',' in address_raw:
        tail=clean(address_raw.rsplit(',',1)[-1])
        if tail in CITY_ALIASES or tail in CITY_ALIASES.values(): city_raw=tail
    city = clean(city_raw); city = CITY_ALIASES.get(city,city)
    address = clean(address_raw)
    number = re.match(r'\d+', address)
    year, days = dates(row.get('incorporated',''))
    # A reference is never a mandatory key. Numeric agreement is merely one
    # learned feature, and reference disagreement is not treated as a veto.
    ref = re.sub(r'^[a-zA-Z]+', '', row.get('registry_ref','').strip())
    return Record(row['record_id'],name,core,core.replace(' ',''),frozenset(tokens),tokens[0] if tokens else '',
                  ' '.join(sorted(suffix)),row.get('jurisdiction','').strip().upper(),city,address,
                  number[0] if number else '',year,days,ref)


def load_records(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f)
        if not {'record_id','name'}.issubset(reader.fieldnames or []):
            raise ValueError('Input needs record_id and name columns')
        records = [normalize(row) for row in reader]
    if len({r.rid for r in records}) != len(records):
        raise ValueError('Duplicate record_id within input')
    return records


def grams(s):
    s = '^'+s+'$'
    return {s[i:i+3] for i in range(len(s)-2)}


class Retriever:
    def __init__(self, records, limit=32):
        self.records = records
        self.limit = limit
        self.exact = collections.defaultdict(list)
        self.token = collections.defaultdict(list)
        self.first = collections.defaultdict(list)
        self.firstgrams = collections.defaultdict(list)
        self.namegrams = collections.defaultdict(list)
        self.address = collections.defaultdict(list)
        self.ref = collections.defaultdict(list)
        self.missing_datecity = collections.defaultdict(list)
        self.datecity = collections.defaultdict(list)
        self.fulldate = collections.defaultdict(list)
        self.compacts = [r.compact for r in records]
        self.sortedcores = [' '.join(sorted(r.core.split())) for r in records]
        for i,r in enumerate(records):
            if r.compact:
                self.exact[r.compact].append(i)
                self.first[r.first].append(i)
                for t in r.tokens:
                    self.token[t].append(i)
                for g in grams(r.compact):
                    self.namegrams[g].append(i)
            if r.address:
                self.address[r.address].append(i)
            if r.ref:
                self.ref[r.ref].append(i)
            if r.year and r.city:
                self.datecity[(r.year,r.city)].append(i)
                if not r.name:
                    self.missing_datecity[(r.year,r.city)].append(i)
            for day in r.days:
                self.fulldate[(r.year,day)].append(i)
        for word in self.first:
            for g in grams(word):
                self.firstgrams[g].append(word)
        n = len(records)
        self.idf = {t: math.log((n+1)/(len(ids)+1))+1 for t,ids in self.token.items()}
        self._first_cache = {}

    def similar_first(self, word):
        cached = self._first_cache.get(word)
        if cached is not None:
            return cached
        counter = collections.Counter()
        for g in grams(word):
            counter.update(self.firstgrams.get(g,()))
        shortlist = heapq.nlargest(30,counter,key=lambda w:(counter[w],w))
        ranked = sorted(((fuzz.ratio(word,w),w) for w in shortlist),reverse=True)
        result = [w for score,w in ranked[:6] if score >= 57]
        self._first_cache[word] = result
        return result

    def candidates(self, a):
        pool = set(self.exact.get(a.compact,())) if a.compact else set()
        protected = set(pool)
        if a.ref:
            ids = self.ref.get(a.ref,()); pool.update(ids); protected.update(ids)
        if a.address:
            ids = self.address.get(a.address,()); pool.update(ids)
            if a.number: protected.update(ids)
        if a.year and a.city:
            ids=self.datecity.get((a.year,a.city),())
            pool.update(ids)
            if len(ids)<=40: protected.update(ids)
        for day in a.days:
            ids=self.fulldate.get((a.year,day),())
            pool.update(ids); protected.update(ids)
        if a.first:
            pool.update(self.first.get(a.first,()))
            for word in self.similar_first(a.first):
                pool.update(self.first[word])
            rare = sorted(a.tokens,key=lambda t:(len(self.token.get(t,())),t))
            for t in rare[:2]:
                ids = self.token.get(t,())
                if len(ids) <= 400:
                    pool.update(ids)
        if not pool:
            return []
        # Batch shortlisting executes string comparisons in native code.
        pool_order=sorted(pool,key=lambda i:self.records[i].rid)
        direct=process.extract(a.compact,{i:self.compacts[i] for i in pool_order},scorer=fuzz.ratio,limit=self.limit)
        if a.compact and (not direct or direct[0][1]<78):
            gs=sorted(grams(a.compact),key=lambda g:(len(self.namegrams.get(g,())),g))
            counts=collections.Counter()
            for g in gs[:7]:
                ids=self.namegrams.get(g,())
                if len(ids)<=1500: counts.update(ids)
            pool.update(heapq.nlargest(45,counts,key=lambda i:(counts[i],self.records[i].rid)))
            pool_order=sorted(pool,key=lambda i:self.records[i].rid)
            direct=process.extract(a.compact,{i:self.compacts[i] for i in pool_order},scorer=fuzz.ratio,limit=self.limit)
        ordered=process.extract(' '.join(sorted(a.core.split())),{i:self.sortedcores[i] for i in pool_order},scorer=fuzz.ratio,limit=max(4,self.limit//2))
        scores={}
        for _,score,i in direct+ordered:
            b=self.records[i]
            score += 3*bool(a.country and a.country==b.country)+2*bool(a.city and a.city==b.city)+3*bool(a.year and a.year==b.year)
            scores[i]=max(scores.get(i,0),score)
        top=heapq.nlargest(self.limit,scores,key=lambda i:(scores[i],-i))
        return sorted(set(top)|protected)


FEATURES = [
    'name_ratio','core_ratio','sorted_ratio','set_ratio','weighted_tokens',
    'first_ratio','core_exact','name_exact','length_ratio','token_count_ratio',
    'country_equal','country_conflict','country_known',
    'city_equal','city_conflict','city_known',
    'address_ratio','address_exact','address_known','number_equal','number_conflict',
    'year_equal','year_conflict','year_known','date_compatible','date_conflict','date_known',
    'reference_equal','suffix_equal','suffix_conflict','name_known','name_missing',
    'name_city','name_country','name_year','name_address','name_country_conflict',
    'name_year_conflict','name_city_conflict','strong_metadata','best_name_gap',
    'body_ratio','tail_ratio','prefix_match','similarity_squared',
    'reference_without_name','date_without_name','address_without_name',
]


def features(a,b,idf,best_name=0):
    known = bool(a.core and b.core)
    nr = fuzz.ratio(a.name,b.name)/100 if known else 0
    cr = fuzz.ratio(a.compact,b.compact)/100 if known else 0
    sr = fuzz.token_sort_ratio(a.core,b.core)/100 if known else 0
    ts = fuzz.token_set_ratio(a.core,b.core)/100 if known else 0
    union = a.tokens|b.tokens
    w = sum(idf.get(t,6) for t in sorted(a.tokens&b.tokens))/sum(idf.get(t,6) for t in sorted(union)) if union and known else 0
    fr = fuzz.ratio(a.first,b.first)/100 if known else 0
    lr = min(len(a.compact),len(b.compact))/max(len(a.compact),len(b.compact)) if known else 0
    tr = min(len(a.tokens),len(b.tokens))/max(len(a.tokens),len(b.tokens)) if known else 0
    ck = bool(a.country and b.country); ce = bool(ck and a.country==b.country); cc = bool(ck and not ce)
    cityk = bool(a.city and b.city); citye = bool(cityk and a.city==b.city); cityc = bool(cityk and not citye)
    ak = bool(a.address and b.address); ae = bool(ak and a.address==b.address)
    ar = fuzz.ratio(a.address,b.address)/100 if ak else 0
    nk = bool(a.number and b.number); ne = bool(nk and a.number==b.number); nc = bool(nk and not ne)
    yk = bool(a.year and b.year); ye = bool(yk and a.year==b.year); yc = bool(yk and not ye)
    dk = bool(a.days and b.days); de = bool(dk and ye and a.days&b.days); dc = bool(dk and not de)
    sk = bool(a.suffix and b.suffix); se = bool(sk and a.suffix==b.suffix); sc = bool(sk and not se)
    sim = max(cr,sr)
    strong = (ce+citye+ye+ae+ne+de)/6
    bodya=a.core.partition(' ')[2]; bodyb=b.core.partition(' ')[2]
    body=fuzz.ratio(bodya,bodyb)/100 if bodya and bodyb else 0
    tail=fuzz.ratio(a.core.rsplit(' ',1)[-1],b.core.rsplit(' ',1)[-1])/100 if known else 0
    prefix=bool(known and min(len(a.compact),len(b.compact))>=7 and (a.compact.startswith(b.compact) or b.compact.startswith(a.compact)))
    refe=bool(a.ref and a.ref==b.ref)
    return [nr,cr,sr,ts,w,fr,bool(known and a.compact==b.compact),bool(known and a.name==b.name),lr,tr,
            ce,cc,ck,citye,cityc,cityk,ar,ae,ak,ne,nc,ye,yc,yk,de,dc,dk,
            bool(a.ref and a.ref==b.ref),se,sc,known,not known,
            sim*citye,sim*ce,sim*ye,sim*ar,sim*cc,sim*yc,sim*cityc,strong,max(0,best_name-sim),
            body,tail,prefix,sim*sim,refe*(1-sim),de*(1-sim),ae*(1-sim)]


def candidate_features(a,retriever):
    ids = retriever.candidates(a)
    best = max((max(fuzz.ratio(a.compact,retriever.records[i].compact),fuzz.token_sort_ratio(a.core,retriever.records[i].core))/100 for i in ids if a.core and retriever.records[i].core),default=0)
    return ids,[features(a,retriever.records[i],retriever.idf,best) for i in ids]


def probability(x,model):
    if model.get('model_type','logistic_regression')=='gradient_boosting':
        z=model['intercept']
        trees=model.get('_compiled_trees')
        if trees is None:
            trees=[(t['left'],t['right'],t['feature'],t['threshold'],t['value']) for t in model['trees']]
            model['_compiled_trees']=trees
        for left,right,feature,threshold,value in trees:
            node=0
            while left[node]!=-1:
                node=left[node] if x[feature[node]]<=threshold[node] else right[node]
            z+=model['learning_rate']*value[node]
    else:
        z = model['intercept']+sum(a*b for a,b in zip(x,model['coefficients']))
    return 1/(1+math.exp(-max(-700,min(700,z))))


def run(a_path,b_path,out_path,model_path=None):
    start = time.perf_counter()
    if 'fuzz_py' in fuzz.ratio.__module__:
        raise RuntimeError('Native RapidFuzz is required for the runtime target. Restore bundled vendor files; see SETUP.md for supported Python/Linux versions.')
    # Affinity makes the one-core contract explicit, even if a library changes.
    if hasattr(os,'sched_getaffinity'):
        os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    model_path = Path(model_path) if model_path else Path(__file__).resolve().parents[1]/'models'/'model.json'
    model = json.loads(model_path.read_text(encoding='utf-8'))
    config=json.loads((model_path.parent/'preprocessing.json').read_text(encoding='utf-8'))
    if config!=preprocessing_config():
        raise ValueError('Saved preprocessing configuration and source do not agree')
    if model['features'] != FEATURES or model['preprocessing_version'] != VERSION:
        raise ValueError('Saved model and preprocessing do not agree')
    a_records,b_records = load_records(a_path),load_records(b_path)
    retriever = Retriever(b_records,model['candidate_limit'])
    ready = time.perf_counter()
    pairs = count = 0
    with open(out_path,'w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        for a in a_records:
            ids,xs = candidate_features(a,retriever)
            count += len(ids)
            for i,x in zip(ids,xs):
                if probability(x,model) >= model['threshold']:
                    writer.writerow([a.rid,b_records[i].rid]); pairs += 1
    elapsed = time.perf_counter()-start
    stats = {'a_records':len(a_records),'b_records':len(b_records),'candidate_pairs':count,
             'output_pairs':pairs,'load_index_seconds':round(ready-start,3),'runtime_seconds':round(elapsed,3)}
    print(json.dumps(stats),file=sys.stderr)
    return stats


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('Usage: reconcile.py register_a.csv register_b.csv matches.csv')
    run(*sys.argv[1:])
