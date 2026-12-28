import { history } from "./records-api.js";
import { historyPanel } from "./history-view.js";

export function historyView(root, signal) {
  const panel = historyPanel(root, load);
  let revision = 0;
  async function load() {
    const version = ++revision;
    panel.loading();
    try {
      const rows = await history(panel.sort(), signal);
      if (!signal.aborted && version === revision) panel.display(rows);
    } catch (error) {
      if (!signal.aborted && version === revision) panel.failure(error);
    }
  }
  load();
}
