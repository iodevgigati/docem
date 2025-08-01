document.addEventListener("DOMContentLoaded", function () {
  function updateTimers() {
    document.querySelectorAll(".tempo-real").forEach(function (span) {
      const start = new Date(span.dataset.start);
      const now = new Date();
      const diffMs = now - start;
      const diffMin = Math.floor(diffMs / 60000);
      const h = Math.floor(diffMin / 60);
      const m = diffMin % 60;
      span.textContent = h > 0 ? `${h}h ${m}min` : `${m}min`;
    });
  }

  updateTimers();
  setInterval(updateTimers, 1000);  // Atualiza a cada segundo
});
