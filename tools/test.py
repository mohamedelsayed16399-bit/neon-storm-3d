import sys,json
from playwright.sync_api import sync_playwright
url=sys.argv[1]; errs=[]; R={}
def chk(name,cond): R[name]=bool(cond); print(("PASS" if cond else "FAIL"),name)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-sandbox"])
    pg=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    pg.on("pageerror",lambda e:errs.append(f"pageerror:{e}"))
    pg.on("console",lambda m:errs.append(m.text) if m.type=="error" else None)
    pg.on("response",lambda r:errs.append(f"http{r.status}:{r.url}") if r.status>=400 else None)
    pg.goto(url,wait_until="load",timeout=60000)
    pg.wait_for_function("window.G&&G.s",timeout=30000)
    # speed up software rendering for sim only (logic unchanged)
    pg.evaluate("RD.setPixelRatio(.45);RD.shadowMap.enabled=false;SC.traverse(o=>{if(o.material)o.material.needsUpdate=true})")
    chk("menu state", pg.evaluate("G.s.state")=="menu")
    pg.evaluate("G.start()"); pg.wait_for_timeout(1200)
    s=pg.evaluate("G.s"); chk("play+level1+spawning", s["state"]=="play" and s["level"]==1 and (s["en"]+s["q"])>0)
    # human-ish movement: keyboard in 4 directions + dash
    p0=pg.evaluate("(()=>{const P=G.P();return[P.x,P.z]})()")
    maxd=0
    for k in ["w","a","s","d"]:
        pg.keyboard.down(k); pg.wait_for_timeout(900); pg.keyboard.up(k)
        q=pg.evaluate("(()=>{const P=G.P();return[P.x,P.z]})()")
        maxd=max(maxd,abs(q[0]-p0[0])+abs(q[1]-p0[1]))
    chk("moved by keys", maxd>0.5)
    pg.keyboard.down(" "); pg.wait_for_timeout(700); pg.keyboard.up(" ")
    chk("dash cooldown engaged", pg.evaluate("G.P().dashCd")>0)
    # combat: cheat damage, let auto-fire kill wave -> upgrade screen
    pg.evaluate("G.cheat()")
    for _ in range(40):
        pg.wait_for_timeout(1000)
        st=pg.evaluate("G.s")
        if st["state"]=="up": break
        if st["en"]==0 and st["q"]>0: pg.wait_for_timeout(1500)
    s=pg.evaluate("G.s"); chk("wave cleared -> upgrade", s["state"]=="up" and s["kills"]>0)
    chk("upgrade cards=3", pg.evaluate("document.querySelectorAll('.card').length")==3)
    pg.evaluate("G.pick()"); pg.wait_for_timeout(800)
    s=pg.evaluate("G.s"); chk("picked -> level2 play", s["state"]=="play" and s["level"]==2)
    # splitter -> minis ; bomber fuse
    pg.evaluate("()=>{G.P().dmg=0.01;G.spawn('splitter');G.spawn('bomber')}")
    pg.wait_for_timeout(1500)
    en0=pg.evaluate("G.s.en")
    pg.evaluate("()=>{G.P().dmg=9999}")  # auto-fire kills splitter -> minis
    pg.wait_for_timeout(6000)
    chk("splitter/minis or kills progressed", pg.evaluate("G.s.kills")>s["kills"])
    # boss level
    pg.evaluate("G.jump(5)")
    for _ in range(20):
        pg.wait_for_timeout(1000)
        if pg.evaluate("G.s.en")>=1: break
    s=pg.evaluate("G.s"); chk("boss level spawns", s["level"]==5 and s["en"]>=1)
    pg.evaluate("()=>{G.P().dmg=99999;G.P().rate=8}")
    for _ in range(30):
        pg.wait_for_timeout(1000)
        if pg.evaluate("G.s.state")=="up": break
    chk("boss killed -> upgrade", pg.evaluate("G.s.state")=="up")
    pg.evaluate("G.pick()"); pg.wait_for_timeout(600)
    # blades upgrade path + gems
    pg.evaluate("()=>{G.P().orb=4;G.P().dmg=500}")
    pg.wait_for_timeout(2500)
    chk("orbit blades exist", pg.evaluate("G.blades()")==4)
    # pause / resume
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    chk("pause overlay", pg.evaluate("document.getElementById('pz').classList.contains('on')"))
    pg.evaluate("document.getElementById('resume').click()"); pg.wait_for_timeout(400)
    chk("resumed", not pg.evaluate("document.getElementById('pz').classList.contains('on')"))
    # hurt -> game over -> restart ; save keys written
    pg.evaluate("()=>{G.sethp(5);G.hitme(50)}"); pg.wait_for_timeout(600)
    chk("game over", pg.evaluate("G.s.state")=="over")
    ls=pg.evaluate("()=>({best:localStorage.ns3best,lv:localStorage.ns3lv,stats:!!localStorage.ns3stats})")
    chk("save keys written", ls["best"] is not None and ls["stats"])
    pg.evaluate("document.getElementById('again').click()"); pg.wait_for_timeout(1000)
    s=pg.evaluate("G.s"); chk("restart level1", s["state"]=="play" and s["level"]==1 and s["hp"]==100)
    # achievements overlay opens/closes
    pg.evaluate("()=>{G.over()}"); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('achb2').click()"); pg.wait_for_timeout(400)
    chk("achievements list", pg.evaluate("document.getElementById('ach').classList.contains('on') && document.getElementById('achl').children.length>=0 && document.getElementById('achl').innerHTML.length>50"))
    print("final:",json.dumps(pg.evaluate("G.s")))
    b.close()
print("ERRORS:",json.dumps(errs,ensure_ascii=False))
print("RESULT:", "ALL PASS" if all(R.values()) and not errs else "FAILURES PRESENT")
