import type { Startup } from './startups.types';
import rauPhoto from '../../assets/startups/rau-photo.webp';
import RegnoPhoto from '../../assets/startups/regno-photo.webp';
import mukkoPhoto from '../../assets/startups/mukko-photo.webp';
import mhpPhoto from '../../assets/startups/mhp-photo.webp';
import rauLogo from '../../assets/startups/rau-logo.png';
import RegnoLogo from '../../assets/startups/regno-logo.png';
import mukkoLogo from '../../assets/startups/mukko-logo.png';
import mhpLogo from '../../assets/startups/mhp-logo.png';

export const mockStartups: Startup[] = [
  {
    id: 1,
    company_name: 'Асоціація рітейлерів України',
    short_description:
      'Профільне об’єднання гравців ринку роздрібної торгівлі та торговельної нерухомості: аналітика, стандарти ринку та B2B-нетворкінг.',
    thumbnail_url: rauPhoto,
    location: 'Київ, Київська обл.',
    tags: ['Ритейл', 'Асоціація', 'B2B'],
    logo_url: rauLogo,
  },
  {
    id: 2,
    company_name: 'Regno',
    short_description:
      'Український бренд посуду та кухонного приладдя з акцентом на сучасний дизайн, ергономіку й щоденне використання.',
    thumbnail_url: RegnoPhoto,
    location: 'Київ, Львівська обл.',
    tags: ['E-commerce', 'Товари для дому', 'Бренд'],
    logo_url: RegnoLogo,
  },
  {
    id: 3,
    company_name: 'Мукко',
    short_description:
      'Виробник борошна та зернових продуктів із контролем якості сировини для пекарень, HoReCa та роздрібних мереж.',
    thumbnail_url: mukkoPhoto,
    location: 'Дніпро, Дніпропетровська обл.',
    tags: ['FMCG', 'Виробництво', 'HoReCa'],
    logo_url: mukkoLogo,
  },
  {
    id: 4,
    company_name: 'МХП',
    short_description:
      'Міжнародна агроіндустріальна компанія у сфері кулінарних та харчових рішень із фокусом на переробку, логістику й експорт.',
    thumbnail_url: mhpPhoto,
    location: 'Київ, Черкаська обл., Вінницька обл.',
    tags: ['AgTech', 'FoodTech', 'Експорт'],
    logo_url: mhpLogo,
  },
];
