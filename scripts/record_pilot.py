from playwright.sync_api import sync_playwright
from pathlib import Path
import subprocess
import json
root=Path.cwd()
with sync_playwright() as pw:
 b=pw.chromium.launch(args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1360,'height':900})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/pilot/demo.json*',lambda r:r.fulfill(path=root/'pilot/demo.json',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'}))
 page.goto((root/'static/index.html').as_uri())
 page.wait_for_selector('#output4 .card4',timeout=8000)
 assert page.locator('#output4 .card4').count()==5
 with open('pilot/demo.json') as stream:
     data = json.load(stream)
 for symbol in ['AAPL','JPM','WMT','TSLA','XOM']:
  page.select_option('#ticker4',label=symbol)
  assert page.locator('#ask4 option').count()==10
  assert symbol in page.locator('#output4 a').first.inner_text()
  page.click('#scores4')
  assert '40 answerable' in page.locator('#output4').inner_text()
  page.locator('#output4 details summary').click()
  assert page.locator('#output4 details .pair').count()==5
  page.locator('#output4 details summary').click()
  page.click('#models4')
  assert 'Reviewed reference' in page.locator('#output4').inner_text()
  page.click('#review4')
 assert not errors,errors
 print('All five issuers, questions, tabs and source links checked')
 page.select_option('#ticker4',label='AAPL')
 page.screenshot(path='pilot.png')
 video=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','12','-i','-','-vcodec','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart','pilot.mp4'],stdin=subprocess.PIPE)
 def hold(n):
  image=page.screenshot(type='jpeg',quality=92)
  for _ in range(n):
   video.stdin.write(image)
 def scroll(y):
  start=page.evaluate('scrollY')
  for i in range(1,14):
   u=i/13
   page.evaluate('y=>window.scrollTo(0,y)',start+(y-start)*u*u*(3-2*u))
   hold(1)
 hold(36)
 scroll(330)
 hold(30)
 scroll(0)
 page.select_option('#ticker4',label='JPM')
 hold(32)
 if data['answers']:
  page.click('#models4')
  hold(58)
 page.select_option('#ticker4',label='TSLA')
 page.select_option('#ask4',index=8)
 hold(42)
 page.click('#scores4')
 assert page.locator('#output4 table tr').count()==7
 assert data['holdout']['display_mrr'] in page.locator('#output4').inner_text()
 assert 'Failed grounding' in page.locator('#output4').inner_text()
 for score in data['scores'].values():
  assert score['display_mrr'] in page.locator('#output4').inner_text()
 hold(40)
 scroll(745)
 hold(65)
 scroll(page.locator('#overview4').evaluate('e=>e.getBoundingClientRect().top+scrollY')-24)
 hold(26)
 page.select_option('#metric',label='Net margin')
 hold(22)
 page.get_by_role('button',name='Select 2024',exact=True).click()
 hold(35)
 video.stdin.close()
 assert video.wait()==0
 b.close()
