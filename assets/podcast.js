(() => {
  "use strict";
  const filter = document.querySelector("[data-podcast-filter]");
  if (filter) {
    document.querySelector("[data-podcast-filter-label]").hidden = false;
    filter.addEventListener("change", () => {
      let count = 0;
      document.querySelectorAll("[data-podcast-series]").forEach(card => {
        card.hidden = filter.value !== "all" && card.dataset.podcastSeries !== filter.value;
        if (!card.hidden) count++;
      });
      document.querySelector("[data-podcast-count]").textContent = count + (count === 1 ? " episode" : " episodes");
    });
  }
  const share = document.querySelector("[data-podcast-share]");
  const copy = document.querySelector("[data-podcast-copy]");
  const status = document.querySelector("[data-podcast-status]");
  const canonical = document.querySelector('link[rel="canonical"]')?.href;
  if (!canonical || !status) return;
  if (share && navigator.share) {
    share.hidden = false;
    share.addEventListener("click", async () => {
      try {
        await navigator.share({ title: document.title, url: canonical });
      } catch (error) {
        if (error.name !== "AbortError") status.textContent = "Couldn't share automatically. Copy the episode link instead.";
      }
    });
  }
  if (copy && navigator.clipboard?.writeText) {
    copy.hidden = false;
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(canonical);
        status.textContent = "Episode link copied.";
      } catch {
        status.textContent = "Copy this episode's URL from your address bar.";
      }
    });
  }
})();
