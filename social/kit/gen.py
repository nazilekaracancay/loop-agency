"""Generate the week's slides as standalone HTML, then render PNGs with Playwright."""
import os, re, sys, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from kit import HEAD, TAIL, LIME, BG, PAPER

OUT = "/home/claude/render/html"
PNG = "/home/claude/render/png"
os.makedirs(OUT, exist_ok=True); os.makedirs(PNG, exist_ok=True)

CSS = """<style>
.wrap{position:absolute;inset:0;padding:80px 88px 0;display:flex;flex-direction:column}
.hdr{display:flex;justify-content:space-between;font-family:'JetBrains Mono',monospace;font-size:20px;letter-spacing:1px;color:#8A877F}
.ttl{margin:44px 0 0;font-weight:600;letter-spacing:-3px;line-height:.98}
.sub{font-family:'JetBrains Mono',monospace;font-size:20px;letter-spacing:1px;color:#C8FF00;margin-top:22px}
.lede{font-size:34px;line-height:1.38;color:#B9B5AD;margin:0}
.lede b{color:#EDEAE4;font-weight:500}
.ft{position:absolute;left:88px;right:88px;top:1230px;border-top:1px solid #2A2A2A;padding-top:22px;display:flex;justify-content:space-between;font-family:'JetBrains Mono',monospace;font-size:18px;color:#8A877F}
.ft .r{color:#C8FF00}
.card{background:#161616;border:1px solid #2E2E2E;border-radius:14px}
.mono{font-family:'JetBrains Mono',monospace}
.lime{color:#C8FF00}
.row{display:flex;gap:36px;align-items:center}
.tile{width:240px;height:170px;flex-shrink:0;padding:24px;display:flex;flex-direction:column;justify-content:center;gap:12px}
.rt{font-size:38px;font-weight:600;letter-spacing:-1px;margin:0}
.rd{font-size:25px;line-height:1.35;color:#B9B5AD;margin:8px 0 0}
.step{display:flex;align-items:center;gap:22px;padding:22px 26px}
.num{font-family:'JetBrains Mono',monospace;font-size:20px;color:#8A877F;width:34px}
.sname{font-size:30px;font-weight:600;letter-spacing:-.5px}
.sdesc{font-size:21px;color:#B9B5AD;margin-top:4px;line-height:1.3}
.role{margin-left:auto;font-family:'JetBrains Mono',monospace;font-size:15px;padding:7px 11px;border-radius:6px;border:1px solid #3A3A3A;color:#B9B5AD;white-space:nowrap}
.role.you{background:#C8FF00;color:#0E0E0E;border-color:#C8FF00}
.limecard{background:#C8FF00;color:#0E0E0E;border-color:#C8FF00}
.limecard .sdesc,.limecard .num{color:#2A3300}
.vline{width:2px;height:22px;background:#3A3A3A;margin-left:43px}
.paper{background:#F4F2EE;border-radius:14px;color:#1A1A1A}
.bar{height:16px;border-radius:4px}
.pill{display:inline-block;font-family:'JetBrains Mono',monospace;font-size:16px;padding:8px 12px;border-radius:6px}
.btn{font-family:'JetBrains Mono',monospace;font-size:20px;padding:16px 24px;border-radius:10px}
</style>"""


def page(series, pg, inner, foot_r="KAYDIR →", lang="tr", foot_l=""):
    return (HEAD.replace("{lang}", lang) + CSS +
            f'<div class="wrap"><div class="hdr"><span>{series}</span><span>{pg}</span></div>{inner}</div>'
            f'<div class="ft"><span>{foot_l}</span><span class="r">{foot_r}</span></div>' + TAIL)


def ttl(html, size=84, mt=44):
    return f'<h1 class="ttl" style="font-size:{size}px;margin-top:{mt}px;letter-spacing:{-size/45:.1f}px">{html}</h1>'


def steps(items, gap_line=True):
    """items: (num, name, desc, role, kind) kind in '', 'lime', 'dashed'"""
    out = []
    for i, (n, name, desc, role, kind) in enumerate(items):
        cls = "card step" + (" limecard" if kind == "lime" else "")
        st = "border-style:dashed;background:transparent" if kind == "dashed" else ""
        rcls = "role you" if role.startswith(("SEN", "YOU")) else "role"
        if kind == "lime":
            rcls = "role" ; rstyle = "background:#0E0E0E;color:#C8FF00;border-color:#0E0E0E"
        else:
            rstyle = ""
        out.append(f'<div class="{cls}" style="{st}"><span class="num">{n}</span><div><div class="sname">{name}</div>'
                   + (f'<div class="sdesc">{desc}</div>' if desc else "") +
                   f'</div><span class="{rcls}" style="{rstyle}">{role}</span></div>')
        if gap_line and i < len(items) - 1:
            out.append('<div class="vline"></div>')
    return '<div style="display:flex;flex-direction:column">' + "".join(out) + "</div>"


def rows(items):
    """items: (tile_html, title, desc)"""
    return ('<div style="display:flex;flex-direction:column;gap:26px">' +
            "".join(f'<div class="row"><div class="card tile">{t}</div><div><p class="rt">{a}</p><p class="rd">{b}</p></div></div>'
                    for t, a, b in items) + "</div>")


def chk(c=LIME, s=22):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12l5 5L20 6"/></svg>'


def xx(c="#6B6B6B", s=22):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>'


def arrow_right(w=60, c="#6B6B6B"):
    return f'<svg width="{w}" height="20" viewBox="0 0 {w} 20" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M2 10H{w-4}M{w-12} 3l8 7-8 7"/></svg>'


def arrow_down(h=40, c="#6B6B6B"):
    return f'<svg width="20" height="{h}" viewBox="0 0 20 {h}" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2V{h-4}M3 {h-12}l7 8 7-8"/></svg>'


def store(w=420, h=560, accent_btn=True):
    """Light storefront wireframe (flow layout)."""
    tw = (w - 40 - 14) // 2
    return (f'<div class="paper" style="width:{w}px;height:{h}px;padding:18px;display:flex;flex-direction:column;gap:14px;flex-shrink:0">'
            '<div style="display:flex;gap:8px"><i style="width:10px;height:10px;border-radius:5px;background:#CFCAC0"></i><i style="width:10px;height:10px;border-radius:5px;background:#CFCAC0"></i><i style="width:10px;height:10px;border-radius:5px;background:#CFCAC0"></i></div>'
            '<div style="background:#fff;border-radius:6px;height:34px;display:flex;align-items:center;padding:0 14px;justify-content:space-between"><i style="width:70px;height:9px;background:#1A1A1A;border-radius:2px"></i><span style="display:flex;gap:8px"><i style="width:30px;height:6px;background:#CFCAC0"></i><i style="width:30px;height:6px;background:#CFCAC0"></i></span></div>'
            f'<div style="background:#fff;border-radius:8px;flex:1.1;padding:24px;display:flex;flex-direction:column;justify-content:space-between"><div><i style="display:block;width:70%;height:18px;background:#1A1A1A;border-radius:3px"></i><i style="display:block;width:48%;height:18px;background:#1A1A1A;border-radius:3px;margin-top:10px"></i></div><i style="width:120px;height:34px;border-radius:17px;background:{LIME if accent_btn else "#1A1A1A"}"></i></div>'
            f'<div style="flex:1;display:grid;grid-template-columns:{tw}px {tw}px;gap:14px"><i style="background:#E2DED6;border-radius:8px"></i><i style="background:#E2DED6;border-radius:8px"></i></div>'
            '</div>')


def admin(w=420, fields=(("Başlık", "Hikâyemiz"), ("Görsel", ""), ("Metin", "")), btn="KAYDET"):
    f = "".join(
        f'<div style="margin-top:14px"><div class="mono" style="font-size:13px;color:#6B6B6B">{k}</div>'
        f'<div style="margin-top:6px;height:{60 if k in ("Metin","Body","Görsel","Image") else 40}px;background:#fff;border:1px solid #D9D4CA;border-radius:6px;padding:10px 12px;font-size:17px;color:#1A1A1A">{v}</div></div>'
        for k, v in fields)
    return (f'<div class="paper" style="width:{w}px;padding:22px;flex-shrink:0">'
            '<div style="display:flex;justify-content:space-between;align-items:center"><span class="mono" style="font-size:14px;color:#6B6B6B">SHOPIFY ADMIN</span>'
            '<i style="width:46px;height:8px;background:#CFCAC0;border-radius:2px"></i></div>' + f +
            f'<div style="margin-top:18px;display:flex;justify-content:flex-end"><span class="pill" style="background:{LIME};color:#0E0E0E">{btn}</span></div></div>')


def closing(q, note, follow="TAKİP ET @ECOM.NAZ", save="KAYDET"):
    return (f'<div style="margin-top:auto;margin-bottom:170px">{ttl(q, 92, 0)}<p class="lede" style="margin-top:36px;max-width:820px">{note}</p>'
            f'<div style="display:flex;gap:16px;margin-top:56px"><span class="btn" style="border:1px solid #3A3A3A;color:#EDEAE4">{save}</span>'
            f'<span class="btn" style="background:{LIME};color:#0E0E0E">{follow}</span></div></div>')


SL = {}  # name -> html

# ============ MONDAY (IG remaining 2,4,5) ============
S = "SHOPIFY × AI / 01"
SL["mon_ig_2"] = page(S, "02 / 06",
    ttl('6 ay önce sorduk:<br><span class="lime">AI premium temayı</span> gereksiz kılar mı?', 80) +
    '<div style="display:flex;align-items:center;gap:40px;margin-top:80px">'
    '<div style="text-align:center"><div class="card" style="width:300px;height:380px;padding:22px;display:flex;flex-direction:column;gap:12px">'
    '<div class="mono" style="font-size:15px;color:#8A877F">PREMIUM TEMA</div>'
    '<i style="flex:1;background:#232323;border-radius:8px"></i><i style="height:60px;background:#232323;border-radius:8px"></i><i style="height:60px;background:#232323;border-radius:8px"></i>'
    '<div class="mono" style="font-size:14px;color:#8A877F">hazır yapı · sınırlı esneklik</div></div></div>'
    + arrow_right(90, LIME) +
    '<div>' + store(340, 380) + '<div class="mono" style="font-size:14px;color:#8A877F;margin-top:12px">özel yapı · marka kuralları</div></div></div>'
    '<p class="lede" style="margin-top:60px">Lüks bir mücevher markasının mağazasını <b>sıfırdan yeniden kurduk.</b> Cevap: tema pahalı kısım değil artık.</p>')

SL["mon_ig_4"] = page(S, "04 / 06",
    ttl('Süreç böyle işliyor.', 84) +
    '<div class="sub">CLAUDE CODE İLE MAĞAZA KURULUMU</div>'
    '<div style="margin-top:56px">' + steps([
        ("01", "Bağla", "Mağaza, tema ve proje hafızası", "SEN", ""),
        ("02", "Kur", "Tasarım sistemi, bölümler, şablonlar", "AI · SENİN KURALLARIN", ""),
        ("03", "Kontrol et", "Mobil, hız, erişilebilirlik, içerik", "AI · SENİN LİSTEN", ""),
        ("04", "Onayla", "Yayına neyin çıkacağına sen karar verirsin", "SEN", "lime"),
    ]) + '</div>'
    '<div class="card" style="margin-top:28px;border-style:dashed;background:transparent;padding:20px 26px;display:flex;justify-content:space-between">'
    '<span class="mono" style="font-size:18px;color:#B9B5AD">PROJE HAFIZASI · HER ADIMDA</span><span class="mono lime" style="font-size:18px">kurallar · kararlar · notlar</span></div>'
    '<p class="lede" style="margin-top:44px">AI kuruyor. <b>Neyin kurulacağına, kontrol edileceğine ve yayına çıkacağına sen karar veriyorsun.</b></p>')

SL["mon_ig_5"] = page(S, "05 / 06",
    ttl('Premium tema hâlâ<br>mantıklı mı?', 92) +
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:70px">'
    '<div class="card" style="padding:32px"><div class="mono" style="font-size:16px;color:#8A877F">EVET, EĞER</div>'
    + "".join(f'<div style="display:flex;gap:14px;align-items:flex-start;margin-top:22px">{chk()}<span style="font-size:27px;line-height:1.3">{t}</span></div>' for t in
              ["Hızlı açılış lazım", "Ekipte geliştirici yok", "Yapı standart bir katalog"]) +
    '</div><div class="card limecard" style="padding:32px"><div class="mono" style="font-size:16px;color:#2A3300">ÖZEL YAPI, EĞER</div>'
    + "".join(f'<div style="display:flex;gap:14px;align-items:flex-start;margin-top:22px">{chk("#0E0E0E")}<span style="font-size:27px;line-height:1.3">{t}</span></div>' for t in
              ["Marka hikâyesi ön planda", "Ekip içeriği Admin\'den yönetecek", "Süreci bilen biri yönetiyor"]) +
    '</div></div>'
    '<p class="lede" style="margin-top:56px">Tema ilk günü çözer. <b>Sonrasını süreci bilen kişi belirler.</b></p>')

# ============ TUESDAY ============
S = "MARKA KURULUMU / 02"
def dec_flow(active=None):
    labels = ["Kime", "Kahraman ürün", "Fiyat", "Güven", "İçerik", "Tema editörü"]
    out = '<div style="display:flex;flex-direction:column;gap:0">'
    for i, l in enumerate(labels):
        on = (i == 5)
        cls = "card"
        st = "padding:20px 26px;display:flex;align-items:center;gap:20px"
        if on:
            st += ";border-style:dashed;background:transparent;opacity:.55"
        elif active is None or active == i:
            st += ""
        out += f'<div class="{cls}" style="{st}"><span class="num">0{i+1}</span><span class="sname" style="font-size:28px">{l}</span>' + (
            '<span class="role" style="margin-left:auto">EN SON</span>' if on else f'<span class="role you" style="margin-left:auto">SEN KARAR VERİRSİN</span>') + '</div>'
        if i < 5:
            out += '<div class="vline" style="height:14px"></div>'
    return out + "</div>"

SL["tue_ig_1"] = page(S, "01 / 07",
    ttl('Tema editörünü açmadan önce <span class="lime">5 karar.</span>', 92) +
    '<div style="margin-top:56px">' + dec_flow() + '</div>')

def dec_slide(n, title, tile_html, body, note=None, pg=None):
    return page(S, f"0{n+1} / 07",
        f'<div class="mono lime" style="font-size:22px;margin-top:44px">KARAR 0{n}</div>' + ttl(title, 84, 18) +
        f'<div style="margin-top:60px;display:flex;justify-content:center">{tile_html}</div>'
        f'<p class="lede" style="margin-top:56px">{body}</p>' +
        (f'<div class="card" style="margin-top:28px;padding:20px 26px;font-size:24px;color:#B9B5AD;border-color:#3A3A3A"><span class="mono lime" style="font-size:16px">NOT · </span>{note}</div>' if note else ""))

persona = ('<div class="card" style="width:904px;padding:36px;display:flex;gap:30px;align-items:center">'
           '<div style="width:120px;height:120px;border-radius:60px;background:#232323;flex-shrink:0;display:flex;align-items:center;justify-content:center"><svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="#8A877F" stroke-width="1.6"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg></div>'
           '<div style="font-size:32px;line-height:1.35">“<span class="lime">[Kim]</span>, <span class="lime">[hangi an]</span> için <span class="lime">[hangi sonucu]</span> arıyor.”</div></div>')
SL["tue_ig_2"] = dec_slide(1, "Kime satıyorsun?", persona,
    "Tek cümleyle yazamıyorsan tasarım da karar veremez. <b>Renk, dil, fotoğraf: hepsi bu cümleden çıkar.</b>")

hero = ('<div style="display:flex;gap:28px;align-items:flex-end">'
        '<div class="card" style="width:150px;height:200px;opacity:.5"></div>'
        f'<div class="card" style="width:300px;height:360px;border:2px solid {LIME};display:flex;align-items:flex-end;justify-content:center;padding:20px"><span class="pill" style="background:{LIME};color:#0E0E0E">KAHRAMAN</span></div>'
        '<div class="card" style="width:150px;height:200px;opacity:.5"></div></div>')
SL["tue_ig_3"] = dec_slide(2, "Kahraman ürün hangisi?", hero,
    "Ana sayfa, reklam ve hikâye aynı ürünün etrafında döner.",
    "Sadece tek ürünlü ya da belirgin bir ana ürün etrafında kurulan niş mağazalar için. Çok ürünlü mağazada bu adım yapılmaz.")

price = ('<div class="card" style="width:904px;padding:36px">' + "".join(
    f'<div style="display:flex;align-items:center;gap:24px;margin-top:{0 if i==0 else 26}px"><span class="mono" style="width:150px;font-size:18px;color:#B9B5AD">{l}</span>'
    f'<div class="bar" style="width:{w}px;background:{c}"></div><span style="font-size:22px;color:#B9B5AD">{d}</span></div>'
    for i, (l, w, c, d) in enumerate([("GİRİŞ", 220, "#3A3A3A", "ilk alım"), ("ANA", 380, LIME, "çoğu sipariş"), ("PREMIUM", 520, "#3A3A3A", "algıyı yükseltir")])) +
    '</div>')
SL["tue_ig_4"] = dec_slide(3, "Fiyat mimarisi", price,
    "Kaç fiyat basamağı var, hangisi satacak? <b>Koleksiyon ve ürün sayfası sırası buna göre kurulur.</b>")

trust = ('<div style="display:flex;flex-direction:column;gap:18px;width:904px">' + "".join(
    f'<div class="card" style="padding:24px 28px;display:flex;align-items:center;gap:20px">{chk()}<span style="font-size:30px;font-weight:500">{t}</span><span class="mono" style="margin-left:auto;font-size:16px;color:#8A877F">{p}</span></div>'
    for t, p in [("İade politikası", "ÜRÜN SAYFASINDA"), ("Kargo süresi", "SEPETTE"), ("Garanti / sertifika", "ÖDEME ÖNCESİ")]) + "</div>")
SL["tue_ig_5"] = dec_slide(4, "Güven nerede duracak?", trust,
    "Müşteri tereddüt ettiği anda cevabı görmeli. <b>Rozet değil, doğru yerde doğru bilgi.</b>")

content = ('<div style="display:flex;gap:18px;align-items:center">' + "".join(
    f'<div class="card" style="width:170px;height:140px;padding:18px;display:flex;flex-direction:column;justify-content:space-between"><span class="mono" style="font-size:14px;color:#8A877F">{k}</span><span style="font-size:24px;font-weight:600">{v}</span></div>'
    for k, v in [("ÇEKİM", "Fotoğraf"), ("METİN", "Hikâye"), ("SOSYAL", "Kanıt")]) +
    arrow_right(50, LIME) + store(230, 300) + '</div>')
SL["tue_ig_6"] = dec_slide(5, "İçerik nereden gelecek?", content,
    "Fotoğraf, metin ve sosyal kanıt hazır değilse <b>en güzel tema bile boş görünür.</b>")

SL["tue_ig_7"] = page(S, "07 / 07",
    closing('Sen hangisini <span class="lime">atlıyorsun?</span>',
            "Bu kararları AI senin yerine vermez. Kararı sen verirsin, <b>AI uygulamayı hızlandırır.</b>"),
    foot_r="KAYDET · PAYLAŞ")

# LinkedIn Tue PDF carousel (EN), 7 pages
S2 = "BRAND BUILD / 02"
def en_dec(n, title, tile_html, body, note=None):
    return page(S2, f"0{n+1} / 07",
        f'<div class="mono lime" style="font-size:22px;margin-top:44px">DECISION 0{n}</div>' + ttl(title, 84, 18) +
        f'<div style="margin-top:60px;display:flex;justify-content:center">{tile_html}</div>'
        f'<p class="lede" style="margin-top:56px">{body}</p>' +
        (f'<div class="card" style="margin-top:28px;padding:20px 26px;font-size:24px;color:#B9B5AD;border-color:#3A3A3A"><span class="mono lime" style="font-size:16px">NOTE · </span>{note}</div>' if note else ""),
        foot_r="SWIPE →", lang="en")

def en_flow():
    labels = ["Who it's for", "Hero product", "Price architecture", "Trust", "Content", "Theme editor"]
    out = '<div style="display:flex;flex-direction:column">'
    for i, l in enumerate(labels):
        last = i == 5
        st = "padding:20px 26px;display:flex;align-items:center;gap:20px" + (";border-style:dashed;background:transparent;opacity:.55" if last else "")
        out += f'<div class="card" style="{st}"><span class="num">0{i+1}</span><span class="sname" style="font-size:28px">{l}</span>' + (
            '<span class="role" style="margin-left:auto">LAST</span>' if last else '<span class="role you" style="margin-left:auto">YOU DECIDE</span>') + '</div>'
        if i < 5: out += '<div class="vline" style="height:14px"></div>'
    return out + "</div>"

SL["tue_li_1"] = page(S2, "01 / 07", ttl('5 decisions before you open the <span class="lime">theme editor.</span>', 88) +
                      f'<div style="margin-top:56px">{en_flow()}</div>', foot_r="SWIPE →", lang="en")
persona_en = persona.replace("[Kim]", "[Who]").replace("[hangi an]", "[which moment]").replace("[hangi sonucu]", "[what outcome]").replace(", ", " needs ", 1).replace(" için ", " for ").replace(" arıyor.", ".")
persona_en = ('<div class="card" style="width:904px;padding:36px;display:flex;gap:30px;align-items:center">'
              '<div style="width:120px;height:120px;border-radius:60px;background:#232323;flex-shrink:0;display:flex;align-items:center;justify-content:center"><svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="#8A877F" stroke-width="1.6"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg></div>'
              '<div style="font-size:32px;line-height:1.35">“<span class="lime">[Who]</span> wants <span class="lime">[what outcome]</span> at <span class="lime">[which moment]</span>.”</div></div>')
SL["tue_li_2"] = en_dec(1, "Who is it for?", persona_en, "If you can't write it in one sentence, the design can't decide either. <b>Color, voice and photography all come from it.</b>")
SL["tue_li_3"] = en_dec(2, "Which is the hero product?", hero.replace("KAHRAMAN", "HERO"),
                        "Homepage, ads and story all orbit the same product.",
                        "Only for single-product stores or niche stores built around one main product. In a multi-product store, skip this one.")
SL["tue_li_4"] = en_dec(3, "Price architecture", price.replace("GİRİŞ", "ENTRY").replace("ANA", "CORE").replace("ilk alım", "first purchase").replace("çoğu sipariş", "most orders").replace("algıyı yükseltir", "lifts perception"),
                        "How many price tiers, and which one sells? <b>Collection and product page order follow from it.</b>")
SL["tue_li_5"] = en_dec(4, "Where does trust live?",
                        trust.replace("İade politikası", "Returns policy").replace("Kargo süresi", "Delivery time").replace("Garanti / sertifika", "Warranty / certificate")
                        .replace("ÜRÜN SAYFASINDA", "ON PRODUCT PAGE").replace("SEPETTE", "IN CART").replace("ÖDEME ÖNCESİ", "BEFORE CHECKOUT"),
                        "The answer should appear the moment the customer hesitates. <b>Not badges: the right fact in the right place.</b>")
SL["tue_li_6"] = en_dec(5, "Where does content come from?",
                        content.replace("ÇEKİM", "SHOOT").replace("Fotoğraf", "Photos").replace("METİN", "COPY").replace("Hikâye", "Story").replace("SOSYAL", "SOCIAL").replace("Kanıt", "Proof"),
                        "Without photos, copy and social proof, <b>even the best theme looks empty.</b>")
SL["tue_li_7"] = page(S2, "07 / 07",
    closing('Which one do <span class="lime">you skip?</span>', "AI won't make these decisions for you. You decide, <b>AI speeds up the build.</b>",
            follow="FOLLOW FOR MORE", save="SAVE"), foot_r="SHOPIFY × AI", lang="en")

# ============ WEDNESDAY ============
def two_col(left_t, left_items, right_t, right_items, mid="APPROVAL GATE"):
    li = "".join(f'<div style="display:flex;gap:12px;align-items:flex-start;margin-top:18px"><span class="mono" style="color:#8A877F;font-size:18px;margin-top:4px">→</span><span style="font-size:25px;line-height:1.3">{t}</span></div>' for t in left_items)
    ri = "".join(f'<div style="display:flex;gap:12px;align-items:flex-start;margin-top:18px">{chk("#0E0E0E")}<span style="font-size:25px;line-height:1.3">{t}</span></div>' for t in right_items)
    return ('<div style="display:flex;align-items:stretch;gap:0;margin-top:60px">'
            f'<div class="card" style="flex:1;padding:30px"><div class="mono" style="font-size:17px;color:#B9B5AD">{left_t}</div>{li}</div>'
            f'<div style="width:90px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px">{arrow_right(70, LIME)}<span class="mono" style="font-size:12px;color:#8A877F;text-align:center;line-height:1.3">{mid}</span></div>'
            f'<div class="card limecard" style="flex:1;padding:30px"><div class="mono" style="font-size:17px;color:#2A3300">{right_t}</div>{ri}</div></div>')

S = "AI OPERASYON / 03"
SL["wed_li"] = page("SHOPIFY × AI / 03", "",
    ttl('Where AI works, and where <span class="lime">a human signs off.</span>', 76) +
    '<div class="sub">AI AGENTS INSIDE A SHOPIFY BRAND</div>' +
    two_col("AI DOES", ["Pulls Shopify + Meta data daily", "Flags anomalies and drafts reports", "Drafts copy, product pages, emails", "Checks theme changes before deploy"],
            "YOU APPROVE", ["Budget and scaling moves", "Anything a customer sees", "Prices, offers, refunds", "What goes live"], mid="YOUR<br>RULES") +
    '<div class="card" style="margin-top:28px;border-style:dashed;background:transparent;padding:20px 26px"><span class="mono" style="font-size:18px;color:#B9B5AD">RULE · </span><span style="font-size:24px">Meta numbers are checked against Shopify orders before any decision.</span></div>'
    '<p class="lede" style="margin-top:40px">AI runs the process. <b>The operator who knows the process decides what it does.</b></p>',
    foot_r="SHOPIFY × AI", lang="en")

SL["wed_ig_1"] = page(S, "01 / 06",
    ttl('AI ajanlarını markaya <span class="lime">nasıl bağlıyoruz?</span>', 92) +
    '<div style="display:flex;align-items:center;justify-content:center;gap:30px;margin-top:90px">'
    + "".join(f'<div class="card" style="width:170px;height:120px;display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:600">{t}</div>' for t in ["Shopify", "Meta"]) +
    '</div><div style="display:flex;justify-content:center;margin-top:14px">' + arrow_down(50) + '</div>'
    '<div style="display:flex;justify-content:center;margin-top:14px"><div class="card" style="width:400px;padding:26px;text-align:center"><div class="mono" style="font-size:16px;color:#8A877F">AI AJANI</div><div style="font-size:30px;font-weight:600;margin-top:6px">analiz · taslak · kontrol</div></div></div>'
    '<div style="display:flex;justify-content:center;margin-top:14px">' + arrow_down(50, LIME) + '</div>'
    f'<div style="display:flex;justify-content:center;margin-top:14px"><div class="card limecard" style="width:400px;padding:26px;text-align:center"><div class="mono" style="font-size:16px;color:#2A3300">SEN</div><div style="font-size:30px;font-weight:600;margin-top:6px">onay · karar</div></div></div>')

def list_slide(series, pg, title, items, dark=True, note=None, lime_box=False):
    ic = (lambda: f'<span class="mono" style="color:{LIME};font-size:22px">→</span>') if dark else (lambda: chk())
    body = "".join(f'<div class="card" style="padding:24px 28px;display:flex;gap:20px;align-items:center;{"background:#C8FF00;color:#0E0E0E;border-color:#C8FF00" if lime_box else ""}">'
                   f'{chk("#0E0E0E") if lime_box else ic()}<span style="font-size:29px;font-weight:500">{a}</span>'
                   f'<span class="mono" style="margin-left:auto;font-size:15px;color:{"#2A3300" if lime_box else "#8A877F"}">{b}</span></div>' for a, b in items)
    return page(series, pg, ttl(title, 84) + f'<div style="display:flex;flex-direction:column;gap:16px;margin-top:64px">{body}</div>' +
                (f'<p class="lede" style="margin-top:48px">{note}</p>' if note else ""))

SL["wed_ig_2"] = list_slide(S, "02 / 06", 'AI\'ın <span class="lime">yaptığı</span> işler',
    [("Shopify + Meta verisini çeker", "HER GÜN"), ("Sapmaları işaretler", "RAPOR"), ("Metin ve sayfa taslağı yazar", "TASLAK"), ("Tema değişikliğini kontrol eder", "QA")],
    note="Tekrarlanan, ölçülebilir işler. <b>Hız burada kazanılıyor.</b>")
SL["wed_ig_3"] = list_slide(S, "03 / 06", 'Senin <span class="lime">onayladığın</span> işler',
    [("Bütçe ve ölçekleme kararı", "PARA"), ("Müşterinin gördüğü her şey", "MARKA"), ("Fiyat, kampanya, iade", "RİSK"), ("Neyin yayına çıkacağı", "SON SÖZ")],
    lime_box=True, note="AI senin yerine iş yapmıyor. <b>Verdiğin yönü büyütüyor.</b>")

SL["wed_ig_4"] = page(S, "04 / 06",
    '<div class="mono lime" style="font-size:22px;margin-top:44px">KURAL 01</div>' + ttl('Önce analiz, sonra aksiyon.', 84, 18) +
    '<div style="display:flex;align-items:center;gap:24px;margin-top:80px">' +
    "".join(f'<div class="card {"limecard" if i==2 else ""}" style="flex:1;padding:30px;height:220px;display:flex;flex-direction:column;justify-content:space-between"><span class="mono" style="font-size:16px;color:{"#2A3300" if i==2 else "#8A877F"}">0{i+1}</span><span style="font-size:32px;font-weight:600;line-height:1.1">{t}</span><span class="mono" style="font-size:14px;color:{"#2A3300" if i==2 else "#8A877F"}">{r}</span></div>' + (arrow_right(50) if i < 2 else "")
            for i, (t, r) in enumerate([("Veriyi oku", "AI"), ("Ne oluyor, neden?", "AI + SEN"), ("Aksiyon", "SEN")])) +
    '</div><p class="lede" style="margin-top:70px">Ajan önce durumu raporlar. <b>Değişiklik, sen “tamam” dedikten sonra yapılır.</b></p>')

SL["wed_ig_5"] = page(S, "05 / 06",
    '<div class="mono lime" style="font-size:22px;margin-top:44px">KURAL 02</div>' + ttl('Meta\'nın değil, <span class="lime">Shopify\'ın</span> rakamına bak.', 80, 18) +
    '<div class="card" style="margin-top:64px;padding:40px">'
    '<div style="display:flex;align-items:flex-end;gap:80px;height:330px;justify-content:center;border-bottom:1px solid #3A3A3A;padding:0 40px">'
    '<div style="display:flex;flex-direction:column;align-items:center;gap:14px"><div style="width:170px;height:290px;background:#3A3A3A;border-radius:8px 8px 0 0"></div></div>'
    f'<div style="display:flex;flex-direction:column;align-items:center;gap:14px"><div style="width:170px;height:200px;background:{LIME};border-radius:8px 8px 0 0"></div></div></div>'
    '<div style="display:flex;gap:80px;justify-content:center;margin-top:16px;padding:0 40px"><span class="mono" style="width:170px;text-align:center;font-size:16px;color:#B9B5AD">META PANELİ</span><span class="mono" style="width:170px;text-align:center;font-size:16px;color:#C8FF00">SHOPIFY SİPARİŞ</span></div>'
    '<div class="mono" style="font-size:13px;color:#6B6B6B;margin-top:22px;text-align:center">TEMSİLİ GÖSTERİM · GERÇEK VERİ DEĞİL</div></div>'
    '<p class="lede" style="margin-top:44px">Reklam paneli satışı olduğundan yüksek gösterebilir. <b>Karar, siparişle doğrulanmış veriyle verilir.</b></p>')

SL["wed_ig_6"] = page(S, "06 / 06",
    closing('Ajan <span class="lime">hızlandırır.</span><br>Yönü sen verirsin.', "Süreci bilmeyen biri için AI sadece daha hızlı hata yapar. <b>Önce süreci kur, sonra ajanı bağla.</b>"),
    foot_r="KAYDET · PAYLAŞ")

# ============ THURSDAY ============
S = "META ADS / 04"
def thu_flow(lang="en"):
    t = {"en": [("TEST", "Creative test", "new ideas compete"), ("VERIFY", "Check in Shopify", "target ROAS, steady, real sales"), ("SCALE", "Separate scale campaign", "built from day one")],
         "tr": [("TEST", "Kreatif testi", "yeni fikirler yarışır"), ("DOĞRULA", "Shopify'da kontrol", "hedef ROAS, istikrar, gerçek satış"), ("ÖLÇEKLE", "Ayrı ölçek kampanyası", "ilk günden kurulur")]}[lang]
    roles = {"en": ["AI · TRACKS", "YOU · DECIDE", "YOU · LAUNCH"], "tr": ["AI · TAKİP", "SEN · KARAR", "SEN · KURULUM"]}[lang]
    out = '<div style="display:flex;align-items:stretch;gap:0">'
    for i, (k, a, b) in enumerate(t):
        lime = i == 2
        out += (f'<div class="card {"limecard" if lime else ""}" style="flex:1;padding:26px;display:flex;flex-direction:column;gap:12px;min-height:270px">'
                f'<span class="mono" style="font-size:16px;color:{"#2A3300" if lime else "#C8FF00"}">{k}</span><span style="font-size:30px;font-weight:600;line-height:1.1">{a}</span>'
                f'<span style="font-size:21px;line-height:1.3;color:{"#2A3300" if lime else "#B9B5AD"}">{b}</span>'
                f'<span class="mono" style="margin-top:auto;font-size:13px;color:{"#2A3300" if lime else "#8A877F"}">{roles[i]}</span></div>')
        if i < 2: out += f'<div style="width:56px;display:flex;align-items:center;justify-content:center">{arrow_right(44, LIME if i==1 else "#6B6B6B")}</div>'
    return out + "</div>"

SL["thu_li"] = page("META ADS × SHOPIFY / 04", "",
    ttl('Stop adding winners to a <span class="lime">campaign that works.</span>', 78) +
    '<div class="sub">TEST → VERIFY → SCALE</div>'
    f'<div style="margin-top:60px">{thu_flow("en")}</div>'
    '<div style="display:flex;gap:24px;margin-top:30px">'
    f'<div class="card" style="flex:1;padding:24px 26px;display:flex;gap:16px;align-items:center">{xx("#FF6B5A")}<span style="font-size:23px;line-height:1.3">Adding to the live CBO resets learning and splits budget</span></div>'
    f'<div class="card" style="flex:1;padding:24px 26px;display:flex;gap:16px;align-items:center">{chk()}<span style="font-size:23px;line-height:1.3">The original test campaign stays untouched</span></div></div>'
    '<p class="lede" style="margin-top:44px">No universal ROAS bar: it depends on your margin. <b>The tool reports. The operator decides when a creative graduates.</b></p>',
    foot_r="SHOPIFY × AI", lang="en")

SL["thu_ig_1"] = page(S, "01 / 06",
    ttl('Kazanan reklamı çalışan kampanyaya <span class="lime">ekleme.</span>', 92) +
    '<div style="display:flex;align-items:center;justify-content:center;gap:40px;margin-top:90px">'
    '<div class="card" style="width:360px;padding:28px"><div class="mono" style="font-size:16px;color:#8A877F">ÇALIŞAN KAMPANYA</div>'
    + "".join('<div style="height:44px;background:#232323;border-radius:6px;margin-top:14px"></div>' for _ in range(3)) +
    f'<div style="height:44px;border:2px dashed #FF6B5A;border-radius:6px;margin-top:14px;display:flex;align-items:center;justify-content:center" class="mono"><span style="font-size:15px;color:#FF6B5A">+ YENİ KAZANAN ?</span></div></div>'
    f'<div style="display:flex;flex-direction:column;align-items:center;gap:10px">{xx("#FF6B5A", 60)}<span class="mono" style="font-size:14px;color:#FF6B5A">ÖĞRENME SIFIRLANIR</span></div></div>')

SL["thu_ig_2"] = page(S, "02 / 06",
    ttl('Neden bozuluyor?', 88) +
    '<div class="card" style="margin-top:70px;padding:40px">'
    '<div class="mono" style="font-size:16px;color:#8A877F">KAMPANYA BÜTÇESİ (CBO)</div>'
    '<div style="display:flex;height:70px;margin-top:24px;border-radius:8px;overflow:hidden"><div style="flex:6;background:#C8FF00"></div><div style="flex:3;background:#7E9A10"></div><div style="flex:1;background:#3A3A3A"></div></div>'
    '<div class="mono" style="font-size:15px;color:#8A877F;margin-top:12px">ÖNCE · bütçe kazananlarda</div>'
    f'<div style="display:flex;justify-content:center;margin:26px 0">{arrow_down(40)}</div>'
    '<div style="display:flex;height:70px;border-radius:8px;overflow:hidden"><div style="flex:3;background:#C8FF00"></div><div style="flex:2;background:#7E9A10"></div><div style="flex:4;background:#FF6B5A"></div><div style="flex:1;background:#3A3A3A"></div></div>'
    '<div class="mono" style="font-size:15px;color:#8A877F;margin-top:12px">SONRA · yeni reklam bütçeyi böler, öğrenme baştan başlar</div></div>'
    '<p class="lede" style="margin-top:50px">Çalışan yapıya dokunmak, <b>kazandıranı da riske atar.</b></p>')

SL["thu_ig_3"] = page(S, "03 / 06", ttl('Bunun yerine:', 88) + f'<div style="margin-top:64px">{thu_flow("tr")}</div>'
    f'<div class="card" style="margin-top:30px;padding:24px 26px;display:flex;gap:16px;align-items:center">{chk()}<span style="font-size:25px">Orijinal test kampanyası olduğu gibi kalır.</span></div>'
    '<p class="lede" style="margin-top:44px">Ölçek kampanyası <b>ilk günden ayrı kurulur.</b> Test, test olarak çalışmaya devam eder.</p>')

SL["thu_ig_4"] = page(S, "04 / 06",
    ttl('Ne zaman <span class="lime">mezun</span> olur?', 88) +
    '<div style="display:flex;flex-direction:column;gap:16px;margin-top:64px">' + "".join(
        f'<div class="card" style="padding:26px 28px;display:flex;gap:20px;align-items:center">{chk()}<span style="font-size:29px;font-weight:500">{a}</span><span class="mono" style="margin-left:auto;font-size:15px;color:#8A877F">{b}</span></div>'
        for a, b in [("Hedef ROAS'ı istikrarlı tutuyor", "SÜREKLİLİK"), ("Gerçek satış hacmi var", "HACİM"), ("Shopify siparişleriyle doğrulandı", "DOĞRULAMA")]) +
    '</div><p class="lede" style="margin-top:50px">Tek iyi gün yetmez. <b>Karar veriyle verilir, hisle değil.</b></p>')

SL["thu_ig_5"] = page(S, "05 / 06",
    ttl('Eşik kaç?', 92) +
    '<div class="card" style="margin-top:64px;padding:40px">'
    '<div style="position:relative;height:120px;margin-top:10px">'
    '<div style="position:absolute;left:0;right:0;top:50px;height:20px;border-radius:10px;background:linear-gradient(90deg,#3A3A3A,#C8FF00)"></div>'
    '<div style="position:absolute;left:58%;top:30px;width:4px;height:60px;background:#EDEAE4;border-radius:2px"></div>'
    '<div class="mono" style="position:absolute;left:58%;top:0;transform:translateX(-50%);font-size:20px;color:#EDEAE4">3.5x</div>'
    '<div class="mono" style="position:absolute;left:0;top:96px;font-size:15px;color:#8A877F">DÜŞÜK MARJ → YÜKSEK EŞİK</div>'
    '<div class="mono" style="position:absolute;right:0;top:96px;font-size:15px;color:#8A877F">YÜKSEK MARJ → DÜŞÜK EŞİK</div></div></div>'
    '<p class="lede" style="margin-top:50px">Evrensel bir rakam yok; <b>eşik, fiyat stratejine ve marjına göre değişir.</b> Yönettiğim markalarda istikrarlı 3.5x iyi bir çıta. Daha düşük ROAS da istikrarlıysa ölçeğe taşınabilir.</p>')

SL["thu_ig_6"] = page(S, "06 / 06",
    closing('Testi koru.<br><span class="lime">Ölçeği ayrı kur.</span>', "AI rakamları takip eder ve raporlar. <b>Ne zaman ölçekleneceğine süreci bilen kişi karar verir.</b>"),
    foot_r="KAYDET · PAYLAŞ")

# ============ FRIDAY ============
S = "SHOPIFY / 05"
SL["fri_li"] = page("SHOPIFY × AI / 05", "",
    ttl('Brand story belongs in the Admin, <span class="lime">not in the theme code.</span>', 74) +
    '<div class="sub">METAOBJECTS FOR BRAND STORYTELLING</div>'
    '<div style="display:flex;align-items:center;gap:26px;margin-top:56px">'
    + admin(380, (("Title", "Our story"), ("Image", ""), ("Body", "")), btn="SAVE") +
    f'<div style="display:flex;flex-direction:column;align-items:center;gap:10px">{arrow_right(80, LIME)}<span class="mono" style="font-size:13px;color:#8A877F">METAOBJECT</span></div>'
    + store(380, 470) + '</div>'
    '<div style="display:flex;gap:24px;margin-top:30px">'
    f'<div class="card" style="flex:1;padding:22px 24px;display:flex;gap:14px;align-items:center">{xx("#FF6B5A")}<span style="font-size:22px">Before: every edit needs a developer</span></div>'
    f'<div class="card" style="flex:1;padding:22px 24px;display:flex;gap:14px;align-items:center">{chk()}<span style="font-size:22px">After: the team edits, the design holds</span></div></div>'
    '<p class="lede" style="margin-top:36px">AI builds the structure. <b>You decide what the team should be able to change.</b></p>',
    foot_r="SHOPIFY × AI", lang="en")

SL["fri_ig_1"] = page(S, "01 / 06",
    ttl('Marka hikâyen tema kodunda <span class="lime">yaşamasın.</span>', 92) +
    '<div style="display:flex;justify-content:center;margin-top:70px">' + admin(560) + '</div>')

SL["fri_ig_2"] = page(S, "02 / 06",
    ttl('Sorun ne?', 88) +
    '<div class="card" style="margin-top:64px;padding:36px;font-family:JetBrains Mono,monospace;font-size:22px;line-height:1.7;color:#8A877F">'
    '&lt;h2&gt;<span style="color:#EDEAE4">Hikâyemiz</span>&lt;/h2&gt;<br>&lt;p&gt;<span style="color:#EDEAE4">2019\'da küçük bir atölyede…</span>&lt;/p&gt;<br>&lt;img src=<span style="color:#EDEAE4">"atolye-2.jpg"</span>&gt;</div>'
    '<div style="display:flex;flex-direction:column;gap:14px;margin-top:30px">' + "".join(
        f'<div style="display:flex;gap:16px;align-items:center">{xx("#FF6B5A")}<span style="font-size:27px">{t}</span></div>'
        for t in ["Metin değişikliği için geliştirici gerekir", "Ekip içeriğe dokunamaz", "Her düzenleme tasarımı bozma riski taşır"]) + '</div>')

SL["fri_ig_3"] = page(S, "03 / 06",
    ttl('Metaobject nedir?', 88) +
    '<div style="display:flex;align-items:center;gap:24px;margin-top:70px">'
    '<div class="card" style="width:270px;padding:26px"><div class="mono" style="font-size:15px;color:#8A877F">ŞABLON</div>'
    + "".join(f'<div style="display:flex;justify-content:space-between;margin-top:14px;font-size:22px"><span>{a}</span><span class="mono" style="font-size:14px;color:#8A877F;margin-top:4px">{b}</span></div>' for a, b in [("Başlık", "metin"), ("Görsel", "dosya"), ("Metin", "zengin"), ("Sıra", "sayı")]) +
    f'</div>{arrow_right(56, LIME)}'
    '<div style="display:flex;flex-direction:column;gap:12px">' + "".join(
        f'<div class="paper" style="width:250px;padding:16px 18px;font-size:21px">{t}</div>' for t in ["Hikâyemiz", "Atölye", "Malzemeler"]) +
    f'</div>{arrow_right(56, LIME)}' + store(240, 330) + '</div>'
    '<p class="lede" style="margin-top:56px">Bir kez tanımlanan içerik kalıbı. <b>Ekip Admin\'den doldurur, tema her yerde aynı şekilde gösterir.</b></p>')

SL["fri_ig_4"] = list_slide(S, "04 / 06", 'Admin\'e <span class="lime">taşıdıklarımız</span>',
    [("Marka hikâyesi bölümleri", "METAOBJECT"), ("Malzeme ve bakım bilgisi", "METAOBJECT"), ("SSS blokları", "METAOBJECT"), ("Ürün videoları", "METAFIELD")],
    note="Kod bir kez yazılır. <b>İçerik her gün güncellenir.</b>")

SL["fri_ig_5"] = page(S, "05 / 06",
    ttl('Ürün videosu da <span class="lime">alan olsun.</span>', 88) +
    '<div style="display:flex;align-items:center;gap:30px;margin-top:70px">'
    + admin(400, (("Ürün", "Keten gömlek"), ("Video", "▶ urun-video.mp4")), btn="KAYDET") +
    f'<div style="display:flex;flex-direction:column;align-items:center;gap:10px">{arrow_right(70, LIME)}<span class="mono" style="font-size:13px;color:#8A877F">METAFIELD</span></div>'
    '<div class="paper" style="width:360px;padding:18px"><div style="height:230px;background:#1A1A1A;border-radius:8px;display:flex;align-items:center;justify-content:center">'
    f'<svg width="60" height="60" viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="{LIME}"/></svg></div>'
    '<i style="display:block;height:16px;width:70%;background:#1A1A1A;border-radius:3px;margin-top:16px"></i><i style="display:block;height:12px;width:40%;background:#CFCAC0;border-radius:3px;margin-top:10px"></i>'
    f'<i style="display:block;height:38px;width:150px;background:{LIME};border-radius:19px;margin-top:18px"></i></div></div>'
    '<p class="lede" style="margin-top:56px">Video ürünün alanına yüklenir, <b>ürün sayfası kendiliğinden gösterir.</b></p>')

SL["fri_ig_6"] = page(S, "06 / 06",
    closing('Yapıyı bir kez kur.<br><span class="lime">İçerik akmaya devam etsin.</span>', "AI bu yapıyı dakikalar içinde kurar. <b>Ekibin neyi değiştirebileceğine sen karar verirsin.</b>"),
    foot_r="KAYDET · PAYLAŞ")


# ============ convert existing Monday .dc.html ============
SRC = "/home/claude/design/naz-visuals/project"
for name, fn in [("mon_li", "Main.dc.html"), ("mon_ig_1", "IG-1.dc.html"), ("mon_ig_3", "IG-3.dc.html"), ("mon_ig_6", "IG-6.dc.html")]:
    t = open(os.path.join(SRC, fn), encoding="utf-8").read()
    helm = re.search(r"<helmet>(.*?)</helmet>", t, re.S).group(1)
    body = re.search(r"</helmet>(.*)</x-dc>", t, re.S).group(1)
    SL[name] = f'<!doctype html><html><head><meta charset="utf-8">{helm}</head><body style="margin:0">{body}</body></html>'


FONTCSS = open("/home/claude/fonts/fonts.css").read()

async def render(names):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": 1080, "height": 1350})
        for n in names:
            path = os.path.join(OUT, n + ".html")
            html = re.sub(r'<link[^>]*fonts\.googleapis[^>]*>', '<style>' + FONTCSS + '</style>', SL[n])
            html = re.sub(r'<link[^>]*preconnect[^>]*>', '', html)
            open(path, "w", encoding="utf-8").write(html)
            await pg.goto("file://" + path)
            await pg.wait_for_load_state("networkidle")
            await pg.evaluate("document.fonts.ready")
            fam = await pg.evaluate("[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family).join(',')")
            if 'Inter Tight' not in fam: print('FONT MISSING', n, fam)
            await pg.evaluate("""() => {
              const w=document.querySelector('.wrap'); if(!w) return;
              const kids=[...w.children]; const i=kids.findIndex(k=>k.tagName==='H1'); if(i<0) return;
              let start=i+1; if(kids[start] && kids[start].classList.contains('sub')) start++;
              const rest=kids.slice(start); if(!rest.length) return;
              const g=document.createElement('div');
              g.style.cssText='flex:1;display:flex;flex-direction:column;justify-content:center;padding-bottom:150px';
              w.insertBefore(g, rest[0]); rest.forEach(r=>g.appendChild(r));
              const f=g.firstElementChild; if(f) f.style.marginTop='0';
            }""")
            # overflow check: any element extending past 1215px (footer line) except footer
            ov = await pg.evaluate("""() => {const r=[];document.querySelectorAll('.wrap *').forEach(e=>{const b=e.getBoundingClientRect(); if(b.bottom>1215||b.right>1000) r.push(e.tagName+':'+Math.round(b.bottom)+':'+Math.round(b.right)+':'+(e.textContent||'').slice(0,30))});return r.slice(0,4)}""")
            if ov: print("OVERFLOW", n, ov)
            await pg.screenshot(path=os.path.join(PNG, n + ".png"), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
        await b.close()

if __name__ == "__main__":
    names = sys.argv[1:] or sorted(SL)
    asyncio.run(render(names))
    print("rendered", len(names))
