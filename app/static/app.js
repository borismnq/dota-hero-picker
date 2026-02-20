const state = {
  activeSection: "my_heroes",
  activeView: "hero-picker-view",
  selections: {
    my_heroes: new Set(),
    ally_heroes: new Set(),
    enemy_heroes: new Set(),
  },
  heroes: [],
};

const LAST_RECOMMENDATION_STORAGE_KEY = "dota-picker:last-recommendation";

const refs = {
  heroPickerView: document.getElementById("hero-picker-view"),
  recommendationView: document.getElementById("recommendation-view"),
  recommendationEmpty: document.getElementById("recommendation-empty"),
  navButtons: document.querySelectorAll(".bottom-nav-btn"),
  heroGrid: document.getElementById("hero-grid"),
  searchInput: document.getElementById("search-input"),
  submitBtn: document.getElementById("submit-btn"),
  clearSectionBtn: document.getElementById("clear-section-btn"),
  clearAllBtn: document.getElementById("clear-all-btn"),
  results: document.getElementById("results"),
  summary: document.getElementById("summary"),
  recommendationsList: document.getElementById("recommendations-list"),
  patchContext: document.getElementById("patch-context"),
  patchSource: document.getElementById("patch-source"),
  errorBox: document.getElementById("error-box"),
  selectedPanels: document.querySelectorAll(".selected-panel"),
  chips: {
    my_heroes: document.getElementById("my_heroes-selected"),
    ally_heroes: document.getElementById("ally_heroes-selected"),
    enemy_heroes: document.getElementById("enemy_heroes-selected"),
  },
};

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setError(message) {
  if (!message) {
    refs.errorBox.classList.add("hidden");
    refs.errorBox.textContent = "";
    return;
  }
  refs.errorBox.classList.remove("hidden");
  refs.errorBox.textContent = message;
}

function renderChips() {
  for (const section of ["my_heroes", "ally_heroes", "enemy_heroes"]) {
    const names = [...state.selections[section]].sort((a, b) => a.localeCompare(b));
    refs.chips[section].innerHTML = names.map((name) => `<span class="chip">${escapeHtml(name)}</span>`).join("");
  }
}

function heroSelectionClass(heroName) {
  if (state.selections.my_heroes.has(heroName)) return "selected-my_heroes";
  if (state.selections.ally_heroes.has(heroName)) return "selected-ally_heroes";
  if (state.selections.enemy_heroes.has(heroName)) return "selected-enemy_heroes";
  return "";
}

function renderHeroGrid() {
  const term = refs.searchInput.value.trim().toLowerCase();
  const filtered = state.heroes.filter((hero) => hero.hero.toLowerCase().includes(term));

  refs.heroGrid.innerHTML = filtered
    .map((hero) => {
      const selectedClass = heroSelectionClass(hero.hero);
      return `
        <button class="hero-card ${selectedClass}" data-hero="${escapeHtml(hero.hero)}" type="button">
          <img src="${escapeHtml(hero.icon)}" alt="${escapeHtml(hero.hero)} icon" loading="lazy" />
          <div class="name">${escapeHtml(hero.hero)}</div>
        </button>
      `;
    })
    .join("");
}

function clearHeroFromAll(heroName) {
  state.selections.my_heroes.delete(heroName);
  state.selections.ally_heroes.delete(heroName);
  state.selections.enemy_heroes.delete(heroName);
}

function toggleHero(heroName) {
  const currentSet = state.selections[state.activeSection];
  if (currentSet.has(heroName)) {
    currentSet.delete(heroName);
  } else {
    clearHeroFromAll(heroName);
    currentSet.add(heroName);
  }
  renderChips();
  renderHeroGrid();
}

function switchSection(sectionName) {
  state.activeSection = sectionName;
  for (const panel of refs.selectedPanels) {
    panel.classList.toggle("active", panel.dataset.section === sectionName);
  }
}

function switchView(viewName) {
  state.activeView = viewName;
  refs.heroPickerView.classList.toggle("hidden", viewName !== "hero-picker-view");
  refs.recommendationView.classList.toggle("hidden", viewName !== "recommendation-view");
  refs.navButtons.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
}

function saveLastRecommendation(result) {
  try {
    localStorage.setItem(LAST_RECOMMENDATION_STORAGE_KEY, JSON.stringify(result));
  } catch (_error) {
    // Ignore storage write errors (private mode/quota/full).
  }
}

function loadLastRecommendation() {
  try {
    const raw = localStorage.getItem(LAST_RECOMMENDATION_STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (_error) {
    return null;
  }
}

async function submitDraft() {
  setError("");

  const payload = {
    my_heroes: [...state.selections.my_heroes],
    ally_heroes: [...state.selections.ally_heroes],
    enemy_heroes: [...state.selections.enemy_heroes],
  };

  if (payload.my_heroes.length === 0) {
    setError("Pick at least one hero in 'My Heroes' before requesting recommendations.");
    return;
  }

  refs.submitBtn.disabled = true;
  refs.submitBtn.textContent = "Thinking...";
  try {
    const response = await fetch("/recommend/llm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail || "Request failed");
    }
    renderResults(result);
  } catch (error) {
    setError(String(error.message || error));
  } finally {
    refs.submitBtn.disabled = false;
    refs.submitBtn.textContent = "Recommend with LLM";
  }
}

function renderResults(result, options = {}) {
  const persist = options.persist ?? true;
  const switchToRecommendation = options.switchToRecommendation ?? true;

  refs.summary.textContent = result.summary || "";
  refs.patchContext.textContent = result.patch_context || "";
  refs.patchSource.textContent = result.patch_source || "";
  refs.patchSource.href = result.patch_source || "#";

  refs.recommendationsList.innerHTML = (result.recommendations || [])
    .map((item) => {
      const hero = state.heroes.find((h) => h.hero === item.hero);
      const reasons = (item.reasons || []).map((reason) => `<li>${escapeHtml(reason)}</li>`).join("");
      return `
        <article class="recommendation">
          <h3>${escapeHtml(item.hero)} (${Number(item.score).toFixed(1)})</h3>
          ${hero ? `<img src="${escapeHtml(hero.icon)}" alt="${escapeHtml(item.hero)} icon" />` : ""}
          <p>${escapeHtml(item.explanation || "")}</p>
          <ul>${reasons}</ul>
        </article>
      `;
    })
    .join("");

  refs.recommendationEmpty.classList.add("hidden");
  refs.results.classList.remove("hidden");

  if (persist) {
    saveLastRecommendation(result);
  }
  if (switchToRecommendation) {
    switchView("recommendation-view");
  }
}

async function loadHeroes() {
  const response = await fetch("/api/heroes");
  if (!response.ok) {
    throw new Error("Failed to load heroes catalog.");
  }
  const payload = await response.json();
  state.heroes = payload;
  renderHeroGrid();
}

function bindEvents() {
  refs.selectedPanels.forEach((panel) => {
    panel.addEventListener("click", () => switchSection(panel.dataset.section));
    panel.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        switchSection(panel.dataset.section);
      }
    });
  });

  refs.heroGrid.addEventListener("click", (event) => {
    const target = event.target.closest("[data-hero]");
    if (!target) return;
    toggleHero(target.dataset.hero);
  });

  refs.searchInput.addEventListener("input", renderHeroGrid);
  refs.submitBtn.addEventListener("click", submitDraft);
  refs.navButtons.forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  refs.clearSectionBtn.addEventListener("click", () => {
    state.selections[state.activeSection].clear();
    renderChips();
    renderHeroGrid();
  });

  refs.clearAllBtn.addEventListener("click", () => {
    state.selections.my_heroes.clear();
    state.selections.ally_heroes.clear();
    state.selections.enemy_heroes.clear();
    renderChips();
    renderHeroGrid();
  });
}

async function init() {
  switchSection("my_heroes");
  switchView("hero-picker-view");
  bindEvents();
  renderChips();

  try {
    await loadHeroes();
  } catch (error) {
    setError(String(error.message || error));
  }

  const storedRecommendation = loadLastRecommendation();
  if (storedRecommendation) {
    renderResults(storedRecommendation, {
      persist: false,
      switchToRecommendation: false,
    });
  }
}

init();
