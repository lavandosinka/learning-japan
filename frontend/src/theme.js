/*
  Тема оформления. Основная — тёмная; светлая (washi) остаётся альтернативой.
  Значение хранится в localStorage и ставится атрибутом на <html>, поэтому
  переключение мгновенное и переживает перезагрузку.
*/
const KEY = "kotonoha.theme";
export const THEMES = ["dark", "light"];

export function getTheme() {
  try {
    const saved = localStorage.getItem(KEY);
    if (THEMES.includes(saved)) return saved;
  } catch {
    /* приватный режим — просто берём тему по умолчанию */
  }
  return "dark";
}

export function applyTheme(theme) {
  const value = THEMES.includes(theme) ? theme : "dark";
  document.documentElement.setAttribute("data-theme", value);
  try {
    localStorage.setItem(KEY, value);
  } catch {
    /* не смогли сохранить — тема всё равно применена на эту сессию */
  }
  return value;
}

/** Вызывается до монтирования React, чтобы не было вспышки чужой темы. */
export function initTheme() {
  return applyTheme(getTheme());
}
