// FormData omits disabled fields. Only manager codes may be edited.
export function accountPayload(values, account) {
  const body = {};
  const changes = {};
  for (const key of ["full_name", "dob", "gender", "status"]) {
    if (!Object.hasOwn(values, key)) continue;
    const value = values[key] || null;
    if (value !== (account?.[key] ?? null)) body[key] = value;
  }
  for (const name of ["manager_code", "department_id", "admission_year", "profile_status"]) {
    if (!Object.hasOwn(values, name)) continue;
    const key = name === "profile_status" ? "status" : name;
    let value = values[name] || null;
    if (value !== null && (key === "admission_year" || key === "department_id")) value = Number(value);
    if (value !== (account?.profile?.[key] ?? null)) changes[key] = value;
  }
  if (Object.keys(changes).length) body.profile = changes;
  if (!account) Object.assign(body, { role: values.role }, values.role === "Manager"
    ? { email: values.email, password: values.password }
    : { personal_email: values.personal_email });
  return body;
}
