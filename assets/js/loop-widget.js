/**
 * LOOP Agency — AI Müşteri Asistanı Widget (v4)
 * loopagency.company sitesine gömülü sohbet asistanı.
 * Kullanım: <script src="assets/js/loop-widget.js"></script>
 * Sistem talimatları, model ve limitler sunucu tarafında (api/chat.js) tutulur.
 */

(function () {
  'use strict';

  // ─── CONFIG ─────────────────────────────────────────────
  const CFG = {
    whatsapp: '+905301431564',
    whatsappMsg: 'Merhaba! Web sitesindeki LOOP asistanından yönlendirildim, bilgi almak istiyorum.',
    contactUrl: '#contact',
    storageKey: 'loop_chat_v4',
    greeting: 'Merhaba, ben LOOP Asistan. Shopify mağaza ve marka kurulumu, Meta reklamları, AI otomasyon, kurumsal web sitesi veya mentörlük hakkında sorularınızı yanıtlayabilirim. Size nasıl yardımcı olabilirim?',
    topics: [
      { label: 'Shopify marka kurulumu', q: 'Sıfırdan Shopify mağazası ve marka kurmak istiyorum.' },
      { label: "Shopify'a geçiş", q: "Mevcut mağazamı Shopify'a taşımak istiyorum." },
      { label: 'Meta reklam yönetimi', q: 'Meta reklamlarımı yönetecek bir ekip arıyorum.' },
      { label: 'AI otomasyon', q: 'İşletmemde AI ile neleri otomatikleştirebilirim?' },
      { label: 'Kurumsal web sitesi', q: 'Online satış yapmıyorum, kurumsal bir web sitesine ihtiyacım var.' },
      { label: 'Mentörlük', q: 'Shopify mentörlüğü nasıl işliyor?' },
    ],
  };
  const WA_URL = `https://wa.me/${CFG.whatsapp.replace(/[^0-9]/g, '')}?text=${encodeURIComponent(CFG.whatsappMsg)}`;

  const ICON = {
    chat: '<path d="M21 12a8.5 8.5 0 01-12.4 7.5L3 21l1.5-5.4A8.5 8.5 0 1121 12z"/>',
    close: '<path d="M18 6L6 18M6 6l12 12"/>',
    send: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    reset: '<path d="M3 12a9 9 0 109-9 9.7 9.7 0 00-6.7 2.8L3 8"/><path d="M3 3v5h5"/>',
    wa: '<path d="M21 11.5a8.4 8.4 0 01-12.3 7.4L3 21l2-5.6A8.4 8.4 0 1121 11.5z"/><path d="M9 9.5c0 3 2.5 5.5 5.5 5.5l1-1.5-2-1-1 .8a3.7 3.7 0 01-1.8-1.8l.8-1-1-2L9 9.5z"/>',
    form: '<path d="M14 3H6a2 2 0 00-2 2v14a2 2 0 002 2h12a2 2 0 002-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
  };
  const svg = (name, extra = '') => `<svg viewBox="0 0 24 24" aria-hidden="true" ${extra}>${ICON[name]}</svg>`;

  // ─── STATE ──────────────────────────────────────────────
  let history = [];
  let isOpen = false;
  let isTyping = false;
  let initialized = false;
  let lastFocus = null;

  // ─── CSS ────────────────────────────────────────────────
  function injectStyles() {
    const style = document.createElement('style');
    style.id = 'loop-widget-styles';
    style.textContent = `
      #loop-widget{--lw-accent:#c8ff00;--lw-bg:#0b0b0b;--lw-surface:#131313;--lw-card:#181818;--lw-line:rgba(255,255,255,.08);--lw-text:#f2efe8;--lw-muted:#8d887d;--lw-dim:#5c584f}
      #loop-widget, #loop-widget *{box-sizing:border-box;margin:0;padding:0;font-family:'DM Sans',-apple-system,BlinkMacSystemFont,sans-serif}
      #loop-widget button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
      #loop-widget svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}
      #loop-widget :focus-visible{outline:2px solid var(--lw-accent);outline-offset:2px}

      /* Launcher */
      #loop-trigger{position:fixed;right:24px;bottom:24px;z-index:99999;height:52px;padding:0 20px 0 16px;border-radius:999px!important;
        background:var(--lw-accent)!important;color:#0a0a0a!important;display:flex;align-items:center;gap:10px;
        box-shadow:0 10px 30px rgba(200,255,0,.22),0 2px 8px rgba(0,0,0,.4);transition:transform .2s,box-shadow .2s;animation:lw-pop .35s ease-out}
      #loop-trigger:hover{transform:translateY(-2px);box-shadow:0 14px 38px rgba(200,255,0,.3),0 2px 8px rgba(0,0,0,.4)}
      #loop-trigger .lw-label{font-size:13px;font-weight:500;letter-spacing:.2px;white-space:nowrap}
      #loop-trigger .lw-ico-close{display:none}
      #loop-trigger.open{padding:0;width:52px;justify-content:center}
      #loop-trigger.open .lw-label,#loop-trigger.open .lw-ico-chat{display:none}
      #loop-trigger.open .lw-ico-close{display:block}

      /* Panel */
      #loop-panel{position:fixed;right:24px;bottom:88px;z-index:99998;width:400px;height:min(640px,calc(100vh - 120px));
        background:var(--lw-bg);border:1px solid var(--lw-line);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;
        box-shadow:0 30px 80px rgba(0,0,0,.65);transform-origin:bottom right;transition:opacity .22s ease,transform .22s ease}
      #loop-panel.hidden{opacity:0;pointer-events:none;transform:translateY(12px) scale(.97);visibility:hidden;transition:opacity .22s,transform .22s,visibility 0s .22s}

      .lw-head{display:flex;align-items:center;gap:12px;padding:16px 14px 16px 18px;border-bottom:1px solid var(--lw-line);background:var(--lw-surface)}
      .lw-mark{width:36px;height:36px;border-radius:10px;background:#0a0a0a;border:1px solid rgba(200,255,0,.25);display:grid;place-items:center;position:relative;flex-shrink:0}
      .lw-mark::after{content:'';width:9px;height:9px;border-radius:50%;background:var(--lw-accent);box-shadow:0 0 12px rgba(200,255,0,.6)}
      .lw-title{flex:1;min-width:0}
      .lw-name{font-family:'Bebas Neue','DM Sans',sans-serif;font-size:20px;letter-spacing:1.5px;color:var(--lw-text);line-height:1}
      .lw-status{font-size:11.5px;color:var(--lw-muted);margin-top:4px;display:flex;align-items:center;gap:6px}
      .lw-status::before{content:'';width:6px;height:6px;border-radius:50%;background:#22c55e}
      .lw-hbtn{width:36px;height:36px;border-radius:10px;display:grid;place-items:center;color:var(--lw-muted);transition:background .15s,color .15s}
      .lw-hbtn:hover{background:rgba(255,255,255,.06);color:var(--lw-text)}
      .lw-hbtn.wa:hover{color:#25d366}

      /* Messages */
      .lw-body{flex:1;overflow-y:auto;padding:20px 16px 8px;display:flex;flex-direction:column;gap:10px;scroll-behavior:smooth;overscroll-behavior:contain}
      .lw-body::-webkit-scrollbar{width:4px}.lw-body::-webkit-scrollbar-thumb{background:rgba(255,255,255,.1);border-radius:4px}
      .lw-msg{display:flex;flex-direction:column;max-width:86%;animation:lw-in .22s ease-out}
      .lw-msg.bot{align-self:flex-start}.lw-msg.user{align-self:flex-end}
      .lw-bubble{padding:11px 14px;border-radius:14px;font-size:14px;line-height:1.6;word-wrap:break-word}
      .lw-msg.bot .lw-bubble{background:var(--lw-card);border:1px solid var(--lw-line);color:var(--lw-text);border-top-left-radius:4px}
      .lw-msg.user .lw-bubble{background:var(--lw-accent);color:#0a0a0a;border-top-right-radius:4px}
      .lw-bubble p+p{margin-top:8px}
      .lw-bubble ul{margin:6px 0 2px 18px}.lw-bubble li{margin:2px 0}
      .lw-bubble strong{font-weight:600}
      .lw-bubble a{color:var(--lw-accent);text-underline-offset:2px}
      .lw-msg.user .lw-bubble a{color:#0a0a0a}

      /* Welcome topics */
      .lw-topics{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:4px}
      .lw-topic{text-align:left;padding:12px;border-radius:12px;border:1px solid var(--lw-line)!important;background:var(--lw-surface)!important;
        font-size:13px;color:var(--lw-text)!important;line-height:1.35;transition:border-color .15s,background .15s}
      .lw-topic:hover{border-color:rgba(200,255,0,.45)!important;background:#161a0c!important}
      .lw-kicker{font-size:10.5px;letter-spacing:2px;text-transform:uppercase;color:var(--lw-dim);margin:6px 2px 2px}

      /* CTA */
      .lw-cta{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
      .lw-cta a{display:inline-flex;align-items:center;gap:8px;padding:9px 14px;border-radius:10px;font-size:13px;font-weight:500;text-decoration:none;transition:filter .15s,background .15s}
      .lw-cta a.primary{background:var(--lw-accent);color:#0a0a0a}
      .lw-cta a.primary:hover{filter:brightness(1.07)}
      .lw-cta a.ghost{border:1px solid var(--lw-line);color:var(--lw-text)}
      .lw-cta a.ghost:hover{background:rgba(255,255,255,.05)}
      .lw-cta svg{width:16px;height:16px}

      /* Typing */
      .lw-typing{display:flex;gap:4px;padding:4px 2px}
      .lw-typing span{width:6px;height:6px;border-radius:50%;background:var(--lw-muted);animation:lw-dot 1.2s infinite ease-in-out}
      .lw-typing span:nth-child(2){animation-delay:.15s}.lw-typing span:nth-child(3){animation-delay:.3s}

      /* Quick replies */
      .lw-qr{display:flex;gap:6px;padding:8px 16px 10px;overflow-x:auto;scrollbar-width:none}
      .lw-qr::-webkit-scrollbar{display:none}
      .lw-qr:empty{display:none}
      .lw-chip{flex-shrink:0;padding:7px 12px;border-radius:999px;border:1px solid rgba(200,255,0,.28)!important;color:var(--lw-accent)!important;font-size:12.5px;white-space:nowrap;transition:background .15s,color .15s}
      .lw-chip:hover{background:var(--lw-accent)!important;color:#0a0a0a!important}

      /* Composer */
      .lw-foot{padding:10px 14px 12px;border-top:1px solid var(--lw-line);background:var(--lw-surface)}
      .lw-composer{display:flex;align-items:flex-end;gap:8px;background:var(--lw-bg);border:1px solid var(--lw-line);border-radius:14px;padding:6px 6px 6px 14px;transition:border-color .15s}
      .lw-composer:focus-within{border-color:rgba(200,255,0,.45)}
      #loop-input{flex:1;background:transparent;border:0;outline:0;resize:none;color:var(--lw-text);font-size:14px;line-height:1.5;padding:7px 0;max-height:120px;min-height:22px}
      #loop-input::placeholder{color:var(--lw-dim)}
      #loop-send{width:38px;height:38px;border-radius:10px!important;background:var(--lw-accent)!important;color:#0a0a0a!important;display:grid;place-items:center;transition:opacity .15s,transform .15s}
      #loop-send:disabled{opacity:.3;cursor:not-allowed}
      #loop-send:not(:disabled):hover{transform:translateX(1px)}
      .lw-note{font-size:11px;color:var(--lw-dim);text-align:center;margin-top:8px}

      @keyframes lw-pop{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
      @keyframes lw-in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
      @keyframes lw-dot{0%,80%,100%{opacity:.25;transform:translateY(0)}40%{opacity:1;transform:translateY(-3px)}}

      @media (max-width:600px){
        #loop-trigger{right:16px;bottom:calc(16px + env(safe-area-inset-bottom));padding:0;width:56px;height:56px;justify-content:center}
        #loop-trigger .lw-label{display:none}
        #loop-panel{inset:0;width:100%;height:100%;height:100dvh;border-radius:0;border:0}
        #loop-widget.is-open #loop-trigger{display:none}
        .lw-foot{padding-bottom:calc(12px + env(safe-area-inset-bottom))}
        #loop-input{font-size:16px}
        .lw-msg{max-width:90%}
      }
      @media (prefers-reduced-motion:reduce){#loop-widget *{animation:none!important;transition:none!important}}
    `;
    document.head.appendChild(style);
  }

  // ─── HTML ────────────────────────────────────────────────
  function buildWidget() {
    const wrap = document.createElement('div');
    wrap.id = 'loop-widget';
    wrap.innerHTML = `
      <button id="loop-trigger" type="button" aria-label="LOOP Asistan'ı aç" aria-expanded="false" aria-controls="loop-panel">
        ${svg('chat', 'class="lw-ico-chat"')}${svg('close', 'class="lw-ico-close"')}
        <span class="lw-label">LOOP'a sor</span>
      </button>

      <div id="loop-panel" class="hidden" role="dialog" aria-modal="false" aria-labelledby="lw-name">
        <div class="lw-head">
          <div class="lw-mark" aria-hidden="true"></div>
          <div class="lw-title">
            <div class="lw-name" id="lw-name">LOOP Asistan</div>
            <div class="lw-status">Çevrimiçi · Genellikle saniyeler içinde yanıtlar</div>
          </div>
          <a class="lw-hbtn wa" href="${WA_URL}" target="_blank" rel="noopener" aria-label="WhatsApp'tan yazın" title="WhatsApp">${svg('wa')}</a>
          <button class="lw-hbtn" type="button" id="lw-reset" aria-label="Yeni sohbet" title="Yeni sohbet">${svg('reset')}</button>
          <button class="lw-hbtn" type="button" id="lw-close" aria-label="Kapat" title="Kapat">${svg('close')}</button>
        </div>

        <div class="lw-body" id="loop-messages" aria-live="polite"></div>
        <div class="lw-qr" id="loop-qr"></div>

        <div class="lw-foot">
          <div class="lw-composer">
            <textarea id="loop-input" rows="1" placeholder="Mesajınızı yazın…" aria-label="Mesajınız" maxlength="2000"></textarea>
            <button id="loop-send" type="button" aria-label="Gönder" disabled>${svg('send')}</button>
          </div>
          <div class="lw-note">AI asistan · Projeye özel teklif için ücretsiz ön görüşme</div>
        </div>
      </div>
    `;
    document.body.appendChild(wrap);
  }

  // ─── SAFE TEXT FORMATTING ───────────────────────────────
  function escapeHtml(t) {
    return String(t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function inline(t) {
    return t
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/(^|[\s(])\*(?!\s)(.+?)\*(?=[\s).,!?]|$)/g, '$1<em>$2</em>')
      .replace(/(https?:\/\/[^\s<]+[^\s<.,;:!?)])/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
  }
  function formatText(raw) {
    const blocks = escapeHtml(raw).trim().split(/\n{2,}/);
    return blocks.map(block => {
      const lines = block.split('\n');
      if (lines.every(l => /^\s*([-•*]|\d+[.)])\s+/.test(l))) {
        return '<ul>' + lines.map(l => `<li>${inline(l.replace(/^\s*([-•*]|\d+[.)])\s+/, ''))}</li>`).join('') + '</ul>';
      }
      return `<p>${lines.map(inline).join('<br>')}</p>`;
    }).join('');
  }

  // ─── RENDER ─────────────────────────────────────────────
  const $ = id => document.getElementById(id);
  function scrollDown() { const c = $('loop-messages'); c.scrollTop = c.scrollHeight; }

  function renderMsg(role, content, cta) {
    const wrap = document.createElement('div');
    wrap.className = `lw-msg ${role === 'user' ? 'user' : 'bot'}`;
    const bubble = document.createElement('div');
    bubble.className = 'lw-bubble';
    bubble.innerHTML = formatText(content);
    wrap.appendChild(bubble);
    if (cta) wrap.appendChild(buildCTA(cta));
    $('loop-messages').appendChild(wrap);
    scrollDown();
  }

  function renderTopics() {
    const box = document.createElement('div');
    box.className = 'lw-msg bot';
    box.style.maxWidth = '100%';
    box.style.alignSelf = 'stretch';
    box.innerHTML = '<div class="lw-kicker">Hızlı başlayın</div><div class="lw-topics"></div>';
    const grid = box.querySelector('.lw-topics');
    CFG.topics.forEach(t => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'lw-topic';
      b.textContent = t.label;
      b.addEventListener('click', () => { box.remove(); send(t.q); });
      grid.appendChild(b);
    });
    $('loop-messages').appendChild(box);
  }

  function buildCTA(data) {
    const row = document.createElement('div');
    row.className = 'lw-cta';
    data.buttons.forEach(b => {
      const a = document.createElement('a');
      a.className = b.primary ? 'primary' : 'ghost';
      a.href = b.href;
      a.innerHTML = `${svg(b.icon)}<span>${escapeHtml(b.label)}</span>`;
      if (b.href === CFG.contactUrl) {
        a.addEventListener('click', e => {
          e.preventDefault();
          const contact = document.getElementById('contact');
          if (isOpen) toggle();
          if (contact) requestAnimationFrame(() => contact.scrollIntoView({ behavior: 'smooth', block: 'start' }));
        });
      } else {
        a.target = '_blank';
        a.rel = 'noopener';
      }
      row.appendChild(a);
    });
    return row;
  }

  const CONTACT_CTA = {
    buttons: [
      { label: 'Ücretsiz ön görüşme', href: '#contact', icon: 'form', primary: true },
      { label: 'WhatsApp', href: WA_URL, icon: 'wa', primary: false },
    ],
  };

  let typingEl = null;
  function showTyping() {
    if (typingEl) return;
    typingEl = document.createElement('div');
    typingEl.className = 'lw-msg bot';
    typingEl.setAttribute('aria-label', 'Yazıyor');
    typingEl.innerHTML = '<div class="lw-bubble"><div class="lw-typing"><span></span><span></span><span></span></div></div>';
    $('loop-messages').appendChild(typingEl);
    scrollDown();
  }
  function hideTyping() { if (typingEl) { typingEl.remove(); typingEl = null; } }

  function setQR(items) {
    const el = $('loop-qr');
    el.innerHTML = '';
    items.forEach(item => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'lw-chip';
      btn.textContent = item;
      btn.addEventListener('click', () => {
        if (item === 'Yeni sohbet') return resetChat();
        send(item);
      });
      el.appendChild(btn);
    });
  }

  // ─── INTENT HELPERS ─────────────────────────────────────
  function wantsContact(userMsg, botReply) {
    const s = (userMsg + ' ' + botReply).toLocaleLowerCase('tr-TR');
    return ['randevu', 'görüşme', 'başvur', 'form', 'iletişim', 'nasıl başlarım', 'almak istiyorum', 'ne yapmalıyım', 'başlamak', 'teklif', 'fiyat']
      .some(k => s.includes(k));
  }

  function getFollowUps(userMsg, botReply) {
    const s = (userMsg + ' ' + botReply).toLocaleLowerCase('tr-TR');
    if (s.includes('mentör')) return ['Mentörlük kimler için?', 'Görüşmeler nasıl yapılıyor?', 'Ön görüşme al'];
    if (s.includes('reklam') || s.includes('meta') || s.includes('roas')) return ['Minimum reklam bütçesi?', 'Raporlama nasıl?', 'Ön görüşme al'];
    if (s.includes('geçiş') || s.includes('taşı')) return ['Verilerim kaybolur mu?', 'SEO etkilenir mi?', 'Ön görüşme al'];
    if (s.includes('shopify') || s.includes('mağaza') || s.includes('e-ticaret')) return ['Kaç günde teslim?', 'Neler dahil?', 'Ön görüşme al'];
    if (s.includes('kurumsal') || s.includes('web site')) return ['Örnek çalışmalar', 'Kaç günde teslim?', 'Ön görüşme al'];
    if (s.includes('ai') || s.includes('otomasyon') || s.includes('asistan') || s.includes('randevu')) return ['Neleri otomatikleştirebilirim?', 'Nasıl kurulur?', 'Ön görüşme al'];
    if (s.includes('abd') || s.includes('global') || s.includes('llc')) return ['Süreç ne kadar sürer?', 'Gerekli belgeler?', 'Ön görüşme al'];
    return ['Ön görüşme al', 'WhatsApp numaranız?'];
  }

  function getDirectContactAnswer(message) {
    const s = message.toLocaleLowerCase('tr-TR');
    const asksForNumber = (s.includes('whatsapp') || s.includes('telefon') || s.includes('numara')) &&
      ['ne', 'nedir', 'kaç', 'ver', 'yaz', 'ulaş'].some(k => s.includes(k));
    if (!asksForNumber) return null;
    return {
      reply: 'WhatsApp numaramız: **+90 530 143 15 64**',
      cta: { buttons: [{ label: "WhatsApp'tan yaz", href: WA_URL, icon: 'wa', primary: true }] },
    };
  }

  function save() {
    try { localStorage.setItem(CFG.storageKey, JSON.stringify(history.slice(-20))); } catch (e) {}
  }

  // ─── SEND ───────────────────────────────────────────────
  async function send(preset) {
    if (isTyping) return;
    const inputEl = $('loop-input');
    const text = (typeof preset === 'string' ? preset : inputEl.value).trim();
    if (!text) return;

    inputEl.value = '';
    autosize();
    $('loop-qr').innerHTML = '';
    const topics = document.querySelector('#loop-messages .lw-topics');
    if (topics) topics.closest('.lw-msg').remove();

    renderMsg('user', text);
    history.push({ role: 'user', content: text });

    const direct = getDirectContactAnswer(text);
    if (direct) {
      renderMsg('bot', direct.reply, direct.cta);
      history.push({ role: 'assistant', content: direct.reply });
      save();
      setQR(['Başka bir sorum var']);
      return;
    }

    isTyping = true;
    updateSendState();
    showTyping();

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: history.map(m => ({ role: m.role, content: m.content })) }),
      });
      const data = await res.json().catch(() => ({ error: { type: 'server_error' } }));
      hideTyping();

      if (!res.ok || data.error) {
        const errMap = {
          overloaded_error: 'Şu an yoğunluk var. Birkaç saniye sonra tekrar deneyin.',
          rate_limit_error: "Kısa sürede çok fazla mesaj gönderildi. Birkaç dakika sonra tekrar deneyin ya da WhatsApp'tan yazın.",
        };
        const type = data.error && data.error.type;
        renderMsg('bot', errMap[type] || 'Şu an yanıt veremiyorum. Size doğrudan ulaşalım:', CONTACT_CTA);
        return;
      }

      const reply = (data.content && data.content[0] && data.content[0].text) || 'Üzgünüm, bir sorun oluştu.';
      history.push({ role: 'assistant', content: reply });
      renderMsg('bot', reply, wantsContact(text, reply) ? CONTACT_CTA : null);
      save();
      setTimeout(() => setQR(getFollowUps(text, reply)), 250);
    } catch (err) {
      hideTyping();
      renderMsg('bot', 'Bağlantı kurulamadı. Size doğrudan ulaşalım:', CONTACT_CTA);
    } finally {
      isTyping = false;
      updateSendState();
      if (isOpen && window.matchMedia('(min-width:601px)').matches) inputEl.focus();
    }
  }

  // ─── UI HELPERS ─────────────────────────────────────────
  function autosize() {
    const el = $('loop-input');
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 120) + 'px';
    updateSendState();
  }
  function updateSendState() {
    $('loop-send').disabled = isTyping || !$('loop-input').value.trim();
  }

  function startFresh() {
    $('loop-messages').innerHTML = '';
    renderMsg('bot', CFG.greeting);
    history = [{ role: 'assistant', content: CFG.greeting }];
    renderTopics();
    setQR([]);
  }

  function resetChat() {
    if (isTyping) return;
    try { localStorage.removeItem(CFG.storageKey); } catch (e) {}
    startFresh();
    $('loop-input').focus();
  }

  function toggle(force) {
    isOpen = typeof force === 'boolean' ? force : !isOpen;
    const panel = $('loop-panel');
    const trigger = $('loop-trigger');
    panel.classList.toggle('hidden', !isOpen);
    trigger.classList.toggle('open', isOpen);
    trigger.setAttribute('aria-expanded', String(isOpen));
    trigger.setAttribute('aria-label', isOpen ? "LOOP Asistan'ı kapat" : "LOOP Asistan'ı aç");
    $('loop-widget').classList.toggle('is-open', isOpen);
    if (isOpen) {
      lastFocus = document.activeElement;
      scrollDown();
      if (window.matchMedia('(min-width:601px)').matches) setTimeout(() => $('loop-input').focus(), 150);
    } else if (lastFocus && typeof lastFocus.focus === 'function') {
      lastFocus.focus();
    }
  }

  // ─── INIT ───────────────────────────────────────────────
  function init() {
    if (initialized) return;
    initialized = true;
    injectStyles();
    buildWidget();

    const inputEl = $('loop-input');
    inputEl.addEventListener('input', autosize);
    inputEl.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
    });
    $('loop-send').addEventListener('click', () => send());
    $('loop-trigger').addEventListener('click', () => toggle());
    $('lw-close').addEventListener('click', () => toggle(false));
    $('lw-reset').addEventListener('click', resetChat);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && isOpen) toggle(false); });

    try {
      const saved = JSON.parse(localStorage.getItem(CFG.storageKey) || '[]');
      if (Array.isArray(saved) && saved.length > 1) {
        history = saved.filter(m => m && (m.role === 'user' || m.role === 'assistant') && typeof m.content === 'string');
        history.forEach(m => renderMsg(m.role, m.content));
        setQR(['Ön görüşme al', 'Yeni sohbet']);
        return;
      }
    } catch (e) {}
    startFresh();
  }

  // ─── PUBLIC API (index.html'deki "Fiyat Al" butonları kullanır) ──
  window.loopWidget = {
    toggle,
    open: () => toggle(true),
    send,
    ask: q => { toggle(true); send(q); },
    resetChat,
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
