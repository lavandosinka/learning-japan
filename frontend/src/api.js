/* API-клиент KOTONOHA: тонкая обёртка над fetch с JWT и авто-обновлением токена. */

const BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000/api";
const TKEY = "kotonoha.tokens.v1";

export function getTokens() {
  try {
    return JSON.parse(localStorage.getItem(TKEY)) || null;
  } catch {
    return null;
  }
}
export function setTokens(tokens) {
  if (tokens) localStorage.setItem(TKEY, JSON.stringify(tokens));
}
export function clearTokens() {
  localStorage.removeItem(TKEY);
}

class ApiError extends Error {
  constructor(status, data) {
    super(typeof data === "object" ? JSON.stringify(data) : String(data));
    this.status = status;
    this.data = data;
  }
}

// Извлечь читаемое сообщение из ошибки DRF (detail / поле / non_field_errors).
export function errorMessage(err, fallback = "Что-то пошло не так") {
  const d = err && err.data;
  if (!d) return err?.message || fallback;
  if (typeof d === "string") return d;
  if (d.detail) return d.detail;
  const first = Object.values(d)[0];
  if (Array.isArray(first)) return first[0];
  if (typeof first === "string") return first;
  return fallback;
}

async function parse(res) {
  const text = await res.text();
  try {
    return text ? JSON.parse(text) : null;
  } catch {
    return text;
  }
}

async function request(path, { method = "GET", body, auth = false } = {}) {
  const headers = { "Content-Type": "application/json" };
  let tokens = getTokens();
  if (auth && tokens?.access) headers.Authorization = `Bearer ${tokens.access}`;

  let res = await fetch(BASE + path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  // Истёк access: пробуем обновить один раз и повторить запрос.
  if (res.status === 401 && auth && tokens?.refresh) {
    try {
      const r = await fetch(BASE + "/auth/refresh/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh: tokens.refresh }),
      });
      if (r.ok) {
        const data = await r.json();
        tokens = { access: data.access, refresh: data.refresh || tokens.refresh };
        setTokens(tokens);
        headers.Authorization = `Bearer ${tokens.access}`;
        res = await fetch(BASE + path, {
          method,
          headers,
          body: body !== undefined ? JSON.stringify(body) : undefined,
        });
      } else {
        clearTokens();
      }
    } catch {
      /* сеть недоступна, отдадим исходную ошибку ниже */
    }
  }

  const data = await parse(res);
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

export const api = {
  // аутентификация
  register: (b) => request("/auth/register/", { method: "POST", body: b }),
  login: (username, password) =>
    request("/auth/login/", { method: "POST", body: { username, password } }),
  me: () => request("/auth/me/", { auth: true }),
  // контент (публичное чтение)
  spirits: () => request("/spirits/"),
  lessons: () => request("/lessons/"),
  lesson: (slug) => request(`/lessons/${slug}/`),
  placement: () => request("/tests/placement/"),
  trainerRandom: (count = 10) => request(`/trainer/random/?count=${count}`),
  // прогресс (требует авторизации)
  placementSubmit: (answers) =>
    request("/tests/placement/submit/", { method: "POST", body: { answers }, auth: true }),
  lessonComplete: (slug, mistakes) =>
    request(`/lessons/${slug}/complete/`, { method: "POST", body: { mistakes }, auth: true }),
  trainerAnswer: (question_id, option_id) =>
    request("/trainer/answer/", { method: "POST", body: { question_id, option_id }, auth: true }),
  profile: () => request("/profile/", { auth: true }),
  activity: (page = 1) => request(`/profile/activity/?page=${page}`, { auth: true }),
  reset: () => request("/profile/reset/", { method: "POST", auth: true }),
};
