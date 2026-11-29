// Server-side price lookup. Prices are read from the live site pages, so they
// always match what customers see — nothing to update here when products change.
//   - normal products: the <script id="catalog"> JSON in /index.html
//   - custom headlights: BASE and OPTIONS in /headlights.html (SKU "HL-housing-cover-drl-proj-install")

let cache = null; // reused while the worker stays warm

async function page(env, request, path) {
  let url = new URL(path, request.url);
  let res = await env.ASSETS.fetch(new Request(url));
  // Pages redirects /index.html → / and /x.html → /x; follow up to 2 hops
  for (let i = 0; i < 2 && res.status >= 300 && res.status < 400 && res.headers.get('location'); i++) {
    url = new URL(res.headers.get('location'), url);
    res = await env.ASSETS.fetch(new Request(url));
  }
  if (!res.ok) throw new Error('Could not load ' + path);
  return res.text();
}

function parseCatalog(html) {
  const m = html.match(/<script[^>]*id="catalog"[^>]*>([\s\S]*?)<\/script>/);
  if (!m) throw new Error('Catalog not found');
  const map = {};
  for (const p of JSON.parse(m[1])) {
    for (const v of p.v || []) {
      map[v.sku] = { name: p.name, label: v.label || '', price: v.price, oos: !!v.oos };
    }
  }
  return map;
}

function parseHeadlights(html) {
  const base = html.match(/const BASE\s*=\s*(\d+(?:\.\d+)?)/);
  const block = html.match(/const OPTIONS\s*=\s*\{([\s\S]*?)\n\};/);
  if (!base || !block) return null;
  const opts = {};
  const order = [];
  const groupRe = /(\w+)\s*:\s*\[([\s\S]*?)\]/g;
  let g;
  while ((g = groupRe.exec(block[1]))) {
    const key = g[1];
    order.push(key);
    opts[key] = {};
    const itemRe = /\{[^{}]*?id:'([^']+)'[^{}]*?name:'([^']+)'[^{}]*?add:(-?\d+(?:\.\d+)?)/g;
    let it;
    while ((it = itemRe.exec(g[2]))) opts[key][it[1]] = { name: it[2], add: +it[3] };
  }
  return { base: +base[1], opts, order };
}

export async function getPricing(env, request) {
  if (cache && Date.now() - cache.at < 5 * 60 * 1000) return cache;
  const [idx, hl] = await Promise.all([
    page(env, request, '/index.html'),
    page(env, request, '/headlights.html').catch(() => ''),
  ]);
  cache = { at: Date.now(), catalog: parseCatalog(idx), headlights: hl ? parseHeadlights(hl) : null };
  return cache;
}

// Returns {name, label, price} or null if the SKU can't be sold online.
export function priceFor(pricing, sku) {
  const c = pricing.catalog[sku];
  if (c) return c.oos || c.price == null ? null : c;

  const h = pricing.headlights;
  if (h && /^HL-/.test(sku)) {
    const parts = sku.slice(3).split('-');
    if (parts.length !== h.order.length) return null;
    let price = h.base;
    const labels = [];
    for (let i = 0; i < parts.length; i++) {
      const o = h.opts[h.order[i]][parts[i]];
      if (!o) return null;
      price += o.add;
      labels.push(o.name);
    }
    return { name: 'Custom FJ Cruiser Projector Headlights (pair)', label: labels.join(' · '), price };
  }
  return null;
}
