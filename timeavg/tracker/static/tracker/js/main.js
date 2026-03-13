// ─── Always dark theme ────────────────────────────────────────────────────────
document.documentElement.setAttribute('data-theme', 'dark');
localStorage.setItem('dq-theme', 'dark');

// ─── Party section toggle ─────────────────────────────────────────────────────
const partyCheckbox = document.getElementById('id_is_party');
const partySection  = document.getElementById('partySection');

function syncParty() {
  if (!partyCheckbox || !partySection) return;
  partySection.classList.toggle('visible', partyCheckbox.checked);
}

if (partyCheckbox) {
  partyCheckbox.addEventListener('change', syncParty);
  syncParty();
}

// ─── Auto-dismiss flash messages ──────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
  const msgs = document.querySelectorAll('.flash');
  if (!msgs.length) return;
  setTimeout(() => {
    msgs.forEach(m => {
      m.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
      m.style.opacity    = '0';
      m.style.transform  = 'translateY(-6px)';
      setTimeout(() => m.remove(), 400);
    });
  }, 4500);
});
