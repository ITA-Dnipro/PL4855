import { Link } from 'react-router';
import type { HeroContent } from './hero.mock';
import './Hero.css';

export default function Hero({ content }: { content: HeroContent }) {
  return (
    <section className="hero-section">
      <div className="hero-section__wrapper container">
        <div className="hero-section__content">
          <h1 className="hero-section__title">{content.title}</h1>
          <p className="hero-section__subtitle">{content.subtitle}</p>
          <Link className="hero-section__cta btn" to="/register">
            {content.cta_text}
          </Link>
        </div>
        <div className="hero-section__images">
          {content.hero_images.map((image, index) => (
            <div key={image.src} className="hero-section__image-wrapper">
              <div className="hero-section__image-box"></div>

              <img
                src={image.src}
                alt={image.alt}
                loading={index === 0 ? 'eager' : 'lazy'}
                fetchPriority={index === 0 ? 'high' : 'auto'}
              />

              <span className="hero-section__image-label">{image.label}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
