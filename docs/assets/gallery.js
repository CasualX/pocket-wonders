"use strict";

const form = document.querySelector(".search");
const input = document.getElementById("level-search");
const clear = document.getElementById("clear-search");
const count = document.getElementById("result-count");
const empty = document.getElementById("empty-state");
const levels = [...document.querySelectorAll(".level")];

function filterLevels() {
  const terms = input.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  let visible = 0;
  for (const level of levels) {
    const matches = terms.every(term => level.dataset.search.includes(term));
    level.hidden = !matches;
    if (matches) visible++;
  }
  clear.hidden = !input.value;
  empty.hidden = visible !== 0;
  count.textContent = terms.length ? `${visible} of ${levels.length} levels` : "";
}

form.hidden = false;
form.addEventListener("submit", event => event.preventDefault());
input.addEventListener("input", filterLevels);
input.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    input.value = "";
    filterLevels();
  }
});
clear.addEventListener("click", () => {
  input.value = "";
  filterLevels();
  input.focus();
});

const setTitle = document.querySelector("h1").textContent;
const playSet = document.getElementById("play-set");
const installNote = document.getElementById("install-note");
const pack = document.getElementById("pack");
playSet.hidden = installNote.hidden = false;
playSet.addEventListener("click", async () => {
  playSet.disabled = true;
  installNote.textContent = `Installing ${setTitle}…`;
  try {
    const response = await fetch(pack.href, { integrity: playSet.dataset.integrity });
    if (!response.ok) throw new Error("Pack download failed");
    const bytes = new Uint8Array(await response.arrayBuffer());
    let binary = "";
    for (let i = 0; i < bytes.length; i += 0x8000) {
      binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    }

    // Match ChipDX's Manage Levelsets import format and save identity.
    const name = pack.getAttribute("href");
    const key = "chipdx-custom-levelset:" + name;
    const value = JSON.stringify({ name, data: btoa(binary) });
    const saved = localStorage.getItem(key);
    if (saved !== value && (saved === null || confirm(`Replace your saved ${setTitle} pack? Cancel to play the existing copy.`))) {
      localStorage.setItem(key, value);
    }
    installNote.textContent = `${setTitle} is saved in this browser.`;
    location.assign("/chipdx/#?levelset=" + encodeURIComponent(name));
  } catch (error) {
    const reason = error.name === "QuotaExceededError" ? "Browser storage is full." : `Couldn’t install ${setTitle}.`;
    installNote.textContent = reason + " Download the ChipDX pack below and import it in Manage Levelsets.";
  } finally {
    playSet.disabled = false;
  }
});
