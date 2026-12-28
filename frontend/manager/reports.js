import { notice } from "../shared/ui.js";
import { listView } from "../shared/lists.js";
import { reportsApi } from "./reports-api.js";
import { reportPanel } from "./reports-view.js";

export async function reportsView(root, signal) {
  const remote = reportsApi(signal);
  try {
    const terms = await remote.terms();
    if (!terms.length) { root.append(notice("No terms available.")); return; }
    reportPanel(root, terms, (body, key, spec) => {
      listView(body, { ...spec, load: query => remote.report(key, query) }, signal);
    });
  } catch (error) { if (!signal.aborted) root.append(notice(error.message, true)); }
}
