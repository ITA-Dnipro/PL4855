import { test, expect } from '@playwright/test';

function createStartup(id: number) {
  return {
    id,
    company_name: `Test Startup ${id}`,
    short_description: `Description for startup ${id}`,
    thumbnail_url: null,
    location: 'Lviv',
    tags: ['Technology'],
  };
}

test('homepage displays all five sections and loads eight startup cards', async ({
  page,
}) => {
  // Mock landing content used by Hero, ForWhomGrid and WhyWorthGrid.
  await page.route('**/api/content/landing/', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        hero: {
          title: 'FORUM',
          subtitle: 'Connecting startups and investors',
          cta_text: 'Learn more',
          hero_images: ['/test-hero.jpg'],
        },
        for_whom: [
          {
            title: 'Startups',
            icon: 'users',
          },
        ],
        why_worth: [
          {
            title: 'Innovation',
            desc: 'Supporting innovative ideas.',
          },
        ],
      }),
    });
  });

  // Mock paginated startups API.
  await page.route('**/api/startups/**', async (route) => {
    const url = new URL(route.request().url());
    const currentPage = Number(url.searchParams.get('page'));

    if (currentPage !== 1 && currentPage !== 2) {
      await route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: `Unexpected page: ${currentPage}`,
        }),
      });
      return;
    }

    const results =
      currentPage === 1
        ? [1, 2, 3, 4].map(createStartup)
        : [5, 6, 7, 8].map(createStartup);

    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        count: 8,
        next: currentPage === 1 ? '/api/startups/?page=2&page_size=4' : null,
        previous:
          currentPage === 2 ? '/api/startups/?page=1&page_size=4' : null,
        results,
      }),
    });
  });

  await page.goto('/');

  // 1. Hero
  await expect(page.getByRole('heading', { name: 'FORUM' })).toBeVisible();

  // 2. Startups
  const startupCards = page.locator('article.startup-card');
  await expect(startupCards).toHaveCount(4);

  // 3. CTA
  const ctaSection = page.locator('section.cta-section');
  await expect(ctaSection).toBeVisible();
  await expect(ctaSection.locator('h2')).toBeVisible();

  // 4. For whom
  const forWhomSection = page.locator('section.for-whom-grid');
  await expect(forWhomSection).toBeVisible();
  await expect(
    forWhomSection.getByRole('heading', { name: 'Для кого' }),
  ).toBeVisible();
  await expect(forWhomSection.locator('.for-whom-grid__card')).toHaveCount(1);

  // 5. Why worth
  const whyWorthSection = page.locator('section.why-worth');
  await expect(whyWorthSection).toBeVisible();
  await expect(
    whyWorthSection.getByRole('heading', { name: 'Чому варто' }),
  ).toBeVisible();
  await expect(whyWorthSection.locator('.why-worth__card')).toHaveCount(1);

  // Prepare to verify the second-page API request.
  const secondPageRequest = page.waitForRequest((request) => {
    const url = new URL(request.url());

    return (
      url.pathname === '/api/startups/' && url.searchParams.get('page') === '2'
    );
  });

  // Load the second page of startups.
  await page.getByRole('button', { name: /Завантажити ще/i }).click();

  // Verify that the frontend requested page 2.
  await secondPageRequest;

  // Verify that eight startup cards are displayed.
  await expect(startupCards).toHaveCount(8);
});
