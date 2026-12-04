document.addEventListener('DOMContentLoaded', () => {
  const slides = [...document.querySelectorAll('.hero__slide')];
  const counter = document.querySelector('#slide-current');
  const progress = document.querySelector('.slide-status__line i');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let current = 0;

  const selectSlide = (index) => {
    slides[current]?.classList.remove('is-active');
    current = index;
    slides[current]?.classList.add('is-active');
    if (counter) counter.textContent = String(current + 1).padStart(2, '0');
    if (progress) progress.style.transform = `translateX(${current * 100}%)`;
  };

  if (slides.length > 1) {
    let timer, visible = true, paused = false;
    const toggle = document.getElementById('slide-toggle');
    function schedule() {
      clearInterval(timer);
      if (visible && !document.hidden && !reducedMotion.matches && !paused) {
        timer = setInterval(() => selectSlide((current + 1) % slides.length), 6500);
      }
      toggle.hidden = reducedMotion.matches;
      toggle.setAttribute('aria-pressed', String(paused));
    }
    toggle.addEventListener('click', () => { paused = !paused; schedule(); });
    new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; schedule(); })
      .observe(document.querySelector('.hero'));
    document.addEventListener('visibilitychange', schedule);
    reducedMotion.addEventListener('change', schedule);
    schedule();
  }

  document.querySelectorAll('.password-toggle').forEach((button) => {
    button.addEventListener('click', () => {
      const input = button.parentElement.querySelector('input');
      const visible = input.type === 'text';
      input.type = visible ? 'password' : 'text';
      const english = document.documentElement.lang === 'en';
      button.textContent = english ? (visible ? 'Show' : 'Hide') : (visible ? 'إظهار' : 'إخفاء');
      button.setAttribute('aria-label', english ? (visible ? 'Show password' : 'Hide password') : (visible ? 'إظهار كلمة المرور' : 'إخفاء كلمة المرور'));
      button.setAttribute('aria-pressed', String(!visible));
    });
  });
});
