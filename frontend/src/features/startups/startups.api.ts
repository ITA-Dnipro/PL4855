import type { StartupListResponse } from './startups.types';
import { mockStartups } from './startups.mocks';

const getMockStartups = (
  page: number,
  pageSize: number,
): StartupListResponse => {
  return {
    count: mockStartups.length,
    next:
      page * pageSize < mockStartups.length
        ? `/api/startups/?page=${page + 1}&page_size=${pageSize}`
        : null,
    previous:
      page > 1 ? `/api/startups/?page=${page - 1}&page_size=${pageSize}` : null,
    results: mockStartups.slice((page - 1) * pageSize, page * pageSize),
  };
};

export const getStartups = async (
  page: number,
  pageSize: number,
): Promise<StartupListResponse> => {
  try {
    const response = await fetch(
      `/api/startups/?page=${page}&page_size=${pageSize}`,
    );

    if (!response.ok) {
      throw new Error('Failed to fetch startups');
    }

    const data: unknown = await response.json();

    // Перевіряємо, що відповідь є об'єктом
    if (typeof data !== 'object' || data === null) {
      throw new Error('Startup list content is incomplete or invalid');
    }

    const responseData = data as Record<string, unknown>;

    // Перевіряємо структуру пагінації та стартапів
    if (
      typeof responseData.count !== 'number' ||
      (typeof responseData.next !== 'string' && responseData.next !== null) ||
      (typeof responseData.previous !== 'string' &&
        responseData.previous !== null) ||
      !Array.isArray(responseData.results) ||
      !responseData.results.every((el) => {
        if (typeof el !== 'object' || el === null) {
          return false;
        }

        const startup = el as Record<string, unknown>;

        return (
          typeof startup.id === 'number' &&
          typeof startup.company_name === 'string' &&
          typeof startup.short_description === 'string' &&
          (typeof startup.thumbnail_url === 'string' ||
            startup.thumbnail_url === null) &&
          typeof startup.location === 'string' &&
          Array.isArray(startup.tags) &&
          startup.tags.every((tag) => typeof tag === 'string')
        );
      })
    ) {
      throw new Error('Startup list content is incomplete or invalid');
    }

    return responseData as unknown as StartupListResponse;
  } catch {
    return getMockStartups(page, pageSize);
  }
};
