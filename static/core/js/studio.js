const themeButton = document.querySelector('#theme-toggle');
function syncTheme() {
  themeButton.setAttribute('aria-pressed', String(document.documentElement.dataset.theme === 'light'));
}
syncTheme();
themeButton.disabled = false;
themeButton.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('career-theme', next); } catch {}
  syncTheme();
});
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const mouse = matchMedia('(any-pointer: fine)');
const landing = document.querySelector('.site-shell');
let lastSpark = 0;
landing?.addEventListener('pointermove', event => {
  if (event.pointerType !== 'mouse' || !mouse.matches || reduced.matches || event.timeStamp-lastSpark < 20) return;
  lastSpark = event.timeStamp;
  for (let i = 0; i < 2; i++) {
    const dot = document.createElement('i');
    dot.className = 'cursor-spark';
    dot.setAttribute('aria-hidden','true');
    dot.style.setProperty('--spark-color', i ? '#fff' : '#daa520');
    dot.style.width = dot.style.height = (i ? 3 : 5) + 'px';
    document.body.append(dot);
    const x = event.clientX, y = event.clientY;
    const motion = dot.animate([
      {transform: `translate(${x}px,${y}px)`, opacity: 1},
      {transform: `translate(${x + Math.random()*18-9}px,${y+10+Math.random()*14}px)`, opacity: 0}
    ], {duration: 320, easing:'cubic-bezier(.2,.65,.3,1)'});
    motion.onfinish = () => dot.remove();
  }
});
const cards = document.querySelectorAll('.step,.feature-card,.insight-panel,.auth-card,.score-panel,.app-heading');
const observer = new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    observer.unobserve(entry.target);
    if (!reduced.matches) entry.target.animate([
      {transform:'translateY(12px)', opacity:.25, filter:'blur(3px)'},
      {transform:'translateY(0)', opacity:1, filter:'blur(0)'}
    ], {duration:280,easing:'cubic-bezier(.16,1,.3,1)'});
  }
});
cards.forEach(card => observer.observe(card));
