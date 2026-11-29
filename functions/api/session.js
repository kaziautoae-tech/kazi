// GET /api/session?id=cs_…  → confirms a Checkout Session was paid (used by the thank-you message)
const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });

export async function onRequestGet({ request, env }) {
  const id = new URL(request.url).searchParams.get('id') || '';
  if (!env.STRIPE_SECRET_KEY || !/^cs_[A-Za-z0-9_]+$/.test(id)) return json({ paid: false }, 400);
  const res = await fetch(`https://api.stripe.com/v1/checkout/sessions/${id}`, {
    headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}` },
  });
  if (!res.ok) return json({ paid: false }, 404);
  const s = await res.json();
  return json({
    paid: s.payment_status === 'paid',
    order: s.client_reference_id,
    total: (s.amount_total || 0) / 100,
    name: (s.metadata && s.metadata.name) || '',
  });
}
