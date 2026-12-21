# React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```

You can also install [eslint-plugin-react-x](https://npmx.dev/package/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://npmx.dev/package/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```

## Login page (#25)

Open `/login` after starting Vite. Both startup and investor accounts use the
same email/password form (no role dropdown; the backend determines the role).
The form validates required fields, email format and an eight-character minimum
password. It handles 401, 429/423, and network/server errors.

```sh
npm ci
npm run dev
npm test
npm run lint
npm run build
```

Use Node.js 24.15+ on the Node 24 release line for the installed test dependencies
(or a compatible version per package engine requirements).

### Demo login

The dev server uses a local mock by default, not a real user database. Use
these **synthetic demo credentials** to test the UI:

| Email | Password | Result |
| --- | --- | --- |
| startup@example.com | DemoPass123! | Startup demo success |
| investor@example.com | DemoPass123! | Investor demo success |
| wrong@example.com | DemoPass123! | 401 |
| locked@example.com | DemoPass123! | 429 |
| error@example.com | DemoPass123! | 503 |

No password or token is saved in local/session storage. The mock never creates a
real session. A production build defaults to the real transport. To test against
the backend after #21 is ready, create `frontend/.env` from `.env.example` and set:

```dotenv
VITE_API_URL=http://localhost:8000
VITE_LOGIN_MOCK=false
```

Restart Vite. The real adapter sends `POST /api/auth/login/` with JSON
`{email, password}` and includes cookies if applicable. It maps response codes
to the UI states. Coordinate authentication response/cookie/CORS settings with
the backend team. Do not send the demo credentials to the real endpoint.

### Integration with the shared layout and auth

The supplied develop snapshot still had the Vite starter app and empty page
files. The route currently renders the standalone login page. Once the shared
layout PRs are merged, keep the team's Header, Footer, existing routes and
styles; import `LoginPage` from `./pages/Login` and mount it at `/login` inside
the existing router. The login form's submit button also uses the shared
`btn` class where present.

`/forgot-password` and `/register` link to temporary pages in the starter
router; the real flows belong to separate issues. Replace those temporary
routes with the team's implementations, rather than creating duplicates.

Issue #26 owns authenticated state, token persistence, token refresh and
protected routes. Pass an `onAuthenticated(data, rememberMe)` callback to
`LoginPage` to hand over the login response and the checkbox preference.
Until #26 is integrated, success is shown inline; no authenticated session or
redirect is simulated.
