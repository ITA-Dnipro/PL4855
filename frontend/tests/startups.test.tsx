import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';

import { getStartups } from '../src/features/startups/startups.api';
import { mockStartups } from '../src/features/startups/startups.mocks';
import { StartupCard } from '../src/features/startups/components/StartupCard';
import { StartupsGrid } from '../src/features/startups/components/StartupsGrid';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('getStartups', () => {
  it('fetches startups from API successfully', async () => {
    const mockResponse = {
      count: 1,
      next: null,
      previous: null,
      results: [mockStartups[0]],
    };

    const fetchMock = vi.fn().mockResolvedValue(Response.json(mockResponse));

    vi.stubGlobal('fetch', fetchMock);

    const data = await getStartups(1, 8);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(data).toEqual(mockResponse);
    expect(fetchMock).toHaveBeenCalledWith('/api/startups/?page=1&page_size=8');
  });

  it('throws an error when API request fails', async () => {
    const fetchMock = vi.fn().mockRejectedValue(new Error('Network error'));

    vi.stubGlobal('fetch', fetchMock);

    await expect(getStartups(2, 4)).rejects.toThrow('Network error');

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith('/api/startups/?page=2&page_size=4');
  });

  it('returns empty response when API returns no startups', async () => {
    const emptyResponse = {
      count: 0,
      next: null,
      previous: null,
      results: [],
    };

    const fetchMock = vi.fn().mockResolvedValue(Response.json(emptyResponse));

    vi.stubGlobal('fetch', fetchMock);

    const data = await getStartups(1, 8);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(data).toEqual(emptyResponse);
  });

  it('throws an error when API returns a non-success status', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(null, { status: 500 }));

    vi.stubGlobal('fetch', fetchMock);

    await expect(getStartups(2, 4)).rejects.toThrow('Failed to fetch startups');
  });
});

describe('StartupCard', () => {
  const startup = mockStartups[0];

  const renderCard = () =>
    render(
      <MemoryRouter>
        <StartupCard startup={startup} />
      </MemoryRouter>,
    );

  it('renders startup name', () => {
    renderCard();

    expect(
      screen.getByRole('heading', { name: startup.company_name }),
    ).not.toBeNull();
  });

  it('renders startup category', () => {
    renderCard();

    expect(screen.getByText(startup.tags[0])).not.toBeNull();
  });

  it('renders startup location', () => {
    renderCard();

    expect(screen.getByText(startup.location)).not.toBeNull();
  });

  it('links to startup details page', () => {
    renderCard();

    expect(
      screen
        .getByRole('link', { name: new RegExp(startup.company_name) })
        .getAttribute('href'),
    ).toBe(`/startups/${startup.id}`);
  });
});

describe('StartupsGrid', () => {
  it('renders startups after successful API request', async () => {
    const mockResponse = {
      count: 2,
      next: null,
      previous: null,
      results: mockStartups.slice(0, 2),
    };

    const fetchMock = vi.fn().mockResolvedValue(Response.json(mockResponse));

    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter>
        <StartupsGrid />
      </MemoryRouter>,
    );

    expect(
      await screen.findByText(mockStartups[0].company_name),
    ).not.toBeNull();
    expect(screen.getByText(mockStartups[1].company_name)).not.toBeNull();

    expect(fetchMock).toHaveBeenCalledWith('/api/startups/?page=1&page_size=4');
  });

  it('shows loading state while fetching startups', async () => {
    let resolveFetch!: (value: Response) => void;

    const fetchMock = vi.fn().mockImplementation(
      () =>
        new Promise<Response>((resolve) => {
          resolveFetch = resolve;
        }),
    );

    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter>
        <StartupsGrid />
      </MemoryRouter>,
    );

    expect(screen.getByText('Завантаження...')).not.toBeNull();

    resolveFetch(
      Response.json({
        count: 0,
        next: null,
        previous: null,
        results: [],
      }),
    );

    expect(await screen.findByText('Стартапів не знайдено.')).not.toBeNull();
  });

  it('loads the next page when clicking load more', async () => {
    const firstPage = {
      count: 5,
      next: '/api/startups/?page=2&page_size=4',
      previous: null,
      results: mockStartups,
    };

    const secondPage = {
      count: 5,
      next: null,
      previous: '/api/startups/?page=1&page_size=4',
      results: [
        {
          ...mockStartups[0],
          id: 5,
          company_name: 'Test Startup 5',
        },
      ],
    };

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(Response.json(firstPage))
      .mockResolvedValueOnce(Response.json(secondPage));

    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter>
        <StartupsGrid />
      </MemoryRouter>,
    );

    expect(
      await screen.findByText(mockStartups[0].company_name),
    ).not.toBeNull();

    expect(fetchMock).toHaveBeenCalledWith('/api/startups/?page=1&page_size=4');

    screen.getByRole('button', { name: 'Завантажити ще' }).click();

    expect(await screen.findByText('Test Startup 5')).not.toBeNull();

    expect(screen.getByText(mockStartups[0].company_name)).not.toBeNull();

    expect(fetchMock).toHaveBeenCalledWith('/api/startups/?page=2&page_size=4');
  });

  it('keeps the current startups and retries the same page after a request failure', async () => {
    const firstPage = {
      count: 5,
      next: '/api/startups/?page=2&page_size=4',
      previous: null,
      results: mockStartups,
    };

    const secondPage = {
      count: 5,
      next: null,
      previous: '/api/startups/?page=1&page_size=4',
      results: [
        {
          ...mockStartups[0],
          id: 5,
          company_name: 'Test Startup 5',
        },
      ],
    };

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(Response.json(firstPage))
      .mockRejectedValueOnce(new Error('Network error'))
      .mockResolvedValueOnce(Response.json(secondPage));

    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter>
        <StartupsGrid />
      </MemoryRouter>,
    );

    // First page loads successfully.
    expect(
      await screen.findByText(mockStartups[0].company_name),
    ).not.toBeNull();

    // Second page request fails.
    screen.getByRole('button', { name: 'Завантажити ще' }).click();

    expect(await screen.findByRole('alert')).not.toBeNull();

    // First page data is still visible.
    expect(screen.getByText(mockStartups[0].company_name)).not.toBeNull();

    // Retry the same page.
    screen.getByRole('button', { name: 'Спробувати ще раз' }).click();

    expect(await screen.findByText('Test Startup 5')).not.toBeNull();

    // First page data is still visible after retry.
    expect(screen.getByText(mockStartups[0].company_name)).not.toBeNull();

    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      '/api/startups/?page=2&page_size=4',
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      '/api/startups/?page=2&page_size=4',
    );
  });
});
