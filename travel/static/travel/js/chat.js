(function () {
  const fab = document.getElementById('chat-fab'); if (!fab) return;
  const panel = document.getElementById('chat-panel'), log = document.getElementById('chat-log'),
        form = document.getElementById('chat-form'), input = document.getElementById('chat-input'),
        url = panel.dataset.url, csrf = document.querySelector('meta[name=csrf-token]').content;
  let loaded = false;
  const add = (cls, text) => { const d = document.createElement('div'); d.className = 'msg ' + cls; d.textContent = text; log.appendChild(d); log.scrollTop = log.scrollHeight; return d; };
  async function open() {
    panel.hidden = false; fab.hidden = true; input.focus();
    if (loaded) return; loaded = true;
    try { const d = await (await fetch(url)).json(); d.messages.forEach(m => add(m.role, m.text)); } catch (e) {}
    if (!log.children.length) add('bot', 'Сайн байна уу! Би Монгол Аялалын туслах. Аялал, үнэ, бүс нутгийн талаар асуугаарай.');
  }
  fab.addEventListener('click', open);
  document.getElementById('chat-close').addEventListener('click', () => { panel.hidden = true; fab.hidden = false; });
  form.addEventListener('submit', async e => {
    e.preventDefault(); const text = input.value.trim(); if (!text) return;
    input.value = ''; add('user', text); const wait = add('bot wait', '...'); input.disabled = true;
    try {
      const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf }, body: JSON.stringify({ message: text }) });
      const d = await r.json(); wait.remove();
      d.reply ? add('bot', d.reply) : add('bot err', d.error || 'Алдаа гарлаа.');
    } catch (err) { wait.remove(); add('bot err', 'Сервертэй холбогдож чадсангүй.'); }
    finally { input.disabled = false; input.focus(); }
  });
})();
