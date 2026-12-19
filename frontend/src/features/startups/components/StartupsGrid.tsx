import { useEffect, useState } from 'react';
import { getStartups } from '../startups.api';
import type { Startup } from '../startups.types';
import { StartupCard } from './StartupCard';
import './StartupsGrid.css';
import { Link } from 'react-router';

const PAGE_SIZE = 4;
export function StartupsGrid() {
  const [startups, setStartups] = useState<Startup[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);

  useEffect(() => {
    const fetchStartups = async () => {
      setIsLoading(true);
      try {
        const data = await getStartups(page, PAGE_SIZE);
        setStartups((prev) =>
          page === 1 ? data.results : [...prev, ...data.results],
        );
        setHasMore(data.next !== null);
      } catch (error) {
        console.error('Error fetching startups:', error);
      } finally {
        setIsLoading(false);
      }
    };
    fetchStartups();
  }, [page]);

  const handleLoadMore = () => {
    if (!hasMore || isLoading) return;

    setPage((prev) => prev + 1);
  };

  return (
    <section>
      <div className="startups-grid__header">
        <h2 className="startups-grid__heading">Нові учасники</h2>

        <Link to="/startups" className="startups-grid__view-all">
          Всі підприємства
          <span aria-hidden="true">→</span>
        </Link>
      </div>
      <div className="startups-grid">
        {startups.map((startup) => (
          <StartupCard key={startup.id} startup={startup} />
        ))}
      </div>

      {isLoading && <p>Завантаження...</p>}

      {!isLoading && startups.length === 0 && <p>Стартапів не знайдено.</p>}

      {hasMore && !isLoading && (
        <button type="button" onClick={handleLoadMore}>
          Завантажити ще
        </button>
      )}
    </section>
  );
}
