import { api, choices } from "./api.js";

export const login = body => api("/auth/login", { method: "POST", body });
export const currentUser = () => api("/auth/me");
export const currentTerm = async signal => (await choices("/terms", signal, { is_current: true }))[0];
