(() => {
  const states = [...document.querySelectorAll("section.bicycle-state")];
  if (states.length !== 2) return;

  // Both charts and their summaries are available in print and without scripts.
  const controls = document.createElement("div");
  controls.className = "bicycle-choice";
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", "Representative days");
  const buttons = states.map((state, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = state.querySelector("h2").firstChild.textContent;
    button.setAttribute("aria-controls", state.id);
    button.addEventListener("click", () => select(index));
    controls.append(button);
    state.classList.add("interactive");
    enableInspection(state.querySelector(".bicycle-plot"));
    return button;
  });

  const announcement = document.createElement("span");
  announcement.className = "visually-hidden";
  announcement.setAttribute("role", "status");
  const example = document.querySelector(".quick-example");

  function select(index) {
    states.forEach((state, i) => {
      state.classList.toggle("inactive", i !== index);
      buttons[i].setAttribute("aria-pressed", String(i === index));
    });
    const active = states[index];
    announcement.textContent = active.querySelector(":scope > p:not(.axis-title)").textContent;
    const chart = active.querySelector(".bicycle-chart");
    const series = Array.from(chart.querySelector("polyline.fitted").points, point => point.y);
    const total = series.reduce((sum, value) => sum + value, 0);
    const k = [...example.querySelectorAll(".mi")].at(-1);
    const output = example.querySelector(".c1");
    if (k && output) {
      k.textContent = chart.dataset.days;
      output.textContent = "# " + total.toFixed(1) + " " + Math.max(...series).toFixed(1);
    }
  }

  function fromHash() {
    const target = document.getElementById(location.hash.slice(1));
    const moved = target?.matches(".former-section") && target.querySelector("a.internal");
    if (moved) location.replace(moved.href);
    else if (states.includes(target)) select(states.indexOf(target));
  }

  function enableInspection(plot) {
    const chart = plot.querySelector("svg");
    const frame = chart.querySelector("svg");
    const [original, fitted] = [...frame.querySelectorAll("polyline")].map(line => line.points);
    const ticks = [...chart.querySelectorAll(".weekday")];
    const dots = chart.querySelectorAll("circle");
    const guide = chart.querySelector(".guide");
    const label = chart.querySelector(".annotation");
    const initial = label.cloneNode(true);
    const count = original.numberOfItems;
    const perDay = count / ticks.length;
    const hours = 24 / perDay;
    const peak = frame.viewBox.baseVal.height;
    const start = Number(chart.dataset.start);
    const top = frame.y.baseVal.valueInSpecifiedUnits;
    const height = frame.height.baseVal.valueInSpecifiedUnits;
    let index = start;

    plot.tabIndex = 0;
    plot.setAttribute("role", "slider");
    plot.setAttribute("aria-label", "Inspect bicycle crossings");
    plot.setAttribute("aria-valuemin", "1");
    plot.setAttribute("aria-valuemax", count);
    chart.setAttribute("aria-hidden", "true");

    function show(i, inspect = true) {
      index = Math.max(0, Math.min(count - 1, i));
      const x = (index + 0.5) * 100 / count + "%";
      const values = [original[index].y, fitted[index].y];
      const day = Math.floor(index / perDay);
      const time = index % perDay * hours;
      const interval = ticks[day].textContent + " " + time + ":00–" + (time + hours) + ":00";
      const description = interval + " · " + values[0] + " original / " + values[1] + " fitted";
      plot.setAttribute("aria-valuenow", index + 1);
      plot.setAttribute("aria-valuetext", description);
      ticks.forEach((tick, j) => tick.classList.toggle("marked", j === day));
      guide.setAttribute("x1", x);
      guide.setAttribute("x2", x);
      dots.forEach((dot, j) => {
        dot.setAttribute("cx", x);
        dot.setAttribute("cy", (top + height * (1 - values[j] / peak)) + "%");
      });
      dots[1].setAttribute("r", values[0] === values[1] ? 3 : 5);
      chart.classList.toggle("inspecting", inspect);
      if (inspect) {
        label.setAttribute("x", "50%");
        label.setAttribute("dx", "0");
        label.textContent = description;
      } else {
        label.setAttribute("x", initial.getAttribute("x"));
        label.setAttribute("dx", initial.getAttribute("dx"));
        label.replaceChildren(...initial.cloneNode(true).childNodes);
      }
    }

    function pointer(event) {
      const bounds = chart.getBoundingClientRect();
      show(Math.floor((event.clientX - bounds.left) * count / bounds.width));
    }
    const reset = () => show(start, false);
    plot.addEventListener("pointerdown", pointer);
    plot.addEventListener("pointermove", e => {
      if (e.pointerType === "mouse" || e.buttons) pointer(e);
    });
    plot.addEventListener("pointerleave", e => {
      if (e.pointerType === "mouse") reset();
    });
    plot.addEventListener("blur", reset);
    plot.addEventListener("keydown", e => {
      const step = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1,
        PageUp: perDay, PageDown: -perDay, Home: -count, End: count};
      if (e.key === "Escape") reset();
      if (Object.hasOwn(step, e.key)) {
        e.preventDefault();
        show(index + step[e.key]);
      }
    });
    reset();
  }

  const key = document.querySelector(".bicycle-key");
  key.append(controls);
  key.after(announcement);
  select(0);
  fromHash();
  window.addEventListener("hashchange", fromHash);
})();
