// POST /api/checkout  → creates a Stripe Checkout Session and returns {url}
// Needs the Worker secret STRIPE_SECRET_KEY (sk_live_… or sk_test_…).
import { getPricing, priceFor } from './stripe-pricing.js';

const FREE_UAE = 500;   // AED — free UAE delivery at or above this subtotal
const UAE_FEE = 30;     // AED — UAE delivery below that

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json' } });

const clip = (s, n = 450) => String(s ?? '').trim().slice(0, n);

export async function checkout(request, env) {
  if (!env.STRIPE_SECRET_KEY) return json({ error: 'Card payment is not set up yet.' }, 503);

  let body;
  try { body = await request.json(); } catch { return json({ error: 'Bad request' }, 400); }

  const items = Array.isArray(body.items) ? body.items.slice(0, 50) : [];
  if (!items.length) return json({ error: 'Your cart is empty.' }, 400);
  if (!body.uae) return json({ error: 'Card payment is available for UAE delivery only.' }, 400);

  let pricing;
  try { pricing = await getPricing(env, request); } catch { return json({ error: 'Please try again in a moment.' }, 500); }

  const ar = body.lang === 'ar';
  const origin = new URL(request.url).origin;
  const home = origin + (ar ? '/ar/' : '/');
  const order = /^FJZ-\d{6}$/.test(body.order) ? body.order : 'FJZ-' + Math.floor(100000 + Math.random() * 900000);

  const f = new URLSearchParams();
  let sub = 0;
  const summary = [];
  for (const [i, it] of items.entries()) {
    const qty = Math.floor(Number(it.qty));
    const info = priceFor(pricing, String(it.sku || ''));
    if (!info || !(qty >= 1 && qty <= 99)) {
      return json({ error: ar ? 'أحد المنتجات في السلة غير متوفر للدفع بالبطاقة. اطلب عبر واتساب.' : 'An item in your cart can’t be paid by card. Please order on WhatsApp.' }, 400);
    }
    sub += info.price * qty;
    summary.push(`${it.sku} x${qty}`);
    f.append(`line_items[${i}][quantity]`, qty);
    f.append(`line_items[${i}][price_data][currency]`, 'aed');
    f.append(`line_items[${i}][price_data][unit_amount]`, Math.round(info.price * 100));
    f.append(`line_items[${i}][price_data][product_data][name]`, clip(info.name, 250));
    if (info.label) f.append(`line_items[${i}][price_data][product_data][description]`, clip(info.label, 250));
  }

  const ship = sub >= FREE_UAE ? 0 : UAE_FEE;
  f.append('shipping_options[0][shipping_rate_data][type]', 'fixed_amount');
  f.append('shipping_options[0][shipping_rate_data][fixed_amount][amount]', ship * 100);
  f.append('shipping_options[0][shipping_rate_data][fixed_amount][currency]', 'aed');
  f.append('shipping_options[0][shipping_rate_data][display_name]', ship ? 'UAE delivery' : 'Free UAE delivery');

  f.append('mode', 'payment');
  f.append('locale', ar ? 'ar' : 'en');
  f.append('client_reference_id', order);
  f.append('phone_number_collection[enabled]', 'true');
  f.append('success_url', `${home}?paid={CHECKOUT_SESSION_ID}`);
  f.append('cancel_url', `${home}?cancelled=1`);
  const meta = {
    order,
    name: clip(body.name, 100),
    phone: clip(body.phone, 30),
    city: clip(body.city, 100),
    address: clip(body.address),
    items: clip(summary.join(', ')),
  };
  for (const [k, v] of Object.entries(meta)) {
    f.append(`metadata[${k}]`, v);
    f.append(`payment_intent_data[metadata][${k}]`, v);
  }
  f.append('payment_intent_data[description]', `FJ ZONE order ${order}`);

  const res = await fetch('https://api.stripe.com/v1/checkout/sessions', {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, 'Content-Type': 'application/x-www-form-urlencoded' },
    body: f,
  });
  const data = await res.json();
  if (!res.ok) {
    console.log('Stripe error', JSON.stringify(data.error || data));
    return json({ error: ar ? 'تعذر بدء الدفع. حاول مرة أخرى أو اطلب عبر واتساب.' : 'Could not start the payment. Please try again or order on WhatsApp.' }, 502);
  }
  return json({ url: data.url, order });
}


// GET /api/session?id=cs_…  → confirms a Checkout Session was paid (used by the thank-you message)
const json2 = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });

export async function session(request, env) {
  const id = new URL(request.url).searchParams.get('id') || '';
  if (!env.STRIPE_SECRET_KEY || !/^cs_[A-Za-z0-9_]+$/.test(id)) return json2({ paid: false }, 400);
  const res = await fetch(`https://api.stripe.com/v1/checkout/sessions/${id}`, {
    headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}` },
  });
  if (!res.ok) return json2({ paid: false }, 404);
  const s = await res.json();
  return json2({
    paid: s.payment_status === 'paid',
    order: s.client_reference_id,
    total: (s.amount_total || 0) / 100,
    name: (s.metadata && s.metadata.name) || '',
  });
}
