import sys, json
from playwright.sync_api import sync_playwright
url, prefix = sys.argv[1], sys.argv[2]
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-sandbox"])
    pg=b.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,
        user_agent="Mozilla/5.0 (Linux; Android 14; SM-A165F) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36")
    pg.on("console",lambda m: errs.append(f"{m.type}: {m.text}") if m.type in("error","warning") else None)
    pg.on("response",lambda r: errs.append(f"http{r.status}: {r.url}") if r.status>=400 else None)
    pg.on("pageerror",lambda e: errs.append(f"pageerror: {e}"))
    pg.goto(url,wait_until="load",timeout=60000)
    try: pg.wait_for_function("window.G && G.s",timeout=30000)
    except Exception as e: errs.append(f"G never ready: {e}")
    pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{prefix}-menu.png",timeout=90000)
    pg.evaluate("window.G && G.start()")
    pg.wait_for_timeout(600)
    pg.evaluate("""()=>{G.cheat();G.P().dmg=0.01;G.stand(0,4);
      ['chaser','dasher','shooter','tank','splitter','bomber'].forEach(t=>G.spawn(t));}""")
    pg.wait_for_timeout(11000)
    pg.screenshot(path=f"{prefix}-game.png",timeout=90000)
    print(json.dumps(pg.evaluate("()=>G.s"),ensure_ascii=False))
    b.close()
print("ERRORS:",json.dumps(errs,ensure_ascii=False))
