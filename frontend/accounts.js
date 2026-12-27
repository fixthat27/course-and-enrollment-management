import { api, choices } from "./api.js";
import { button, element, field, notice, roles, statuses, submitOnce } from "./ui.js";

export async function accountForm(root, id, signal, back) {
  let account;
  if (id) {
    root.append(notice("Loading profile…"));
    try { account = await api("/manager/users/" + id, { signal }); }
    catch (error) {
      if (!signal.aborted) root.replaceChildren(notice(error.message, true), button("Back", () => back()));
      return;
    }
  }
  let departments;
  try { departments = await choices("/departments", signal); }
  catch (error) {
    if (!signal.aborted) root.replaceChildren(notice(error.message, true), button("Back", () => back()));
    return;
  }
  const form = element("form", "panel");
  const accountGrid = element("div", "form-grid");
  const profileGrid = element("div", "form-grid");
  const message = element("div");
  const profile = account?.profile ?? {};
  const role = roles.find(value => value.toLowerCase() === account?.role.toLowerCase()) ?? "Student";
  accountGrid.append(
    field("full_name", "Full name", { value: account?.full_name, required: true, maxLength: 150 }),
    field("email", "Email", { type: "email", value: account?.email, required: true, disabled: !!id }),
    field("role", "Role", { options: roles, value: role, disabled: !!id }),
    field("status", "Account status", { options: statuses, value: account?.status ?? "Active" }),
    field("dob", "Date of birth", { type: "date", min: "1930-01-01", value: account?.dob }),
    field("gender", "Gender", { options: ["", "Male", "Female", "Other"], value: account?.gender }),
  );
  if (!id) accountGrid.append(field("password", "Password (8–128 characters)", {
    type: "password", required: true, minLength: 8, maxLength: 128, autocomplete: "new-password",
  }));
  const actions = element("div", "actions");
  actions.append(button(id ? "Save changes" : "Create account", null, true), button("Back", () => back()));
  form.append(accountGrid, element("h2", "h4 mt-4 mb-3", "Profile"), profileGrid, actions, message);
  root.replaceChildren(form);

  function showProfile() {
    const selected = form.elements.role.value;
    const key = selected.toLowerCase() + "_code";
    profileGrid.replaceChildren(field(key, selected + " code", { required: true, maxLength: 20, value: profile[key] }));
    if (selected !== "Manager") {
      const item = field("department_id", "Department", { options: [""] });
      const select = item.querySelector("select");
      for (const d of departments) select.add(new Option(d.name, d.id));
      select.value = profile.department_id ?? "";
      profileGrid.append(item);
    }
    if (selected === "Student") profileGrid.append(
      field("admission_year", "Admission year", { type: "number", min: 1956, max: new Date().getFullYear(), value: profile.admission_year }),
      field("profile_status", "Study level", {
        options: ["Undergraduate", "Graduate", "Postgraduate"], value: profile.status ?? "Undergraduate",
      }),
    );
  }
  showProfile();
  form.elements.role.addEventListener("change", showProfile);
  submitOnce(form, async () => {
    const values = Object.fromEntries(new FormData(form));
    const body = {};
    const changes = {};
    for (const key of ["full_name", "dob", "gender", "status"]) {
      const value = values[key] || null;
      if (id ? value !== (account[key] ?? null) : value !== null) body[key] = value;
    }
    for (const input of profileGrid.querySelectorAll("input,select")) {
      const key = input.name === "profile_status" ? "status" : input.name;
      let value = input.value || null;
      if (value !== null && (input.type === "number" || key === "department_id")) value = Number(value);
      if (id ? value !== (profile[key] ?? null) : value !== null) changes[key] = value;
    }
    if (Object.keys(changes).length) body.profile = changes;
    if (!id) Object.assign(body, { email: values.email, password: values.password, role: values.role });
    if (!Object.keys(body).length) {
      message.replaceChildren(notice("No changes to save."));
      return;
    }
    message.replaceChildren(notice("Saving account…"));
    try {
      const saved = await api(id ? "/manager/users/" + id : "/manager/users", { method: id ? "PATCH" : "POST", body, signal });
      if (!signal.aborted) back("Saved account · " + saved.full_name);
    } catch (error) {
      if (!signal.aborted) message.replaceChildren(notice(error.message, true));
    }
  });
}
