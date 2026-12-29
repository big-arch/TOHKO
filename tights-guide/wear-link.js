/* Keep the local diary identifier on this site only. */
(() => {
  const id = new URLSearchParams(location.search).get('pair');
  const next = document.querySelector('[data-lab-next]');
  if (next && /^[a-f0-9]{32}$/.test(id || '')) next.href = 'lab.html?pair=' + id + '#test';
})();
