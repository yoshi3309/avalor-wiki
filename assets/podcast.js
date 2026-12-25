(() => {
  "use strict";
  const tools = document.querySelector("[data-podcast-tools]");
  const list = document.querySelector("#episode-list");
  const groups = [...document.querySelectorAll("[data-podcast-group]")];
  const rows = [...document.querySelectorAll(".podcast-row")];
  const audio = [...document.querySelectorAll("[data-podcast-audio]")];
  const autoplay = document.querySelector("[data-podcast-autoplay]");
  const prefix = "avalor-podcast-v1:";
  const read = key => {
    try { return localStorage.getItem(prefix + key); } catch { return null; }
  };
  const write = (key, value) => {
    try { localStorage.setItem(prefix + key, String(value)); } catch { /* Playback still works. */ }
  };
  const normalize = value => value.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  const story = (a, b) => Number(a.dataset.season || 0) - Number(b.dataset.season || 0) || Number(a.dataset.number) - Number(b.dataset.number) ||
    a.dataset.date.localeCompare(b.dataset.date) || a.dataset.episodeId.localeCompare(b.dataset.episodeId);
  const chronological = (a, b) => a.dataset.date.localeCompare(b.dataset.date) || story(a, b);
  const countText = count => count + (count === 1 ? " episode" : " episodes");

  if (tools && list) {
    tools.hidden = false;
    const filter = tools.querySelector("[data-podcast-filter]");
    const search = tools.querySelector("[data-podcast-search]");
    const sort = tools.querySelector("[data-podcast-sort]");
    const originalOpen = new Map(groups.map(group => [group, group.open]));
    let searching = false;
    function refresh() {
      const query = normalize(search.value);
      const activeFilter = Boolean(query || filter.value !== "all");
      if (activeFilter && !searching) groups.forEach(group => originalOpen.set(group, group.open));
      let total = 0;
      groups.forEach(group => {
        const groupRows = [...group.querySelectorAll(".podcast-row")];
        const compare = sort.value === "story" ? story : sort.value === "newest"
          ? (a, b) => chronological(b, a) : chronological;
        groupRows.sort(compare);
        const parent = group.querySelector(".podcast-rows");
        let count = 0;
        groupRows.forEach(row => {
          row.hidden = (filter.value !== "all" && row.dataset.podcastSeries !== filter.value)
            || !query.split(/\s+/).every(word => normalize(row.dataset.search).includes(word));
          if (!row.hidden) count++;
          parent.append(row);
        });
        group.hidden = count === 0;
        group.querySelector("[data-volume-count]").textContent = countText(count);
        if (activeFilter && count) group.open = true;
        else if (!activeFilter && searching) group.open = originalOpen.get(group);
        total += count;
      });
      const groupDate = group => {
        const visible = [...group.querySelectorAll(".podcast-row")].filter(row => !row.hidden);
        return visible[0]?.dataset.date || "";
      };
      groups.slice().sort((a, b) => {
        if (sort.value !== "story" && !a.hidden && !b.hidden) {
          const order = groupDate(a).localeCompare(groupDate(b));
          if (order) return sort.value === "newest" ? -order : order;
        }
        return Number(a.dataset.groupOrder) - Number(b.dataset.groupOrder);
      }).forEach(group => list.append(group));
      document.querySelector("[data-podcast-count]").textContent = countText(total);
      document.querySelector("[data-podcast-empty]").hidden = total !== 0;
      searching = activeFilter;
    }
    search.addEventListener("input", refresh);
    filter.addEventListener("change", refresh);
    sort.addEventListener("change", refresh);
    if (autoplay) {
      autoplay.checked = read("autoplay") === "true";
      autoplay.addEventListener("change", () => write("autoplay", autoplay.checked));
    }
    refresh();
  }

  function position(id) {
    const value = Number(read("position:" + id));
    return Number.isFinite(value) && value > 0 ? value : 0;
  }
  const continueSection = document.querySelector("[data-podcast-continue]");
  if (continueSection) {
    const candidates = [...continueSection.querySelectorAll("[data-continue-id]")];
    const recent = read("last-episode");
    const next = candidates.find(item => item.dataset.continueId === recent && position(recent) >= 5)
      || candidates.find(item => position(item.dataset.continueId) >= 5);
    if (next) {
      const seconds = position(next.dataset.continueId);
      next.querySelector("[data-continue-position]").textContent = "Continue at " + Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
      next.hidden = false;
      continueSection.hidden = false;
    }
  }
  function resumeLabel(id, seconds) {
    rows.filter(row => row.dataset.episodeId === id).forEach(row => {
      const label = row.querySelector("[data-podcast-resume]");
      if (!label) return;
      label.hidden = seconds < 5;
      const mins = Math.floor(seconds / 60);
      const secs = String(Math.floor(seconds % 60)).padStart(2, "0");
      label.textContent = seconds >= 5 ? "Continue at " + mins + ":" + secs : "";
    });
  }
  rows.forEach(row => resumeLabel(row.dataset.episodeId, position(row.dataset.episodeId)));
  let activeAudio = null;
  audio.forEach(player => {
    const id = player.dataset.episodeId;
    let lastSaved = -1;
    function restore() {
      const saved = position(id);
      if (saved >= 5 && Number.isFinite(player.duration) && saved < player.duration - 3) {
        try { player.currentTime = saved; } catch { /* Unseekable audio. */ }
      }
    }
    function save(force = false) {
      if (player !== activeAudio || player.ended || !Number.isFinite(player.currentTime) || !player.readyState) return;
      const seconds = player.currentTime;
      if (!force && Math.abs(seconds - lastSaved) < 5) return;
      lastSaved = seconds;
      write("position:" + id, seconds);
      resumeLabel(id, seconds);
    }
    player.addEventListener("loadedmetadata", restore);
    player.addEventListener("play", () => {
      if (activeAudio && activeAudio !== player) {
        if (!activeAudio.ended && activeAudio.readyState) {
          write("position:" + activeAudio.dataset.episodeId, activeAudio.currentTime);
          resumeLabel(activeAudio.dataset.episodeId, activeAudio.currentTime);
        }
        activeAudio.pause();
      }
      activeAudio = player;
      write("last-episode", id);
      audio.forEach(other => { if (other !== player && !other.paused) other.pause(); });
      if (player.readyState && player.currentTime === 0) restore();
    });
    player.addEventListener("timeupdate", () => save());
    player.addEventListener("pause", () => { if (!player.ended) save(true); });
    player.addEventListener("seeked", () => save(true));
    window.addEventListener("pagehide", () => save(true));
    player.addEventListener("ended", () => {
      write("position:" + id, 0);
      resumeLabel(id, 0);
      if (!autoplay?.checked) return;
      const sequence = rows.filter(row => row.dataset.podcastSeries === player.dataset.episodeSeries).sort(story);
      const index = sequence.findIndex(row => row.dataset.episodeId === id);
      const next = index >= 0 ? sequence[index + 1] : null;
      if (!next || next.hidden || next.closest("details").hidden) return;
      next.closest("details").open = true;
      const nextPlayer = next.querySelector("[data-podcast-audio]");
      if (nextPlayer) nextPlayer.play().catch(() => { /* Browser may require another click. */ });
    });
  });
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
