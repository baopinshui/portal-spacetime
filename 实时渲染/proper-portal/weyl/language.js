// Translate presentation only. Scene objects, saved JSON and diagnostic data keep their original values.
(() => {
  'use strict';
  const catalog = /* ENGLISH_CATALOG */;
  const key = 'portal.v33.language';
  const picker = document.getElementById('language');
  const startup = document.getElementById('startup');
  const selectors = [picker];
  if (startup) {
    const copy = picker.cloneNode(true);
    copy.id = 'startLanguage';
    startup.append(copy);
    selectors.push(copy);
  }
  const exact = new Map();
  const formats = [];
  const han = /[\u3400-\u9fff，]/;
  const quote = s => s.replace(/[.*+?^$()|[\]\\]/g, '\\$&');
  for (const [source, en] of Object.entries(catalog)) {
    const parts = source.split(/〔[^〕]+〕/);
    if (parts.length === 1) {
      exact.set(source.trim(), en.trim());
    } else {
      const hint = parts.reduce((a,b) => a.length > b.length ? a : b);
      formats.push({hint, test:new RegExp('^' + parts.map(quote).join('(.+?)') + '$'), en});
    }
  }
  // Match detailed messages before more general prefixes such as "Object …".
  formats.sort((a,b) => b.hint.length - a.hint.length);
  function translate(s, depth = 0) {
    if (!han.test(s) || depth > 6) return s;
    const literal = exact.get(s);
    if (literal !== undefined) return literal;
    if (s.includes('\n')) return s.split('\n').map(line => translate(line, depth+1)).join('\n');
    if (s.startsWith('Error: ')) return 'Error: ' + translate(s.slice(7), depth+1);
    if (s.length > 4096) return s;
    for (const {hint,test,en} of formats) {
      if (!s.includes(hint)) continue;
      const match = test.exec(s);
      if (match) return en.replace(/\{(\d+)\}/g, (_,i) => translate(match[i], depth+1));
    }
    if (s.includes('。') && !s.endsWith('。')) return s.split('。').map(x => translate(x,depth+1)).join(' ');
    return s;
  }

  // Keep originals on the live nodes only, including text regenerated while English is selected.
  const originals = new WeakMap();
  const attrs = ['title','aria-label','alt','placeholder'];
  let english = false;
  function localize(node, attr) {
    const current = attr ? node.getAttribute(attr) : node.data;
    if (!current) return;
    const saved = originals.get(node)?.get(attr);
    const source = saved && saved.output === current ? saved.source : current;
    if (!han.test(source)) return;
    const output = english ? source.replace(/\S[\s\S]*\S|\S/, t => translate(t)) : source;
    if (output === current) return;
    if (!originals.has(node)) originals.set(node,new Map());
    originals.get(node).set(attr,{source,output});
    if (attr) node.setAttribute(attr,output);
    else node.data = output;
  }
  function visit(node) {
    if (node.nodeType === Node.TEXT_NODE) {
      if (!node.parentElement?.matches('script,style,textarea,option[lang]')) localize(node);
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE || node.matches('script,style,noscript,#inset')) return;
    for (const attr of attrs) if (node.hasAttribute(attr)) localize(node,attr);
    if (node.matches('textarea,option[lang]')) return;
    for (let c=node.firstChild; c; c=c.nextSibling) visit(c);
  }
  // No observer in Chinese. In English only visit changed nodes, never rescan a whole frame.
  const changes = new MutationObserver(records => {
    for (const r of records) {
      if (r.type === 'attributes') localize(r.target,r.attributeName);
      else if (r.type === 'characterData') visit(r.target);
      else for (const c of r.addedNodes) {
        if (c.nodeType === Node.TEXT_NODE && !han.test(c.data)) continue;
        if (c.isConnected) visit(c);
      }
    }
    changes.takeRecords();
  });
  function setLanguage(lang) {
    changes.disconnect();
    english = lang === 'en';
    document.documentElement.lang = english ? 'en' : 'zh-CN';
    for (const el of selectors) el.value = document.documentElement.lang;
    visit(document.querySelector('title'));
    visit(document.body);
    if (english) changes.observe(document.body,{childList:true,subtree:true,characterData:true,attributeFilter:attrs});
  }
  for (const el of selectors) el.addEventListener('change', () => {
    setLanguage(el.value);
    try { localStorage.setItem(key,el.value); } catch {}
    el.blur();
  });
  let saved;
  try { saved=localStorage.getItem(key); } catch {}
  setLanguage(saved);
})();
