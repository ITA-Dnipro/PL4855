import type { HeroContent } from './hero.mock';

interface LandingContentResponse {
  hero: {
    title: string;
    subtitle: string;
    cta_text: string;
    hero_images: string[];
  };
}

export async function fetchHeroContent(): Promise<HeroContent> {
  const response = await fetch('/api/content/landing/');

  if (!response.ok) {
    throw new Error('Failed to fetch landing content');
  }

  const data: LandingContentResponse = await response.json();

  if (
    !data.hero ||
    typeof data.hero.title !== 'string' ||
    data.hero.title.trim().length === 0 ||
    typeof data.hero.subtitle !== 'string' ||
    data.hero.subtitle.trim().length === 0 ||
    typeof data.hero.cta_text !== 'string' ||
    data.hero.cta_text.trim().length === 0 ||
    !Array.isArray(data.hero.hero_images) ||
    data.hero.hero_images.length === 0 ||
    !data.hero.hero_images.every(
      (img) => typeof img === 'string' && img.trim().length > 0,
    )
  ) {
    throw new Error('Hero content is incomplete or invalid');
  }

  const heroImageLabels = ['Виноробство', 'Доставка', 'Сироварня', 'Упаковка'];

  return {
    ...data.hero,
    hero_images: data.hero.hero_images.map((src, index) => ({
      src,
      alt: '',
      label: heroImageLabels[index] ?? '',
    })),
  };
}
