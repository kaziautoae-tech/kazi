"""Builds public/google-products.xml (Google Merchant feed) from the product pages.
Runs automatically on every Cloudflare deploy (see wrangler.jsonc). Manual: python3 scripts/build_feed.py public"""
import json,os,re,html,sys
from xml.sax.saxutils import escape
os.chdir(sys.argv[1] if len(sys.argv)>1 else "public")
items=[];skipped_noimg=0;skipped_noprice=0

# Google needs product images of at least 500x500 px (from 31 Jan 2027). For our own photos that are smaller,
# the feed uses a copy in /gfeed/ padded onto a white square (upscaled first if the photo is tiny).
# The website keeps using the original photos.
def feed_img(u):
    pre='https://kaziautotrading.com/'
    # Photos hosted on Amazon: ask Amazon's image server for an 800x800 square copy (white padding, no cropping)
    m=re.match(r'(https://m\.media-amazon\.com/images/I/[^./]+)(?:\.[^/]*)?\.(jpg|jpeg|png)$',u.split('?')[0],re.I)
    if m: return m.group(1)+'._SS800_.jpg'
    if not u.startswith(pre): return u
    src=u[len(pre):].split('?')[0]
    dst='gfeed/'+src.replace('/','-').rsplit('.',1)[0]+'.jpg'
    if os.path.exists(dst): return pre+dst
    try:
        from PIL import Image
        im=Image.open(src); w,h=im.size
        if w>=500 and h>=500: return u
        im=im.convert('RGB'); m=max(w,h)
        if m<500: im=im.resize((round(w*500/m),round(h*500/m)),Image.LANCZOS); w,h=im.size
        side=max(500,w,h); c=Image.new('RGB',(side,side),'white'); c.paste(im,((side-w)//2,(side-h)//2))
        os.makedirs('gfeed',exist_ok=True); c.save(dst,quality=90); return pre+dst
    except Exception: return u
for sl in sorted(os.listdir('products')):
    f=f'products/{sl}/index.html'
    if not os.path.exists(f): continue
    t=open(f,encoding='utf-8').read()
    prod=None
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>',t,re.S):
        try: j=json.loads(m.group(1))
        except Exception: continue
        for o in j.get('@graph',[j]):
            if o.get('@type')=='Product': prod=o
    if not prod: continue
    off=prod.get('offers') or {}
    if isinstance(off,list): off=off[0]
    price=off.get('price') or off.get('lowPrice')
    if not price or float(price)<=0: skipped_noprice+=1; continue
    imgs=[i if isinstance(i,str) else i.get('url') for i in (prod.get('image') or [])]
    imgs=[i for i in imgs if i and not re.search(r'logo-|truck-',i)]
    if not imgs: skipped_noimg+=1; continue
    imgs=[feed_img(i) for i in imgs]
    av='out_of_stock' if 'OutOfStock' in off.get('availability','') else 'in_stock'
    brand=prod.get('brand'); brand=brand.get('name') if isinstance(brand,dict) else (brand or 'FJ ZONE')
    desc=re.sub(r'\s+',' ',html.unescape(prod.get('description') or prod['name'])).strip()
    hl=[]
    # Screens / car electronics: Google asks for more detail. Add facts taken from the page itself
    # (screen size and fitment from the title, RAM/storage/CarPlay from "Available options") - nothing invented.
    if 'Screens' in prod.get('category','') or 'Electronics' in prod.get('category',''):
        nm=html.unescape(prod['name'])
        size=re.search(r'(\d{1,2}(?:\.\d{1,2})?)\s*(?:"|”|\'\'|-?\s*inch)',nm,re.I)
        yrs=re.search(r'\b((?:19|20)\d{2})\s*[-–]\s*((?:19|20)?\d{2})\b',nm)
        om=re.search(r'<h3>Available options</h3><ul>(.*?)</ul>',t,re.S)
        opts=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',o))).strip() for o in re.findall(r'<li>(.*?)</li>',om.group(1),re.S)] if om else []
        def tidy(o):
            if o.isupper(): o=o[:1]+o[1:].lower()
            for a,b in [(r'(\d)\s*gb\b',r'\1GB'),(r'\bram\b','RAM'),(r'\bcarplay\b','CarPlay'),(r'\bandroid auto\b','Android Auto'),(r'\bandroid\b','Android')]: o=re.sub(a,b,o,flags=re.I)
            return o
        opts=[tidy(o) for o in opts if o][:8]
        bits=[]
        if size: bits.append(f'Screen size: {size.group(1)} inch.'); hl.append(f'{size.group(1)} inch touch screen')
        if yrs: bits.append(f'Fits model years {yrs.group(1)}-{yrs.group(2)}.')
        if opts: bits.append('Available options: '+'; '.join(opts)+'.'); hl+=opts
        if 'Kazi Auto, Naif' not in desc: bits.append('Supplied and installed at Kazi Auto, Naif, Deira, Dubai. Message us on WhatsApp to confirm it fits your car.')
        hl.append('Installation available at Kazi Auto, Deira, Dubai')
        desc=desc.rstrip(' ,;')
        if desc[-1:] not in '.!?': desc+='.'
        desc=desc+' '+' '.join(bits)
    desc=desc[:4900]
    items.append(dict(slug=sl,id=(prod.get('sku') or sl)[:50],title=(lambda s:(s if len(s)<=150 else s[:150][:s[:150].rfind(' ')]))(html.unescape(prod['name'])),desc=desc,link=prod['url'],img=imgs[0],extra=imgs[1:10],price=f"{float(price):.2f} AED",av=av,brand=brand,ptype=prod.get('category',''),hl=[h[:150] for h in hl][:10]))
out=['<?xml version="1.0" encoding="UTF-8"?>','<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">','<channel>','<title>FJ ZONE by Kazi Auto</title>','<link>https://kaziautotrading.com/</link>','<description>FJ ZONE product feed for Google Merchant Center</description>']
seen=set()
for it in items:
    if it['id'] in seen: it['id']=(it['id']+'-'+it['link'].rstrip('/').split('/')[-1])[:50]
    seen.add(it['id'])
    e=lambda s:escape(str(s))
    out.append('<item>')
    out+= [f'<g:id>{e(it["id"])}</g:id>',f'<g:title>{e(it["title"])}</g:title>',f'<g:description>{e(it["desc"])}</g:description>',f'<g:link>{e(it["link"])}</g:link>',f'<g:image_link>{e(it["img"])}</g:image_link>']
    out+=[f'<g:additional_image_link>{e(x)}</g:additional_image_link>' for x in it['extra']]
    out+=[f'<g:price>{it["price"]}</g:price>',f'<g:availability>{it["av"]}</g:availability>','<g:condition>new</g:condition>',f'<g:brand>{e(it["brand"])}</g:brand>',f'<g:product_type>{e(it["ptype"])}</g:product_type>','<g:identifier_exists>no</g:identifier_exists>',
          '<g:shipping><g:country>AE</g:country><g:price>0.00 AED</g:price></g:shipping>' if float(it['price'].split()[0])>=500 else '<g:shipping><g:country>AE</g:country><g:price>30.00 AED</g:price></g:shipping>']
    out+=[f'<g:product_highlight>{e(h)}</g:product_highlight>' for h in it['hl']]
    out.append('</item>')
out+=['</channel>','</rss>']
open('google-products.xml','w',encoding='utf-8').write('\n'.join(out)+'\n')
print('items',len(items),'no image',skipped_noimg,'no price',skipped_noprice)

# ---- Arabic feed (google-products-ar.xml): same products, IDs, prices, stock and images; Arabic title/description; links to /ar/ pages
ar_out=['<?xml version="1.0" encoding="UTF-8"?>','<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">','<channel>','<title>FJ ZONE من كازي أوتو</title>','<link>https://kaziautotrading.com/ar/</link>','<description>موجز منتجات FJ ZONE باللغة العربية</description>']
ar_n=0; ar_skip=0
for it in items:
    f=f'ar/products/{it["slug"]}/index.html'
    if not os.path.exists(f): ar_skip+=1; continue
    t=open(f,encoding='utf-8').read(); ap=None
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>',t,re.S):
        try: j=json.loads(m.group(1))
        except Exception: continue
        for o in j.get('@graph',[j]):
            if o.get('@type')=='Product': ap=o
    if not ap or not re.search(r'[\u0600-\u06FF]',ap.get('name','')): ar_skip+=1; continue
    title=html.unescape(ap['name'])
    if len(title)>150: title=title[:150]; title=title[:title.rfind(' ')]
    desc=re.sub(r'\s+',' ',html.unescape(ap.get('description') or ap['name'])).strip()[:4900]
    e=lambda s:escape(str(s))
    ar_out.append('<item>')
    ar_out+=[f'<g:id>{e(it["id"])}</g:id>',f'<g:title>{e(title)}</g:title>',f'<g:description>{e(desc)}</g:description>',f'<g:link>https://kaziautotrading.com/ar/products/{it["slug"]}/</g:link>',f'<g:image_link>{e(it["img"])}</g:image_link>']
    ar_out+=[f'<g:additional_image_link>{e(x)}</g:additional_image_link>' for x in it['extra']]
    ar_out+=[f'<g:price>{it["price"]}</g:price>',f'<g:availability>{it["av"]}</g:availability>','<g:condition>new</g:condition>',f'<g:brand>{e(it["brand"])}</g:brand>',f'<g:product_type>{e(ap.get("category") or it["ptype"])}</g:product_type>','<g:identifier_exists>no</g:identifier_exists>',
          '<g:shipping><g:country>AE</g:country><g:price>0.00 AED</g:price></g:shipping>' if float(it['price'].split()[0])>=500 else '<g:shipping><g:country>AE</g:country><g:price>30.00 AED</g:price></g:shipping>']
    ar_out.append('</item>'); ar_n+=1
ar_out+=['</channel>','</rss>']
open('google-products-ar.xml','w',encoding='utf-8').write('\n'.join(ar_out)+'\n')
print('arabic items',ar_n,'skipped',ar_skip)
