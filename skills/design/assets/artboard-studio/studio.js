(function () {
  "use strict";

  const manifest = window.DESIGN_BOARD_MANIFEST;
  const boardTitle = document.getElementById("board-title");
  const boardBrief = document.getElementById("board-brief");
  const viewMode = document.getElementById("view-mode");
  const viewportControl = document.getElementById("viewport");
  const stateControl = document.getElementById("state");
  const reducedMotionControl = document.getElementById("reduced-motion");
  const parametersContainer = document.getElementById("design-parameters");
  const grid = document.getElementById("artboard-grid");
  const liveStatus = document.getElementById("live-status");

  if (!manifest || typeof manifest !== "object") {
    liveStatus.textContent = "Unable to read the local design manifest.";
    return;
  }

  const directions = manifest.directions;
  const cards = [];
  const frames = [];
  const frameLayouts = [];
  const parameterValues = Object.create(null);
  const viewportById = new Map();
  const artboardHeight = 720;
  let activeIndex = Math.max(
    0,
    directions.findIndex(function (direction) {
      return direction.id === manifest.selected_direction;
    })
  );

  function humanize(identifier) {
    return identifier
      .split("-")
      .map(function (part) {
        return part.charAt(0).toUpperCase() + part.slice(1);
      })
      .join(" ");
  }

  function appendTextElement(parent, tagName, className, value) {
    const element = document.createElement(tagName);
    if (className) {
      element.className = className;
    }
    element.textContent = String(value);
    parent.appendChild(element);
    return element;
  }

  function addMetadata(list, term, value) {
    appendTextElement(list, "dt", "", term);
    appendTextElement(list, "dd", "", value);
  }

  function currentViewport() {
    return viewportById.get(viewportControl.value) || manifest.viewports[0];
  }

  function statePayload() {
    return {
      type: "design-state",
      state: stateControl.value,
      reducedMotion: reducedMotionControl.checked,
      parameters: Object.assign({}, parameterValues),
    };
  }

  function postState(frame) {
    if (frame.contentWindow) {
      frame.contentWindow.postMessage(statePayload(), "*");
    }
  }

  function broadcastState() {
    frames.forEach(postState);
  }

  function updateStatus() {
    const viewport = currentViewport();
    const parameterSummary = Object.keys(parameterValues)
      .map(function (identifier) {
        return humanize(identifier) + " " + parameterValues[identifier];
      })
      .join(", ");
    const parts = [
      humanize(viewMode.value) + " view",
      viewport.width + "px",
      humanize(stateControl.value) + " state",
      directions[activeIndex].name,
    ];
    if (parameterSummary) {
      parts.push(parameterSummary);
    }
    liveStatus.textContent = parts.join(" · ");
  }

  function updateFrameLayouts() {
    const viewport = currentViewport();
    const focused = viewMode.value === "focus";
    frameLayouts.forEach(function (entry) {
      const availableWidth = Math.max(1, entry.stage.clientWidth);
      const scale = focused
        ? 1
        : Math.min(1, availableWidth / viewport.width);
      const wrapperWidth = focused
        ? Math.min(availableWidth, viewport.width)
        : viewport.width * scale;
      const wrapperHeight = focused ? artboardHeight : artboardHeight * scale;

      entry.frame.style.width = viewport.width + "px";
      entry.frame.style.height = artboardHeight + "px";
      entry.frame.style.transform = "scale(" + scale + ")";
      entry.frame.dataset.previewScale = String(scale);
      entry.viewportFrame.style.width = wrapperWidth + "px";
      entry.viewportFrame.style.height = wrapperHeight + "px";
      entry.viewportFrame.style.overflowX = focused ? "auto" : "hidden";
    });
  }

  function applyViewMode() {
    grid.classList.toggle("focus-mode", viewMode.value === "focus");
    updateFrameLayouts();
    updateStatus();
  }

  function applyViewport() {
    const viewport = currentViewport();
    document.documentElement.style.setProperty(
      "--artboard-width",
      viewport.width + "px"
    );
    updateFrameLayouts();
    updateStatus();
  }

  function applyReducedMotion() {
    document.documentElement.classList.toggle(
      "reduce-motion",
      reducedMotionControl.checked
    );
    broadcastState();
    updateStatus();
  }

  function setActiveDirection(index, moveFocus) {
    activeIndex = (index + directions.length) % directions.length;
    cards.forEach(function (card, cardIndex) {
      const active = cardIndex === activeIndex;
      card.dataset.active = String(active);
      if (active) {
        card.setAttribute("aria-current", "true");
      } else {
        card.removeAttribute("aria-current");
      }
    });
    if (moveFocus) {
      cards[activeIndex].focus();
    }
    updateStatus();
  }

  function createParameterControl(parameter) {
    const label = document.createElement("label");
    label.className = "parameter-control";
    appendTextElement(label, "span", "parameter-name", humanize(parameter.id));

    let control;
    let rangeValue = null;
    if (parameter.type === "select") {
      control = document.createElement("select");
      parameter.options.forEach(function (value) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        control.appendChild(option);
      });
      control.value = parameter.default;
    } else {
      control = document.createElement("input");
      control.type = "range";
      control.min = String(parameter.min);
      control.max = String(parameter.max);
      control.step = String(parameter.step);
      control.value = String(parameter.default);
      rangeValue = appendTextElement(
        label,
        "output",
        "range-value",
        control.value
      );
    }

    control.id = "parameter-" + parameter.id;
    control.dataset.parameterId = parameter.id;
    control.setAttribute("aria-label", humanize(parameter.id));
    parameterValues[parameter.id] =
      parameter.type === "range" ? Number(control.value) : control.value;
    label.appendChild(control);

    function handleParameterChange() {
      parameterValues[parameter.id] =
        parameter.type === "range" ? Number(control.value) : control.value;
      if (rangeValue) {
        rangeValue.textContent = control.value;
      }
      broadcastState();
      updateStatus();
    }

    control.addEventListener("input", handleParameterChange);
    control.addEventListener("change", handleParameterChange);
    parametersContainer.appendChild(label);
  }

  function createDirectionCard(direction, index) {
    const card = document.createElement("article");
    card.className = "direction-card";
    card.tabIndex = 0;
    card.dataset.directionId = direction.id;
    card.setAttribute("aria-label", direction.name + " design direction");

    const summary = document.createElement("div");
    summary.className = "direction-summary";

    const heading = document.createElement("div");
    heading.className = "direction-heading";
    appendTextElement(heading, "h2", "", direction.name);
    appendTextElement(heading, "span", "revision", manifest.revision);
    summary.appendChild(heading);

    const metadata = document.createElement("dl");
    metadata.className = "direction-metadata";
    addMetadata(metadata, "Thesis", direction.thesis);
    addMetadata(metadata, "Signature move", direction.signature_move);
    addMetadata(metadata, "Tradeoff", direction.tradeoff);
    addMetadata(metadata, "Axes", direction.axes.join(" · "));
    summary.appendChild(metadata);
    card.appendChild(summary);

    const stage = document.createElement("div");
    stage.className = "viewport-stage";
    const viewportFrame = document.createElement("div");
    viewportFrame.className = "viewport-frame";
    const frame = document.createElement("iframe");
    frame.src = "artboards/" + direction.id + ".html";
    frame.title = direction.name + " interactive artboard";
    frame.loading = "eager";
    frame.setAttribute("sandbox", "allow-scripts");
    frame.addEventListener("load", function () {
      postState(frame);
    });
    viewportFrame.appendChild(frame);
    stage.appendChild(viewportFrame);
    card.appendChild(stage);

    card.addEventListener("click", function () {
      setActiveDirection(index, false);
    });
    card.addEventListener("focus", function () {
      setActiveDirection(index, false);
    });

    cards.push(card);
    frames.push(frame);
    grid.appendChild(card);
    frameLayouts.push({ stage, viewportFrame, frame });
    if (layoutObserver) {
      layoutObserver.observe(stage);
    }
  }

  boardTitle.textContent = manifest.title;
  boardBrief.textContent = [
    manifest.brief.product,
    manifest.brief.audience,
    manifest.brief.job,
  ].join(" · ");

  manifest.viewports.forEach(function (viewport) {
    viewportById.set(viewport.id, viewport);
    const option = document.createElement("option");
    option.value = viewport.id;
    option.textContent = humanize(viewport.id) + " — " + viewport.width + "px";
    viewportControl.appendChild(option);
  });

  manifest.states.forEach(function (state) {
    const option = document.createElement("option");
    option.value = state;
    option.textContent = humanize(state);
    stateControl.appendChild(option);
  });

  const layoutObserver =
    typeof window.ResizeObserver === "function"
      ? new window.ResizeObserver(updateFrameLayouts)
      : null;

  manifest.parameters.forEach(createParameterControl);
  directions.forEach(createDirectionCard);

  viewMode.addEventListener("change", applyViewMode);
  viewportControl.addEventListener("change", function () {
    applyViewport();
    broadcastState();
  });
  stateControl.addEventListener("change", function () {
    broadcastState();
    updateStatus();
  });
  reducedMotionControl.addEventListener("change", applyReducedMotion);

  grid.addEventListener("keydown", function (event) {
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      setActiveDirection(activeIndex - 1, true);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      setActiveDirection(activeIndex + 1, true);
    } else if (event.key === "Enter") {
      event.preventDefault();
      viewMode.value = "focus";
      applyViewMode();
    }
  });

  applyViewport();
  applyViewMode();
  setActiveDirection(activeIndex, false);
  broadcastState();
})();
