# Optional browser test (requires playwright and Chromium). Uses request interception
# to work in environments where browser loopback connections are restricted.
import tempfile, pathlib, threading, urllib.request, urllib.error, json
import core,app
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp:
 core.DB=str(pathlib.Path(tmp)/'test.db');core.init();server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
 def handle(route):
  req=route.request;url=base+req.url.split('growth.test',1)[1];r=urllib.request.Request(url,data=req.post_data_buffer,method=req.method,headers={'Content-Type':req.headers.get('content-type','application/json')})
  try:resp=urllib.request.urlopen(r)
  except urllib.error.HTTPError as e:resp=e
  route.fulfill(status=resp.status,body=resp.read(),headers={'content-type':resp.headers.get('Content-Type','text/plain')})
 def backend(url,opts):
  r=urllib.request.Request(base+url,data=opts.get('body','').encode() if 'body' in opts else None,method=opts.get('method','GET'),headers={'Content-Type':'application/json'})
  try:resp=urllib.request.urlopen(r)
  except urllib.error.HTTPError as e:resp=e
  return {'status':resp.status,'body':resp.read().decode()}
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1);errors=[];page.set_default_timeout(6000);page.on('pageerror',lambda e:errors.append(str(e)));page.expose_function('backend',lambda url,opts: backend(url,opts))
  html=(core.ROOT/'static'/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','<style>'+(core.ROOT/'static'/'style.css').read_text()+'</style>').replace('<script src="/app.js"></script>','<script>window.fetch=async(url,opts={})=>{let r=await window.backend(url,opts);return {ok:r.status<400,json:async()=>JSON.parse(r.body)}};</script><script>'+(core.ROOT/'static'/'app.js').read_text()+'</script>')
  page.set_content(html);page.get_by_text('Campaign snapshot').wait_for();page.screenshot(path='/mnt/data/sponsor_growth_center_preview.png',full_page=True)
  for name,heading in [('pipeline','Sponsor CRM'),('campaigns','Five growth bets'),('payments','Signed sponsor balances'),('tasks','Action tracker'),('historical','Historical campaign performance'),('copilot','Analyst workspace')]:
   page.locator(f'button[data-view="{name}"]').click();page.get_by_text(heading,exact=False).first.wait_for();print('view ok',name)
  page.get_by_role('button',name='Create task to follow up overdue payments').click();page.get_by_text('Proposed task · review before saving').wait_for();page.screenshot(path='/mnt/data/sponsor_copilot_preview.png',full_page=True);page.get_by_role('button',name='Confirm & create task').click();page.get_by_text('Confirmed task saved').wait_for();page.locator('button[data-view="tasks"]').click();page.get_by_text('Review highest-priority collection gaps').wait_for();print('task workflow ok');page.locator('button[data-view="payments"]').click();page.get_by_role('button',name='Record receipt').first.click();page.locator('input[name="amount"]').fill('1000');page.get_by_role('button',name='Save changes').click();page.get_by_text('Changes saved. Analytics refreshed.').wait_for();print('receipt workflow ok');page2=b.new_page();page2.expose_function('backend',lambda url,opts: backend(url,opts));page2.set_content(html);page2.get_by_text('Campaign snapshot').wait_for();assert not errors,errors;print('fresh page ok, no browser JS errors');b.close()
 server.shutdown()
