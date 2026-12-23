(function () {
  const toggle = document.getElementById("source-toggle");
  const source = document.getElementById("source-content");
  const searchInput = document.getElementById("source-search-input");
  const searchCount = document.getElementById("source-search-count");
  const previousMatch = document.getElementById("source-search-prev");
  const nextMatch = document.getElementById("source-search-next");
  const readingProgress = document.getElementById("reading-progress");
  const readingProgressContainer = document.getElementById("reading-progress-container");
  const backToTop = document.getElementById("back-to-top");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const scrollBehavior = reducedMotion ? "auto" : "smooth";
  const summarySentences = Array.from(document.querySelectorAll(".summary-sentence"))
    .map(node => ({
      text: node.textContent.trim(),
      start: Number.parseInt(node.dataset.charStart, 10),
      end: Number.parseInt(node.dataset.charEnd, 10),
    }))
    .filter(sentence => sentence.text && Number.isFinite(sentence.start)
      && Number.isFinite(sentence.end));
  let activeKeyword = "";
  let activeSourceRange = null;
  let searchMatches = [];
  let activeSearchIndex = -1;
  let activeSearchMatch = null;
  let sectionObserver = null;

  function escapeRegex(text) {
    return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function phrasePattern(text) {
    const words = text.trim().split(/\s+/).filter(Boolean);
    return words.length
      ? new RegExp("\\b" + words.map(escapeRegex).join("\\s+") + "\\b", "gi")
      : null;
  }

  function decorateSummarySentences() {
    document.querySelectorAll(".summary-text").forEach(summaryText => {
      const original = summaryText.textContent;
      const matches = [];
      summarySentences.forEach(sentence => {
        const pattern = phrasePattern(sentence.text);
        if (!pattern) return;
        let match;
        while ((match = pattern.exec(original)) !== null) {
          matches.push({
            start: match.index,
            end: match.index + match[0].length,
            sourceStart: sentence.start,
            sourceEnd: sentence.end,
            text: match[0],
          });
        }
      });
      matches.sort((first, second) => first.start - second.start || first.end - second.end);
      const selected = [];
      matches.forEach(match => {
        const previous = selected[selected.length - 1];
        if (previous && match.start < previous.end) return;
        selected.push(match);
      });
      const fragment = document.createDocumentFragment();
      let cursor = 0;
      selected.forEach(match => {
        fragment.append(document.createTextNode(original.slice(cursor, match.start)));
        const button = document.createElement("button");
        button.type = "button";
        button.className = "summary-source-link";
        button.dataset.charStart = String(match.sourceStart);
        button.dataset.charEnd = String(match.sourceEnd);
        button.setAttribute("aria-label", "Open source for selected sentence");
        button.textContent = match.text;
        fragment.append(button);
        cursor = match.end;
      });
      fragment.append(document.createTextNode(original.slice(cursor)));
      summaryText.replaceChildren(fragment);
    });
  }

  function sourceStartFor(element) {
    const start = Number.parseInt(element.dataset.sourceStart, 10);
    return Number.isFinite(start) ? start : null;
  }

  function keywordRanges(original, sourceStart) {
    if (!activeKeyword) return [];
    const pattern = phrasePattern(activeKeyword);
    if (!pattern) return [];
    const ranges = [];
    let match;
    while ((match = pattern.exec(original)) !== null) {
      ranges.push({
        start: sourceStart + match.index,
        end: sourceStart + match.index + match[0].length,
        kind: "keyword",
      });
    }
    return ranges;
  }

  function renderSourceHighlights() {
    if (!source) return;
    const summaryRanges = summarySentences.map(sentence => ({
      start: sentence.start,
      end: sentence.end,
      kind: "summary",
    }));
    document.querySelectorAll(".source-text").forEach(sourceText => {
      const sourceStart = sourceStartFor(sourceText);
      if (sourceStart === null) return;
      const original = sourceText.textContent;
      const sourceEnd = sourceStart + original.length;
      const ranges = [
        ...summaryRanges,
        ...keywordRanges(original, sourceStart),
        ...searchMatches,
      ].filter(range => range.start >= sourceStart && range.end <= sourceEnd);
      if (activeSourceRange
          && activeSourceRange.start >= sourceStart
          && activeSourceRange.end <= sourceEnd) {
        ranges.push({
          start: activeSourceRange.start,
          end: activeSourceRange.end,
          kind: "active",
        });
      }
      const boundaries = new Set([0, original.length]);
      ranges.forEach(range => {
        boundaries.add(range.start - sourceStart);
        boundaries.add(range.end - sourceStart);
      });
      const orderedBoundaries = Array.from(boundaries).sort((a, b) => a - b);
      const fragment = document.createDocumentFragment();
      for (let index = 0; index < orderedBoundaries.length - 1; index += 1) {
        const localStart = orderedBoundaries[index];
        const localEnd = orderedBoundaries[index + 1];
        if (localEnd <= localStart) continue;
        const globalStart = sourceStart + localStart;
        const globalEnd = sourceStart + localEnd;
        const covering = ranges.filter(range =>
          range.start < globalEnd && range.end > globalStart
        );
        const text = original.slice(localStart, localEnd);
        if (!covering.length) {
          fragment.append(document.createTextNode(text));
          continue;
        }
        const mark = document.createElement("mark");
        if (covering.some(range => range.kind === "summary")) mark.classList.add("summary-highlight");
        if (covering.some(range => range.kind === "keyword")) mark.classList.add("keyword-highlight");
        if (covering.some(range => range.kind === "search")) mark.classList.add("search-highlight");
        if (covering.some(range => range.kind === "active"
            || (range.kind === "search" && range === activeSearchMatch))) {
          mark.classList.add("source-active");
        }
        mark.dataset.globalStart = String(globalStart);
        mark.dataset.globalEnd = String(globalEnd);
        mark.textContent = text;
        fragment.append(mark);
      }
      sourceText.replaceChildren(fragment);
    });
  }

  function setSourceVisibility(shown) {
    if (!toggle || !source) return;
    source.classList.toggle("d-none", !shown);
    toggle.textContent = shown ? "Hide Original Sources" : "Show Original Sources";
    toggle.setAttribute("aria-expanded", String(shown));
    if (shown) renderSourceHighlights();
  }

  function scrollToRange(range) {
    if (!range || !source) return;
    const target = Array.from(source.querySelectorAll("mark")).find(mark => {
      const start = Number.parseInt(mark.dataset.globalStart, 10);
      const end = Number.parseInt(mark.dataset.globalEnd, 10);
      return start <= range.start && end > range.start;
    });
    if (!target) return;
    target.tabIndex = -1;
    target.focus({ preventScroll: true });
    target.scrollIntoView({ behavior: scrollBehavior, block: "center" });
  }

  function setActiveSection(section) {
    if (!section) return;
    document.querySelectorAll(".section-nav a").forEach(link => {
      const active = link.getAttribute("href") === "#" + section.id;
      link.classList.toggle("active", active);
      if (active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
  }

  function observeSourceSections() {
    if (!source || sectionObserver || !("IntersectionObserver" in window)) return;
    sectionObserver = new IntersectionObserver(entries => {
      const visible = entries.filter(entry => entry.isIntersecting)
        .sort((first, second) =>
          first.boundingClientRect.top - second.boundingClientRect.top
        )[0];
      if (visible) setActiveSection(visible.target);
    }, {root: source, rootMargin: "0px 0px -65% 0px", threshold: 0});
    source.querySelectorAll(".source-section").forEach(section => {
      sectionObserver.observe(section);
    });
  }

  if (toggle && source) {
    toggle.addEventListener("click", function () {
      const shown = source.classList.contains("d-none");
      setSourceVisibility(shown);
      if (shown) observeSourceSections();
    });
  }

  document.querySelectorAll(".section-nav a").forEach(link => {
    link.addEventListener("click", function (event) {
      event.preventDefault();
      const section = document.querySelector(link.getAttribute("href"));
      setSourceVisibility(true);
      observeSourceSections();
      setActiveSection(section);
      if (section) section.scrollIntoView({behavior: scrollBehavior, block: "start"});
    });
  });

  document.addEventListener("click", function (event) {
    const sentenceButton = event.target.closest(".summary-source-link");
    if (!sentenceButton) return;
    activeKeyword = "";
    activeSourceRange = {
      start: Number.parseInt(sentenceButton.dataset.charStart, 10),
      end: Number.parseInt(sentenceButton.dataset.charEnd, 10),
    };
    setSourceVisibility(true);
    observeSourceSections();
    scrollToRange(activeSourceRange);
  });

  function updateSearchCount() {
    const total = searchMatches.length;
    searchCount.textContent = total
      ? (activeSearchIndex + 1) + " of " + total + " matches"
      : "0 matches";
    previousMatch.disabled = total < 2;
    nextMatch.disabled = total < 2;
  }

  function findSourceMatches(query) {
    if (!phrasePattern(query)) return [];
    const matches = [];
    document.querySelectorAll(".source-text").forEach(sourceText => {
      const sourceStart = sourceStartFor(sourceText);
      if (sourceStart === null) return;
      const original = sourceText.textContent;
      const matcher = phrasePattern(query);
      let match;
      while ((match = matcher.exec(original)) !== null) {
        matches.push({
          start: sourceStart + match.index,
          end: sourceStart + match.index + match[0].length,
          kind: "search",
        });
      }
    });
    return matches;
  }

  function updateSearch() {
    activeKeyword = "";
    activeSourceRange = null;
    searchMatches = findSourceMatches(searchInput.value.trim());
    activeSearchIndex = searchMatches.length ? 0 : -1;
    activeSearchMatch = activeSearchIndex >= 0 ? searchMatches[activeSearchIndex] : null;
    updateSearchCount();
    renderSourceHighlights();
    if (activeSearchMatch) scrollToRange(activeSearchMatch);
  }

  function moveSearch(direction) {
    if (searchMatches.length < 2) return;
    activeSearchIndex = (activeSearchIndex + direction + searchMatches.length)
      % searchMatches.length;
    activeSearchMatch = searchMatches[activeSearchIndex];
    updateSearchCount();
    renderSourceHighlights();
    scrollToRange(activeSearchMatch);
  }

  searchInput.addEventListener("input", updateSearch);
  previousMatch.addEventListener("click", () => moveSearch(-1));
  nextMatch.addEventListener("click", () => moveSearch(1));

  document.querySelectorAll(".keyword-action").forEach(button => {
    button.addEventListener("click", function () {
      activeKeyword = button.dataset.keyword;
      activeSourceRange = null;
      setSourceVisibility(true);
      observeSourceSections();
      const firstMatch = Array.from(document.querySelectorAll(".source-text"))
        .map(sourceText => {
          const sourceStart = sourceStartFor(sourceText);
          return sourceStart === null
            ? null
            : keywordRanges(sourceText.textContent, sourceStart)[0];
        })
        .find(Boolean);
      renderSourceHighlights();
      if (firstMatch) scrollToRange(firstMatch);
    });
  });

  document.querySelectorAll(".summary-card-toggle").forEach(button => {
    button.addEventListener("click", function () {
      const expanded = button.getAttribute("aria-expanded") === "true";
      const content = document.getElementById(button.getAttribute("aria-controls"));
      content.hidden = expanded;
      button.setAttribute("aria-expanded", String(!expanded));
    });
  });

  async function copyText(text, button, defaultLabel) {
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = "Copied";
      if (window.paperDigestToast) window.paperDigestToast("Summary copied.", "success");
    } catch (error) {
      button.textContent = "Copy unavailable";
      if (window.paperDigestToast) {
        window.paperDigestToast("Could not copy the summary. Check clipboard permissions.", "danger");
      }
    }
    setTimeout(() => { button.textContent = defaultLabel; }, 1800);
  }

  document.querySelectorAll(".copy-summary-card").forEach(button => {
    button.addEventListener("click", function () {
      const summaryText = button.closest(".summary-card").querySelector(".summary-text");
      copyText(summaryText.textContent.trim(), button, "Copy");
    });
  });

  const copyButton = document.getElementById("copy-summary");
  if (copyButton) copyButton.addEventListener("click", function () {
    const cards = Array.from(document.querySelectorAll(".summary-card"));
    const text = cards.map(card =>
      card.querySelector(".summary-card-title").textContent.trim()
      + "\n" + card.querySelector(".summary-text").textContent.trim()
    ).join("\n\n");
    copyText(text, copyButton, "Copy Summary");
  });

  function updateReadingProgress() {
    const scrollableHeight = document.documentElement.scrollHeight - window.innerHeight;
    const percent = scrollableHeight > 0
      ? Math.min(100, Math.max(0, window.scrollY / scrollableHeight * 100))
      : 100;
    readingProgress.style.width = percent + "%";
    readingProgressContainer.setAttribute("aria-valuenow", String(Math.round(percent)));
    backToTop.classList.toggle("d-none", window.scrollY < 320);
  }

  window.addEventListener("scroll", updateReadingProgress, {passive: true});
  window.addEventListener("resize", updateReadingProgress);
  backToTop.addEventListener("click", function () {
    window.scrollTo({top: 0, behavior: scrollBehavior});
  });
  decorateSummarySentences();
  renderSourceHighlights();
  updateReadingProgress();
})();
