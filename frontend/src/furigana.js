/*
  Режим чтения: разбор японского текста на слова и подстановка фуриганы.

  Полноценный морфологический разбор (kuromoji/kuroshiro) весит несколько
  мегабайт словаря — для встроенного «прочитай вывеску» это неоправданно.
  Здесь работает словарный подход: текст жадно разбирается по самым длинным
  совпадениям из каталогов лексики и кандзи, полученных с бэкенда.
  Незнакомые фрагменты остаются как есть — без выдуманных чтений.
*/

/** Есть ли в строке хотя бы один кандзи (для этих слов нужна фуригана). */
export const hasKanji = (s) => /[一-龯々]/.test(String(s || ""));

/**
 * Строит индекс «запись → сведения» из каталогов.
 *
 * Ключевое поле записи — `trusted`: оно означает, что чтение относится именно
 * к этой записи целиком. У отдельного кандзи чтение зависит от окружения
 * (電 — «дэн» в 電車, но «дэн» же не годится для 電話 отдельно от него),
 * поэтому такие записи помечаются недостоверными и фуригану не получают.
 *
 * @param {Array} vocab  элементы /api/vocab/
 * @param {Array} kanji  элементы /api/kanji/?full=1
 */
export function buildIndex(vocab = [], kanji = []) {
  const index = new Map();

  // Достоверная запись вытесняет ранее добавленную недостоверную.
  const put = (key, entry) => {
    if (!key) return;
    const existing = index.get(key);
    if (existing && (existing.trusted || !entry.trusted)) return;
    index.set(key, entry);
  };

  for (const v of vocab) {
    if (v.kanji_form) {
      put(v.kanji_form, {
        surface: v.kanji_form,
        reading: v.word,
        meaning: v.meaning,
        level: v.jlpt_level,
        kind: "vocab",
        trusted: true,
      });
    }
    // Запись каной сама себе чтение — фуригана ей не нужна.
    put(v.word, {
      surface: v.word,
      reading: "",
      meaning: v.meaning,
      level: v.jlpt_level,
      kind: "vocab",
      trusted: true,
    });
  }

  for (const k of kanji) {
    // Составные слова из карточки знака — достоверные чтения.
    for (const ex of k.examples || []) {
      put(ex.jp, {
        surface: ex.jp,
        reading: ex.reading || "",
        meaning: ex.ru || "",
        level: k.jlpt_level,
        kind: "word",
        trusted: true,
      });
    }
    // Одиночный знак: значение показать можем, чтение — нет.
    put(k.char, {
      surface: k.char,
      reading: "",
      readings: [k.kun_readings, k.on_readings].filter(Boolean).join(" · "),
      meaning: k.meaning,
      level: k.jlpt_level,
      kind: "kanji",
      trusted: false,
    });
  }

  const maxLen = Math.max(1, ...[...index.keys()].map((k) => k.length));
  return { index, maxLen };
}

/**
 * Жадный разбор слева направо: на каждой позиции берём самое длинное
 * известное совпадение. Возвращает список токенов для отрисовки.
 * @returns {Array<{text: string, entry?: object}>}
 */
export function tokenize(text, { index, maxLen }) {
  const src = String(text || "");
  const tokens = [];
  let buffer = "";
  let i = 0;

  const flush = () => {
    if (buffer) {
      tokens.push({ text: buffer });
      buffer = "";
    }
  };

  while (i < src.length) {
    let matched = null;
    for (let len = Math.min(maxLen, src.length - i); len > 0; len--) {
      const slice = src.slice(i, i + len);
      const entry = index.get(slice);
      if (entry) {
        matched = { slice, entry };
        break;
      }
    }
    if (matched) {
      flush();
      tokens.push({ text: matched.slice, entry: matched.entry });
      i += matched.slice.length;
    } else {
      buffer += src[i];
      i += 1;
    }
  }
  flush();
  return tokens;
}
