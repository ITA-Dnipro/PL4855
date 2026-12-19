import type { Startup } from './startups.types';

export const mockStartups: Startup[] = [
  {
    id: 1,
    company_name: 'Асоціація рітейлерів України',
    short_description:
      'Профільне об’єднання гравців ринку роздрібної торгівлі та торговельної нерухомості: аналітика, стандарти ринку та B2B-нетворкінг.',
    thumbnail_url: null,
    location: 'Київ, Київська обл.',
    tags: ['Ритейл', 'Асоціація', 'B2B'],
  },
  {
    id: 2,
    company_name: 'Regno',
    short_description:
      'Український бренд посуду та кухонного приладдя з акцентом на сучасний дизайн, ергономіку й щоденне використання.',
    thumbnail_url: null,
    location: 'Київ, Львівська обл.',
    tags: ['E-commerce', 'Товари для дому', 'Бренд'],
  },
  {
    id: 3,
    company_name: 'Мукко',
    short_description:
      'Виробник борошна та зернових продуктів із контролем якості сировини для пекарень, HoReCa та роздрібних мереж.',
    thumbnail_url: null,
    location: 'Дніпро, Дніпропетровська обл.',
    tags: ['FMCG', 'Виробництво', 'HoReCa'],
  },
  {
    id: 4,
    company_name: 'МХП',
    short_description:
      'Міжнародна агроіндустріальна компанія у сфері кулінарних та харчових рішень із фокусом на переробку, логістику й експорт.',
    thumbnail_url: null,
    location: 'Київ, Черкаська обл., Вінницька обл.',
    tags: ['AgTech', 'FoodTech', 'Експорт'],
  },
];
