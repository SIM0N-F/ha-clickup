/* Foldable to-do list card, part of the ClickUp integration for Home Assistant. */
const SEP = " › ";
const DONE = "done";
const plural = (n, one, many) => `${n} ${n > 1 ? many : one}`;
const TEXTS = {
  en: {
    card: "ClickUp tasks",
    about: "A to-do list with subtasks that fold",
    no_entity: "Choose a to-do list",
    failed: "ClickUp did not answer",
    today: "today",
    tomorrow: "tomorrow",
    late: (d) => `overdue, ${d}`,
    steps: (n) => plural(n, "subtask", "subtasks"),
    steps_done: "subtasks done",
    ask: (n) => `${plural(n, "subtask", "subtasks")} left. Complete everything?`,
    yes: "Yes, complete all",
    cancel: "Cancel",
    save: "Save",
    add_step: "+ Subtask",
    new_step: "New subtask",
    edit: "Edit",
    name: "Task name",
    due: "Due date",
    todo: (n) => `${n} to do`,
    empty: "Nothing to do here.",
    offline: "ClickUp cannot be reached right now.",
    loading: "Loading…",
    add_task: "Add a task",
    add: "Add",
    done: (n) => `Completed (${n})`,
  },
  fr: {
    card: "Tâches ClickUp",
    about: "Une liste de tâches dont les sous-tâches se replient",
    no_entity: "Choisis une liste de tâches",
    failed: "ClickUp n'a pas répondu",
    today: "aujourd'hui",
    tomorrow: "demain",
    late: (d) => `en retard, ${d}`,
    steps: (n) => plural(n, "étape", "étapes"),
    steps_done: "étapes finies",
    ask: (n) => `Il reste ${plural(n, "étape", "étapes")}. Tout terminer ?`,
    yes: "Oui, tout terminer",
    cancel: "Annuler",
    save: "Enregistrer",
    add_step: "+ Étape",
    new_step: "Nouvelle étape",
    edit: "Modifier",
    name: "Nom de la tâche",
    due: "Date prévue",
    todo: (n) => `${n} à faire`,
    empty: "Rien à faire ici.",
    offline: "ClickUp n'est pas joignable pour le moment.",
    loading: "Chargement…",
    add_task: "Ajouter une tâche",
    add: "Ajouter",
    done: (n) => `Terminées (${n})`,
  },
};
const texts = (lang) => TEXTS[(lang || "en").split("-")[0]] || TEXTS.en;
const CSS = `
:host{display:block}
ha-card,.c{display:block;box-sizing:border-box;padding:14px 10px 10px;background:var(--ha-card-background,var(--card-background-color,#fff));color:var(--primary-text-color,#212121)}
.h{display:flex;align-items:center;gap:8px;padding:0 8px 8px;font-size:18px;font-weight:600}
.h span{flex:1}
.h small,.n,.d{font-weight:400;font-size:13px;color:var(--secondary-text-color,#727272)}
.r{display:flex;align-items:center;min-height:44px;border-radius:12px;padding-left:calc(var(--l,0)*26px)}
button{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0;cursor:pointer;-webkit-tap-highlight-color:transparent}
button:focus-visible,input:focus-visible{outline:2px solid var(--primary-color,#2f9e8f);outline-offset:-2px;border-radius:10px}
.k{flex:none;width:44px;height:44px;display:grid;place-items:center}
.k i{width:20px;height:20px;box-sizing:border-box;border:2px solid var(--secondary-text-color,#727272);border-radius:6px;display:grid;place-items:center}
.k[aria-checked=true] i{background:var(--primary-color,#2f9e8f);border-color:var(--primary-color,#2f9e8f)}
.k[aria-checked=true] i:after{content:"";width:9px;height:4px;border:solid #fff;border-width:0 0 2px 2px;transform:translateY(-1px) rotate(-45deg)}
.t{flex:1;min-width:0;min-height:44px;text-align:left;display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:4px 8px 4px 0;line-height:1.3}
.t b{font-weight:500;overflow-wrap:anywhere}
.g{padding-left:12px}
.f b{text-decoration:line-through;opacity:.55}
.d.w{color:var(--error-color,#c4512f);font-weight:600}
.d.j{color:var(--warning-color,#c07a1c);font-weight:600}
.v{flex:none;width:9px;height:9px;margin:0 14px 0 6px;border:solid var(--secondary-text-color,#727272);border-width:0 2px 2px 0;transform:rotate(-45deg);transition:transform .15s}
.o .v{transform:rotate(45deg)}
.a{display:flex;flex-wrap:wrap;gap:8px;padding:4px 8px 10px calc(var(--l,0)*26px + 44px);align-items:center}
.a p{margin:0;flex:1 1 100%}
.a button,.z button{min-height:40px;padding:0 14px;border-radius:20px;background:rgba(127,127,127,.14);font-size:14px}
.a button.p,.z button{background:var(--primary-color,#2f9e8f);color:var(--text-primary-color,#fff)}
.a button:disabled{opacity:.5}
input{font:inherit;color:inherit;box-sizing:border-box;min-height:40px;padding:0 12px;border-radius:12px;border:1px solid var(--divider-color,#c4c4c4);background:transparent;flex:1 1 150px;min-width:0;color-scheme:light dark}
.z{display:flex;gap:8px;padding:8px}
.e{padding:8px;color:var(--error-color,#c4512f)}
.q{padding:10px;color:var(--secondary-text-color,#727272)}
@media (prefers-reduced-motion:reduce){.v{transition:none}}
`;
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};
const btn = (cls, text, on) => {
  const b = el("button", cls, text);
  b.type = "button";
  b.addEventListener("click", on);
  return b;
};
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

class ClickUpTasksCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity) throw new Error(texts(navigator.language).no_entity);
    const changed = this._c?.entity !== config.entity;
    this._c = config;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      const style = el("style");
      style.textContent = CSS;
      this._box = el(customElements.get("ha-card") ? "ha-card" : "div", "c");
      this.shadowRoot.append(style, this._box);
    }
    if (changed) {
      this._items = undefined;
      this._mode = undefined;
      try {
        this._open = new Set(JSON.parse(localStorage.getItem(this._key) || "[]"));
      } catch (_) {
        this._open = new Set();
      }
      this._stop();
      this._start();
    }
    this._draw();
  }
  static getStubConfig(hass) {
    const lists = Object.keys(hass.states).filter((id) => id.startsWith("todo."));
    return { entity: lists.find((id) => id.startsWith("todo.clickup_")) || lists[0] || "" };
  }
  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { domain: "todo" } } },
        { name: "title", selector: { text: {} } },
      ],
    };
  }
  get _lang() {
    return this._hass?.locale?.language || this._hass?.language || navigator.language;
  }
  get _t() {
    return texts(this._lang);
  }
  get _key() {
    return `clickup-tasks-card:${this._c.entity}`;
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const state = hass.states[this._c?.entity]?.state;
    if (first || state !== this._state) {
      this._state = state;
      this._start();
      if (!this._mode) this._draw();
    }
  }
  connectedCallback() {
    this._start();
  }
  disconnectedCallback() {
    this._stop();
  }
  getCardSize() {
    return 2 + (this._items?.length || 1);
  }
  getGridOptions() {
    return { columns: 12, rows: "auto" };
  }
  _start() {
    if (this._sub || !this._hass || !this.isConnected || !this._c) return;
    if (!this._hass.states[this._c.entity]) return;
    const sub = this._hass.connection.subscribeMessage(
      (m) => {
        if (this._sub !== sub) return;
        this._items = m.items || [];
        if (!this._mode) this._draw();
      },
      { type: "todo/item/subscribe", entity_id: this._c.entity }
    );
    this._sub = sub;
    sub.catch(() => {
      if (this._sub === sub) this._sub = undefined;
    });
  }
  _stop() {
    const sub = this._sub;
    this._sub = undefined;
    if (sub) sub.then((off) => off()).catch(() => {});
  }
  _tree() {
    const roots = [];
    const seen = [];
    for (const item of this._items || []) {
      const node = { ...item, name: item.summary, kids: [] };
      let parent;
      for (let i = seen.length - 1; i >= 0; i--) {
        if (item.summary.startsWith(seen[i].summary + SEP)) {
          parent = seen[i];
          break;
        }
      }
      if (parent) {
        node.name = item.summary.slice(parent.summary.length + SEP.length);
        parent.kids.push(node);
      } else roots.push(node);
      seen.push(node);
    }
    return roots;
  }
  /* Open tasks only. The open subtasks of a completed task move up one level. */
  _todo(nodes) {
    return nodes.flatMap((n) => (n.status === "completed" ? this._todo(n.kids).map((k) => ({ ...k, name: k.summary })) : [n]));
  }
  _left(node) {
    return node.kids.reduce((n, k) => n + (k.status === "completed" ? 0 : 1) + this._left(k), 0);
  }
  async _do(service, data) {
    this._error = undefined;
    this._busy = true;
    try {
      await this._hass.callService("todo", service, data, { entity_id: this._c.entity });
      return true;
    } catch (err) {
      this._error = err?.message || this._t.failed;
      return false;
    } finally {
      this._busy = false;
    }
  }
  _set(mode) {
    this._mode = mode;
    this._draw();
    this.shadowRoot.querySelector(".a input")?.focus();
  }
  _toggle(node) {
    this._open.has(node.uid) ? this._open.delete(node.uid) : this._open.add(node.uid);
    try {
      const known = new Set((this._items || []).map((i) => i.uid));
      localStorage.setItem(this._key, JSON.stringify([...this._open].filter((u) => u === DONE || known.has(u))));
    } catch (_) {}
    this._mode = undefined;
    this._draw();
  }
  async _check(nodes, status) {
    if (this._busy) return;
    this._mode = undefined;
    const before = this._items;
    const uids = new Set(nodes.map((n) => n.uid));
    this._items = this._items.map((i) => (uids.has(i.uid) ? { ...i, status } : i));
    this._draw();
    for (const node of nodes) {
      if (!(await this._do("update_item", { item: node.uid, status }))) {
        this._items = before;
        break;
      }
    }
    if (!this._mode) this._draw();
  }
  _due(node) {
    if (!node.due) return;
    const today = iso(new Date());
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const timed = node.due.length > 10;
    const when = new Date(timed ? node.due : `${node.due}T12:00:00`);
    const day = iso(when);
    let text = day === today ? this._t.today : day === iso(tomorrow) ? this._t.tomorrow : when.toLocaleDateString(this._lang, { weekday: "short", day: "numeric", month: "short" });
    if (timed) text += ` ${when.toLocaleTimeString(this._lang, { hour: "2-digit", minute: "2-digit" })}`;
    const now = node.status !== "completed";
    const late = now && day < today;
    return el("span", late ? "d w" : now && day === today ? "d j" : "d", late ? this._t.late(text) : text);
  }
  _rows(nodes, level, out) {
    for (const node of nodes) {
      const done = node.status === "completed";
      const has = !done && node.kids.some((k) => k.status !== "completed");
      const open = has && this._open.has(node.uid);
      const row = el("div", `r${done ? " f" : ""}${open ? " o" : ""}`);
      row.style.setProperty("--l", level);
      const left = this._left(node);
      const all = (n) => n.kids.flatMap((k) => [...all(k), k]).filter((k) => k.status !== "completed");
      const box = btn("k", undefined, () => {
        if (!done && left) this._set({ ask: node.uid });
        else this._check([node], done ? "needs_action" : "completed");
      });
      box.setAttribute("role", "checkbox");
      box.setAttribute("aria-checked", done);
      box.setAttribute("aria-label", node.name);
      box.append(el("i"));
      const text = btn("t", undefined, () => (has ? this._toggle(node) : this._set(this._mode?.edit === node.uid ? undefined : { edit: node.uid })));
      if (has) text.setAttribute("aria-expanded", open);
      text.append(el("b", "", node.name));
      if (!done && node.kids.length) text.append(el("span", "n", left ? this._t.steps(left) : this._t.steps_done));
      const due = this._due(node);
      if (due) text.append(due);
      row.append(box, text);
      if (has) row.append(el("span", "v"));
      out.append(row);
      const mode = this._mode;
      if (mode?.ask === node.uid) {
        const a = this._panel(level);
        a.append(el("p", "", this._t.ask(left)), btn("p", this._t.yes, () => this._check([...all(node), node], "completed")), btn("", this._t.cancel, () => this._set()));
        out.append(a);
      }
      if (mode?.edit === node.uid) out.append(this._edit(node, level));
      if (mode?.step === node.uid) out.append(this._step(node, level));
      if (open) {
        this._rows(this._todo(node.kids), level + 1, out);
        if (!mode) {
          const a = this._panel(level);
          a.append(btn("", this._t.add_step, () => this._set({ step: node.uid })), btn("", this._t.edit, () => this._set({ edit: node.uid })));
          out.append(a);
        }
      }
    }
  }
  _panel(level) {
    const a = el("div", "a");
    a.style.setProperty("--l", level);
    return a;
  }
  _form(level, save) {
    const a = this._panel(level);
    const send = btn("p", this._t.save, async () => {
      if (this._busy) return;
      send.disabled = true;
      const ok = await save();
      if (ok) this._set();
      else {
        send.disabled = false;
        a.querySelector(".e")?.remove();
        if (this._error) a.append(el("p", "e", this._error));
      }
    });
    a.addEventListener("keydown", (ev) => {
      ev.stopPropagation();
      if (ev.key === "Enter" && ev.target.tagName === "INPUT") send.click();
      if (ev.key === "Escape") this._set();
    });
    return [a, send, btn("", this._t.cancel, () => this._set())];
  }
  _edit(node, level) {
    const name = el("input");
    name.value = node.name;
    name.setAttribute("aria-label", this._t.name);
    const date = el("input");
    date.type = "date";
    date.value = (node.due || "").slice(0, 10);
    date.setAttribute("aria-label", this._t.due);
    const [a, send, cancel] = this._form(level, async () => {
      const data = { item: node.uid };
      const text = name.value.trim();
      if (text && text !== node.name) data.rename = node.summary.slice(0, node.summary.length - node.name.length) + text;
      if (date.value !== (node.due || "").slice(0, 10)) data.due_date = date.value || null;
      return Object.keys(data).length === 1 || this._do("update_item", data);
    });
    a.append(name, date, send);
    if (!node.kids.some((k) => k.status !== "completed") && node.status !== "completed") a.append(btn("", this._t.add_step, () => this._set({ step: node.uid })));
    a.append(cancel);
    return a;
  }
  _step(node, level) {
    const name = el("input");
    name.placeholder = this._t.new_step;
    name.setAttribute("aria-label", this._t.new_step);
    const [a, send, cancel] = this._form(level, async () => {
      const text = name.value.trim();
      if (!text) return true;
      this._open.add(node.uid);
      return this._do("add_item", { item: node.summary + SEP + text });
    });
    a.append(name, send, cancel);
    return a;
  }
  _draw() {
    if (!this._box || !this._c) return;
    const kept = this._box.querySelector(".z input")?.value || "";
    const out = document.createDocumentFragment();
    const state = this._hass?.states[this._c.entity];
    const head = el("div", "h");
    head.append(el("span", "", this._c.title || state?.attributes.friendly_name || this._c.entity));
    out.append(head);
    if (this._error && !this._mode) out.append(el("div", "e", this._error));
    if (!state || state.state === "unavailable") out.append(el("div", "q", this._t.offline));
    else if (!this._items) out.append(el("div", "q", this._t.loading));
    else {
      const tree = this._tree();
      const todo = this._todo(tree);
      const done = this._items.filter((i) => i.status === "completed").map((i) => ({ ...i, name: i.summary, kids: [] }));
      head.append(el("small", "", todo.length ? this._t.todo(todo.length) : ""));
      if (!todo.length) out.append(el("div", "q", this._t.empty));
      this._rows(todo, 0, out);
      const add = el("div", "z");
      const input = el("input");
      input.placeholder = this._t.add_task;
      input.setAttribute("aria-label", this._t.add_task);
      input.value = kept;
      const send = async () => {
        const text = input.value.trim();
        if (!text || this._busy) return;
        if (await this._do("add_item", { item: text })) input.value = "";
        this._mode = undefined;
        this._draw();
      };
      input.addEventListener("focus", () => (this._mode ??= { add: true }));
      input.addEventListener("blur", () => {
        if (this._mode?.add) this._mode = undefined;
      });
      input.addEventListener("keydown", (ev) => {
        ev.stopPropagation();
        if (ev.key === "Enter") send();
      });
      add.append(input, btn("", this._t.add, send));
      out.append(add);
      if (done.length) {
        const open = this._open.has(DONE);
        const row = el("div", `r g${open ? " o" : ""}`);
        const text = btn("t", undefined, () => this._toggle({ uid: DONE }));
        text.setAttribute("aria-expanded", open);
        text.append(el("span", "n", this._t.done(done.length)));
        row.append(text, el("span", "v"));
        out.append(row);
        if (open) this._rows(done, 0, out);
      }
    }
    this._box.replaceChildren(out);
  }
}
if (!customElements.get("clickup-tasks-card")) {
  customElements.define("clickup-tasks-card", ClickUpTasksCard);
  const t = texts(document.documentElement.lang || navigator.language);
  (window.customCards ??= []).push({
    type: "clickup-tasks-card",
    name: t.card,
    description: t.about,
    documentationURL: "https://github.com/SIM0N-F/ha-clickup",
  });
}
