import type { HeroContent } from './hero.mock';

interface LandingContentResponse {
  hero: HeroContent;
}

export async function fetchHeroContent(): Promise<HeroContent> {
  const response = await fetch('/api/content/landing/');

  if (!response.ok) {
    throw new Error('Failed to fetch landing content');
  }

  const data: LandingContentResponse = await response.json();

  return data.hero;
}
