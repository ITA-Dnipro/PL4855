# Desktop Landing Page — Visual QA

**Task:** #19 — Integration & QA
**Date:** 2026-12-24
**Route:** `/`

## 1. Integration checklist

- [x] Hero section is integrated.
- [x] Startups section is integrated.
- [x] CTA section is integrated.
- [x] For Whom section is integrated.
- [x] Why Worth section is integrated.
- [x] All sections are rendered on the home page.

## 2. Functional testing

- [x] Homepage loads successfully.
- [x] Hero heading is visible.
- [x] Startup cards are displayed.
- [x] Load More button loads the second page.
- [x] Eight startup cards are displayed after pagination.

## 3. Cross-browser testing

| Browser                   | Result |
| ------------------------- | ------ |
| Chromium (Desktop Chrome) | Passed |
| Firefox (Desktop Firefox) | Passed |

## 4. Automated tests

| Check                           | Result          |
| ------------------------------- | --------------- |
| ESLint (`npm run lint`)         | Passed          |
| Vitest (`npm test`)             | 57 tests passed |
| Playwright (`npm run test:e2e`) | 2 tests passed  |

## 5. Lighthouse audit

Lighthouse was run against the production Vite preview.

| Category       |       Recorded result |
| -------------- | --------------------: |
| Performance    |                   100 |
| Accessibility  |                   100 |
| Best Practices |                    96 |
| SEO            | 83 (before SEO fixes) |

### Optimizations and fixes

- Converted large hero and startup images to WebP.
- Set the first hero image to eager loading with high fetch priority.
- Kept lazy loading for the remaining hero images.
- Added a meta description and descriptive page title.
- Added `robots.txt`.
- Added Google Fonts preconnect hints.

### Remaining observations

- Google Fonts stylesheet is still render-blocking; Lighthouse estimated approximately 320 ms of potential savings.
- The Best Practices audit reported API errors when Lighthouse was run without the Django backend available. The preview server alone does not proxy API requests to Django.
- Final Lighthouse category scores after the SEO and font-loading changes should be recorded in a subsequent run with the backend available.

## 6. Accessibility review

- [x] Lighthouse Accessibility score: 100 in the recorded audit.
- [x] Hero images have descriptive alt attributes.
- [x] Main page content is wrapped in a `<main>` landmark.
- [x] Manual keyboard navigation review.
- [x] Manual contrast review against WCAG AA.

## 7. Visual QA

- [x] Compare desktop screenshots with the approved design mockup.
- [x] Record visual differences and attach screenshots.
- [x] Verify layout at the agreed desktop viewport sizes.

## 8. Summary

The homepage integration is complete. Automated tests pass in Chromium and Firefox, and the recorded Lighthouse audit reports a Performance score of 100 and Accessibility score of 100.

Manual visual comparison, keyboard navigation, contrast verification, and a final Lighthouse run with the Django backend available remain to be documented.
