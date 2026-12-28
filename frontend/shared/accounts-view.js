import { button, element, field, notice, roles, statuses } from "./ui.js";

export function profileButton(user, avatar, identity) {
  const trigger = element("button", "profile-button");
  trigger.type = "button";
  trigger.append(avatar, identity);
  trigger.setAttribute("aria-label", "View profile for " + user.full_name);
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.addEventListener("click", () => {
    const dialog = element("dialog", "profile-dialog");
    dialog.setAttribute("aria-labelledby", "profile-name");
    const header = element("header");
    const name = element("h2", "", user.full_name);
    name.id = "profile-name";
    const title = element("div");
    title.append(name, element("span", "", user.role));
    const close = button("Close", () => dialog.close());
    header.append(avatar.cloneNode(true), title, close);
    const profile = user.profile ?? {};
    const details = element("dl");
    function add(label, value) {
      details.append(element("dt", "", label), element("dd", "", value ?? "—"));
    }
    add("Email", user.email);
    add(user.role + " code", profile[user.role.toLowerCase() + "_code"]);
    add("Account status", user.status);
    add("Date of birth", user.dob);
    add("Gender", user.gender);
    if (user.role.toLowerCase() !== "manager") add("Department", profile.department_name);
    if (user.role.toLowerCase() === "student") {
      add("Study level", profile.status);
      add("Admission year", profile.admission_year);
    }
    dialog.append(header, details);
    document.body.append(dialog);
    dialog.addEventListener("close", () => dialog.remove(), { once: true });
    dialog.showModal();
  });
  return trigger;
}

export function accountEditor(root, id, account, departments, back) {
  const form = element("form", "panel");
  const accountGrid = element("div", "form-grid");
  const profileGrid = element("div", "form-grid");
  const message = element("div");
  const profile = account?.profile ?? {};
  const role = roles.find(value => value.toLowerCase() === account?.role.toLowerCase()) ?? "Student";
  accountGrid.append(
    field("full_name", "Full name", { value: account?.full_name, required: true, maxLength: 150 }),
    field("role", "Role", { options: roles, value: role, disabled: !!id }),
    field("status", "Account status", { options: statuses, value: account?.status ?? "Active" }),
    field("dob", "Date of birth", { type: "date", min: "1930-01-01", value: account?.dob }),
    field("gender", "Gender", { options: ["", "Male", "Female", "Other"], value: account?.gender }),
  );
  const fullName = accountGrid.firstElementChild;
  const email = field("email", "Email", { type: "email", value: account?.email, required: true, disabled: !!id });
  const password = field("password", "Password (8–128 characters)", {
    type: "password", required: true, minLength: 8, maxLength: 128, autocomplete: "new-password",
  });
  const personalEmail = field("personal_email", "Email to send", {
    type: "email", required: true, maxLength: 254, autocomplete: "off",
    // The API needs a full domain. Browsers alone accept name@host.
    pattern: "[^@\\s]+@[^@\\s]+\\.[^@\\s]+", title: "Enter a full email address, such as name@example.com",
  });
  const deliveryHint = element("p", "hint mt-3 mb-0",
    "Use the person's own email in “Email to send”. The system creates the login email and password and sends them there. The address is used once and not saved.");
  deliveryHint.id = "delivery-hint";
  personalEmail.querySelector("input").setAttribute("aria-describedby", deliveryHint.id);
  const actions = element("div", "actions");
  actions.append(button(id ? "Save changes" : "Create account", null, true), button("Back", () => back()));
  form.append(accountGrid, element("h2", "h4 mt-4 mb-3", "Profile"), profileGrid, actions, message);
  root.replaceChildren(form);

  const year = Number(new Intl.DateTimeFormat("en", { year: "numeric", timeZone: "Asia/Ho_Chi_Minh" }).format(new Date()));
  function showRoleFields() {
    const selected = form.elements.role.value;
    // Detached fields are neither validated nor included in FormData.
    for (const node of [email, password, personalEmail, deliveryHint]) node.remove();
    if (id || selected === "Manager") fullName.after(email);
    else {
      fullName.after(personalEmail);
      accountGrid.after(deliveryHint);
    }
    if (!id && selected === "Manager") accountGrid.append(password);
    const key = selected.toLowerCase() + "_code";
    profileGrid.replaceChildren();
    if (id) {
      // Student and lecturer codes are issued once. Only manager codes can change.
      profileGrid.append(field(key, selected + " code", {
        required: true, maxLength: 20, value: profile[key], disabled: selected !== "Manager",
      }));
    }
    if (selected !== "Manager") {
      const item = field("department_id", "Department", {
        options: [""], required: !id && selected === "Lecturer",
      });
      const select = item.querySelector("select");
      for (const d of departments) select.add(new Option(d.name, d.id));
      select.value = profile.department_id ?? "";
      profileGrid.append(item);
    }
    if (selected === "Student") profileGrid.append(
      field("admission_year", "Admission year", { type: "number", min: 1956, max: year, required: !id, value: id ? profile.admission_year : year }),
      field("profile_status", "Study level", {
        options: ["Undergraduate", "Graduate", "Postgraduate"], value: profile.status ?? "Undergraduate",
      }),
    );
    if (!id) {
      profileGrid.append(element("p", "hint", selected + " code is assigned automatically" +
        (selected === "Student" ? " using the admission year." : ".")));
    }
  }
  showRoleFields();
  form.elements.role.addEventListener("change", showRoleFields);
  return { form, message };
}
