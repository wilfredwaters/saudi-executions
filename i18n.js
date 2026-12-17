// Language: English (default) or one other, named on this script tag: data-lang (ar, km...).
// Arabic reads right to left. The choice comes from ?lang=, else the last one picked, kept in
// localStorage under the key in data-key. Switching language reloads the page.
//
// The translations are in i18n-<lang>.js: window.I18N = {'English text': 'translation'}.
// A key can stand for many strings: numbers in it are written {0}, {1}... and month names {m0}, {m1}...
// so 'Step {0} of {1}' covers 'Step 3 of 48', and '{0} {m0} {1}' covers '12 March 2015'.
// The page is translated as it is drawn: every text node, and every title, aria-label, alt and
// placeholder, is looked up when it appears or changes. A paragraph mixing text with inline tags
// (b, a, i, small...) is looked up whole first, tags included, so its word order can change.
// Text drawn on a canvas or as a Cesium label goes through tr() in the page's own code.
(function(){
'use strict';
var me = document.currentScript;
var KEY = (me && me.dataset.key) || 'app-lang';
var OTHER = (me && me.dataset.lang) || 'ar';
var q = new URLSearchParams(location.search).get('lang');
var stored = null;
try { stored = localStorage.getItem(KEY); } catch(e){}
var lang = q === OTHER || q === 'en' ? q : stored === OTHER ? OTHER : 'en';
try { localStorage.setItem(KEY, lang); } catch(e){}
var AR = function(){ return window.I18N || {}; };
var has = function(k){ return Object.prototype.hasOwnProperty.call(AR(), k); };
var MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
var ABBR = {Jan:0, Feb:1, Mar:2, Apr:3, Jun:5, Jul:6, Aug:7, Sep:8, Sept:8, Oct:9, Nov:10, Dec:11};
var MONTH_NAMES = {
  ar:['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'],
  km:['មករា','កុម្ភៈ','មីនា','មេសា','ឧសភា','មិថុនា','កក្កដា','សីហា','កញ្ញា','តុលា','វិច្ឆិកា','ធ្នូ']};
var MONTHS_AR = MONTH_NAMES[OTHER] || MONTHS;
var PART = new RegExp('\\b(' + MONTHS.join('|') + '|' + Object.keys(ABBR).join('|') + ')\\b|\\d[\\d,.]*\\d|\\d', 'g');

// The Arabic for s, or null when there is none. Failing a key for the whole, a trailing bracket of
// numbers is kept as it is ('Amnesty International (2015-03-02)'), and a run of parts joined by
// ' · ' is translated part by part.
function lookup(s){
  if(!s){ return null; }
  var t = whole(s);
  if(t != null){ return t; }
  var m = s.match(/^(.*\S)(\s*\((?=[^()]*\d)[^\p{L}()]*\))$/u);   // digits only: a translation never matches itself
  if(m && (t = lookup(m[1])) != null){ return t + m[2]; }
  if(s.indexOf(' · ') >= 0){
    var any = false, parts = s.split(' · ').map(function(p){
      var x = p.trim() ? lookup(p.trim()) : null;
      if(x != null){ any = true; return p.replace(p.trim(), x); }
      return p;
    });
    if(any){ return parts.join(' · '); }
  }
  return null;
}
function whole(s){
  var t = AR();
  if(has(s)){ return t[s]; }
  var nums = [], mons = [];
  var shape = s.replace(PART, function(m, mon){
    if(mon){ mons.push(mon); return '{m' + (mons.length - 1) + '}'; }
    nums.push(m); return '{' + (nums.length - 1) + '}';
  });
  if(shape === s || !has(shape)){ return null; }
  return t[shape].replace(/\{(m?)(\d+)\}/g, function(m, isMon, i){
    if(isMon){ var name = mons[i]; var k = MONTHS.indexOf(name); if(k < 0){ k = ABBR[name]; } return MONTHS_AR[k] || name; }
    return nums[i] != null ? nums[i] : m;
  });
}

window.LANG = lang;
// tr('English', {n: 3}) gives the Arabic, or the English when there is none; {n} is filled from vars.
window.tr = function(s, vars){
  var t = lang === OTHER ? lookup(s) : null;
  if(t == null){ t = s; }
  return vars ? t.replace(/\{(\w+)\}/g, function(m, k){ return vars[k] != null ? vars[k] : m; }) : t;
};
// The same as L, which is left alone where the page already has one (Leaflet).
if(!window.L){ window.L = window.tr; }
// The other language's words, Western digits: the numbers in the sources and charts stay as they are.
window.LOCALE = lang === OTHER ? OTHER + '-u-nu-latn' : 'en-US';
window.OTHER_LANG = OTHER;
window.setLang = function(to){
  try { localStorage.setItem(KEY, to); } catch(e){}
  var u = new URL(location.href);
  u.searchParams.set('lang', to);
  location.href = u.toString();
};

var ATTRS = ['title', 'aria-label', 'alt', 'placeholder'];
var INLINE = /^(B|I|EM|STRONG|A|SMALL|SPAN|BR|SUP|SUB|ABBR|CODE|CITE|Q|U|S|MARK|TIME)$/;
var SKIP = /^(SCRIPT|STYLE|CANVAS|TEXTAREA|svg)$/;

function doText(n){
  var v = n.nodeValue, s = v.trim();
  if(!s){ return; }
  var t = lookup(s);
  if(t != null && t !== s){ n.nodeValue = v.replace(s, t); }
}
function doAttrs(el){
  ATTRS.forEach(function(a){
    var v = el.getAttribute && el.getAttribute(a);
    if(v){ var t = lookup(v.trim()); if(t != null && t !== v){ el.setAttribute(a, t); } }
  });
}
// A paragraph of text and inline tags only: look it up whole.
function mixedWhole(el){
  var text = false, kids = el.children;
  if(!kids.length){ return false; }
  for(var c = el.firstChild; c; c = c.nextSibling){ if(c.nodeType === 3 && c.nodeValue.trim()){ text = true; break; } }
  if(!text){ return false; }
  var all = el.getElementsByTagName('*');
  for(var i = 0; i < all.length; i++){ if(!INLINE.test(all[i].tagName)){ return false; } }
  var h = el.innerHTML, s = h.trim();
  if(s.length > 6000){ return false; }
  var t = lookup(s);
  if(t == null){ return false; }
  if(t !== s){ el.innerHTML = h.replace(s, t); }
  return true;
}
function walk(node){
  if(node.nodeType === 3){ doText(node); return; }
  if(node.nodeType !== 1 || node.hasAttribute('data-no-l')){ return; }
  doAttrs(node);
  if(SKIP.test(node.tagName)){ return; }
  if(mixedWhole(node)){ node.querySelectorAll('[title],[aria-label],[alt]').forEach(doAttrs); return; }
  for(var c = node.firstChild; c; c = c.nextSibling){ walk(c); }
}
window.translatePage = function(root){ if(lang === OTHER){ walk(root || document.body); } };

if(lang === OTHER){
  document.documentElement.lang = OTHER;
  if(OTHER === 'ar'){ document.documentElement.dir = 'rtl'; }
  document.documentElement.classList.add('lang-' + OTHER);
  var busy = false;
  var obs = new MutationObserver(function(list){
    if(busy){ return; }
    busy = true;
    try {
      list.forEach(function(m){
        if(m.type === 'characterData'){ var p = m.target.parentElement; if(p && !p.closest('[data-no-l]') && !(p.parentElement && mixedWhole(p.parentElement))){ doText(m.target); } }
        else if(m.type === 'attributes'){ doAttrs(m.target); }
        else {
          var el = m.target;
          if(el.nodeType === 1 && !el.closest('[data-no-l]') && mixedWhole(el)){ return; }
          m.addedNodes.forEach(function(n){ if(!(n.parentElement && n.parentElement.closest('[data-no-l]'))){ walk(n); } });
        }
      });
    } finally { busy = false; }
  });
  var go = function(){
    document.title = window.tr(document.title);
    walk(document.body);
    obs.observe(document.body, {childList:true, subtree:true, characterData:true, attributes:true, attributeFilter:ATTRS});
  };
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', go); } else { go(); }
}
})();
