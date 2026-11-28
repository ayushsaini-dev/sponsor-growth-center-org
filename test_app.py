import unittest, tempfile, pathlib, sqlite3, os, threading, urllib.request, json
from http.server import ThreadingHTTPServer
import core, app
class GrowthTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.old=core.DB;core.DB=str(pathlib.Path(self.tmp.name)/'test.db');core.init();self.c=core.connect()
 def tearDown(self):self.c.close();core.DB=self.old;self.tmp.cleanup()
 def test_historical(self):
  h=core.hist_snapshot(self.c);self.assertEqual((h['reached'],h['replied'],h['qualified'],h['proposals'],h['confirmed'],h['cash_deals'],h['cash_value'],h['late_pipeline'],h['interaction_count']),(180,109,60,42,24,20,2000000,1050000,948));self.assertIsNone(h['actual_cash']);self.assertLess(core.hist_snapshot(self.c,'2025-02-01')['cash_value'],h['cash_value']);self.assertEqual(sum(x['cash_value'] for x in h['campaigns']),h['cash_value'])
 def test_payment_persistence(self):
  s=core.snapshot(self.c);r=next(r for r in s['sponsors'] if r['overdue']>0);app.edit(self.c,'payment',{'sponsor_id':r['id'],'amount':1000,'received':s['settings']['as_of'],'note':'Test receipt'});self.c.commit()
  with core.connect() as c:
   t=core.snapshot(c);self.assertEqual(t['cash'],s['cash']+1000);self.assertEqual(t['overdue'],s['overdue']-1000)
   with self.assertRaises(ValueError):app.edit(c,'payment',{'sponsor_id':r['id'],'amount':r['amount']+1,'received':s['settings']['as_of'],'note':'Overpayment'})
 def test_campaign_and_budget(self):
  s=core.snapshot(self.c);r=s['campaigns'][0];app.edit(self.c,'campaign',dict(r,spent=r['spent']+500));self.assertEqual(core.snapshot(self.c)['spent'],s['spent']+500)
  with self.assertRaises(ValueError):app.edit(self.c,'campaign',dict(r,budget=200000))
 def test_sponsor_stage(self):
  s=core.snapshot(self.c);r=next(r for r in s['sponsors'] if r['stage']=='Negotiation');app.edit(self.c,'sponsor',dict(r,stage='Signed'));t=core.snapshot(self.c);self.assertEqual(t['signed'],s['signed']+1);self.assertEqual(t['signed_value'],s['signed_value']+r['amount'])
 def test_task_confirm(self):
  s=core.snapshot(self.c);answer,d=app.local_answer(self.c,'simulation',s['settings']['as_of'],'Create task to follow up overdue payments',[]);self.assertIn('No task has been created',answer);self.assertEqual(len(core.snapshot(self.c)['tasks']),len(s['tasks']));app.edit(self.c,'confirm',{'id':d});self.assertEqual(len(core.snapshot(self.c)['tasks']),len(s['tasks'])+1)
  with self.assertRaises(ValueError):app.edit(self.c,'confirm',{'id':d})
 def test_unknown_and_queries(self):
  a,_=app.local_answer(self.c,'historical',core.HIST,'How much cash was actually collected?',[]);self.assertIn('unknown',a);q=app.query(self.c,'historical',core.HIST,"SELECT SUM(confirmed_value_inr) total FROM latest_opportunity WHERE stage='partner_confirmed' AND support_type='cash'");self.assertEqual(q['rows'][0]['total'],2000000)
  q=app.query(self.c,'historical','2025-01-31',"SELECT MAX(occurred_at) max_date FROM interactions");self.assertLessEqual(q['rows'][0]['max_date'],'2025-01-31 23:59:59')
  with self.assertRaises((ValueError,sqlite3.Error)):app.query(self.c,'simulation',core.HIST,'DELETE FROM sponsors')
  with self.assertRaises(sqlite3.Error):app.query(self.c,'historical',core.HIST,'SELECT * FROM payments')
 def test_settings_and_deliverable(self):
  s=core.snapshot(self.c);app.edit(self.c,'settings',{'as_of':s['settings']['as_of'],'target':4000000,'budget':250000});self.assertEqual(core.snapshot(self.c)['settings']['target'],4000000);r=next(r for r in s['tasks'] if r['kind']=='Deliverable');app.edit(self.c,'task',dict(r,status='Done'));self.assertEqual(next(t for t in core.snapshot(self.c)['tasks'] if t['id']==r['id'])['status'],'Done')
if __name__=='__main__':unittest.main(verbosity=2)
