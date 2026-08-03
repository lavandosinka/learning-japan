/*
  Озвучка японского через Web Speech API.

  Настоящей аудиодорожки у контента нет, поэтому произношение синтезируется
  голосом ja-JP прямо в браузере: это работает офлайн и покрывает любое слово
  каталога. Скорость регулируется — нужно для упражнений на аудирование.
*/

// Прогреваем список голосов: часть браузеров отдаёт его асинхронно.
if (typeof window !== "undefined" && "speechSynthesis" in window) {
  window.speechSynthesis.getVoices();
  window.speechSynthesis.addEventListener?.("voiceschanged", () => {
    window.speechSynthesis.getVoices();
  });
}

export const ttsSupported = () =>
  typeof window !== "undefined" && "speechSynthesis" in window;

const JP_RE = /[぀-ゟ゠-ヿ一-龯々ー]+/g;

/** Оставляет только японские фрагменты — латиница и кириллица голосу ja-JP не нужны. */
export function japaneseOnly(text) {
  return (String(text || "").match(JP_RE) || []).join("");
}

function pickVoice() {
  const voices = window.speechSynthesis.getVoices() || [];
  return voices.find((v) => /^ja/i.test(v.lang)) || null;
}

/**
 * Произносит японский текст.
 * @param {string} text  исходная строка (нежапонские части отбрасываются)
 * @param {{rate?: number, onEnd?: () => void}} options
 * @returns {boolean} удалось ли начать воспроизведение
 */
export function speak(text, { rate = 0.85, onEnd } = {}) {
  const jp = japaneseOnly(text);
  if (!jp || !ttsSupported()) return false;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(jp);
    u.lang = "ja-JP";
    u.rate = rate;
    const voice = pickVoice();
    if (voice) u.voice = voice;
    if (onEnd) {
      u.onend = onEnd;
      u.onerror = onEnd;
    }
    window.speechSynthesis.speak(u);
    return true;
  } catch {
    return false;
  }
}

export function stopSpeaking() {
  if (ttsSupported()) window.speechSynthesis.cancel();
}
