"use strict";

const choices = [...document.querySelectorAll(".set")];
choices.forEach((choice, index) => {
  choice.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    choices[index + (event.key === "ArrowDown" ? 1 : -1)]?.focus();
  });
});
