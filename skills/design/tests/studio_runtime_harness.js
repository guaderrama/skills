"use strict";

const fs = require("fs");
const vm = require("vm");


class FakeClassList {
  constructor() {
    this.names = new Set();
  }

  toggle(name, force) {
    const enabled = force === undefined ? !this.names.has(name) : Boolean(force);
    if (enabled) {
      this.names.add(name);
    } else {
      this.names.delete(name);
    }
    return enabled;
  }
}


class FakeStyle {
  constructor(owner) {
    this.owner = owner;
    this.values = Object.create(null);
  }

  setProperty(name, value) {
    this.values[name] = String(value);
  }
}


class FakeElement {
  constructor(tagName, postedMessages) {
    this.tagName = tagName.toUpperCase();
    this.children = [];
    this.dataset = Object.create(null);
    this.classList = new FakeClassList();
    this.style = new FakeStyle(this);
    this.attributes = Object.create(null);
    this.listeners = Object.create(null);
    this.className = "";
    this.id = "";
    this.textContent = "";
    this.checked = false;
    this.min = "";
    this.max = "";
    this.step = "";
    this._type = "";
    this._value = "";
    this.clientWidth = 0;
    if (this.tagName === "IFRAME") {
      const frame = this;
      this.contentWindow = {
        get innerWidth() {
          return Number.parseFloat(frame.style.width) || 0;
        },
        postMessage(message) {
          postedMessages.push(message);
        },
      };
    }
  }

  set type(value) {
    this._type = String(value);
  }

  get type() {
    return this._type;
  }

  set value(value) {
    const serialized = String(value);
    if (
      this.tagName === "INPUT" &&
      this.type === "range" &&
      this.min !== "" &&
      this.max !== "" &&
      this.step !== ""
    ) {
      const minimum = Number(this.min);
      const maximum = Number(this.max);
      const step = Number(this.step);
      const numeric = Math.min(maximum, Math.max(minimum, Number(serialized)));
      const nearest = minimum + Math.round((numeric - minimum) / step) * step;
      this._value = String(Number(nearest.toFixed(12)));
    } else {
      this._value = serialized;
    }
  }

  get value() {
    return this._value;
  }

  appendChild(child) {
    this.children.push(child);
    if (this.tagName === "SELECT" && this.value === "" && child.tagName === "OPTION") {
      this.value = child.value;
    }
    return child;
  }

  addEventListener(type, listener) {
    this.listeners[type] = listener;
  }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
  }

  removeAttribute(name) {
    delete this.attributes[name];
  }

  focus() {}
}


const postedMessages = [];
const fixedElements = Object.create(null);
const documentElement = new FakeElement("html", postedMessages);

function fixed(id, tagName, value = "") {
  const element = new FakeElement(tagName, postedMessages);
  element.id = id;
  element.value = value;
  fixedElements[id] = element;
  return element;
}

fixed("board-title", "h1");
fixed("board-brief", "p");
fixed("view-mode", "select", "compare");
fixed("viewport", "select");
fixed("state", "select");
fixed("reduced-motion", "input");
fixed("design-parameters", "div");
fixed("artboard-grid", "main");
fixed("live-status", "p");

const document = {
  documentElement,
  getElementById(id) {
    return fixedElements[id];
  },
  createElement(tagName) {
    return new FakeElement(tagName, postedMessages);
  },
};

const manifest = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
class FakeResizeObserver {
  constructor(callback) {
    this.callback = callback;
  }

  observe(target) {
    this.callback([{ target }]);
  }
}

const window = {
  DESIGN_BOARD_MANIFEST: manifest,
  ResizeObserver: FakeResizeObserver,
};
const context = vm.createContext({ document, window, Map, Object, Number, String, Set });
const studioSource = fs.readFileSync(process.argv[2], "utf8");
vm.runInContext(studioSource, context, { filename: process.argv[2] });

const parameterLabel = fixedElements["design-parameters"].children.find(function (label) {
  return label.children.some(function (child) {
    return child.id === "parameter-type-scale";
  });
});
const rangeControl = parameterLabel.children.find(function (child) {
  return child.id === "parameter-type-scale";
});
const rangeOutput = parameterLabel.children.find(function (child) {
  return child.tagName === "OUTPUT";
});
const posted = postedMessages[postedMessages.length - 1];
const stages = fixedElements["artboard-grid"].children.map(function (card) {
  return card.children.find(function (child) {
    return child.className === "viewport-stage";
  });
});

function observeLayouts() {
  const observations = [];
  [
    { mode: "compare", stageWidth: 352 },
    { mode: "focus", stageWidth: 1180 },
  ].forEach(function (mode) {
    stages.forEach(function (stage) {
      stage.clientWidth = mode.stageWidth;
    });
    fixedElements["view-mode"].value = mode.mode;
    fixedElements["view-mode"].listeners.change();

    manifest.viewports.forEach(function (viewport) {
      fixedElements.viewport.value = viewport.id;
      fixedElements.viewport.listeners.change();
      observations.push({
        mode: mode.mode,
        viewport: viewport.id,
        selectedWidth: viewport.width,
        stageWidth: mode.stageWidth,
        frames: stages.map(function (stage) {
          const viewportFrame = stage.children[0];
          const frame = viewportFrame.children[0];
          return {
            contentWidth: frame.contentWindow.innerWidth,
            scale: Number(frame.dataset.previewScale || 0),
            wrapperWidth: Number.parseFloat(viewportFrame.style.width) || 0,
            overflowX: viewportFrame.style.overflowX || "",
          };
        }),
      });
    });
  });
  return observations;
}

process.stdout.write(
  JSON.stringify({
    nativeValue: rangeControl.value,
    outputValue: rangeOutput.textContent,
    liveStatus: fixedElements["live-status"].textContent,
    postedValue: posted.parameters["type-scale"],
    frameSandboxes: stages.map(function (stage) {
      return stage.children[0].children[0].attributes.sandbox || "";
    }),
    layouts: observeLayouts(),
  })
);
