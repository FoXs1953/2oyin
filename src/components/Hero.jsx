import { useRef } from "react";
import { ArrowRight, MapPin } from "lucide-react";
import { useCountUp, useInView, useRotator } from "../hooks";
import { gameImage } from "../data/content";

const heroImages = ["kach-myach", "arkan-tartu", "raketomaniya"];

export default function Hero({ t, lang }) {
  const idx = useRotator(t.rotator.words.length, 2400);
  const mediaRef = useRef(null);

  // Gentle parallax inside the photo frames, desktop pointers only.
  const onPointerMove = (e) => {
    if (e.pointerType !== "mouse" || !mediaRef.current) return;
    const r = mediaRef.current.getBoundingClientRect();
    mediaRef.current.style.setProperty("--mx", ((e.clientX - r.left) / r.width - 0.5).toFixed(3));
    mediaRef.current.style.setProperty("--my", ((e.clientY - r.top) / r.height - 0.5).toFixed(3));
  };
  const onPointerLeave = () => {
    mediaRef.current?.style.setProperty("--mx", "0");
    mediaRef.current?.style.setProperty("--my", "0");
  };

  return (
    <section id="top" className="container hero">
      <div className="hero__text">
        <span className="pill anim-rise" style={{ "--d": 0 }}>
          <MapPin size={16} aria-hidden="true" />
          {t.heroBadge}
        </span>
        <h1 className="hero__title anim-rise" style={{ "--d": 1 }}>
          {t.heroTitle[0]}
          <span className="text-red">{t.heroTitle[1]}</span>
          {t.heroTitle[2]}
        </h1>
        <p className="hero__lead anim-rise" style={{ "--d": 2 }}>
          {t.heroText}
        </p>
        <div className="hero__actions anim-rise" style={{ "--d": 3 }}>
          <a href="#games" className="btn btn--red btn--lg">
            {t.heroCta}
            <ArrowRight size={18} className="btn__arrow" aria-hidden="true" />
          </a>
          <a href="#formats" className="btn btn--outline btn--lg">
            {t.heroCta2}
          </a>
        </div>
        <p className="rotator anim-rise" style={{ "--d": 4 }} aria-hidden="true">
          {t.rotator.prefix && <span>{t.rotator.prefix}</span>}
          <span className="rotator__window">
            <span key={`${lang}-${idx}`} className="rotator__word">
              {t.rotator.words[idx]}
            </span>
          </span>
          {t.rotator.suffix && <span>{t.rotator.suffix}</span>}
        </p>
      </div>

      <div
        className="hero__media"
        ref={mediaRef}
        onPointerMove={onPointerMove}
        onPointerLeave={onPointerLeave}
      >
        {heroImages.map((slug, i) => (
          <figure
            key={slug}
            className={`hero__img anim-pop ${i === 0 ? "hero__img--main" : ""}`}
            style={{ "--d": i + 1, "--depth": `${10 - i * 3}px` }}
          >
            <img
              src={gameImage(slug, i === 0 ? 1280 : 640)}
              srcSet={`${gameImage(slug, 640)} 640w, ${gameImage(slug, 1280)} 1280w`}
              sizes={i === 0 ? "(max-width: 959px) 50vw, 30vw" : "(max-width: 959px) 50vw, 25vw"}
              alt={t.heroImgAlt[i]}
              width="640"
              height="480"
              loading={i === 0 ? "eager" : "lazy"}
              fetchPriority={i === 0 ? "high" : undefined}
              decoding="async"
            />
          </figure>
        ))}
        <div className="hero__float anim-pop" style={{ "--d": 4 }}>
          <div className="hero__float-inner">
            <strong>{t.heroFloat[0]}</strong>
            <span>{t.heroFloat[1]}</span>
          </div>
        </div>
      </div>
    </section>
  );
}

function Stat({ stat, start }) {
  const value = useCountUp(stat.value ?? 0, start);
  return (
    <div className="stat">
      <span className={`stat__value ${stat.accent ? "text-red" : ""}`}>
        {stat.text ?? `${value}${stat.suffix}`}
      </span>
      <span className="stat__label">{stat.label}</span>
    </div>
  );
}

export function Stats({ t }) {
  const [ref, inView] = useInView({ threshold: 0.4 });
  return (
    <section className="container" aria-label={t.statsLabel}>
      <div className="stats" ref={ref} data-reveal>
        {t.stats.map((s) => (
          <Stat key={s.label} stat={s} start={inView} />
        ))}
      </div>
    </section>
  );
}
