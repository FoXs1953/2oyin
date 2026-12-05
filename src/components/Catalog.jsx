import { useRef } from "react";
import { Check, Clock, Plus, Users, ArrowRight, Info, MessageCircle } from "lucide-react";
import { WhatsAppIcon } from "./Icons";
import { categories, categoryLabel, gameImage, games, WHATSAPP_NUMBER } from "../data/content";
import { flyToCart } from "../hooks";

function Tags({ game, t, lang, className }) {
  return (
    <span className={className}>
      <span className="tag">{categoryLabel[game.cat][lang]}</span>
      {game.screen && <span className="tag tag--red">{t.tagScreen}</span>}
      {game.sale && <span className="tag tag--dark">{t.tagSale}</span>}
    </span>
  );
}

function GameCard({ game, index, t, lang, inCart, onToggle, onOpen }) {
  const imgRef = useRef(null);

  const toggle = () => {
    if (!inCart) flyToCart(imgRef.current);
    onToggle(game.id);
  };

  return (
    <article
      className={`game ${inCart ? "is-in-cart" : ""}`}
      data-reveal
      style={{ "--d": index % 4 }}
    >
      <button
        type="button"
        className="game__media"
        onClick={() => onOpen(game.id)}
        aria-label={`${t.details}: ${game.name}`}
      >
        <img
          ref={imgRef}
          src={gameImage(game.slug, 640)}
          srcSet={`${gameImage(game.slug, 640)} 640w, ${gameImage(game.slug, 1280)} 1280w`}
          sizes="(max-width: 599px) 120px, (max-width: 959px) 50vw, (max-width: 1199px) 33vw, 25vw"
          alt=""
          width="640"
          height="480"
          loading="lazy"
          decoding="async"
        />
        <Tags game={game} t={t} lang={lang} className="game__tags" />
        {inCart && (
          <span className="game__check" aria-hidden="true">
            <Check size={16} strokeWidth={3} />
          </span>
        )}
      </button>

      <div className="game__body">
        <h3 className="game__title">{game.name}</h3>
        <Tags game={game} t={t} lang={lang} className="game__tags-inline" />
        <div className="game__meta">
          <span>
            <Users size={15} aria-hidden="true" />
            {game.people[lang]}
          </span>
          <span>
            <Clock size={15} aria-hidden="true" />
            {t.minutes}
          </span>
        </div>
        <p className="game__short">{game.short[lang]}</p>
      </div>

      <div className="game__actions">
        <button
          type="button"
          className={`btn btn--add ${inCart ? "is-added" : ""}`}
          aria-pressed={inCart}
          onClick={toggle}
        >
          <span key={inCart ? "on" : "off"} className="btn__icon-swap">
            {inCart ? <Check size={18} strokeWidth={2.6} aria-hidden="true" /> : <Plus size={18} strokeWidth={2.4} aria-hidden="true" />}
          </span>
          <span className="btn__text">{inCart ? t.added : t.add}</span>
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--details"
          onClick={() => onOpen(game.id)}
          aria-label={`${t.details}: ${game.name}`}
          title={t.details}
        >
          <Info size={18} className="btn--details__icon" aria-hidden="true" />
          <span className="btn--details__text">{t.details}</span>
        </button>
      </div>
    </article>
  );
}

function HelpCard({ t, index }) {
  const href = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(t.helpMessage)}`;
  return (
    <article className="game game--help" data-reveal style={{ "--d": index % 4 }}>
      <span className="game--help__icon" aria-hidden="true">
        <MessageCircle size={24} />
      </span>
      <h3 className="game__title">{t.helpTitle}</h3>
      <p className="game__short">{t.helpText}</p>
      <a className="btn btn--red" href={href} target="_blank" rel="noopener noreferrer">
        <WhatsAppIcon size={18} />
        {t.helpCta}
      </a>
    </article>
  );
}

export default function Catalog({ t, lang, filter, setFilter, cartIds, onToggle, onOpen }) {
  const list = games.filter((g) => filter === "all" || g.cat === filter);
  const saleHref = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(t.saleMessage)}`;

  return (
    <section id="games" className="container section">
      <div className="section-head" data-reveal>
        <div className="section-head__titles">
          <span className="eyebrow">{t.catalogEyebrow}</span>
          <h2 className="h2">{t.catalogTitle}</h2>
        </div>
        <p className="section-head__text">{t.catalogText}</p>
      </div>

      <div className="chips" role="group" aria-label={t.filterLabel}>
        {categories.map((c) => {
          const n = c.id === "all" ? games.length : games.filter((g) => g.cat === c.id).length;
          const on = filter === c.id;
          return (
            <button
              key={c.id}
              type="button"
              className={`chip ${on ? "is-active" : ""}`}
              aria-pressed={on}
              onClick={() => setFilter(c.id)}
            >
              {c[lang]}
              <span className="chip__n">{n}</span>
            </button>
          );
        })}
      </div>

      <div className="games" key={filter}>
        {list.map((g, i) => (
          <GameCard
            key={g.id}
            game={g}
            index={i}
            t={t}
            lang={lang}
            inCart={cartIds.includes(g.id)}
            onToggle={onToggle}
            onOpen={onOpen}
          />
        ))}
        <HelpCard t={t} index={list.length} />
      </div>

      <div className="sale" data-reveal>
        <p>
          <strong>{t.saleTitle}</strong> {t.saleText}
        </p>
        <a className="link-arrow" href={saleHref} target="_blank" rel="noopener noreferrer">
          {t.saleLink}
          <ArrowRight size={16} aria-hidden="true" />
        </a>
      </div>
    </section>
  );
}
