/* King Customs page runtime: renders the page template with its data and keeps buttons, galleries and sliders working. */
(function () {
  'use strict';
  function DCLogic(props) { this.props = props || {}; this.state = {}; }
  DCLogic.prototype.setState = function (p, cb) {
    var next = typeof p === 'function' ? p(this.state, this.props) : p;
    this.state = Object.assign({}, this.state, next || {});
    schedule(cb);
  };
  DCLogic.prototype.forceUpdate = function (cb) { schedule(cb); };

  var tpl = document.getElementById('dc-tpl');
  var root = document.getElementById('dc-root');
  var src = document.getElementById('dc-logic');
  if (!tpl || !root || !src) return;
  var Component;
  try {
    Component = new Function('DCLogic', src.textContent + '\n;return Component;')(DCLogic);
  } catch (e) { console.error(e); return; }
  if (Object.getPrototypeOf(Component.prototype) !== DCLogic.prototype) {
    Object.setPrototypeOf(Component.prototype, DCLogic.prototype);
  }
  var inst = new Component({});
  if (!inst.state) inst.state = {};
  if (typeof inst.setState !== 'function') inst.setState = DCLogic.prototype.setState;

  var HOLE = /\{\{\s*([^}]+?)\s*\}\}/g;
  var WHOLE = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/;
  function lookup(path, scope) {
    path = path.trim();
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (path === 'null') return null;
    if (/^-?\d+(\.\d+)?$/.test(path)) return Number(path);
    if (/^(['"]).*\1$/.test(path)) return path.slice(1, -1);
    var parts = path.split('.');
    var v = scope;
    for (var i = 0; i < parts.length; i++) {
      if (v == null) return undefined;
      v = v[parts[i]];
    }
    return v;
  }
  function str(v) { return v == null ? '' : String(v); }
  function interp(text, scope) { return text.replace(HOLE, function (_, p) { return str(lookup(p, scope)); }); }

  function proc(node, scope, out) {
    if (node.nodeType === 3) {
      var t = node.nodeValue;
      out.push(document.createTextNode(t.indexOf('{{') >= 0 ? interp(t, scope) : t));
      return;
    }
    if (node.nodeType !== 1) return;
    var tag = node.localName;
    if (tag === 'sc-for') {
      var lm = WHOLE.exec(node.getAttribute('list') || '');
      var list = lm ? lookup(lm[1], scope) : null;
      var as = node.getAttribute('as') || 'item';
      if (list && list.length) {
        for (var i = 0; i < list.length; i++) {
          var s = Object.create(scope); s[as] = list[i]; s.$index = i;
          for (var c = node.firstChild; c; c = c.nextSibling) proc(c, s, out);
        }
      }
      return;
    }
    if (tag === 'sc-if') {
      var vm = WHOLE.exec(node.getAttribute('value') || '');
      var ok = vm ? lookup(vm[1], scope) : node.getAttribute('value');
      if (ok) for (var c2 = node.firstChild; c2; c2 = c2.nextSibling) proc(c2, scope, out);
      return;
    }
    var el = node.cloneNode(false);
    var attrs = Array.prototype.slice.call(node.attributes);
    for (var a = 0; a < attrs.length; a++) {
      var name = attrs[a].name, val = attrs[a].value;
      if (name.indexOf('hint-') === 0) { el.removeAttribute(name); continue; }
      if (val.indexOf('{{') < 0) continue;
      var w = WHOLE.exec(val);
      if (/^on[a-z]+$/.test(name)) {
        el.removeAttribute(name);
        var fn = w ? lookup(w[1], scope) : null;
        if (typeof fn === 'function') el.addEventListener(name.slice(2), fn);
        continue;
      }
      if (w) {
        var raw = lookup(w[1], scope);
        if (raw === false || raw == null) el.removeAttribute(name);
        else if (raw === true) el.setAttribute(name, '');
        else el.setAttribute(name, String(raw));
      } else {
        el.setAttribute(name, interp(val, scope));
      }
    }
    var kids = [];
    var from = tag === 'template' ? node.content : node;
    for (var k = from.firstChild; k; k = k.nextSibling) proc(k, scope, kids);
    for (var j = 0; j < kids.length; j++) el.appendChild(kids[j]);
    out.push(el);
  }

  var pending = false, cbs = [], mounted = false;
  function render() {
    pending = false;
    var vals = {};
    try { vals = inst.renderVals ? inst.renderVals() || {} : {}; } catch (e) { console.error(e); }
    var out = [];
    for (var n = tpl.content.firstChild; n; n = n.nextSibling) proc(n, vals, out);
    var frag = document.createDocumentFragment();
    for (var i = 0; i < out.length; i++) frag.appendChild(out[i]);
    root.replaceChildren(frag);
    root.setAttribute('data-ready', '1');
    var list = cbs; cbs = [];
    list.forEach(function (f) { try { f(); } catch (e) { console.error(e); } });
    if (!mounted) {
      mounted = true;
      if (typeof inst.componentDidMount === 'function') { try { inst.componentDidMount(); } catch (e) { console.error(e); } }
      if (location.hash) { var t = document.getElementById(decodeURIComponent(location.hash.slice(1))); if (t) t.scrollIntoView(); }
    }
  }
  function schedule(cb) {
    if (cb) cbs.push(cb);
    if (pending) return;
    pending = true;
    (window.requestAnimationFrame || setTimeout)(render);
  }
  window.addEventListener('beforeunload', function () { if (typeof inst.componentWillUnmount === 'function') inst.componentWillUnmount(); });
  render();
})();
