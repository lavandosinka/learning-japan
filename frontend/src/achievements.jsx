/* Уведомления о достижениях: очередь всплывающих карточек поверх всего приложения. */
import { createContext, useContext, useState, useEffect, useCallback } from "react";

const Ctx = createContext(() => {});
export const useAchievements = () => useContext(Ctx);

export function AchievementProvider({ children }) {
  const [queue, setQueue] = useState([]);
  const [current, setCurrent] = useState(null);

  const notify = useCallback((list) => {
    if (Array.isArray(list) && list.length) setQueue((q) => [...q, ...list]);
  }, []);

  // Берём следующее достижение из очереди, когда экран свободен.
  useEffect(() => {
    if (!current && queue.length) {
      setCurrent(queue[0]);
      setQueue((q) => q.slice(1));
    }
  }, [queue, current]);

  // Автоскрытие через ~4.5 с.
  useEffect(() => {
    if (!current) return;
    const t = setTimeout(() => setCurrent(null), 4500);
    return () => clearTimeout(t);
  }, [current]);

  return (
    <Ctx.Provider value={notify}>
      {children}
      {current && (
        <div className="ach-popup" style={{ "--accent": current.color }}
          role="status" onClick={() => setCurrent(null)}>
          <div className="ach-pop-medal">{current.kanji}</div>
          <div className="ach-pop-body">
            <span className="ach-pop-title">🎉 Достижение получено!</span>
            <strong>{current.emoji} {current.name}</strong>
            <span className="ach-pop-desc">{current.description}</span>
          </div>
        </div>
      )}
    </Ctx.Provider>
  );
}
