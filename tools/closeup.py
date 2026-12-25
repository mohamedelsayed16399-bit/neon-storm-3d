import sys,json
from playwright.sync_api import sync_playwright
url,prefix=sys.argv[1],sys.argv[2]
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-sandbox"])
    pg=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.on("console",lambda m:errs.append(m.text) if m.type=="error" else None)
    pg.goto(url,wait_until="load",timeout=60000)
    pg.wait_for_function("window.G&&G.s",timeout=30000)
    pg.evaluate("G.start()");pg.wait_for_timeout(500)
    pg.evaluate("""()=>{G.cheat();const P=G.P();P.dmg=0.01;P.rate=0.5;G.stand(0,3);
      ['chaser','dasher','shooter','tank','splitter','bomber','mini'].forEach(t=>G.spawn(t));}""")
    pg.wait_for_timeout(10000)
    pg.screenshot(path=f"{prefix}-enemies.png",timeout=90000)
    print("enemies:",json.dumps(pg.evaluate("()=>G.s")))
    pg.evaluate("()=>{G.kill();G.spawn('bossA');G.spawn('bossB');}")
    pg.wait_for_timeout(9000)
    pg.screenshot(path=f"{prefix}-boss.png",timeout=90000)
    print("boss:",json.dumps(pg.evaluate("()=>G.s")))
    print("meshes:",pg.evaluate("()=>{let n=0,tri=0;SC.traverse(o=>{if(o.isMesh){n++;const g=o.geometry;tri+=(g.index?g.index.count:g.attributes.position.count)/3}});return{meshes:n,tri:Math.round(tri)}}"))
    b.close()
print("ERRORS:",json.dumps(errs,ensure_ascii=False))
