import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Check, ChevronLeft, ChevronRight, Monitor, Plus, X } from "lucide-react";
import { categoryLabel, gameImage, games } from "../data/content";
import { flyToCart, useScrollLock } from "../hooks";

const FOCUSABLE = 'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])';

export default function GameModal({ gameId, t, lang, cartIds, onToggle, onClose, onNavigate }) {
  const [closing, setClosing] = useState(false);
  const dialogRef = useRef(null);
  const imgRef = useRef(null);
  const lastFocus = useRef(null);
  useScrollLock(true);

  const index = games.findIndex((g) => g.id === gameId);
  const game = games[index];
  const inCart = cartIds.includes(gameId);

  const close = useCallback(() => {
    setClosing(true);
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    setTimeout(onClose, reduce ? 0 : 220);
  }, [onClose]);

  const go = useCallback(
    (step) => onNavigate(games[(index + step + games.length) % games.length].id),
    [index, onNavigate]
  );

  useEffect(() => {
    lastFocus.current = document.activeElement;
    dialogRef.current?.querySelector(".modal__close")?.focus();
    return () => lastFocus.current?.focus?.();
  }, []);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") close();
      else if (e.key === "ArrowRight") go(1);
      else if (e.key === "ArrowLeft") go(-1);
      else if (e.key === "Tab" && dialogRef.current) {
        const items = Array.from(dialogRef.current.querySelectorAll(FOCUSABLE));
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close, go]);

  if (!game) return null;

  const toggle = () => {
    if (!inCart) flyToCart(imgRef.current);
    onToggle(game.id);
  };

  return createPortal(
    <div className={`modal ${closing ? "is-closing" : ""}`}>
      <div className="modal__backdrop" onClick={close} aria-hidden="true" />
      <div
        className="modal__dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="game-modal-title"
        ref={dialogRef}
      >
        <div className="modal__scroll">
          <div key={game.id} className="modal__content">
            <div className="modal__media">
              <img
                ref={imgRef}
                src={gameImage(game.slug, 1280)}
                srcSet={`${gameImage(game.slug, 640)} 640w, ${gameImage(game.slug, 1280)} 1280w`}
                sizes="(max-width: 760px) 100vw, 760px"
                alt={game.name}
                width="1280"
                height="800"
              />
              <span className="modal__handle" aria-hidden="true" />
              <span className="game__tags">
                <span className="tag">{categoryLabel[game.cat][lang]}</span>
                {game.screen && <span className="tag tag--red">{t.tagScreen}</span>}
                {game.sale && <span className="tag tag--dark">{t.tagSale}</span>}
              </span>
            </div>

            <div className="modal__body">
              <div>
                <span className="eyebrow">{game.type[lang]}</span>
                <h2 id="game-modal-title" className="modal__title">
                  {game.name}
                </h2>
              </div>
              <p className="modal__lead">{game.short[lang]}</p>
              <div className="modal__facts">
                <div className="fact">
                  <span className="fact__label">{t.modal.players}</span>
                  <span className="fact__value">{game.people[lang]}</span>
                </div>
                <div className="fact">
                  <span className="fact__label">{t.modal.duration}</span>
                  <span className="fact__value">{t.modal.durationValue}</span>
                </div>
              </div>
              <div className="modal__section">
                <h3>{t.modal.how}</h3>
                <p>{game.description[lang]}</p>
              </div>
              <div className="modal__section">
                <h3>{t.modal.win}</h3>
                <p>{game.goal[lang]}</p>
              </div>
              {game.props && (
                <div className="modal__section">
                  <h3>{t.modal.props}</h3>
                  <p>{game.props[lang]}</p>
                </div>
              )}
              {game.requirements && (
                <div className="notice">
                  <Monitor size={20} aria-hidden="true" />
                  <div>
                    <strong>{t.modal.req}</strong>
                    <p>{game.requirements[lang]}</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        <button type="button" className="modal__close" onClick={close} aria-label={t.modal.close}>
          <X size={20} aria-hidden="true" />
        </button>

        <div className="modal__footer">
          <button type="button" className="icon-btn" onClick={() => go(-1)} aria-label={t.modal.prev}>
            <ChevronLeft size={20} aria-hidden="true" />
          </button>
          <button
            type="button"
            className={`btn btn--add btn--lg ${inCart ? "is-added" : ""}`}
            aria-pressed={inCart}
            onClick={toggle}
          >
            <span key={inCart ? "on" : "off"} className="btn__icon-swap">
              {inCart ? <Check size={18} strokeWidth={2.6} aria-hidden="true" /> : <Plus size={18} strokeWidth={2.4} aria-hidden="true" />}
            </span>
            {inCart ? t.added : t.add}
          </button>
          <button type="button" className="icon-btn" onClick={() => go(1)} aria-label={t.modal.next}>
            <ChevronRight size={20} aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
}
