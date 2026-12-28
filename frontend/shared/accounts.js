import { accountsApi } from "./accounts-api.js";
import { accountEditor } from "./accounts-view.js";
import { accountPayload } from "./accounts-schema.js";
import { button, notice, submitOnce } from "./ui.js";

export async function accountForm(root, id, signal, back) {
  const remote = accountsApi(signal);
  let account, departments;
  try {
    if (id) {
      root.append(notice("Loading profile…"));
      account = await remote.account(id);
    }
    departments = await remote.departments();
  } catch (error) {
    if (!signal.aborted) root.replaceChildren(notice(error.message, true), button("Back", () => back()));
    return;
  }
  if (signal.aborted) return;
  const { form, message } = accountEditor(root, id, account, departments, back);
  submitOnce(form, async () => {
    const body = accountPayload(Object.fromEntries(new FormData(form)), account);
    if (!Object.keys(body).length) {
      message.replaceChildren(notice("No changes to save."));
      return;
    }
    message.replaceChildren(notice("Saving account…"));
    try {
      const saved = await remote.save(id, body);
      if (!signal.aborted) back([id ? "Saved account" : "Tạo tài khoản thành công", saved.full_name,
        saved.profile?.[saved.role.toLowerCase() + "_code"], !id && "Email đăng nhập: " + saved.email].filter(Boolean).join(" · "));
    } catch (error) {
      if (!signal.aborted) message.replaceChildren(notice(error.message, true));
    }
  });
}
