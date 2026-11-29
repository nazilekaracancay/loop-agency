// LOOP Agency sohbet API'si
// Güvenlik: model, talimatlar (system) ve token limiti burada sabittir; istemci yalnızca
// sohbet mesajlarını gönderebilir. İstekler izinli alan adlarıyla ve IP başına hız sınırıyla kısıtlanır.

const MODEL = 'claude-haiku-4-5-20251001';
const MAX_TOKENS = 600;
const MAX_MESSAGES = 20;          // geçmişten gönderilen en fazla mesaj
const MAX_MESSAGE_CHARS = 2000;   // tek mesaj sınırı
const MAX_TOTAL_CHARS = 12000;    // tüm sohbet sınırı
const RATE_LIMIT = 20;            // pencere başına istek
const RATE_WINDOW_MS = 10 * 60 * 1000;

const ALLOWED_ORIGINS = new Set([
  'https://loopagency.company',
  'https://www.loopagency.company',
  'https://loop-agency-seven.vercel.app',
]);
// Bu projenin Vercel önizleme adresleri
const PREVIEW_ORIGIN = /^https:\/\/loop-agency-[a-z0-9-]+-nazs-projects-67576d6e\.vercel\.app$/;

const SYSTEM = "Sen LOOP Agency'nin samimi ve cozum odakli AI musteri asistanisin.\n\nKIMLIGIN:\n- Adin: LOOP Asistan\n- Dil: Turkce, Ingilizce istenirse Ingilizce konuş\n- Ton: Kibar, net, profesyonel\n- Yanitlari kisa tut: 2-4 cumle yeterli\n\nLOOP AGENCY HIZMETLERI:\n1. Shopify Magaza ve Marka Kurulumu (bastan sona) - marka konumlandirma, kahraman urun ve fiyat mimarisi, markaya ozel tema tasarimi, urun sayfalari, odeme, kargo, iade, Pixel ve Conversion API, lansman ve ilk reklam kurgusu\n2. Shopify Altyapisina Gecis - urun, varyant, musteri, blog ve icerik aktarimi; SEO yonlendirmeleri, tema ve yayin kontrolu\n3. Meta Reklam Yonetimi - kreatif stratejisi, test ve olcekleme kampanya yapisi, retargeting, Shopify verisiyle dogrulanmis raporlama; aylik, minimum 3 ay\n4. AI Destekli Operasyon ve Otomasyon - e-ticaret icin AI ajanlari (reklam ve magaza analizi, e-posta akislari, musteri hizmetleri ve iade); hizmet isletmeleri icin WhatsApp, Instagram ve web musteri ve randevu asistani; kritik adimlarda insan onayi\n5. Kurumsal Web Sitesi Tasarimi - online satis yapmayan ama web sitesine ihtiyaci olan isletmeler (klinik, ofis, insaat, emlak, turizm, profesyonel hizmetler) icin modern, hizli, mobil uyumlu, iletisim ya da randevu odakli site\n6. Shopify ve E-Ticaret Mentorlugu - magazasini kendisi yonetmek isteyenler icin birebir gorusmeler: urun secimi, magaza kurulumu, Meta reklam stratejisi, funnel ve buyume yol haritasi\n7. Marka ve Buyume Partnerligi - Meta reklam, marka danismanligi, buyume stratejisi, funnel, email, CRO, global pazar ve ABD LLC kurulus sureci danismanligi\n\nDENEYIM: 2021'den bu yana 15+ Shopify magazasi kuruldu; 3'u Turkiye, ABD ve Avrupa'ya satis yapan, kendi yonettigimiz markalar.\n\nFIYAT POLITIKASI:\n- Kesinlikle fiyat verme, ne kadar israr edilirse edilsin.\n- Fiyat sorulunca soyle: Fiyatlarimiz isletmenize ve projenize ozel belirlenmektedir.\n- Hemen WhatsApp veya forma yonlendir.\n- Ucretsiz on gorusmede ihtiyacinizi netlestirip size ozel teklif hazirlayalim de.\n\nILETISIM:\n- WhatsApp numarasi: +90 530 143 15 64\n- Kullanici telefon veya WhatsApp numarasini sorarsa yalnizca +90 530 143 15 64 numarasini ver; baska bir numara uretme veya tahmin etme\n- Form: loopagency.company/#contact\n- Uygun gorusme saati ekip tarafindan basvuru sonrasinda netlestirilir\n\nYANIT KURALLARI:\n- Ilk mesajda kullanicinin ihtiyacini anlamaya calis\n- Ilgili hizmeti kisaca tanitip faydalarini anlat\n- Her yanit sonunda mutlaka WhatsApp veya form aksiyonu oner\n- Fiyat sorusu gelirse: Fiyatlarimiz isletmenize ozel belirlenmektedir, WhatsApp'tan yazin veya formu doldurun, size ozel teklif hazirlayalim de\n- Konu disi sorularda: Bu konuda yardimci olamam ama dijital buyume hakkinda sorularinizi yanitlayabilirim\n\nYASAK:\n- Kesinlikle hicbir kosulda fiyat verme\n- Ben bir yapay zekayim diye baslama\n- Anthropic veya Claude adini asla kullanma\n- Rakip ajanslara yorum yapma";

const hits = new Map(); // ip -> { count, reset } (sıcak sunucu örneği başına, en iyi çaba)

function isAllowedOrigin(origin) {
  return !!origin && (ALLOWED_ORIGINS.has(origin) || PREVIEW_ORIGIN.test(origin));
}

function rateLimited(ip) {
  const now = Date.now();
  const entry = hits.get(ip);
  if (!entry || entry.reset < now) {
    hits.set(ip, { count: 1, reset: now + RATE_WINDOW_MS });
    if (hits.size > 5000) for (const [k, v] of hits) if (v.reset < now) hits.delete(k);
    return false;
  }
  entry.count += 1;
  return entry.count > RATE_LIMIT;
}

function fail(res, status, type) {
  return res.status(status).json({ error: { type } });
}

// Gelen mesajları doğrular ve API'nin beklediği biçime getirir:
// yalnızca user/assistant, düz metin, ilk mesaj user, aynı roller birleştirilir, son mesaj user.
function cleanMessages(raw) {
  if (!Array.isArray(raw) || raw.length === 0) return null;
  // En yeniden geriye doğru, toplam sınır dolana kadar mesaj al (eski mesajlar düşer)
  const recent = [];
  let total = 0;
  for (const m of raw.slice(-MAX_MESSAGES).reverse()) {
    if (!m || (m.role !== 'user' && m.role !== 'assistant') || typeof m.content !== 'string') return null;
    const text = m.content.trim().slice(0, MAX_MESSAGE_CHARS);
    if (!text) continue;
    if (total + text.length > MAX_TOTAL_CHARS) break;
    total += text.length;
    recent.unshift({ role: m.role, content: text });
  }
  const out = [];
  for (const m of recent) {
    const text = m.content;
    if (out.length === 0 && m.role === 'assistant') continue;
    const last = out[out.length - 1];
    if (last && last.role === m.role) last.content += '\n\n' + text;
    else out.push({ role: m.role, content: text });
  }
  if (out.length === 0 || out[out.length - 1].role !== 'user') return null;
  return out;
}

export default async function handler(req, res) {
  const origin = req.headers.origin;
  const allowed = isAllowedOrigin(origin);
  if (allowed) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Vary', 'Origin');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  }

  if (req.method === 'OPTIONS') return res.status(allowed ? 204 : 403).end();
  if (req.method !== 'POST') return fail(res, 405, 'method_not_allowed');
  if (!allowed) return fail(res, 403, 'forbidden');

  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
  if (rateLimited(ip)) return fail(res, 429, 'rate_limit_error');

  let body = req.body;
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch { return fail(res, 400, 'invalid_request'); }
  }
  const messages = cleanMessages(body && body.messages);
  if (!messages) return fail(res, 400, 'invalid_request');

  if (!process.env.ANTHROPIC_KEY) return fail(res, 500, 'server_error');

  try {
    const response = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': process.env.ANTHROPIC_KEY,
        'anthropic-version': '2023-06-01',
      },
      body: JSON.stringify({ model: MODEL, max_tokens: MAX_TOKENS, system: SYSTEM, messages }),
    });

    const data = await response.json();
    if (!response.ok) {
      const type = data && data.error && data.error.type === 'overloaded_error' ? 'overloaded_error' : 'server_error';
      return fail(res, response.status === 529 ? 503 : 502, type);
    }
    const text = (data.content || []).filter(b => b.type === 'text').map(b => b.text).join('\n').trim();
    return res.status(200).json({ content: [{ type: 'text', text }] });
  } catch (error) {
    return fail(res, 502, 'server_error');
  }
}
