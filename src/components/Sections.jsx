import { useState } from "react";
import { Check, Instagram, MapPin, Phone, Plus, Star } from "lucide-react";
import {
  faqs,
  INSTAGRAM_URL,
  PHONE_DISPLAY,
  plans,
  PRICES,
  steps,
  testimonials,
  WHATSAPP_NUMBER,
} from "../data/content";
import { WhatsAppIcon } from "./Icons";
import { scrollToId } from "./Header";

// Non-breaking spaces keep "50 000 ₸" on one line.
export const money = (n) => `${String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00A0")}\u00A0₸`;

function SectionHead({ eyebrow, title, children }) {
  return (
    <div className="section-head" data-reveal>
      <div className="section-head__titles">
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h2 className="h2">{title}</h2>
      </div>
      {children}
    </div>
  );
}

export function Formats({ t, lang, fmt, setFmt }) {
  const full = PRICES[1];
  const choose = (id) => {
    setFmt(id);
    scrollToId("order");
  };
  return (
    <section id="formats" className="container section">
      <SectionHead eyebrow={t.formatsEyebrow} title={t.formatsTitle} />

      <div className="prices">
        {[1, 2, 3].map((n, i) => {
          const save = full * n - PRICES[n];
          return (
            <div key={n} className={`price ${n === 3 ? "price--best" : ""}`} data-reveal style={{ "--d": i }}>
              <span className="price__label">{t.priceLabels[i]}</span>
              <span className="price__value">{money(PRICES[n])}</span>
              {save > 0 && <span className="price__save">{t.saving(money(save))}</span>}
            </div>
          );
        })}
      </div>

      <div className="plans">
        {plans.map((p, i) => {
          const selected = fmt === p.id;
          return (
            <article
              key={p.id}
              className={`plan ${p.popular ? "plan--popular" : ""} ${selected ? "is-selected" : ""}`}
              data-reveal
              style={{ "--d": i }}
            >
              {p.popular && <span className="plan__badge">{t.popular}</span>}
              <h3 className="plan__title">{p.name[lang]}</h3>
              <p className="plan__desc">{p.description[lang]}</p>
              <ul className="plan__list">
                {p.features[lang].map((f) => (
                  <li key={f}>
                    <Check size={18} strokeWidth={2.6} aria-hidden="true" />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>
              <p className="plan__foot">{p.footer[lang]}</p>
              <button
                type="button"
                className={`btn ${p.popular ? "btn--dark" : "btn--outline"}`}
                aria-pressed={selected}
                onClick={() => choose(p.id)}
              >
                {selected && <Check size={18} aria-hidden="true" />}
                {t.choosePlan}
              </button>
            </article>
          );
        })}
      </div>
    </section>
  );
}

export function HowItWorks({ t, lang }) {
  return (
    <section id="how" className="container section">
      <SectionHead eyebrow={t.howEyebrow} title={t.howTitle} />
      <ol className="steps">
        {steps.map((s, i) => (
          <li key={s.ru[0]} className="step" data-reveal data-n={i + 1} style={{ "--d": i }}>
            <span className="step__num">0{i + 1}</span>
            <h3 className="step__title">{s[lang][0]}</h3>
            <p className="step__text">{s[lang][1]}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}

export function Reviews({ t, lang }) {
  return (
    <section className="section" aria-labelledby="reviews-title">
      <div className="container">
        <div className="section-head" data-reveal>
          <h2 className="h2" id="reviews-title">
            {t.reviewsTitle}
          </h2>
        </div>
      </div>
      <div className="reviews-scroller" data-reveal>
        <div className="reviews">
          {testimonials.map((r) => (
            <figure key={r.role.ru} className="review">
              <div className="review__stars" aria-hidden="true">
                {Array.from({ length: 5 }).map((_, k) => (
                  <Star key={k} size={16} fill="currentColor" strokeWidth={0} />
                ))}
              </div>
              <blockquote>«{r.text[lang]}»</blockquote>
              <figcaption>
                <span className="review__avatar" aria-hidden="true">
                  {r.role[lang].slice(0, 1)}
                </span>
                {r.role[lang]}
              </figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Faq({ t, lang }) {
  const [open, setOpen] = useState(0);
  return (
    <section id="faq" className="container section">
      <div className="faq-wrap">
        <div className="faq-side" data-reveal>
          <h2 className="h2">{t.faqTitle}</h2>
          <p className="faq-side__text">{t.faqMore}</p>
          <a
            className="btn btn--outline"
            href={`https://wa.me/${WHATSAPP_NUMBER}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            <WhatsAppIcon size={18} />
            {t.faqWrite}
          </a>
        </div>
        <div className="faq" data-reveal>
          {faqs[lang].map(([q, a], i) => {
            const isOpen = open === i;
            return (
              <div key={q} className={`faq__item ${isOpen ? "is-open" : ""}`}>
                <h3 className="faq__h">
                  <button
                    type="button"
                    className="faq__q"
                    aria-expanded={isOpen}
                    aria-controls={`faq-a-${i}`}
                    id={`faq-q-${i}`}
                    onClick={() => setOpen(isOpen ? -1 : i)}
                  >
                    {q}
                    <span className="faq__icon" aria-hidden="true">
                      <Plus size={18} strokeWidth={2.4} />
                    </span>
                  </button>
                </h3>
                <div
                  className="faq__a"
                  id={`faq-a-${i}`}
                  role="region"
                  aria-labelledby={`faq-q-${i}`}
                  inert={isOpen ? undefined : true}
                >
                  <div>
                    <p>{a}</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export function Footer({ t }) {
  return (
    <footer className="footer">
      <div className="container footer__top">
        <div className="footer__brand">
          <a href="#top" className="logo logo--light" aria-label={t.toTop}>
            <span className="logo__accent">2o</span>iyn
          </a>
          <p>{t.footerText}</p>
        </div>
        <div>
          <h2 className="footer__h">{t.contacts}</h2>
          <ul className="footer__links">
            <li>
              <a href={`tel:+${WHATSAPP_NUMBER}`}>
                <Phone size={18} aria-hidden="true" />
                {PHONE_DISPLAY}
              </a>
            </li>
            <li>
              <span>
                <MapPin size={18} aria-hidden="true" />
                {t.city}
              </span>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="footer__h">{t.socials}</h2>
          <ul className="footer__links">
            <li>
              <a href={INSTAGRAM_URL} target="_blank" rel="noopener noreferrer">
                <Instagram size={18} aria-hidden="true" />
                Instagram
              </a>
            </li>
            <li>
              <a href={`https://wa.me/${WHATSAPP_NUMBER}`} target="_blank" rel="noopener noreferrer">
                <WhatsAppIcon size={18} />
                WhatsApp
              </a>
            </li>
          </ul>
        </div>
      </div>
      <div className="container footer__bottom">
        <span>
          © {new Date().getFullYear()} 2oiyn. {t.rights}
        </span>
      </div>
    </footer>
  );
}
