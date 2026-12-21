(function () {
  const toggle = document.getElementById("source-toggle");
  const source = document.getElementById("source-content");
  if (toggle && source) toggle.addEventListener("click", function () {
    source.classList.toggle("d-none");
    const shown = !source.classList.contains("d-none");
    toggle.textContent = shown ? "Hide Original Sources" : "Show Original Sources";
    toggle.setAttribute("aria-expanded", String(shown));
    if (shown) highlightSourceSentences();
  });
  function highlightSourceSentences() {
    const sourceSentences = Array.from(document.querySelectorAll(".summary-sentence"))
      .map(node => node.textContent.trim()).filter(Boolean);
    document.querySelectorAll(".source-text").forEach(sourceText => {
      const original = sourceText.textContent;
      const matches = [];
      sourceSentences.forEach(sentence => {
        let start = 0;
        while ((start = original.indexOf(sentence, start)) !== -1) {
          matches.push([start, start + sentence.length]);
          start += sentence.length;
        }
      });
      matches.sort((a, b) => a[0] - b[0]);
      const merged = [];
      matches.forEach(match => {
        const last = merged[merged.length - 1];
        if (last && match[0] <= last[1]) last[1] = Math.max(last[1], match[1]);
        else merged.push(match.slice());
      });
      const fragment = document.createDocumentFragment();
      let cursor = 0;
      merged.forEach(([start, end]) => {
        fragment.append(document.createTextNode(original.slice(cursor, start)));
        const mark = document.createElement("mark");
        mark.textContent = original.slice(start, end);
        fragment.append(mark);
        cursor = end;
      });
      fragment.append(document.createTextNode(original.slice(cursor)));
      sourceText.replaceChildren(fragment);
    });
  }
  const copyButton = document.getElementById("copy-summary");
  if (copyButton) copyButton.addEventListener("click", async function () {
    const cards = Array.from(document.querySelectorAll(".summary-card"));
    const text = cards.map(card => card.querySelector("h2").textContent + "\n" + card.querySelector("p").textContent).join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
      copyButton.textContent = "Copied";
      setTimeout(() => copyButton.textContent = "Copy Summary", 1800);
    } catch (error) {
      copyButton.textContent = "Copy unavailable";
    }
  });
})();
