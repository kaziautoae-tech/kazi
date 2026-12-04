"""Builds the FJ Projects page (/projects/ and /ar/projects/) from data/projects.json.
To add a project: put the video in public/projects/v/project-N.mp4 (+ .jpg cover), add an entry to
data/projects.json, then run: python3 scripts/build_projects.py public"""
import json, os, re, sys, html
from urllib.parse import quote
ROOT = sys.argv[1] if len(sys.argv) > 1 else 'public'
DATA = json.load(open('data/projects.json', encoding='utf-8'))['projects']
DOM = 'https://kaziautotrading.com'
WA = 'https://wa.me/971582413312?text='
e = lambda s: html.escape(str(s), quote=True)
def rd(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(os.path.join(ROOT, p)), exist_ok=True)
    open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(t)
fmt = lambda x: f"{int(x):,}" if float(x).is_integer() else f"{x:,.2f}"

CSS = """<style>
body{background:#0b0b0c}
main.pjp{max-width:none;padding:0;color:#ECE7DC;background:#0b0b0c;font-family:Archivo,system-ui,sans-serif}
.pjp .in{max-width:1240px;margin:0 auto;padding:0 max(5vw,16px)}
.pjp .crumbs{padding:14px 0 0;color:#8d877b}.pjp .crumbs a{color:#cfc9bc}
.pj-hero{position:relative;min-height:min(86vh,760px);display:flex;align-items:flex-end;overflow:hidden;margin-top:10px}
.pj-hero video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(1.15) contrast(1.05)}
.pj-hero:before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(11,11,12,.25) 0%,rgba(11,11,12,.35) 40%,#0b0b0c 96%),radial-gradient(ellipse at 20% 100%,rgba(215,25,32,.45),transparent 60%)}
.pj-hero .in{position:relative;z-index:2;width:100%;padding-bottom:clamp(28px,6vw,72px)}
.pj-ey{display:inline-flex;align-items:center;gap:10px;font:800 13px Montserrat,sans-serif;letter-spacing:.2em;text-transform:uppercase;color:#F2B705}
.pj-ey i{width:10px;height:10px;border-radius:50%;background:#ff2a2a;box-shadow:0 0 12px #ff2a2a;animation:pjblink 1.2s infinite}
@keyframes pjblink{50%{opacity:.25}}
.pj-hero h1{font:900 clamp(52px,11vw,148px)/.88 Montserrat,sans-serif;letter-spacing:-.02em;text-transform:uppercase;color:#fff;margin:14px 0 16px;text-wrap:balance}
.pj-hero h1 span{color:transparent;-webkit-text-stroke:2px #F2B705}
.pj-hero p{max-width:56ch;font-size:clamp(16px,1.6vw,19px);color:#d8d2c5;margin:0}
.pj-cta{display:flex;flex-wrap:wrap;gap:12px;margin-top:24px}
.pj-cta a{display:inline-flex;align-items:center;min-height:50px;padding:0 24px;border-radius:999px;font:800 14px Montserrat,sans-serif;letter-spacing:.08em;text-transform:uppercase;text-decoration:none}
.pj-cta .a{background:#F2B705;color:#121110}.pj-cta .b{border:2px solid #fff;color:#fff}
.pj-stats{display:flex;flex-wrap:wrap;gap:clamp(18px,4vw,48px);margin-top:30px;font:600 13px 'JetBrains Mono',monospace;color:#9d968a;text-transform:uppercase;letter-spacing:.08em}
.pj-stats b{display:block;font:900 clamp(26px,3.4vw,40px) Montserrat,sans-serif;color:#fff;letter-spacing:0}
.pj-tick{background:linear-gradient(90deg,#d71920,#ff6a00);color:#fff;overflow:hidden;white-space:nowrap;transform:rotate(-1.2deg);margin:8px -2% 0;padding:12px 0;box-shadow:0 10px 40px rgba(215,25,32,.35)}
.pj-tick div{display:inline-block;font:900 clamp(16px,2vw,22px) Montserrat,sans-serif;letter-spacing:.12em;text-transform:uppercase;animation:pjmove 28s linear infinite}
@keyframes pjmove{to{transform:translateX(-50%)}}
.pj-list{padding:clamp(40px,7vw,90px) 0 20px}
.pj{position:relative;display:grid;grid-template-columns:minmax(0,400px) minmax(0,1fr);gap:clamp(22px,4vw,60px);align-items:start;margin:0 0 clamp(50px,8vw,110px);scroll-margin-top:90px}
.pj .big{position:absolute;top:-.32em;right:0;font:900 clamp(120px,20vw,280px)/1 Montserrat,sans-serif;color:transparent;-webkit-text-stroke:1.5px rgba(242,183,5,.22);pointer-events:none;z-index:0}
[dir=rtl] .pj .big{right:auto;left:0}
.pj .phone{position:relative;z-index:1;border-radius:26px;padding:8px;background:#1b1a18;box-shadow:0 0 0 1px #2c2a26,0 30px 80px rgba(215,25,32,.28)}
.pj video{width:100%;aspect-ratio:9/16;object-fit:cover;border-radius:20px;background:#000;display:block}
.pj .sheet{position:relative;z-index:1}
.pj .tag{display:inline-block;background:linear-gradient(90deg,#d71920,#ff6a00);color:#fff;font:900 12px Montserrat,sans-serif;letter-spacing:.18em;padding:8px 14px;border-radius:999px}
.pj h2{font:900 clamp(28px,4vw,48px)/1.02 Montserrat,sans-serif;text-transform:uppercase;color:#fff;margin:16px 0 12px;text-wrap:balance}
.pj .intro{color:#bdb6a8;margin:0 0 24px;max-width:60ch;font-size:16.5px}
.pj .sh{display:flex;justify-content:space-between;gap:12px;font:700 12px 'JetBrains Mono',monospace;letter-spacing:.14em;text-transform:uppercase;color:#F2B705;border-bottom:1px solid #2c2a26;padding-bottom:10px}
.pj ol{list-style:none;margin:0;padding:0;counter-reset:m}
.pj li{counter-increment:m;display:grid;grid-template-columns:34px minmax(0,1fr) auto;gap:10px 14px;align-items:baseline;padding:13px 0;border-bottom:1px solid #22211e}
.pj li:before{content:counter(m,decimal-leading-zero);font:700 13px 'JetBrains Mono',monospace;color:#ff6a00}
.pj li .n{color:#F4EFE4;font-size:16px}.pj li .n a{color:inherit;text-decoration-color:#F2B705;text-underline-offset:3px}
.pj li .c{font:600 13px 'JetBrains Mono',monospace;color:#9d968a;text-align:end;white-space:nowrap}
.pj li .c b{color:#fff;font-weight:700}
.pj .tot{display:flex;justify-content:space-between;align-items:center;margin-top:16px;padding:16px 18px;border-radius:12px;background:#171614;border:1px solid #2c2a26;font:800 15px Montserrat,sans-serif;text-transform:uppercase;letter-spacing:.06em}
.pj .tot b{font-size:clamp(20px,2.4vw,28px);color:#F2B705;white-space:nowrap}
.pj .note{font-size:13px;color:#8d877b;margin:12px 0 0}
.pj .btns{display:flex;flex-wrap:wrap;gap:12px;margin-top:22px}
.pj .btns a{display:inline-flex;align-items:center;min-height:50px;padding:0 22px;border-radius:999px;font:800 14px Montserrat,sans-serif;letter-spacing:.08em;text-transform:uppercase;text-decoration:none}
.pj .wa{background:#25D366;color:#0b0b0c}.pj .sp{border:2px solid #F2B705;color:#F2B705}
.pj-next{margin:0 0 70px;border-radius:24px;padding:clamp(28px,6vw,64px);background:radial-gradient(ellipse at 80% 0%,rgba(255,106,0,.35),transparent 60%),#151412;border:1px solid #2c2a26;text-align:center}
.pj-next h2{font:900 clamp(32px,6vw,72px)/.95 Montserrat,sans-serif;text-transform:uppercase;color:#fff;margin:10px 0 14px}
.pj-next h2 span{color:#F2B705}
.pj-next p{color:#bdb6a8;margin:0 auto 22px;max-width:52ch}
.pj-next a{display:inline-flex;align-items:center;min-height:54px;padding:0 30px;border-radius:999px;background:#25D366;color:#0b0b0c;font:800 15px Montserrat,sans-serif;letter-spacing:.08em;text-transform:uppercase;text-decoration:none}
@media(max-width:760px){.pj{grid-template-columns:minmax(0,1fr)}.pj .phone{max-width:360px;margin:0 auto}.pj .big{top:-.2em}.pj-hero{min-height:78vh}.pj li{grid-template-columns:28px minmax(0,1fr)}.pj li .c{grid-column:2;text-align:start}}
@media(prefers-reduced-motion:reduce){.pj-tick div,.pj-ey i{animation:none}}
</style>"""

def page(ar):
    pre = '/ar' if ar else ''
    tpl = rd(('ar/' if ar else '') + 'shop/fj-cruiser-tail-lights/index.html')
    head_end = tpl.index('<main')
    foot = tpl[tpl.index('</main>'):]
    title = 'مشاريع إف جي كروزر: التعديلات والتكلفة | FJ ZONE دبي' if ar else 'FJ Cruiser Projects: Builds, Mods & Costs | FJ ZONE Dubai'
    desc = ('شاهد مشاريع إف جي كروزر من FJ ZONE في دبي: فيديو لكل سيارة مع قائمة التعديلات المركّبة وسعر القطع والتركيب.' if ar else
            'Real FJ Cruiser builds from FJ ZONE by Kazi Auto in Dubai: a video of every car with the full list of mods installed, part prices and installation cost.')
    url = f'{DOM}{pre}/projects/'
    s = tpl[:head_end]
    s = re.sub(r'<title>.*?</title>', lambda m: f'<title>{e(title)}</title>', s, count=1)
    for prop in ['name="description"', 'property="og:description"']:
        s = re.sub(r'(<meta ' + prop + r' content=")[^"]*', lambda m: m.group(1) + e(desc), s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + e(title), s, count=1)
    s = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda m: m.group(1) + DOM + DATA[-1]['poster'], s, count=1)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, s, count=1)
    s = re.sub(r'<link rel="alternate" hreflang[^>]*>', '', s)
    s = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="alternate" hreflang="en" href="{DOM}/projects/"><link rel="alternate" hreflang="ar" href="{DOM}/ar/projects/"><link rel="canonical" href="{url}">', s, count=1)
    s = s.replace('</head>', CSS + '\n</head>', 1)
    # structured data
    vids = [{"@type": "VideoObject", "name": (p['title_ar'] if ar else p['title']), "description": (p['intro_ar'] if ar else p['intro']),
             "thumbnailUrl": DOM + p['poster'], "contentUrl": DOM + p['video'], "uploadDate": p['date']} for p in DATA]
    ld = {"@context": "https://schema.org", "@graph": [{"@type": "CollectionPage", "name": title, "url": url, "description": desc, "inLanguage": "ar" if ar else "en"}] + vids}
    s = re.sub(r'(<script type="application/ld\+json">.*?</script>\s*)+', lambda m: '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>\n', s, count=1, flags=re.S)
    # language button
    s = re.sub(r'(<a class="lang-btn" href=")[^"]*', lambda m: m.group(1) + ('/projects/' if ar else '/ar/projects/'), s)
    s = s.replace('class="on" href="' + pre + '/shop/fj-cruiser-tail-lights/"', 'class="" href="' + pre + '/shop/fj-cruiser-tail-lights/"')

    secs = []
    def money(x):
        if x is None: return '—'
        if x == 'none': return 'لا يحتاج' if ar else 'Not needed'
        if x == 0: return 'مشمول' if ar else 'Included'
        return f'{fmt(x)} درهم' if ar else f'AED {fmt(x)}'
    nmods = sum(len(p['mods']) for p in DATA)
    for p in reversed(DATA):
        n = p['n']; t = p['title_ar'] if ar else p['title']
        rows = ''; ptot = itot = 0; missing = False
        for m in p['mods']:
            name = e(m['ar'] if ar else m['en'])
            if m.get('link'):
                lk = m['link'] if m['link'].startswith('/headlights') else pre + m['link']
                name = f'<a href="{lk}">{name}</a>'
            if m.get('part') is None or m.get('install') is None: missing = True
            ptot += m.get('part') or 0; itot += (m.get('install') if isinstance(m.get('install'), (int, float)) else 0)
            pl, il = ('القطعة', 'التركيب') if ar else ('Part', 'Install')
            rows += f'<li><span class="n">{name}</span><span class="c">{pl} <b>{money(m.get("part"))}</b> · {il} <b>{money(m.get("install"))}</b></span></li>'
        tot = ptot + itot
        totrow = f'<div class="tot"><span>{"إجمالي المشروع" if ar else "Build total"}</span><b>{money(tot)}</b></div>' if tot and not missing else ''
        note = ('الأسعار تقريبية وقد تختلف حسب السيارة. اسألنا على واتساب عن عرض لسيارتك.' if ar else
                'Prices are a guide and can change with your car. Ask us on WhatsApp for a quote for your FJ.')
        wa = (f'مرحبًا FJ ZONE، أريد مثل المشروع {n} لسيارتي الإف جي' if ar else f"Hi FJ ZONE, I want a build like Project {n} for my FJ Cruiser")
        sh = (f'<span>ورقة المشروع</span><span>{len(p["mods"])} تعديلات</span>' if ar else f'<span>Build sheet</span><span>{len(p["mods"])} mods</span>')
        secs.append(f'''<article class="pj" id="{p['slug']}"><div class="big" aria-hidden="true">{n:02d}</div>
<div class="phone"><video src="{p['video']}" poster="{p['poster']}" controls playsinline muted loop preload="metadata"></video></div>
<div class="sheet"><span class="tag">{'المشروع' if ar else 'PROJECT'} {n:02d}</span><h2>{e(t)}</h2><p class="intro">{e(p['intro_ar'] if ar else p['intro'])}</p>
<div class="sh">{sh}</div><ol>{rows}</ol>{totrow}
<p class="note">{note}</p>
<div class="btns"><a class="wa" href="{WA}{quote(wa)}" rel="noopener">{'أريد هذا المشروع' if ar else 'Get this build'}</a><a class="sp" href="{pre}/#shop">{'تسوّق القطع' if ar else 'Shop the parts'}</a></div>
</div></article>''')
    last = DATA[-1]
    tick_t = ('سيارات حقيقية ✦ تعديلات حقيقية ✦ أسعار حقيقية ✦ ديرة، دبي ✦ ' if ar else 'Real cars ✦ Real mods ✦ Real prices ✦ Built in Deira, Dubai ✦ ')
    tick = f'<div class="pj-tick" aria-hidden="true"><div>{tick_t*8}</div></div>'
    nxt = len(DATA) + 1
    wa_new = 'مرحبًا FJ ZONE، أريد تعديل سيارتي الإف جي' if ar else "Hi FJ ZONE, I want to build my FJ Cruiser"
    if ar:
        crumbs = '<div class="crumbs"><a href="/ar/">الرئيسية</a> ‹ مشاريع إف جي كروزر</div>'
        hero = f'''<section class="pj-hero"><video src="{last['video']}" poster="{last['poster']}" autoplay muted loop playsinline aria-hidden="true"></video><div class="in"><div class="pj-ey"><i></i>ملفات مشاريع FJ ZONE</div><h1>مشاريع <span>إف جي</span></h1><p>سيارات حقيقية عدّلناها في محلنا في ديرة. شاهد كل مشروع، وكل تعديل ركّبناه، وكم كلّفت القطع والتركيب.</p><div class="pj-cta"><a class="a" href="#{last['slug']}">شاهد المشروع {last['n']:02d}</a><a class="b" href="{WA}{quote(wa_new)}" rel="noopener">ابدأ مشروعك</a></div><div class="pj-stats"><div><b>{len(DATA):02d}</b>مشاريع</div><div><b>{nmods}</b>تعديلات</div><div><b>ديرة</b>دبي</div></div></div></section>'''
        nx = f'<section class="pj-next"><div class="pj-ey"><i></i>المشروع التالي</div><h2>سيارتك ممكن تكون <span>المشروع {nxt:02d}</span></h2><p>أرسل لنا صورة سيارتك والتعديلات اللي تحبها، ونرسل لك عرض سعر للقطع والتركيب.</p><a href="{WA}{quote(wa_new)}" rel="noopener">ابدأ على واتساب</a></section>'
    else:
        crumbs = '<div class="crumbs"><a href="/">Home</a> › FJ Cruiser Projects</div>'
        hero = f'''<section class="pj-hero"><video src="{last['video']}" poster="{last['poster']}" autoplay muted loop playsinline aria-hidden="true"></video><div class="in"><div class="pj-ey"><i></i>FJ ZONE build files</div><h1>The FJ <span>Builds</span></h1><p>Real FJ Cruisers we built at our Deira shop. Watch every project, see every mod we fitted, and what the parts and installation cost.</p><div class="pj-cta"><a class="a" href="#{last['slug']}">Watch Project {last['n']:02d}</a><a class="b" href="{WA}{quote(wa_new)}" rel="noopener">Start your build</a></div><div class="pj-stats"><div><b>{len(DATA):02d}</b>Projects</div><div><b>{nmods}</b>Mods fitted</div><div><b>Deira</b>Dubai</div></div></div></section>'''
        nx = f'<section class="pj-next"><div class="pj-ey"><i></i>Next up</div><h2>Your FJ could be <span>Project {nxt:02d}</span></h2><p>Send us a photo of your FJ and the mods you want. We will reply with a price for the parts and installation.</p><a href="{WA}{quote(wa_new)}" rel="noopener">Start on WhatsApp</a></section>'
    body = f'<main class="pjp">\n<div class="in">{crumbs}</div>\n{hero}\n{tick}\n<div class="in"><div class="pj-list">' + '\n'.join(secs) + f'</div>\n{nx}\n</div>\n'
    wr(('ar/' if ar else '') + 'projects/index.html', s + body + foot)

page(False); page(True)
print('projects', len(DATA))
