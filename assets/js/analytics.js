// Visitor counts with GoatCounter (no cookies). Counts every page view, and on the
// homepage also counts each section the first time it scrolls into view.
(() => {
  const ENDPOINT = 'https://rachmurali02.goatcounter.com/count';

  const queue = [];
  const send = (event) => {
    if (window.goatcounter && window.goatcounter.count) window.goatcounter.count(event);
    else queue.push(event);
  };

  const script = document.createElement('script');
  script.async = true;
  script.src = 'https://gc.zgo.at/count.js';
  script.dataset.goatcounter = ENDPOINT;
  script.onload = () => {
    while (queue.length) window.goatcounter.count(queue.shift());
  };
  document.head.appendChild(script);

  const sections = document.querySelectorAll('main section[id]');
  if (!sections.length || !('IntersectionObserver' in window)) return;
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      const section = entry.target;
      const label = section.querySelector('.sec-label .label');
      send({
        path: `section-${section.id}`,
        title: `Section: ${label ? label.textContent.trim() : section.id}`,
        event: true,
      });
      observer.unobserve(section);
    });
  }, { threshold: 0.35 });
  sections.forEach(section => observer.observe(section));
})();
