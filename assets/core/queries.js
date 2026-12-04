import { initStore } from "@rdf/store.js";
import { createQueryService } from "@rdf/queryService.js";
import { bus } from "@core/events.js";

class QueriesApp {
  constructor() {
    this.store = null;
    this.qs = null;
    this._initPromise = null;
  }

  async init() {
    if (this._initPromise) return this._initPromise;
    this._initPromise = (async () => {
      this.store = await initStore();
      this.qs = createQueryService(this.store, {
        // One place tells the panes that the data changed.
        onUpdate: ({ source }) => bus.emit("store:changed", { source }),
      });
    })();
    return this._initPromise;
  }

  // Convenience: run a query file and get a QueryResult back (rows/update)
  async runPath(queryPath, fetchOpts = { cache: "no-store", bust: true }) {
    await this.init();
    return this.qs.runPath(queryPath, fetchOpts);
  }

  // Convenience: run inline query text and get a QueryResult back (rows/update)
  async runText(queryText, { source = "inline" } = {}) {
    await this.init();
    return this.qs.runText(queryText, { source });
  }

  // Keep this exactly (Table/Editor panes often want raw binding terms)
  async selectBindings(queryText) {
    await this.init();

    const q = String(queryText || "").trim();
    const res = this.store.query(q);

    const rows = [];
    for (const binding of res) {
      const row = {};
      for (const [name, term] of binding) {
        row[name] = { value: term.value, term };
      }
      rows.push(row);
    }
    return rows;
  }
}

export default new QueriesApp();
