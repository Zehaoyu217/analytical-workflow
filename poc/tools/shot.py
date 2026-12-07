#!/usr/bin/env python3
"""Load the monitor in headless Chrome, collect console errors, exercise the views, save screenshots and a page-built notebook."""
import json, sys, os
from playwright.sync_api import sync_playwright
url = "file://" + os.path.abspath(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, vp in [("mobile", {"width": 390, "height": 844}), ("desktop", {"width": 1320, "height": 900})]:
        ctx = b.new_context(viewport=vp, device_scale_factor=2 if name == "mobile" else 1)
        pg = ctx.new_page()
        pg.on("console", lambda m: errs.append(name + " console: " + m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errs.append(name + " pageerror: " + str(e)))
        pg.goto(url); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{out}/{name}_1_graph.png", full_page=True)
        if len(sys.argv) > 3 and sys.argv[3] == "quick":
            ctx.close(); continue
        info = pg.evaluate("""() => ({nodes: document.querySelectorAll('#g .n').length, edges: document.querySelectorAll('#g .e').length,
            bodyW: document.documentElement.scrollWidth, winW: window.innerWidth, sel: window.__wf.st.sel, title: document.title})""")
        print(name, info)
        # click a node (the failed dead-end join), then a decision
        pg.evaluate("() => { const d = document.getElementById('dead'); if (!d.checked) d.click(); }")
        pg.wait_for_timeout(100)
        for view in ["script", "claims", "decisions", "checks", "ledger", "export"]:
            pg.evaluate(f"() => {{ location.hash = '#{view}'; }}"); pg.wait_for_timeout(150)
            if view == "decisions":
                pg.fill("#ov-spec", '"adj_headcount"'); pg.click("[data-ovset=spec]"); pg.wait_for_timeout(100)
            pg.screenshot(path=f"{out}/{name}_2_{view}.png", full_page=True)
        ov_nb = pg.evaluate("() => JSON.stringify(window.__wf.buildNotebook('claim:effect').nb)")
        open(f"{out}/{name}_page_override.ipynb", "w").write(ov_nb)
        pg.evaluate("() => { window.__wf.st.ov = {}; }")
        nb = pg.evaluate("() => JSON.stringify(window.__wf.buildNotebook('claim:effect').nb)")
        open(f"{out}/{name}_page_effect.ipynb", "w").write(nb)
        # replay: jump to the failed check in run 2, then mid-way, then play a few ticks
        seq = pg.evaluate("() => window.__wf.D.events.find(e => e.t === 'check' && e.ok === false).seq")
        pg.evaluate("() => { location.hash = '#graph'; }"); pg.wait_for_timeout(100)
        pg.evaluate(f"() => window.__wf.setCur({seq})"); pg.wait_for_timeout(100)
        pg.screenshot(path=f"{out}/{name}_3_replay_failed_check.png", full_page=True)
        pg.evaluate("() => window.__wf.setCur(0)"); pg.wait_for_timeout(100)
        pg.screenshot(path=f"{out}/{name}_4_replay_start.png", full_page=True)
        pg.click("#play"); pg.wait_for_timeout(1500); pg.click("#play")
        print(name, "after 1.5s of replay, cursor =", pg.evaluate("() => window.__wf.st.cur"))
        pg.click("#latest")
        key = pg.evaluate("() => Object.values(window.__wf.D.nodes).find(n => n.name === 'join_vendor' && !n.current).key")
        pg.evaluate(f"() => window.__wf.select('{key}')"); pg.wait_for_timeout(100)
        pg.click("#lin"); pg.wait_for_timeout(100)
        pg.screenshot(path=f"{out}/{name}_5_dead_end_lineage.png", full_page=True)
        pg.click("#lin")
        pg.wait_for_timeout(250)
        pg.click("#g .n.k-decision"); pg.wait_for_timeout(150)
        print(name, "clicked decision ->", pg.evaluate("() => document.querySelector('#detail h2').textContent"))
        ctx.close()
    b.close()
print("ERRORS:", errs if errs else "none")
