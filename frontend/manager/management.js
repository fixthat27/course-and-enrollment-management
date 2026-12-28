import { button, element, notice, submitOnce } from "../shared/ui.js";
import { importForm } from "./imports/bulk-import.js";
import { templates } from "./imports/import-schema.js";
import { lecturerPicker } from "./lecturer-picker.js";
import { managementApi } from "./management-api.js";
import { formError, formValues, managedResources, requestBody } from "./management-schema.js";
import { recordForm, rowActions } from "./management-view.js";
import { participation } from "./participation.js";

export { managedResources };

export function managementTools(head, key, open) {
  const [resource, label] = managedResources[key];
  const create = button("Create " + label, () => open("Create " + label), true);
  if (templates[key]) {
    const actions = element("div", "d-flex flex-wrap gap-2");
    actions.append(button("Import file", () => open("Import " + resource)), create);
    head.append(actions);
  } else head.append(create);
  return row => rowActions(key, row, open);
}

// Opens the screen for one action: import, course lecturers, or a create, edit or assign form.
export async function managementForm(root, key, id, action, signal, back) {
  const [resource, label] = managedResources[key];
  if (templates[key] && action === "Import " + resource) {
    return importForm(root, key, resource, signal, back);
  }
  const remote = managementApi(signal);
  const assigning = action === "Assign lecturer";
  const cancel = button("Back", () => back());
  root.append(notice("Loading " + label + "…"));
  try {
    const row = id ? await remote.record(resource, id) : {};
    if (action === "Course lecturers") {
      await participation(root, row, remote, signal, back);
      return;
    }
    const options = await remote.formOptions(key, id);
    const view = recordForm({ key, row, options, assigning, cancel });
    const { form, controls, feedback } = view;
    if (form.elements.lecturer_id) await lecturerPicker(view, row, options.offerings, assigning, remote, signal);

    const values = () => formValues(new FormData(form));
    const initial = values();
    async function send(request, message) {
      form.inert = true;
      try {
        await request();
        if (!signal.aborted) back(message);
      } catch (error) {
        if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
      } finally { form.inert = false; }
    }
    submitOnce(form, async () => {
      const fields = values();
      const problem = formError(key, fields, initial, id);
      if (problem) {
        feedback.replaceChildren(notice(problem, true));
        return;
      }
      const body = requestBody(fields, initial, id && !assigning);
      if (!Object.keys(body).length) {
        feedback.replaceChildren(notice("No fields have changed."));
        return;
      }
      await send(() => assigning ? remote.assign(id, body)
        : id ? remote.update(resource, id, body) : remote.create(resource, body), "Changes saved.");
    });
    if (id && !assigning) {
      const remove = button("Delete " + label, () => {
        if (confirm("Delete this " + label + "? This cannot be undone.")) send(() => remote.remove(resource, id), "Record deleted.");
      });
      remove.classList.add("ms-auto", "text-danger");
      controls.append(remove);
    }
    if (!signal.aborted) root.replaceChildren(form);
  } catch (error) {
    if (!signal.aborted) root.replaceChildren(notice(error.message, true), cancel);
  }
}
