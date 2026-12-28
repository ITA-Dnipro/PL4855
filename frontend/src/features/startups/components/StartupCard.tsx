import { Link } from 'react-router';
import type { Startup } from '../startups.types';
import './StartupCard.css';

interface StartupCardProps {
  startup: Startup;
}

export function StartupCard({ startup }: StartupCardProps) {
  return (
    <article className="startup-card">
      <Link to={`/startups/${startup.id}`} className="startup-card__link">
        <div className="startup-card__image-wrapper">
          {startup.thumbnail_url ? (
            <img
              className="startup-card__image"
              src={startup.thumbnail_url}
              alt={startup.company_name}
            />
          ) : (
            <div className="startup-card__image-placeholder" />
          )}

          <div className="startup-card__logo">
            {startup.logo_url ? (
              <img
                src={startup.logo_url}
                alt={`${startup.company_name} logo`}
              />
            ) : (
              startup.company_name.charAt(0)
            )}
          </div>
        </div>

        <div className="startup-card__content">
          <span className="startup-card__category">
            {startup.tags[0] ?? 'Інші послуги'}
          </span>

          <h3 className="startup-card__title">{startup.company_name}</h3>

          <p className="startup-card__location">{startup.location}</p>

          <span className="startup-card__cta">Послуги</span>
        </div>
      </Link>
    </article>
  );
}
