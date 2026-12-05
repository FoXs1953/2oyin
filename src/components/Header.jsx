import { useEffect, useRef, useState } from "react";
import { ShoppingBag, ArrowUpRight, Phone } from "lucide-react";
import { useScrollLock, useScrollState } from "../hooks";
import { PHONE_DISPLAY, WHATSAPP_NUMBER } from "../data/content";
import { WhatsAppIcon } from "./Icons";

export function LangSwitch({ lang, setLang, label, large = false, className = "" }) {
  return (
    <div
      role="group"
      aria-label={label}
      data-lang={lang}
      className={`lang ${large ? "lang--lg" : ""} ${className}`}
    >
      <span className="lang__thumb" aria-hidden="true" />
      <button type="button" aria-pressed={lang === "ru"} onClick={() => setLang("ru")}>
        RU
      </button>
      <button type="button" aria-pressed={lang === "kz"} onClick={() => setLang("kz")}>
        KZ
      </button>
    </div>
  );
}

export function scrollToId(id) {
  const el = document.getElementById(id);
  if (!el) return;
  const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
}

export default function Header({ t, lang, setLang, count, active }) {
  const progressRef = useRef(null);
  const scrolled = useScrollState(progressRef);
  const [open, setOpen] = useState(false);
  useScrollLock(open);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    const onResize = () => window.innerWidth >= 1024 && setOpen(false);
    window.addEventListener("keydown", onKey);
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("resize", onResize);
    };
  }, [open]);

  const links = [
    ["games", t.nav.games],
    ["formats", t.nav.formats],
    ["how", t.nav.how],
    ["faq", t.nav.faq],
  ];

  const goFromMenu = (e, id) => {
    e.preventDefault();
    setOpen(false);
    // Wait for the scroll lock to be released before scrolling.
    requestAnimationFrame(() => requestAnimationFrame(() => scrollToId(id)));
  };

  return (
    <>
      <header className={`header ${scrolled ? "is-scrolled" : ""} ${open ? "is-open" : ""}`}>
        <div className="container header__bar">
          <a href="#top" className="logo" aria-label={t.toTop}>
            <span className="logo__accent">2o</span>iyn
          </a>

          <nav className="header__nav" aria-label={t.navLabel}>
            {links.map(([id, label]) => (
              <a
                key={id}
                href={`#${id}`}
                className={`header__link ${active === id ? "is-active" : ""}`}
                aria-current={active === id ? "true" : undefined}
              >
                {label}
              </a>
            ))}
          </nav>

          <div className="header__actions">
            <LangSwitch lang={lang} setLang={setLang} label={t.langLabel} className="header__lang" />
            <a
              href="#order"
              className="cart-btn"
              data-cart-target
              aria-label={`${t.cart}: ${t.countLabel(count)}`}
              onClick={() => setOpen(false)}
            >
              <ShoppingBag size={18} aria-hidden="true" />
              <span className="cart-btn__label">{t.cart}</span>
              {count > 0 && (
                <span key={count} className="cart-btn__badge">
                  {count}
                </span>
              )}
            </a>
            <button
              type="button"
              className="burger"
              aria-expanded={open}
              aria-controls="mobile-menu"
              aria-label={open ? t.menuClose : t.menuOpen}
              onClick={() => setOpen((o) => !o)}
            >
              <span />
              <span />
            </button>
          </div>
        </div>
        <div className="header__progress" ref={progressRef} aria-hidden="true" />
      </header>

      <div
        id="mobile-menu"
        className={`mobile-menu ${open ? "is-open" : ""}`}
        inert={open ? undefined : true}
        aria-hidden={!open}
      >
        <nav className="mobile-menu__links" aria-label={t.navLabel}>
          {links.map(([id, label], i) => (
            <a key={id} href={`#${id}`} style={{ "--i": i }} onClick={(e) => goFromMenu(e, id)}>
              {label}
              <ArrowUpRight size={24} aria-hidden="true" />
            </a>
          ))}
        </nav>
        <LangSwitch lang={lang} setLang={setLang} label={t.langLabel} large />
        <div className="mobile-menu__contacts">
          <a
            className="btn btn--red btn--lg"
            href={`https://wa.me/${WHATSAPP_NUMBER}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            <WhatsAppIcon size={20} /> WhatsApp
          </a>
          <a className="btn btn--outline btn--lg" href={`tel:+${WHATSAPP_NUMBER}`}>
            <Phone size={18} aria-hidden="true" /> {PHONE_DISPLAY}
          </a>
        </div>
      </div>
    </>
  );
}
