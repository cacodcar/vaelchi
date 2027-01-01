(() => {
  const states = [...document.querySelectorAll("section.bicycle-state")];
  if (states.length !== 2) return;

  const controls = document.createElement("div");
  controls.className = "bicycle-choice";
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", "Representative days");
  const buttons = states.map((state, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = state.querySelector("h2").firstChild.textContent;
    button.setAttribute("aria-controls", state.id);
    button.addEventListener("click", () => select(i));
    controls.append(button);
    return button;
  });

  function select(index) {
    states.forEach((state, i) => {
      state.classList.toggle("inactive", i !== index);
      buttons[i].setAttribute("aria-pressed", String(i === index));
    });
  }

  const fromHash = () => select(Number(location.hash === "#" + states[1].id));
  window.addEventListener("hashchange", fromHash);
  document.querySelector(".bicycle-key").prepend(controls);
  fromHash();
})();
