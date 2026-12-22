import { useEffect, useState } from 'react';
import { getMockStartups, getStartups } from '../startups.api';
import type { Startup } from '../startups.types';
import { StartupCard } from './StartupCard';
import './StartupsGrid.css';
import { Link } from 'react-router';
import arrowLeft from '../../../assets/ArrowLeft.svg';

const PAGE_SIZE = 4;
export function StartupsGrid() {
  const [startups, setStartups] = useState<Startup[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dataSource, setDataSource] = useState<'api' | 'mock' | null>(null);

  useEffect(() => {
    const fetchInitialStartups = async () => {
      setIsLoading(true);

      try {
        const data = await getStartups(1, PAGE_SIZE);

        setStartups(data.results);
        setHasMore(data.next !== null);
        setDataSource('api');
      } catch (error) {
        console.error('Error fetching startups from API:', error);

        const mockData = getMockStartups(1, PAGE_SIZE);

        setStartups(mockData.results);
        setHasMore(mockData.next !== null);
        setDataSource('mock');
      } finally {
        setIsLoading(false);
      }
    };

    fetchInitialStartups();
  }, []);

  const handleLoadMore = async () => {
    if (!hasMore || isLoading || !dataSource) return;

    const nextPage = page + 1;

    setIsLoading(true);
    setError(null);

    try {
      const data =
        dataSource === 'mock'
          ? getMockStartups(nextPage, PAGE_SIZE)
          : await getStartups(nextPage, PAGE_SIZE);

      setStartups((prev) => [...prev, ...data.results]);
      setHasMore(data.next !== null);
      setPage(nextPage);
    } catch (error) {
      console.error('Error fetching next startups page:', error);
      setError('Не вдалося завантажити стартапи. Спробуйте ще раз.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <section className="startups-grid__section">
      <div className="container startups-grid__wrapper">
        <div className="startups-grid__header">
          <h2 className="startups-grid__heading">Нові учасники</h2>

          <Link to="/startups" className="startups-grid__view-all">
            Всі підприємства
            <span aria-hidden="true">
              <img src={arrowLeft} alt="" aria-hidden="true" />
            </span>
          </Link>
        </div>
        <div className="startups-grid">
          {startups.map((startup) => (
            <StartupCard key={startup.id} startup={startup} />
          ))}
        </div>

        {isLoading && <p>Завантаження...</p>}

        {error && (
          <div role="alert">
            <p>{error}</p>
            <button type="button" onClick={handleLoadMore}>
              Спробувати ще раз
            </button>
          </div>
        )}

        {!isLoading && !error && startups.length === 0 && (
          <p>Стартапів не знайдено.</p>
        )}

        {hasMore && !isLoading && !error && (
          <button type="button" onClick={handleLoadMore}>
            Завантажити ще
          </button>
        )}
      </div>
    </section>
  );
}
