/**
 * Doc-UX Suite - Client Runtime (answers.js)
 * Lightweight, zero-dependency helper for presentation and simple save.
 * 
 * Features:
 * 1. Reading progress bar & floating back-to-top button.
 * 2. Code block one-click copy buttons with visual feedback.
 * 3. Answer completion tracking (counts filled fields).
 * 4. Simple explicit form save (on button click/submit).
 */
(() => {
  const form = document.querySelector('#answers');
  const statusEl = document.querySelector('#save-status');
  const counterEl = document.querySelector('#completion-counter');
  const progressBar = document.querySelector('#reading-progress');
  const backToTopBtn = document.querySelector('#back-to-top');

  /* -------------------------------------------------------------
     1. Reading Progress & Back-to-Top
     ------------------------------------------------------------- */
  window.addEventListener('scroll', () => {
    const totalHeight = document.documentElement.scrollHeight - window.innerHeight;
    if (totalHeight > 0 && progressBar) {
      const progress = (window.scrollY / totalHeight) * 100;
      progressBar.style.width = Math.min(100, Math.max(0, progress)) + '%';
    }
    if (backToTopBtn) {
      if (window.scrollY > 350) {
        backToTopBtn.classList.add('visible');
      } else {
        backToTopBtn.classList.remove('visible');
      }
    }
  }, { passive: true });

  if (backToTopBtn) {
    backToTopBtn.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  /* -------------------------------------------------------------
     2. Code Block Copy Buttons
     ------------------------------------------------------------- */
  document.querySelectorAll('pre').forEach((pre) => {
    let wrapper = pre.closest('.code-wrapper');
    if (!wrapper) {
      wrapper = document.createElement('div');
      wrapper.className = 'code-wrapper';
      pre.parentNode.insertBefore(wrapper, pre);
      wrapper.appendChild(pre);

      const header = document.createElement('div');
      header.className = 'code-header';
      header.innerHTML = `
        <span class="code-lang">Code</span>
        <button type="button" class="btn-copy">📋 复制</button>
      `;
      wrapper.insertBefore(header, pre);
    }

    const copyBtn = wrapper.querySelector('.btn-copy');
    if (copyBtn && !copyBtn.dataset.bound) {
      copyBtn.dataset.bound = 'true';
      copyBtn.addEventListener('click', async () => {
        const codeText = pre.textContent || '';
        try {
          await navigator.clipboard.writeText(codeText);
          const original = copyBtn.innerHTML;
          copyBtn.innerHTML = '✓ 已复制';
          copyBtn.style.color = 'var(--success, #16a34a)';
          setTimeout(() => {
            copyBtn.innerHTML = original;
            copyBtn.style.color = '';
          }, 2000);
        } catch (_) {
          copyBtn.innerHTML = '复制失败';
          setTimeout(() => { copyBtn.innerHTML = '📋 复制'; }, 2000);
        }
      });
    }
  });

  if (!form) return;

  /* -------------------------------------------------------------
     3. Completion Tracker
     ------------------------------------------------------------- */
  const textareas = Array.from(form.querySelectorAll('textarea'));

  const updateCompletionStats = () => {
    let answered = 0;
    textareas.forEach((ta) => {
      const val = ta.value.trim();
      const statusBadge = document.querySelector(`#status-${ta.name}`);
      if (val.length > 0) {
        answered++;
        if (statusBadge) {
          statusBadge.textContent = '已填写';
          statusBadge.classList.add('answered');
        }
      } else {
        if (statusBadge) {
          statusBadge.textContent = '未填写';
          statusBadge.classList.remove('answered');
        }
      }
    });

    if (counterEl) {
      counterEl.textContent = `${answered}/${textareas.length} 已填写`;
    }
  };

  form.addEventListener('input', updateCompletionStats);
  textareas.forEach((ta) => ta.removeAttribute('readonly'));
  updateCompletionStats();

  /* -------------------------------------------------------------
     4. Simple Explicit Save
     ------------------------------------------------------------- */
  form.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    if (!statusEl) return;

    statusEl.textContent = '正在保存...';
    statusEl.style.color = '';

    const payload = {};
    for (const el of form.elements) {
      if (el.name && (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT')) {
        payload[el.name] = el.value;
      }
    }

    try {
      const res = await fetch(location.pathname, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (res.ok) {
        const timeStr = new Date().toLocaleTimeString('zh-CN', { hour12: false });
        statusEl.textContent = `✓ 已保存 (${timeStr})`;
        statusEl.style.color = 'var(--success, #16a34a)';
      } else {
        statusEl.textContent = `保存失败 (HTTP ${res.status})`;
        statusEl.style.color = 'var(--danger, #dc2626)';
      }
    } catch (_) {
      statusEl.textContent = '保存失败：未能连接到本地服务';
      statusEl.style.color = 'var(--danger, #dc2626)';
    }
  });
})();
