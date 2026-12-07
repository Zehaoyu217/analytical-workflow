#!/usr/bin/env node
/* Browser driver for tests/test_monitor_browser.py (S28 to S33): opens monitor pages from file:// in headless Chromium
   and reports what it saw as one JSON object on stdout. The Python tests decide pass or fail.

   usage: node driver.js JOB.json        (WF_PLAYWRIGHT: path of the playwright package, else require('playwright'))

   A job is {"kind": ..., ...}; see JOBS below. Every page is watched for console errors and warnings, page errors,
   dialogs (each one is dismissed and counted) and requests (anything other than the page itself). */
'use strict';
const fs = require('fs');
const {chromium} = require(process.env.WF_PLAYWRIGHT || 'playwright');

const VIEWS = ['graph', 'script', 'claims', 'decisions', 'checks', 'ask', 'ledger', 'export'];

async function open(browser, url, width, height) {
  const ctx = await browser.newContext({viewport: {width, height: height || 900}, acceptDownloads: true});
  const page = await ctx.newPage();
  const log = {console: [], pageerrors: [], requests: [], local: [], dialogs: []};
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') log.console.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', e => log.pageerrors.push(String(e && e.stack || e)));
  page.on('request', r => {
    const u = r.url();
    if (u === url) return;
    if (/^(blob|data):/.test(u)) log.local.push(u.slice(0, 60)); else log.requests.push(u);
  });
  page.on('dialog', d => { log.dialogs.push(d.type() + ': ' + d.message()); d.dismiss().catch(() => {}); });
  const t0 = Date.now();
  await page.goto(url, {waitUntil: 'load'});
  await page.waitForFunction(() => window.__wfReady !== undefined, null, {timeout: 20000});
  log.openMs = Date.now() - t0;
  log.readyMs = await page.evaluate(() => window.__wfReady);
  return {ctx, page, log};
}

async function view(page, v) {
  await page.evaluate(h => { location.hash = '#' + h; }, v);
  await page.waitForFunction(h => !document.getElementById('v-' + h).hidden, v);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}

/* sideways page scroll: how far the document is wider than the window, and the elements that stick out of it
   (ignoring those clipped by a scrolling or clipping ancestor that itself fits) */
async function overflow(page) {
  return page.evaluate(() => {
    const doc = document.scrollingElement || document.documentElement, W = doc.clientWidth, over = doc.scrollWidth - W, bad = [];
    if (over > 0) {
      for (const el of document.querySelectorAll('body *')) {
        const r = el.getBoundingClientRect();
        if (!r.width || r.right <= W + 0.5) continue;
        let p = el.parentElement, clipped = false;
        while (p && p !== document.body) {
          if (/(auto|scroll|hidden|clip)/.test(getComputedStyle(p).overflowX) && p.getBoundingClientRect().right <= W + 0.5) { clipped = true; break; }
          p = p.parentElement;
        }
        if (!clipped) bad.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : '') + ' right=' + Math.round(r.right));
      }
    }
    return {over, bad: bad.slice(0, 8)};
  });
}

async function readDownload(page, selector) {
  const [dl] = await Promise.all([page.waitForEvent('download', {timeout: 10000}), page.click(selector)]);
  const p = await dl.path();
  return {name: dl.suggestedFilename(), text: fs.readFileSync(p, 'utf8')};
}

const JOBS = {
  /* S28: the page's replay state at the given positions */
  async replay(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, 1320);
    const states = await page.evaluate(ks => ks.map(k => window.wfReplayState(k)), job.positions);
    // the graph and the detail panel follow the slider without errors at every sampled position
    const drawn = [];
    for (const k of job.positions) {
      await page.evaluate(k => window.__wf.setCur(k), k);
      drawn.push(await page.evaluate(() => ({nodes: document.querySelectorAll('#g .n').length, detail: document.getElementById('detail').textContent.length})));
    }
    await ctx.close();
    return {states, drawn, log};
  },

  /* S30 and S31: every view at each width, with the interactions that build text in the page */
  async scan(browser, job) {
    const out = [];
    for (const width of job.widths) {
      const {ctx, page, log} = await open(browser, job.url, width);
      const res = {width, views: {}, log};
      res.protocol = await page.evaluate(() => location.protocol);
      for (const v of VIEWS) {
        await view(page, v);
        res.views[v] = await overflow(page);
      }
      await view(page, 'graph');
      // select every few boxes, replay to the middle, and look again
      const n = await page.locator('#g .n').count();
      for (let i = 0; i < n; i += Math.max(1, Math.floor(n / 6))) {
        await page.locator('#g .n').nth(i).click();
        const o = await overflow(page);
        if (o.over > 0) res.views['graph+select' + i] = o;
      }
      const mid = await page.evaluate(() => Math.floor(Number(document.getElementById('seq').max) / 2));
      await page.evaluate(k => window.__wf.setCur(k), mid);
      res.views['graph@mid'] = await overflow(page);
      res.boxesAtMid = await page.locator('#g .n').count();
      await page.click('#latest');
      if (job.search) {
        await page.fill('#q', job.search);
        res.searchHits = await page.locator('#q-res button').count();
        if (res.searchHits) { await page.locator('#q-res button').first().click(); res.searchSelected = await page.locator('#detail h2').first().textContent(); }
        res.views['graph+search'] = await overflow(page);
      }
      // decisions: set an override; checks: compose, add to the patch, download it; export: download the notebook
      await view(page, 'decisions');
      const ta = page.locator('#decisions-list textarea').first();
      if (await ta.count()) {
        const val = await ta.inputValue();
        await ta.fill(val);
        await page.locator('#decisions-list [data-ovset]').first().click();
        res.overrideBox = await page.evaluate(() => !document.getElementById('ovbox').hidden);
        res.views['decisions+override'] = await overflow(page);
      }
      await view(page, 'checks');
      if (await page.locator('#mk-on option').count()) {
        // one check of each kind of slot (none, an integer, field/op/value, another result, a function name); the
        // preview of each is read before it is added
        res.previews = [];
        const add = async () => { res.previews.push(await page.locator('#mk-out').textContent()); await page.click('#mk-add'); };
        await page.selectOption('#mk-tpl', 'nulls');
        await add();
        await page.selectOption('#mk-tpl', 'rows');
        await page.fill('#mk-val', '5');
        await page.check('#mk-block');
        await add();
        await page.uncheck('#mk-block');
        await page.selectOption('#mk-tpl', 'field');
        await page.fill('#mk-val', 'max_smd <= 1e-3');
        await add();
        await page.selectOption('#mk-tpl', 'keep');
        await page.selectOption('#mk-other', {index: (await page.locator('#mk-other option').count()) - 1});
        await add();
        await page.selectOption('#mk-tpl', 'from');
        await page.fill('#mk-val', 'validate_model');
        await page.fill('#mk-name', 'from_validate');
        await add();
        res.patch = await readDownload(page, '#mk-dl');
        res.patchShown = await page.locator('#mk-patch').textContent();
        res.patchLines = await page.locator('#mk-lines').textContent();
        res.views['checks+patch'] = await overflow(page);
      }
      await view(page, 'export');
      res.exportTargets = await page.locator('#ex-target option').evaluateAll(os => os.map(o => o.value));
      if (res.exportTargets.length) {
        res.notebook = await readDownload(page, '#ex-dl');
        res.whatif = await page.locator('#ex-whatif').textContent();
        res.views['export+override'] = await overflow(page);
      }
      await view(page, 'ledger');
      const ev = page.locator('#ledger-list .ev').nth(3);
      if (await ev.count()) { await ev.click(); res.ledgerJump = await page.evaluate(() => ({hash: location.hash, cur: window.__wf.st.cur})); }
      await ctx.close();
      out.push(res);
    }
    return out;
  },

  /* S29: the large fixture */
  async large(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, job.width || 1320);
    const r = {log};
    r.boxes = await page.locator('#g .n').count();
    r.groups = await page.locator('#g .n.k-group').count();
    r.grpButton = await page.locator('#grp').textContent();
    // a group box opens its members; expanding it draws them
    const grp = page.locator('#g .n.k-group').first();
    if (await grp.count()) {
      r.groupName = await grp.getAttribute('data-id');
      await grp.click();
      r.groupDetail = (await page.locator('#detail').textContent()).slice(0, 300);
      await page.locator('#detail [data-expand]').click();
      r.boxesExpanded = await page.locator('#g .n').count();
      // the same with the keyboard: Enter selects another group, Enter again draws its members
      const g2 = page.locator('#g .n.k-group').nth(1);
      await g2.focus();
      await page.keyboard.press('Enter');
      await page.keyboard.press('Enter');
      r.boxesExpandedByKeyboard = await page.locator('#g .n').count();
    }
    // search reaches any node, inside a collapsed group, and the detail panel shows it
    await page.fill('#q', job.search);
    r.searchHits = await page.locator('#q-res button').count();
    const t0 = Date.now();
    await page.press('#q', 'Enter');
    r.searchSelected = await page.locator('#detail h2').first().textContent();
    r.searchMs = Date.now() - t0;
    r.focusedAfterSearch = await page.evaluate(() => document.activeElement && document.activeElement.getAttribute('data-id'));
    // replay: move to the middle and back; time a slider step
    const t1 = Date.now();
    const mid = await page.evaluate(() => Math.floor(Number(document.getElementById('seq').max) / 2));
    await page.evaluate(k => window.__wf.setCur(k), mid);
    r.replayStepMs = Date.now() - t1;
    r.detailAtMid = (await page.locator('#detail').textContent()).slice(0, 200);
    const t2 = Date.now();
    r.stateSize = await page.evaluate(k => Object.keys(window.wfReplayState(k).nodes).length, mid);
    r.replayStateMs = Date.now() - t2;
    // every view opens
    r.views = {};
    for (const v of VIEWS) {
      const t = Date.now();
      await view(page, v);
      r.views[v] = Date.now() - t;
    }
    await ctx.close();
    return r;
  },

  /* S32: keyboard only. In each view, Tab from the top: which focusable things are reached, and does each show focus */
  async keyboard(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, job.width || 1320, 1100);
    const res = {log, views: {}};
    for (const v of VIEWS) {
      await view(page, v);
      const expected = await page.evaluate(v => {
        const sel = 'a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])';
        const roots = [document.querySelector('header.top'), document.querySelector('section.replay'), document.querySelector('nav.views'), document.getElementById('v-' + v)];
        const els = [];
        roots.forEach(r => r.querySelectorAll(sel).forEach(el => {
          if (el.disabled || !el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') return;
          const d = el.closest('details'); if (d && !d.open && el.tagName !== 'SUMMARY') return;
          els.push(el);
        }));
        els.forEach((el, i) => el.setAttribute('data-kbd', String(i)));
        document.activeElement && document.activeElement.blur && document.activeElement.blur();
        window.scrollTo(0, 0);
        return els.map(el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.getAttribute('data-id') ? '[' + el.getAttribute('data-id').slice(0, 24) + ']' : '') + (el.textContent ? ' "' + el.textContent.trim().slice(0, 30) + '"' : ''));
      }, v);
      await page.mouse.click(2, 2);   // the next Tab starts from the top of the page
      const seen = new Set(), invisible = [];
      let presses = 0, started = false;
      while (presses < expected.length + 60) {
        await page.keyboard.press('Tab');
        presses++;
        const a = await page.evaluate(() => {
          const el = document.activeElement;
          if (!el || el === document.body) return null;
          const cs = getComputedStyle(el);
          let vis = el.matches(':focus-visible') && ((cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none');
          if (!vis && el.classList.contains('n')) { const fr = el.querySelector('.fr'); vis = !!fr && getComputedStyle(fr).display !== 'none'; }
          return {kbd: el.getAttribute('data-kbd'), vis, desc: el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : '')};
        });
        if (!a) { if (started) break; continue; }
        started = true;
        if (a.kbd != null) seen.add(a.kbd);
        if (!a.vis) invisible.push(a.desc);
      }
      res.views[v] = {expected: expected.length, reached: seen.size, presses, missing: expected.filter((d, i) => !seen.has(String(i))).slice(0, 10), invisible: invisible.slice(0, 10)};
    }
    // Enter on a focused graph box selects it; Enter on the search box selects the best match
    await view(page, 'graph');
    const box = page.locator('#g .n').nth(2);
    const id = await box.getAttribute('data-id');
    await box.focus();
    await page.keyboard.press('Enter');
    res.enterSelects = await page.evaluate(id => window.__wf.st.sel === id || (window.__wf.model().rid.get(window.__wf.st.sel) === id), id);
    await page.keyboard.press('Enter');   // Enter again moves into the details, with the focus visible there
    res.enterAgain = await page.evaluate(() => { const el = document.activeElement, cs = getComputedStyle(el); return {id: el.id, vis: el.matches(':focus-visible') && cs.outlineStyle !== 'none'}; });
    await page.focus('#q');
    await page.keyboard.type(job.search || 'a');
    await page.keyboard.press('Enter');
    res.searchEnter = await page.evaluate(() => window.__wf.st.sel);
    // the replay slider moves with the arrow keys
    await page.focus('#seq');
    const before = await page.evaluate(() => window.__wf.st.cur);
    await page.keyboard.press('Home');
    await page.keyboard.press('ArrowRight');
    await page.waitForTimeout(50);
    res.slider = {before, after: await page.evaluate(() => window.__wf.st.cur)};
    await ctx.close();
    return res;
  },

  /* S33: a ledger full of markup; nothing may become markup */
  async hostile(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, job.width || 1320);
    const r = {log, views: {}};
    for (const v of VIEWS) { await view(page, v); r.views[v] = await page.evaluate(() => document.body.innerText.length); }
    await view(page, 'graph');
    await page.check('#dead');
    const n = await page.locator('#g .n').count();
    r.details = [];
    for (let i = 0; i < n; i++) { await page.locator('#g .n').nth(i).click(); r.details.push(await page.locator('#detail').textContent()); }
    const seqMax = await page.evaluate(() => Number(document.getElementById('seq').max));
    for (let k = 0; k <= seqMax; k += Math.max(1, Math.floor(seqMax / 12))) {
      await page.evaluate(k => window.__wf.setCur(k), k);
      r.details.push(await page.locator('#detail').textContent());
    }
    await page.click('#latest');
    await page.fill('#q', job.search || 's');
    r.searchHits = await page.locator('#q-res button').count();
    await page.locator('#q-res button').first().click().catch(() => {});
    r.details.push(await page.locator('#detail').textContent());
    await view(page, 'export');
    const targets = await page.locator('#ex-target option').evaluateAll(os => os.map(o => o.value));
    r.notebooks = [];
    for (const t of targets) { await page.selectOption('#ex-target', t); r.notebooks.push(await page.locator('#ex-text').inputValue()); }
    await view(page, 'ask');
    const qs = await page.locator('#ask-q option').count();
    for (let i = 0; i < qs; i++) await page.selectOption('#ask-q', String(i));
    await view(page, 'checks');
    await page.fill('#mk-name', 'x</script><img src=x onerror=window.__pwned=1>');
    await view(page, 'decisions');
    await view(page, 'script');
    r.text = await page.evaluate(() => Array.from(document.querySelectorAll('main section, header')).map(s => s.textContent).join('\n'));
    await view(page, 'graph');
    r.dom = await page.evaluate(() => {
      const onAttrs = [];
      document.querySelectorAll('*').forEach(el => { for (const a of el.attributes) if (/^on/i.test(a.name)) onAttrs.push(el.tagName + ' ' + a.name); });
      return {pwned: window.__pwned === undefined ? null : String(window.__pwned), img: document.querySelectorAll('img').length, iframe: document.querySelectorAll('iframe, object, embed, frame').length,
        scripts: document.querySelectorAll('script').length, bold: Array.from(document.querySelectorAll('b, i, strong, em')).filter(e => ['bold', 'flag', 'x'].indexOf(e.textContent) >= 0).length, onAttrs: onAttrs.slice(0, 10),
        comments: (() => { let c = 0; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT); while (w.nextNode()) c++; return c; })(),
        title: document.getElementById('m-title').textContent, detail: document.getElementById('detail').textContent};
    });
    r.detailBig = await page.evaluate(big => {
      const k = Object.keys(window.__wf.D.nodes).find(key => { const d = window.__wf.D.nodes[key].digest; return d && d.value && d.value.big !== undefined; });
      if (!k) return null;
      window.__wf.select(k);
      const dd = Array.from(document.querySelectorAll('#detail dl.kv dt')).find(dt => dt.textContent === 'big');
      return {island: window.__wf.D.nodes[k].digest.value.big, shown: dd ? dd.nextElementSibling.textContent : null};
    });
    await ctx.close();
    return r;
  },
};

(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch({headless: true});
  const out = {};
  try { out.result = await JOBS[job.kind](browser, job); } catch (e) { out.error = String(e && e.stack || e); }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { process.stdout.write(JSON.stringify({error: String(e && e.stack || e)})); process.exit(0); });
