import { useEffect, useState } from 'react';
import { whyWorthMock, type WhyWorthItem } from './whyWorth.mock';
import './WhyWorthGrid.css';

export default function WhyWorthGrid() {
  const [items, setItems] = useState<WhyWorthItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function loadItems() {
      try {
        const response = await fetch('/api/content/landing/');
        if (!response.ok) throw new Error('API error');
        const data = await response.json();
        setItems(data.why_worth?.length ? data.why_worth : whyWorthMock);
      } catch {
        setItems(whyWorthMock);
      }
      setIsLoading(false);
    }

    loadItems();
  }, []);

  return (
    <section className="why-worth">
      <h2 className="why-worth__title">Чому варто</h2>

      {isLoading ? (
        <p className="why-worth__loading">Завантаження...</p>
      ) : (
        <div className="why-worth__grid container">
          {items.map((item) => (
            <article key={item.title} className="why-worth__card" tabIndex={0}>
              <h3 className="why-worth__card-title">{item.title}</h3>
              <p className="why-worth__card-desc">{item.desc}</p>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
