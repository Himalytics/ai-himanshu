"""Optional browser regression checks; install Playwright separately.

Runs against a temporary local FastAPI database. Chat responses are intercepted
fixtures; no model API, paid inference, or public deployment is used.
"""
import os,sys,threading,tempfile,socket,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
Path('docs/images/ui-v3').mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import uvicorn
from himanshu.main import create_app
from himanshu.config import Settings
from playwright.sync_api import sync_playwright,expect

checks=[]
def check(name):checks.append(name);print('PASS',name,flush=True)
with tempfile.TemporaryDirectory() as tmp:
 sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 server=uvicorn.Server(uvicorn.Config(create_app(Settings(db_path=tmp+'/ui.db',provider='ollama',seed_file=str(Path.cwd()/'data/profile.public.json'))),log_level='error'))
 thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
 for _ in range(100):
  if server.started:break
  time.sleep(.05)
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.getenv('UI_BROWSER_EXECUTABLE') or None,headless=True,args=['--disable-dev-shm-usage']+(['--no-sandbox','--single-process','--no-zygote'] if os.getenv('UI_SINGLE_PROCESS')=='1' else []))
  context=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',accept_downloads=True)
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  base=f'http://127.0.0.1:{port}'
  page.goto(base);expect(page.locator('#featured-projects .project-card')).to_have_count(4);expect(page.locator('#studio-link')).to_be_hidden();check('portfolio loads and public owner controls stay hidden')
  page.locator('.engineering-disclosure summary').click();page.get_by_role('button',name='Local workspace',exact=True).click();expect(page.locator('#node-1')).to_have_text('SQLite / FTS5');page.locator('[data-node="2"]').click();expect(page.locator('#map-detail-text')).to_contain_text('Qwen3');check('architecture path and node explanations respond')
  page.locator('#spotlight-next').click();expect(page.locator('#spotlight-title')).to_have_text('UXLens');page.locator('#spotlight-tab-result').click();expect(page.locator('#spotlight-copy')).to_contain_text('five passing unit tests');page.locator('#spotlight-tab-result').press('Home');expect(page.locator('#spotlight-tab-summary')).to_have_attribute('aria-selected','true');check('featured story switches projects and supports keyboard tabs')
  page.locator('[data-focus="Data Engineering"]').click();assert page.locator('#featured-projects .project-card').count()<=4;expect(page.locator('#featured-projects')).not_to_contain_text('UXLens');page.locator('#focus-explore').click();expect(page.locator('#all-projects .project-card')).to_have_count(7);page.goto(base+'/#about');page.locator('[data-focus="All"]').click();check('work focus curates relevant projects and carries the discipline into the explorer')
  page.goto(base+'/#projects/uxlens');expect(page.locator('#project-dialog')).to_be_visible();context.grant_permissions(['clipboard-read','clipboard-write'],origin=base);page.locator('#share-project').click();expect(page.locator('#toast')).to_contain_text('Project link copied');assert page.evaluate('navigator.clipboard.readText()').endswith('#projects/uxlens');expect(page.locator('#detail-panel-result')).to_be_visible();page.locator('#detail-tab-approach').click();expect(page.locator('#detail-approach')).to_contain_text('FLAN-T5');page.locator('#detail-tab-approach').press('Home');expect(page.locator('#detail-panel-result')).to_be_visible();page.locator('#next-project').click();expect(page.locator('#detail-title')).to_have_text('Order-fallout anomaly detection');assert page.url.endswith('#projects/order-fallout');page.reload();expect(page.locator('#detail-title')).to_have_text('Order-fallout anomaly detection');page.keyboard.press('Escape');expect(page.locator('#project-dialog')).not_to_be_visible();page.goto(base+'/#projects/unknown');expect(page.locator('#project-dialog')).not_to_be_visible();check('shareable case-study routes, refresh, keyboard sections and adjacent navigation work')
  page.goto(base+'/#about');page.locator('#spotlight-open').click();expect(page.locator('#project-dialog')).to_be_visible();page.go_back();expect(page.locator('#project-dialog')).not_to_be_visible();expect(page.locator('#about')).to_be_visible();check('browser Back dismisses the project route and restores the overview')
  page.goto(base+'/#projects');page.locator('#advanced-filters summary').click();page.locator('#kind-filter').select_option('Academic');assert page.locator('#all-projects .project-card').count()>0;expect(page.locator('#all-projects')).not_to_contain_text('PROFESSIONAL');page.locator('#reset-filters').click();page.locator('#advanced-filters summary').click();page.goto(base+'/#about');check('secondary scope filters disclose on request and reset correctly')
  page.get_by_role('button',name='Theme and display settings').click();page.get_by_role('button',name='Daylight').click();expect(page.locator('html')).to_have_attribute('data-theme','light');page.get_by_role('button',name='Violet + cyan').click();expect(page.locator('html')).to_have_attribute('data-palette','violet');page.get_by_role('switch',name='Reduce motion',exact=True).click();page.get_by_role('button',name='Close display settings').click();page.reload();expect(page.locator('html')).to_have_attribute('data-theme','light');expect(page.locator('html')).to_have_attribute('data-palette','violet');expect(page.locator('html')).to_have_attribute('data-motion','reduced');check('theme, palette, and motion preference persist')
  page.get_by_role('button',name='Theme and display settings').click();page.get_by_role('button',name='System',exact=False).click();page.emulate_media(color_scheme='dark');expect(page.locator('html')).to_have_attribute('data-theme','dark');page.emulate_media(color_scheme='light');expect(page.locator('html')).to_have_attribute('data-theme','light');page.get_by_role('button',name='Midnight').click();page.get_by_role('button',name='Cyan + violet').click();page.get_by_role('button',name='Close display settings').click();check('system appearance follows operating-system changes')
  page.goto(base+'/#projects');expect(page.locator('#all-projects .project-card')).to_have_count(24)
  page.get_by_role('button',name='Data science',exact=True).click();expect(page.locator('#all-projects .project-card')).to_have_count(6)
  page.locator('#project-search').fill('nosuchproject');expect(page.locator('#no-projects')).to_be_visible();page.get_by_role('button',name='Clear all filters').click();expect(page.locator('#all-projects .project-card')).to_have_count(24);check('discipline and search filters combine and reset')
  page.get_by_role('button',name='Save AI Himanshu',exact=True).click();expect(page.locator('#saved-count')).to_have_text('1');expect(page.get_by_role('button',name='Unsave AI Himanshu',exact=True)).to_be_focused();page.get_by_role('button',name='Saved 1',exact=False).click();expect(page.locator('#all-projects .project-card')).to_have_count(1);page.reload();expect(page.locator('#saved-count')).to_have_text('1');check('bookmarks persist without losing keyboard focus')
  page.get_by_role('button',name='List view').click();expect(page.locator('#all-projects')).to_have_class('projects-grid list-layout');page.reload();expect(page.locator('#all-projects')).to_have_class('projects-grid list-layout');page.get_by_role('button',name='Grid view').click();check('project layout preference persists')
  for title in ['AI Himanshu','UXLens','Order-fallout anomaly detection']:page.get_by_role('button',name='Compare '+title,exact=True).click()
  page.get_by_role('button',name='Compare Pricing monitor & alert pipeline',exact=True).click();expect(page.locator('#compare-count')).to_have_text('3 of 3 selected');expect(page.locator('#toast')).to_contain_text('up to three');page.locator('#open-compare').click();expect(page.locator('#comparison th[scope=col]')).to_have_count(4);expect(page.locator('#comparison')).to_contain_text('80%');page.screenshot(path='docs/images/ui-v3/comparison-desktop.png');page.get_by_role('button',name='Close comparison').click();page.locator('#clear-compare').click();check('comparison cap and evidence-based side-by-side view work')
  page.get_by_role('button',name='Explore UXLens',exact=True).click();expect(page.locator('#detail-title')).to_have_text('UXLens');expect(page.locator('#detail-result')).to_contain_text('80%');expect(page.locator('#detail-repo')).to_have_attribute('href','https://github.com/Himalytics/UXLens');page.screenshot(path='docs/images/ui-v3/project-detail-desktop.png');page.get_by_role('button',name='Ask AI about this project').click()
  expect(page.locator('#question')).to_have_value(__import__('re').compile('.*UXLens.*'));check('project detail exposes scope and starts a contextual question')
  page.goto(base+'/#resume');expect(page.locator('#experience .experience')).to_have_count(5);expect(page.locator('#experience li')).to_have_count(14);page.locator('#resume-detail').click();expect(page.locator('#experience details[open]')).to_have_count(0);page.locator('#resume-detail').click();expect(page.locator('#experience details[open]')).to_have_count(5);page.get_by_role('button',name='Python',exact=True).click();expect(page.locator('#project-search')).to_have_value('Python');expect(page.locator('#all-projects .project-card').first).to_be_visible();check('resume details and skill-to-project navigation work')
  page.keyboard.press('Control+k');expect(page.locator('#command-dialog')).to_be_visible();page.locator('#command-search').fill('UXLens');page.locator('#command-search').press('ArrowDown');page.locator('#command-search').press('Enter');expect(page.locator('#project-dialog')).to_be_visible();page.keyboard.press('Escape');page.locator('#project-search').blur();page.keyboard.press('/');expect(page.locator('#project-search')).to_be_focused();check('command palette and search shortcuts support keyboard operation')
  # Hold a response while a second draft is typed; no live model is called.
  pending=[]
  page.route('**/api/chat',lambda r:pending.append(r))
  page.goto(base+'/#ask');page.locator('#question').fill('Describe UXLens');page.locator('#send').click();expect(page.locator('#question')).to_have_value('');page.locator('#question').fill('My next question');
  for _ in range(50):
   if pending:break
   page.wait_for_timeout(20)
  pending.pop(0).fulfill(json={'kind':'generated','answer':'A reviewed **academic prototype** [S1]. <img src=x onerror=alert(1)>\n\n```\n[S1]\n```','sources':[{'citation':'S1','title':'UXLens evidence','body':'Academic prototype; 80% Top-1 on ten scenarios.','source':'Browser-test fixture','updated':'2026-12-05'}],'warnings':[]})
  expect(page.locator('#send')).to_be_enabled();expect(page.locator('#question')).to_have_value('My next question');expect(page.locator('.sources')).not_to_have_attribute('open','');expect(page.locator('.answer img')).to_have_count(0);expect(page.locator('.citation')).to_have_count(1);page.locator('.citation').click();expect(page.locator('#source-title')).to_have_text('[S1] UXLens evidence');page.keyboard.press('Escape');expect(page.locator('.citation')).to_be_focused();check('composer protects a newer draft; safe citations open the correct evidence')
  with page.expect_download() as info:page.locator('#export-chat').click()
  downloaded=info.value;assert downloaded.suggested_filename.endswith('.md');check('conversation exports only on a visitor request')
  stored=page.evaluate('Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)])');assert not any('My next question' in v or 'Describe UXLens' in v for k,v in stored);check('conversation text is absent from saved browser preferences')
  page.locator('#send').click();page.locator('#question').fill('Keep this draft');
  for _ in range(50):
   if pending:break
   page.wait_for_timeout(20)
  pending.pop(0).fulfill(status=503,json={'detail':'Fixture service unavailable.'});expect(page.locator('#send')).to_be_enabled();expect(page.locator('#question')).to_have_value('Keep this draft');check('failed request preserves a newer draft')
  page.locator('#question').fill('Restore this on error');page.locator('#send').click()
  for _ in range(50):
   if pending:break
   page.wait_for_timeout(20)
  pending.pop(0).fulfill(status=503,json={'detail':'Fixture service unavailable.'});expect(page.locator('#question')).to_have_value('Restore this on error');check('failed request restores an otherwise empty composer')
  page.locator('#new-chat').click();expect(page.locator('#messages .message')).to_have_count(0);expect(page.locator('#export-chat')).to_be_disabled();check('new conversation clears in-memory history and export state')
  # Screenshot chat welcome with the default theme.
  page.locator('#question').fill('');page.screenshot(path='docs/images/ui-v3/chat-desktop.png',full_page=True)
  page.goto(base+'/#about');page.screenshot(path='docs/images/ui-v3/overview-desktop.png',full_page=True)
  page.locator('#open-display').click();page.screenshot(path='docs/images/ui-v3/display-desktop.png');page.get_by_role('button',name='Daylight').click();page.keyboard.press('Escape');page.screenshot(path='docs/images/ui-v3/overview-light.png',full_page=True)
  page.locator('#open-display').click();page.get_by_role('button',name='Midnight').click();page.keyboard.press('Escape')
  for width in [360,390,768,1440]:
   page.set_viewport_size({'width':width,'height':844 if width<1000 else 1000})
   for route in ['about','projects','resume','ask']:
    page.goto(base+'/#'+route);page.locator('#'+route).wait_for();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,route,page.evaluate("()=>[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1}).slice(0,12).map(e=>({tag:e.tagName,id:e.id,cls:String(e.className),right:e.getBoundingClientRect().right,width:e.getBoundingClientRect().width}))"))
    if width==390:page.screenshot(path=f'docs/images/ui-v3/{route}-mobile.png',full_page=True)
   if width<570:
    page.locator('#mobile-menu').click();expect(page.locator('#main-nav')).to_have_class('open');page.get_by_role('link',name='Projects',exact=True).click();expect(page.locator('#mobile-menu')).to_have_attribute('aria-expanded','false')
   page.locator('#open-display').click();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.keyboard.press('Escape')
  check('all four pages and display dialog fit 360, 390, 768, and 1440 px widths')
  # Preferences must degrade gracefully if storage is disabled.
  blocked=browser.new_context();blocked.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked','SecurityError')}})")
  bp=blocked.new_page();bp.goto(base);expect(bp.locator('#featured-projects .project-card')).to_have_count(4);bp.locator('#open-display').click();bp.get_by_role('button',name='Daylight').click();expect(bp.locator('html')).to_have_attribute('data-theme','light');check('display controls still work when browser storage is blocked')
  axe_path=os.getenv('AXE_CORE_PATH')
  if axe_path:
   scans=[]
   # Load the audit library through a test-only intercepted same-origin request.
   # The application's CSP remains intact, including its ban on inline scripts.
   page.route('**/__ui-audit/axe.js',lambda r:r.fulfill(path=axe_path,content_type='application/javascript'))
   def audit(width,theme,palette,route):
    if not page.evaluate("typeof window.axe !== 'undefined'"):page.add_script_tag(url=base+'/__ui-audit/axe.js')
    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})")
    violations=[{'id':v['id'],'impact':v['impact'],'nodes':[{'target':n['target'],'summary':n.get('failureSummary')} for n in v['nodes']]} for v in result['violations']]
    scans.append({'width':width,'theme':theme,'palette':palette,'route':route,'violations':violations})
    Path('docs/images/ui-v3/accessibility-checks.json').write_text(json.dumps(scans,indent=2)+'\n')
    assert not violations,(width,theme,palette,route,violations)
   for width in [390,1440]:
    page.set_viewport_size({'width':width,'height':1000})
    for theme in ['dark','light']:
     for palette in ['cyan','violet']:
      page.evaluate("v=>{document.documentElement.dataset.theme=v.theme;document.documentElement.dataset.palette=v.palette}",{'theme':theme,'palette':palette})
      for route in ['about','projects','resume','ask','projects/uxlens']:
       page.goto(base+'/#'+route);audit(width,theme,palette,route)
       if page.locator('#project-dialog').is_visible():page.keyboard.press('Escape')
      page.locator('#open-display').click();audit(width,theme,palette,'display-dialog');page.keyboard.press('Escape')
   check('48 automated accessibility scans cover both themes/palettes, responsive pages and dialogs')
  assert not errors,errors;check('no uncaught browser JavaScript errors')
  Path('docs/images/ui-v3/browser-checks.json').write_text(json.dumps({'checks':checks,'passed':len(checks),'widths':[360,390,768,1440],'chat':'intercepted fixture responses; no live inference'},indent=2)+'\n')
  try:browser.close()
  except Exception:pass
 server.should_exit=True;thread.join(3)
