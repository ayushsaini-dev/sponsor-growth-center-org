import sqlite3, json, os, datetime, pathlib, random, collections, math
ROOT=pathlib.Path(__file__).parent
DB=os.environ.get('SPONSOR_DB',str(ROOT/'data'/'growth.db'))
SOURCE=json.loads((ROOT/'data'/'source.json').read_text())
EVENT='2027-04-11'; DEFAULT='2027-03-15'; HIST='2025-04-11'; TARGET=3060000; STRETCH=5085000
CAMPAIGNS=[('C1','Payment & sponsor success','Sponsor success',20000,360000,'collection',.85,.70),('C2','Custom proposals & inbound','Partnerships',45000,600000,'avg_deal',120000,100000),('C3','Alumni & creator referrals','Acquisition',35000,300000,'meeting_rate',.40,.20),('C4','Pipeline recovery','Partnerships',20000,150000,'recovery_rate',.30,.15),('C5','Email & LinkedIn optimization','Acquisition',30000,150000,'positive_rate',.25,.15)]
STAGES=['Prospect','Conversation','Qualified','Proposal','Negotiation','Signed','Lost']
PACKAGES={'Title':500000,'Category':250000,'Event':125000,'Local':50000}
class ManagedConnection(sqlite3.Connection):
 def __exit__(self,*args):
  try:return super().__exit__(*args)
  finally:self.close()
def connect(path=None):
 c=sqlite3.connect(path or DB,timeout=10,factory=ManagedConnection); c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c
def rows(c,q,p=()):return [dict(x) for x in c.execute(q,p)]
def init(path=None):
 p=path or DB; pathlib.Path(p).parent.mkdir(parents=True,exist_ok=True)
 with connect(p) as c:
  if c.execute("SELECT name FROM sqlite_master WHERE name='settings'").fetchone():return
  for name,rs in SOURCE.items():
   keys=list(rs[0]); types=['REAL' if any(isinstance(r.get(k),(int,float)) for r in rs) else 'TEXT' for k in keys]
   c.execute('CREATE TABLE hist_'+name+' ('+','.join('"'+k+'" '+t for k,t in zip(keys,types))+')')
   c.executemany('INSERT INTO hist_'+name+' VALUES ('+','.join('?' for k in keys)+')',[[r.get(k) for k in keys] for r in rs])
  c.executescript('''CREATE TABLE settings(id INTEGER PRIMARY KEY CHECK(id=1),as_of TEXT NOT NULL,target INTEGER NOT NULL,budget INTEGER NOT NULL,deadline TEXT NOT NULL);
CREATE TABLE campaigns(id TEXT PRIMARY KEY,name TEXT NOT NULL,owner TEXT NOT NULL,budget INTEGER NOT NULL,spent INTEGER NOT NULL,incremental_target INTEGER NOT NULL,status TEXT NOT NULL,kpi TEXT NOT NULL,scale REAL NOT NULL,stop REAL NOT NULL);
CREATE TABLE sponsors(id INTEGER PRIMARY KEY,name TEXT NOT NULL,industry TEXT NOT NULL,campaign_id TEXT NOT NULL REFERENCES campaigns(id),owner TEXT NOT NULL,stage TEXT NOT NULL,package TEXT NOT NULL,amount INTEGER NOT NULL,positive INTEGER NOT NULL,meeting INTEGER NOT NULL,recovery INTEGER NOT NULL,score INTEGER NOT NULL,created TEXT NOT NULL,updated TEXT NOT NULL,signed_date TEXT,probability REAL NOT NULL,expected_close TEXT NOT NULL,notes TEXT NOT NULL);
CREATE TABLE payments(id INTEGER PRIMARY KEY,sponsor_id INTEGER NOT NULL REFERENCES sponsors(id),amount INTEGER NOT NULL,received TEXT NOT NULL,note TEXT NOT NULL);
CREATE TABLE tasks(id INTEGER PRIMARY KEY,title TEXT NOT NULL,owner TEXT NOT NULL,due TEXT NOT NULL,status TEXT NOT NULL,priority TEXT NOT NULL,campaign_id TEXT REFERENCES campaigns(id),sponsor_id INTEGER REFERENCES sponsors(id),kind TEXT NOT NULL,notes TEXT NOT NULL);
CREATE TABLE chat(id INTEGER PRIMARY KEY,mode TEXT NOT NULL,question TEXT NOT NULL,answer TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE drafts(id INTEGER PRIMARY KEY,title TEXT NOT NULL,owner TEXT NOT NULL,due TEXT NOT NULL,priority TEXT NOT NULL,notes TEXT NOT NULL,confirmed INTEGER NOT NULL DEFAULT 0);
''')
  c.execute('INSERT INTO settings VALUES(1,?,?,?,?)',(DEFAULT,TARGET,200000,EVENT))
  for i,(cid,n,o,b,t,k,sc,st) in enumerate(CAMPAIGNS):c.execute('INSERT INTO campaigns VALUES(?,?,?,?,?,?,?,?,?,?)',(cid,n,o,b,[12000,28000,18000,9000,22000][i],t,'Active' if i!=4 else 'Testing',k,sc,st))
  rng=random.Random(27); industries=['Consumer products','Mobility','Food & beverage','Education','Media','Fashion','Fintech','Quick commerce','Electronics']
  # 222 distinct prospects; mutually exclusive acquisition attribution; payment strategy is cross-cutting.
  counts={'C2':[20,12,12,9,5,8,6],'C3':[9,9,10,6,5,8,3],'C4':[8,6,5,5,8,3,5],'C5':[23,12,8,4,2,1,10]}
  # exact signed mix: 1 title, 2 category, 9 event, 8 local (20 signed)
  signed_pk=iter(['Title']+['Category']*2+['Event']*9+['Local']*8)
  brand_no=0
  for cid,nums in counts.items():
   for stage,num in zip(STAGES,nums):
    for j in range(num):
     brand_no+=1; pk=next(signed_pk) if stage=='Signed' else rng.choices(list(PACKAGES),[1,12,42,45])[0]; amt=PACKAGES[pk]; name=f'{rng.choice(["Nova","Urban","Blue","Green","Peak","Bright","Mosaic","Aster"])} {rng.choice(["Labs","Collective","Works","Studio","Market","Brands"])} {brand_no:03d}'
     created=(datetime.date(2027,1,12)+datetime.timedelta(days=rng.randrange(45))).isoformat(); signed='2027-03-01' if stage=='Signed' else None
     prob={'Prospect':.005,'Conversation':.02,'Qualified':.05,'Proposal':.10,'Negotiation':.18,'Signed':1,'Lost':0}[stage]
     c.execute('INSERT INTO sponsors VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(brand_no,name,rng.choice(industries),cid, 'Acquisition' if cid in ('C3','C5') else 'Partnerships',stage,pk,amt,int(stage not in ('Prospect','Lost') or rng.random()<.2),int(stage in ('Qualified','Proposal','Negotiation','Signed')),int(cid=='C4'),rng.randrange(45,96),created,DEFAULT,signed,prob,'2027-03-28','Synthetic planning record; not historical.'))
     if stage=='Signed':
      # some delayed advances: 75% of signed value for most, 60% for others, never more than 90%
      if brand_no%5!=0:c.execute('INSERT INTO payments(sponsor_id,amount,received,note) VALUES(?,?,?,?)',(brand_no,int(amt*.6),'2027-03-05','Simulated advance'))
      if brand_no%3==0:c.execute('INSERT INTO payments(sponsor_id,amount,received,note) VALUES(?,?,?,?)',(brand_no,int(amt*.3),'2027-03-12','Simulated milestone'))
  for i,(title,owner,due,pri,cid,kind) in enumerate([('Follow up overdue advances','Sponsor success','2027-03-14','High','C1','Task'),('Send revised brand-specific proposals','Partnerships','2027-03-19','High','C2','Task'),('Ask alumni for warm introductions','Acquisition','2027-03-20','Medium','C3','Task'),('Review stalled negotiations','Partnerships','2027-03-17','High','C4','Task'),('Review outbound test results','Growth analytics','2027-03-18','Medium','C5','Task'),('Approve title partner branding mockup','Sponsor success','2027-03-24','High','C1','Deliverable'),('Prepare sponsor impact report','Sponsor success','2027-04-19','Medium','C1','Deliverable')]):
   sid=c.execute("SELECT id FROM sponsors WHERE stage='Signed' ORDER BY id LIMIT 1").fetchone()[0] if kind=='Deliverable' else None
   c.execute('INSERT INTO tasks(title,owner,due,status,priority,campaign_id,sponsor_id,kind,notes) VALUES(?,?,?,?,?,?,?,?,?)',(title,owner,due,'Open',pri,cid,sid,kind,'Simulated task'))
def hist_snapshot(c,date=HIST):
 end=date+' 23:59:59'
 i=rows(c,'SELECT DISTINCT * FROM hist_interactions WHERE occurred_at<=?',(end,)); q=rows(c,'SELECT DISTINCT * FROM hist_qualification WHERE effective_at<=? ORDER BY effective_at,history_id',(end,)); h=rows(c,'SELECT DISTINCT * FROM hist_opportunity_history WHERE effective_at<=? ORDER BY effective_at,history_id',(end,)); o={r['opportunity_id']:r for r in rows(c,'SELECT * FROM hist_opportunities WHERE created_at<=?',(end,))}; qs={r['brand_id']:r for r in q}; hs={r['opportunity_id']:r for r in h if r['opportunity_id'] in o}; touched={r['brand_id'] for r in i if r['event_type'] in ('outreach_sent','introduction_received','web_inbound')}; replied={r['brand_id'] for r in i if r['event_type']=='replied'}; qualified={k for k,v in qs.items() if v['qualification_status']=='qualified'}; proposed={r['opportunity_id'] for r in h if r['stage'] in ('proposal_sent','negotiating','partner_confirmed') and r['opportunity_id'] in o}; confirmed={k:r for k,r in hs.items() if r['stage']=='partner_confirmed'}; cash={k:r for k,r in confirmed.items() if o[k]['support_type']=='cash'}
 cs=[]
 for ca in rows(c,'SELECT * FROM hist_campaigns WHERE created_at<=?',(end,)):
  cid=ca['sponsor_campaign_id']; a=[r for r in i if r['sponsor_campaign_id']==cid]; deals=[r for k,r in confirmed.items() if o[k]['sponsor_campaign_id']==cid]; val=sum(r['confirmed_value_inr'] or 0 for k,r in cash.items() if o[k]['sponsor_campaign_id']==cid)
  cs.append(dict(name=ca['campaign_name'],id=cid,reached=len({r['brand_id'] for r in a if r['event_type'] in ('outreach_sent','introduction_received','web_inbound')}),replied=len({r['brand_id'] for r in a if r['event_type']=='replied'}),qualified=sum(r['qualification_status']=='qualified' and r['sponsor_campaign_id']==cid for r in qs.values()),confirmed=len(deals),cash_value=val))
 targets=rows(c,'SELECT * FROM hist_targets WHERE effective_at<=? ORDER BY effective_at DESC LIMIT 1',(end,))
 return dict(date=date,reached=len(touched),replied=len(replied),qualified=len(qualified),proposals=len({o[k]['brand_id'] for k in proposed if o[k]['brand_id'] in qualified}),proposed_opps=len(proposed),confirmed=len(confirmed),cash_deals=len(cash),cash_value=sum(r['confirmed_value_inr'] or 0 for r in cash.values()),in_kind=sum(r['confirmed_value_inr'] or 0 for k,r in confirmed.items() if k not in cash),actual_cash=None,late_pipeline=sum(r['proposed_value_inr'] or 0 for k,r in hs.items() if r['stage'] in ('proposal_sent','negotiating') and o[k]['support_type']=='cash'),campaigns=cs,targets=targets[0] if targets else None,interaction_count=len(i))
def snapshot(c):
 s=dict(c.execute('SELECT * FROM settings').fetchone()); date=s['as_of']; deadline=s['deadline']; sponsors=rows(c,'SELECT * FROM sponsors WHERE created<=?',(date,)); pay=rows(c,'SELECT * FROM payments'); paid=collections.defaultdict(int)
 for p in pay:
  if p['received']<=min(date,deadline):paid[p['sponsor_id']]+=p['amount']
 signed=[r for r in sponsors if r['stage']=='Signed' and r['signed_date'] and r['signed_date']<=date]; signed_ids={r['id'] for r in signed}; collected=sum(paid[k] for k in signed_ids); signed_value=sum(r['amount'] for r in signed)
 # signed unpaid balance projected to 85% (never subtract actual); open weighted by probability, 85% collection, only timely close.
 projected=sum(max(paid[r['id']],r['amount']*.85) for r in signed)+sum(r['amount']*r['probability']*.85 for r in sponsors if r['stage'] not in ('Signed','Lost') and r['expected_close']<=deadline) if date<deadline else collected
 stages=collections.Counter(r['stage'] for r in sponsors); funnel=[len(sponsors),sum(r['stage'] not in ('Prospect','Lost') for r in sponsors),sum(r['stage'] in ('Qualified','Proposal','Negotiation','Signed') for r in sponsors),sum(r['stage'] in ('Proposal','Negotiation','Signed') for r in sponsors),len(signed),sum(paid[r['id']]>=r['amount']*.9 for r in signed)]
 campaign=[]
 for ca in rows(c,'SELECT * FROM campaigns ORDER BY id'):
  rr=[r for r in sponsors if r['campaign_id']==ca['id']]; ss=[r for r in signed if r['campaign_id']==ca['id']]; n=len(rr); value=sum(r['amount'] for r in ss); cp=sum(paid[r['id']] for r in ss); k=ca['kpi']; denom= len([r for r in rr if r['recovery']]) if k=='recovery_rate' else n
  due_rate=.9 if date >= (datetime.date.fromisoformat(deadline)-datetime.timedelta(days=6)).isoformat() else .6
  due_total=sum(r['amount']*due_rate for r in signed); due_received=sum(min(paid[r['id']],r['amount']*due_rate) for r in signed)
  metric=(due_received/due_total if due_total else None) if k=='collection' else ((value/len(ss) if ss else None) if k=='avg_deal' else ((sum(r['meeting'] for r in rr)/n if n else None) if k=='meeting_rate' else (len(ss)/denom if denom else None) if k=='recovery_rate' else (sum(r['positive'] for r in rr)/n if n else None)))
  decision='Insufficient data' if metric is None or (k!='collection' and n<10) else 'Scale candidate' if metric>=ca['scale'] else 'Improve' if metric>=ca['stop'] else 'Redesign'
  if decision=='Scale candidate' and k!='collection' and len(ss)/max(n,1)<.05:decision='Improve'
  if ca['status']=='Paused':decision='Paused'
  campaign.append(dict(ca,reached=n,signed=len(ss),signed_value=value,cash=cp,metric=metric,decision=decision,positive=sum(r['positive'] for r in rr),meetings=sum(r['meeting'] for r in rr),proposal_plus=sum(r['stage'] in ('Proposal','Negotiation','Signed') for r in rr)))
 for r in sponsors:r['paid']=paid[r['id']];r['overdue']=max(0,int(r['amount']*(.9 if date>= (datetime.date.fromisoformat(deadline)-datetime.timedelta(days=6)).isoformat() else .6))-r['paid']) if r['id'] in signed_ids else 0
 tasks=rows(c,'SELECT * FROM tasks ORDER BY status,due'); return dict(settings=s,sponsors=sponsors,campaigns=campaign,tasks=tasks,payments=pay,funnel=funnel,stages=dict(stages),signed_value=signed_value,cash=collected,forecast=round(projected),gap=s['target']-round(projected),spent=sum(r['spent'] for r in campaign),overdue=sum(r['overdue'] for r in sponsors),signed=len(signed),collection_rate=collected/signed_value if signed_value else None,stretch=STRETCH)
