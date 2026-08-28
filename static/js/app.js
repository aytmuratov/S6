function setType(type) {
  document.getElementById('typeField').value = type;
  document.querySelectorAll('#typeSeg button').forEach(function (b) {
    b.classList.toggle('active', b.getAttribute('data-type') === type);
  });
}

document.getElementById('monthInput').addEventListener('change', function () {
  const url = new URL(window.location.href);
  url.searchParams.set('month', this.value);
  window.location.href = url.toString();
});

// Auto-hide flash
document.querySelectorAll('.flash').forEach(function (el) {
  setTimeout(function () { el.style.opacity = '0'; setTimeout(function () { el.remove(); }, 400); }, 3200);
});

// Load and render charts
(function () {
  const month = document.getElementById('monthInput').value;
  fetch('/api/stats?month=' + month).then(function (r) { return r.json(); }).then(function (data) {
    const canvas = document.getElementById('catChart');
    if (!canvas) return;
    const byCat = data.by_category || [];
    if (byCat.length === 0) {
      canvas.parentElement.innerHTML += '<p style="color:var(--muted);font-size:0.85rem;padding:10px 0">No expense data for this month.</p>';
      return;
    }
    const colors = ['#6366f1','#8b5cf6','#ec4899','#f59e0b','#10b981','#06b6d4','#ef4444','#f97316','#14b8a6'];
    new Chart(canvas, {
      type: 'doughnut',
      data: { labels: byCat.map(function (d) { return d.category; }), datasets: [{ data: byCat.map(function (d) { return d.total; }), backgroundColor: colors, borderWidth: 0 }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { color: '#8b96a8' } } } }
    });
  }).catch(function () {});
})();
