import { forwardRef } from "react";
import { ArrowRight, Copy, ShoppingBag, Trash2, X } from "lucide-react";
import { formats, gameImage, PRICES } from "../data/content";
import { WhatsAppIcon } from "./Icons";
import { money } from "./Sections";

const todayISO = () => {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 10);
};

const Order = forwardRef(function Order(
  { t, lang, items, onRemove, onClear, fmt, setFmt, date, setDate, message, waHref, onCopy },
  ref
) {
  const n = items.length;
  const totalText = n === 0 ? money(0) : PRICES[n] ? money(PRICES[n]) : t.onRequest;
  const hint = t.hints[Math.min(n, 4)];

  return (
    <section id="order" className="container section" ref={ref}>
      <div className="section-head" data-reveal>
        <div className="section-head__titles">
          <span className="eyebrow">{t.orderEyebrow}</span>
          <h2 className="h2">{t.orderTitle}</h2>
        </div>
      </div>

      <div className="order">
        <div className="cart-card" data-reveal>
          <div className="cart-card__head">
            <span className="cart-card__count">{t.countLabel(n)}</span>
            {n > 0 && (
              <button type="button" className="text-btn" onClick={onClear}>
                <Trash2 size={16} aria-hidden="true" />
                {t.clear}
              </button>
            )}
          </div>

          {n === 0 ? (
            <div className="empty">
              <span className="empty__icon" aria-hidden="true">
                <ShoppingBag size={26} />
              </span>
              <p className="empty__title">{t.emptyTitle}</p>
              <p className="empty__text">{t.emptyText}</p>
              <a href="#games" className="btn btn--red">
                {t.toCatalog}
                <ArrowRight size={18} className="btn__arrow" aria-hidden="true" />
              </a>
            </div>
          ) : (
            <ul className="cart-list">
              {items.map((g) => (
                <li key={g.id} className="cart-item">
                  <img src={gameImage(g.slug, 640)} alt="" width="64" height="64" loading="lazy" />
                  <div className="cart-item__text">
                    <span className="cart-item__name">{g.name}</span>
                    <span className="cart-item__meta">
                      {g.people[lang]} · {t.minutes}
                    </span>
                  </div>
                  <button
                    type="button"
                    className="icon-btn icon-btn--danger"
                    onClick={() => onRemove(g.id)}
                    aria-label={`${t.remove}: ${g.name}`}
                  >
                    <X size={18} aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          )}

          <div className="tracker" aria-hidden="true">
            {[1, 2, 3].map((k) => (
              <div key={k} className={`tracker__step ${n >= k ? "is-done" : ""}`}>
                <span className="tracker__bar" />
                <span className="tracker__label">{t.priceLabels[k - 1]}</span>
                <span className="tracker__price">{money(PRICES[k])}</span>
              </div>
            ))}
          </div>

          <div className="total">
            <span className="total__label">{t.total}</span>
            <span key={totalText} className="total__value">
              {totalText}
            </span>
          </div>

          {hint && (
            <p key={hint} className="hint" aria-live="polite">
              {hint}
            </p>
          )}
        </div>

        <div className="send-card" data-reveal style={{ "--d": 1 }}>
          <div className="field">
            <span className="field__label" id="fmt-label">
              {t.formatLabel} <span className="field__opt">— {t.optional}</span>
            </span>
            <div className="chips chips--dark" role="group" aria-labelledby="fmt-label">
              {formats.map((f) => {
                const on = fmt === f.id;
                return (
                  <button
                    key={f.id}
                    type="button"
                    className={`chip ${on ? "is-active" : ""}`}
                    aria-pressed={on}
                    onClick={() => setFmt(on ? "" : f.id)}
                  >
                    {f[lang]}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="field">
            <label className="field__label" htmlFor="event-date">
              {t.dateLabel} <span className="field__opt">— {t.optional}</span>
            </label>
            <input
              id="event-date"
              className="input"
              type="date"
              min={todayISO()}
              value={date}
              onChange={(e) => setDate(e.target.value)}
            />
          </div>

          <div className="field">
            <span className="field__label field__label--muted">{t.previewLabel}</span>
            <div className="bubble">
              <p>{message}</p>
              <span className="bubble__meta" aria-hidden="true">
                ✓✓
              </span>
            </div>
          </div>

          <div className="send-actions">
            <a
              href={waHref}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn--red btn--xl send-btn"
            >
              <WhatsAppIcon size={22} />
              {n > 0 ? t.send : t.sendEmpty}
            </a>
            <button type="button" className="btn btn--line" onClick={onCopy}>
              <Copy size={18} aria-hidden="true" />
              {t.copy}
            </button>
          </div>
          <p className="send-note">{t.sendNote}</p>
        </div>
      </div>
    </section>
  );
});

export default Order;

export function CartBar({ t, count, total, priced, visible }) {
  return (
    <a
      href="#order"
      className={`cart-bar ${priced ? "cart-bar--priced" : ""} ${visible ? "is-visible" : ""}`}
      inert={visible ? undefined : true}
      aria-hidden={!visible}
    >
      <span className="cart-bar__icon" aria-hidden="true">
        <ShoppingBag size={18} />
        <span key={count} className="cart-bar__count">
          {count}
        </span>
      </span>
      <span className="cart-bar__info">
        <span>{t.countLabel(count)}</span>
        <span className="cart-bar__dot" aria-hidden="true">
          ·
        </span>
        <span>{total}</span>
      </span>
      <span className="cart-bar__cta">
        {t.checkout}
        <ArrowRight size={17} aria-hidden="true" />
      </span>
    </a>
  );
}

export function Toast({ toast }) {
  return (
    <div className="toast-region" role="status" aria-live="polite">
      {toast && (
        <div key={toast.id} className="toast">
          {toast.text}
        </div>
      )}
    </div>
  );
}
