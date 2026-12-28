/* The HA2ATV Notifications settings page. Plain browser code, with nothing to build. */

const DOMAIN = "ha2atv_notifications";
const ROWS = [
  ["text_size"],
  ["icon_size"],
  ["icon_color", "icon_color_note"],
  ["background"],
  ["time", "time_note"],
  ["door_note", "door_note_note"],
  ["show_notifications", "show_notifications_note"],
  ["show_sign_ins", "show_sign_ins_note"],
  ["keep_copy", "keep_copy_note"],
];

const STYLE = `
  :host {
    display: block;
    min-height: 100%;
    background: var(--primary-background-color);
    color: var(--primary-text-color);
    font-family: var(--ha-font-family-body, Roboto, system-ui, sans-serif);
    font-size: 16px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }
  * { box-sizing: border-box; }
  header {
    position: sticky;
    top: 0;
    z-index: 2;
    display: flex;
    align-items: center;
    gap: 8px;
    height: var(--header-height, 56px);
    padding: 0 12px;
    background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, #fff);
    border-bottom: var(--app-header-border-bottom, none);
  }
  h1 { margin: 0; font-size: 20px; font-weight: 400; }
  .back {
    display: grid;
    place-items: center;
    width: 48px;
    height: 48px;
    border-radius: 50%;
    color: inherit;
  }
  [dir="rtl"] .back svg { transform: scaleX(-1); }
  main {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 24px;
    align-items: start;
    max-width: 1040px;
    margin: 0 auto;
    padding: 24px 16px 40px;
  }
  .card {
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: 1px solid var(--ha-card-border-color, var(--divider-color));
    border-radius: var(--ha-card-border-radius, 12px);
  }
  .preview { position: sticky; top: calc(var(--header-height, 56px) + 24px); padding: 16px; }
  .screen {
    aspect-ratio: 16 / 9;
    padding: 4% 4% 0;
    border-radius: 8px;
    background: #24403f;
    overflow: hidden;
  }
  .popup { width: 66%; margin-left: auto; border-radius: 18px; overflow: hidden; background: #4b6361; }
  .popup img { display: block; width: 100%; min-height: 40px; }
  .door {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 16px;
    color: #fff;
    font-size: 13px;
    font-weight: 500;
  }
  .top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  h2 { margin: 0; font-size: 16px; font-weight: 500; }
  /* Tabs for the picture, kept unlike the settings so they don't read as one. */
  .views { display: flex; gap: 20px; }
  .views label { font-size: 14px; }
  .views input { width: 100%; height: 100%; }
  .views span {
    display: grid;
    place-items: center;
    min-height: 40px;
    color: var(--secondary-text-color);
    border-bottom: 2px solid transparent;
  }
  .views input:checked + span { color: var(--primary-text-color); border-color: var(--primary-color); }
  .test { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-top: 16px; }
  button {
    min-height: 40px;
    padding: 8px 20px;
    border: 0;
    border-radius: 20px;
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
    font: inherit;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
  }
  .status { font-size: 14px; color: var(--secondary-text-color); }
  .error { color: var(--error-color); }
  fieldset { min-width: 0; margin: 0; padding: 16px; border: 0; }
  fieldset + fieldset { border-top: 1px solid var(--divider-color); }
  legend { float: left; width: 100%; padding: 0; margin-bottom: 8px; font-weight: 500; }
  .segments, .swatches, .note { clear: both; }
  .words { display: block; margin-top: 8px; }
  .words[hidden] { display: none; }
  .words input {
    position: static;
    box-sizing: border-box;
    width: 100%;
    min-height: 44px;
    padding: 8px 12px;
    border: 1px solid var(--secondary-text-color);
    border-radius: 10px;
    background: var(--card-background-color, #fff);
    color: var(--primary-text-color);
    font: inherit;
    font-size: 16px;
    opacity: 1;
    cursor: text;
  }
  .note { margin: 8px 0 0; font-size: 14px; color: var(--secondary-text-color); }
  .segments {
    display: flex;
    gap: 4px;
    padding: 4px;
    border-radius: 10px;
    background: var(--secondary-background-color);
  }
  label { position: relative; cursor: pointer; }
  input { position: absolute; inset: 0; margin: 0; opacity: 0; cursor: pointer; }
  .segments label { flex: 1 1 0; text-align: center; font-size: 14px; }
  .segments span {
    display: grid;
    place-items: center;
    height: 100%;
    min-height: 36px;
    padding: 4px 8px;
    border-radius: 7px;
  }
  .segments input { width: 100%; height: 100%; }
  .segments input:checked + span {
    background: var(--card-background-color, #fff);
    box-shadow: inset 0 0 0 2px var(--primary-color);
    font-weight: 500;
  }
  .switches, .none { clear: both; }
  .none { margin: 0; font-size: 14px; }
  .switches label {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    min-height: 48px;
    font-size: 14px;
  }
  .switches label + label { border-top: 1px solid var(--divider-color); }
  .switches input { width: 100%; height: 100%; }
  .switches b { min-width: 0; padding: 4px 0; font-weight: 400; overflow-wrap: anywhere; }
  .switches span {
    position: relative;
    order: 1;
    flex: none;
    width: 44px;
    height: 26px;
    border-radius: 13px;
    background: var(--secondary-background-color);
    box-shadow: inset 0 0 0 2px var(--secondary-text-color);
  }
  .switches span::after {
    content: "";
    position: absolute;
    inset-inline-start: 6px;
    top: 6px;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: var(--secondary-text-color);
  }
  .switches input:checked + span { background: var(--primary-color); box-shadow: none; }
  .switches input:checked + span::after {
    inset-inline-start: 21px;
    top: 4px;
    width: 18px;
    height: 18px;
    background: #fff;
  }
  .swatches { display: flex; flex-wrap: wrap; gap: 4px; margin-left: -4px; }
  .swatches label { width: 44px; height: 44px; padding: 4px; }
  .swatches input { width: 44px; height: 44px; }
  .swatches span { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 9px; color: #fff; }
  .swatches svg { opacity: 0; }
  .swatches input:checked + span svg { opacity: 1; }
  input:focus-visible + span, button:focus-visible, a:focus-visible {
    outline: 2px solid var(--primary-text-color);
    outline-offset: 2px;
  }
  .more { grid-column: 1 / -1; margin: 0; font-size: 14px; }
  .more a { color: var(--primary-color); }
  @media (max-width: 760px) {
    main { grid-template-columns: minmax(0, 1fr); gap: 16px; padding-top: 16px; }
    /* Only the picture stays in view while the settings scroll under it. */
    .preview { display: contents; }
    .screen {
      position: sticky;
      top: calc(var(--header-height, 56px) + 8px);
      z-index: 1;
      box-shadow: 0 0 0 8px var(--primary-background-color);
    }
    .popup { border-radius: 14px; }
    .door { padding: 5px 12px; font-size: 12px; }
    .top { margin-bottom: -8px; }
    .preview .note, .test { margin-top: 0; }
    .segments span { padding: 4px; }
    /* Longer words get more of the width. */
    .segments label { flex: 1 1 auto; }
  }
`;

const icon = (path, size = 24) =>
  `<svg viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"><path fill="currentColor" d="${path}"/></svg>`;
const BACK = icon("M20 11v2H8l5.5 5.5-1.42 1.42L4.16 12l7.92-7.92L13.5 5.5 8 11z");
const CHECK = icon("M21 7 9 19l-5.5-5.5 1.41-1.41L9 16.17 19.59 5.59z", 20);
const CAMERA = icon(
  "M12 2a8 8 0 0 0-3 15.42V20H7v2h10v-2h-2v-2.58A8 8 0 0 0 12 2m0 2a6 6 0 1 1 0 12 6 6 0 0 1 0-12m0 3a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
);

const element = (tag, properties = {}, ...children) => {
  const made = Object.assign(document.createElement(tag), properties);
  made.append(...children);
  return made;
};

class AlertsSettings extends HTMLElement {
  #hass;
  #ready = false;
  #sample = "one";
  #saving = Promise.resolve();
  #newest = 0;

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  /* Home Assistant sets this again on every change in the house. */
  set hass(hass) {
    const first = !this.#hass;
    this.#hass = hass;
    if (first) this.#start();
  }

  async #start() {
    this.shadowRoot.append(element("style", { textContent: STYLE }));
    try {
      await this.#hass.loadBackendTranslation("selector", DOMAIN);
      this.localize = await this.#hass.loadBackendTranslation("config_panel", DOMAIN);
      this.data = await this.#ask("settings");
      this.#build();
      await this.#draw();
    } catch (error) {
      console.error("HA2ATV Notifications:", error);
      if (this.#ready) this.#say("no_answer", true);
      else {
        const text = this.#text("load_failed") || "Settings could not load. Reload the page.";
        this.shadowRoot.append(element("p", { textContent: text, style: "padding: 24px" }));
      }
    }
  }

  #ask(command, rest = {}) {
    return this.#hass.callWS({ type: `${DOMAIN}/${command}`, ...rest });
  }

  #text(key) {
    return this.localize?.(`component.${DOMAIN}.config_panel.${key}`);
  }

  #choice(setting, value) {
    if (typeof value === "boolean") return this.#text(value ? "on" : "off");
    const name = setting === "icon_color" ? "color" : setting;
    return this.localize(`component.${DOMAIN}.selector.${name}.options.${value}`);
  }

  #build() {
    const page = element("div", { dir: getComputedStyle(this).direction });
    const back = element("a", {
      className: "back",
      href: `/config/integrations/integration/${DOMAIN}`,
      innerHTML: BACK,
    });
    back.setAttribute("aria-label", this.#text("back"));
    back.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      history.pushState(null, "", back.getAttribute("href"));
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    });

    this.picture = element("img", { alt: "" });
    this.status = element("span", { className: "status" });
    this.status.setAttribute("role", "status");
    const door = element("div", { className: "door", innerHTML: CAMERA });
    door.append(element("span", { textContent: this.#text("someone") }));
    const views = this.#segments("sample", ["one", "list"], "one", (value) =>
      this.#text(value === "one" ? "one_notification" : "list"),
    );
    views.className = "views";
    views.setAttribute("role", "radiogroup");
    views.setAttribute("aria-label", this.#text("preview"));
    views.addEventListener("change", (event) => {
      this.#sample = event.target.value;
      this.#say("");
      this.#redraw();
    });
    const test = element("button", { type: "button", textContent: this.#text("send_test") });
    test.addEventListener("click", () => this.#test());

    const preview = element(
      "section",
      { className: "card preview" },
      element(
        "div",
        { className: "top" },
        element("h2", { textContent: this.#text("preview") }),
        views,
      ),
      element(
        "div",
        { className: "screen" },
        element("div", { className: "popup" }, this.picture, door),
      ),
      element("p", { className: "note", textContent: this.#text("someone_note") }),
      element("div", { className: "test" }, test, this.status),
    );
    const settings = element("section", { className: "card" });
    for (const [setting, note] of ROWS) settings.append(this.#row(setting, note));
    settings.append(this.#categories());

    page.append(
      element("header", {}, back, element("h1", { textContent: this.#text("title") })),
      element(
        "main",
        {},
        preview,
        settings,
        element(
          "p",
          { className: "more" },
          element("a", {
            href: "https://ha2atv.info",
            target: "_blank",
            rel: "noopener",
            textContent: this.#text("ha2atv"),
          }),
        ),
      ),
    );
    this.shadowRoot.append(page);
    this.#ready = true;
  }

  #row(setting, note) {
    const choices = this.data.choices[setting];
    const now = this.data.settings[setting];
    const controls =
      setting === "icon_color"
        ? this.#swatches(setting, choices, now)
        : this.#segments(setting, choices, now, (value) => this.#choice(setting, value));
    const row = element(
      "fieldset",
      {},
      element("legend", { textContent: this.#text(setting) }),
      controls,
    );
    if (setting === "door_note") row.append(this.#noteText(now));
    if (note) row.append(element("p", { className: "note", textContent: this.#text(note) }));
    row.addEventListener("change", (event) =>
      this.#save(setting, choices.find((value) => String(value) === event.target.value)),
    );
    return row;
  }

  /* The owner's own words. Left empty, it goes back to the ones it came with. */
  #noteText(shown) {
    const setting = "door_note_text";
    const { text, longest } = this.data.door_note;
    const input = element("input", {
      type: "text",
      name: setting,
      value: this.data.settings[setting],
      placeholder: text,
      maxLength: longest,
    });
    input.setAttribute("aria-label", this.#text(setting));
    input.addEventListener("change", (event) => {
      event.stopPropagation();
      input.value = input.value.trim() || text;
      this.#save(setting, input.value);
    });
    this.noteText = element("label", { className: "words", hidden: !shown }, input);
    return this.noteText;
  }

  #categories() {
    const row = element(
      "fieldset",
      {},
      element("legend", { textContent: this.#text("categories") }),
    );
    const some = this.data.categories;
    if (some.length) {
      const list = element("div", { className: "switches" });
      for (const { name, on } of some) {
        const input = element("input", { type: "checkbox", checked: on });
        input.setAttribute("role", "switch");
        input.addEventListener("change", () => this.#switch(name, input));
        list.append(element("label", {}, input, element("span"), element("b", { textContent: name })));
      }
      row.append(list);
    } else {
      row.append(element("p", { className: "none", textContent: this.#text("no_categories") }));
    }
    const note = this.#text(some.length ? "categories_note" : "no_categories_note");
    row.append(element("p", { className: "note", textContent: note }));
    return row;
  }

  #switch(name, input) {
    const on = input.checked;
    this.#say("");
    this.#saving = this.#saving
      .then(() => this.#ask("category", { name, on }))
      .catch((error) => {
        this.#fail(error, "failed");
        input.checked = !on;
      });
  }

  #segments(name, choices, now, label) {
    const group = element("div", { className: "segments" });
    for (const value of choices) {
      group.append(
        element(
          "label",
          {},
          element("input", { type: "radio", name, value: String(value), checked: value === now }),
          element("span", { textContent: label(value) }),
        ),
      );
    }
    return group;
  }

  #swatches(name, choices, now) {
    const group = element("div", { className: "swatches" });
    for (const value of choices) {
      const input = element("input", { type: "radio", name, value, checked: value === now });
      input.setAttribute("aria-label", this.#choice(name, value));
      const swatch = element("span", { innerHTML: CHECK });
      swatch.style.background = this.data.colors[value];
      group.append(element("label", { title: this.#choice(name, value) }, input, swatch));
    }
    return group;
  }

  /* Saves go one after another, so quick clicks cannot finish out of order. */
  #save(setting, value) {
    this.#say("");
    this.#saving = this.#saving
      .then(() => this.#ask("save", { settings: { [setting]: value } }))
      .then(() => {
        this.data.settings[setting] = value;
        if (setting === "door_note") this.noteText.hidden = !value;
        this.#redraw();
      })
      .catch((error) => {
        this.#fail(error, "failed");
        const kept = String(this.data.settings[setting]);
        for (const input of this.shadowRoot.querySelectorAll(`input[name="${setting}"]`))
          if (input.type === "text") {
            // Words typed since then are still waiting to be saved.
            if (input.value === value) input.value = kept;
          } else input.checked = input.value === kept;
      });
  }

  async #draw() {
    const turn = ++this.#newest;
    const { image } = await this.#ask("preview", { sample: this.#sample });
    if (turn === this.#newest) this.picture.src = image;
  }

  #redraw() {
    this.#draw().catch((error) => this.#fail(error, "no_answer"));
  }

  async #test() {
    this.#say("");
    try {
      await this.#saving;
      const { waiting } = await this.#ask("test");
      this.#say(waiting ? "waiting" : "sent");
    } catch (error) {
      this.#fail(error, "no_answer");
    }
  }

  #fail(error, key) {
    console.error("HA2ATV Notifications:", error);
    this.#say(key, true);
  }

  #say(key, wrong = false) {
    this.status.textContent = key ? this.#text(key) : "";
    this.status.classList.toggle("error", wrong);
  }
}

if (!customElements.get("ha2atv-notifications-settings"))
  customElements.define("ha2atv-notifications-settings", AlertsSettings);
