import { useCallback, useEffect, useMemo, useState } from "react";
import Header from "./components/Header";
import Hero, { Stats } from "./components/Hero";
import Catalog from "./components/Catalog";
import GameModal from "./components/GameModal";
import { Faq, Footer, Formats, HowItWorks, Reviews, money } from "./components/Sections";
import Order, { CartBar, Toast } from "./components/Order";
import { formats, games, PRICES, ui, WHATSAPP_NUMBER } from "./data/content";
import { useActiveSection, useInView, useReveal, useStoredState, useToast } from "./hooks";

const gameIds = new Set(games.map((g) => g.id));
const SECTION_IDS = ["games", "formats", "how", "faq", "order"];

function copyText(text) {
  if (navigator.clipboard?.writeText) return navigator.clipboard.writeText(text);
  return new Promise((resolve, reject) => {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    if (ok) resolve();
    else reject(new Error("copy failed"));
  });
}

export default function LandingPage() {
  const [lang, setLang] = useStoredState("lang", "ru", (v) => v === "ru" || v === "kz");
  const [cart, setCart] = useStoredState("2oiyn-cart", [], Array.isArray);
  const [filter, setFilter] = useState("all");
  const [modalId, setModalId] = useState(null);
  const [fmt, setFmt] = useState("");
  const [date, setDate] = useState("");
  const [toast, showToast] = useToast();

  const t = ui[lang] || ui.ru;
  const cartIds = useMemo(() => cart.filter((id) => gameIds.has(id)), [cart]);
  const items = useMemo(() => cartIds.map((id) => games.find((g) => g.id === id)), [cartIds]);
  const n = items.length;

  const active = useActiveSection(SECTION_IDS);
  const [orderRef, orderInView] = useInView({ threshold: 0.05 });
  useReveal([filter, lang]);

  useEffect(() => {
    document.documentElement.lang = t.htmlLang;
    document.title = t.pageTitle;
  }, [t]);

  const toggle = useCallback(
    (id) => setCart((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id])),
    [setCart]
  );
  const remove = useCallback((id) => setCart((c) => c.filter((x) => x !== id)), [setCart]);
  const closeModal = useCallback(() => setModalId(null), []);

  const message = useMemo(() => {
    const lines = n
      ? [t.msg.hello, ...items.map((g, i) => `${i + 1}. ${g.name}`)]
      : [t.msg.helloEmpty];
    const format = formats.find((f) => f.id === fmt);
    if (format) lines.push(`${t.msg.format}: ${format[lang]}`);
    if (date) lines.push(`${t.msg.date}: ${date.split("-").reverse().join(".")}`);
    if (PRICES[n]) lines.push(`${t.msg.sum}: ${money(PRICES[n])}`);
    return lines.join("\n");
  }, [items, n, fmt, date, lang, t]);

  const waHref = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
  const totalText = n === 0 ? money(0) : PRICES[n] ? money(PRICES[n]) : t.onRequest;

  const onCopy = () =>
    copyText(message)
      .then(() => showToast(t.copied))
      .catch(() => {});

  return (
    <>
      <a className="skip-link" href="#games">
        {t.skip}
      </a>
      <Header t={t} lang={lang} setLang={setLang} count={n} active={active} />
      <main>
        <Hero t={t} lang={lang} />
        <Stats t={t} />
        <Catalog
          t={t}
          lang={lang}
          filter={filter}
          setFilter={setFilter}
          cartIds={cartIds}
          onToggle={toggle}
          onOpen={setModalId}
        />
        <Formats t={t} lang={lang} fmt={fmt} setFmt={setFmt} />
        <HowItWorks t={t} lang={lang} />
        <Reviews t={t} lang={lang} />
        <Faq t={t} lang={lang} />
        <Order
          ref={orderRef}
          t={t}
          lang={lang}
          items={items}
          onRemove={remove}
          onClear={() => setCart([])}
          fmt={fmt}
          setFmt={setFmt}
          date={date}
          setDate={setDate}
          message={message}
          waHref={waHref}
          onCopy={onCopy}
        />
      </main>
      <Footer t={t} />

      <CartBar t={t} count={n} total={totalText} priced={Boolean(PRICES[n])} visible={n > 0 && !orderInView && !modalId} />
      <Toast toast={toast} />

      {modalId && (
        <GameModal
          gameId={modalId}
          t={t}
          lang={lang}
          cartIds={cartIds}
          onToggle={toggle}
          onClose={closeModal}
          onNavigate={setModalId}
        />
      )}
    </>
  );
}
