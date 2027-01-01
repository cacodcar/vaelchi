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

  const announcement = document.createElement("span");
  announcement.className = "visually-hidden";
  announcement.setAttribute("role", "status");

  function select(index) {
    states.forEach((state, i) => {
      state.classList.toggle("inactive", i !== index);
      buttons[i].setAttribute("aria-pressed", String(i === index));
    });
    announcement.textContent = states[index].querySelector("p").textContent;
  }

  function fromHash() {
    const target = document.getElementById(location.hash.slice(1));
    const moved = target?.matches(".former-section") && target.querySelector("a.internal");
    if (moved) {
      location.replace(moved.href);
      return;
    }
    select(Number(location.hash === "#" + states[1].id));
  }
  window.addEventListener("hashchange", fromHash);
  document.querySelector(".bicycle-key").prepend(controls);
  document.querySelector(".bicycle-key").after(announcement);
  fromHash();
})();
