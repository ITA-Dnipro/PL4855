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

No password or token is saved in local/session storage. The mock creates only a
short-lived in-memory demo session, not a real account or server session. A production build defaults to the real transport. To test against
the backend after #21 is ready, create `frontend/.env` from `.env.example` and set:

```dotenv
VITE_API_URL=http://localhost:8000
VITE_LOGIN_MOCK=false
```

Restart Vite. The real adapter sends `POST /api/auth/login/` with JSON
`{email, password, remember}` and includes cookies if applicable. It maps response codes
to the UI states. Coordinate authentication response/cookie/CORS settings with
the backend team. Do not send the demo credentials to the real endpoint.

### Integration with the shared layout and auth

The supplied develop snapshot still had the Vite starter app and empty page
files. The route currently renders the standalone login page. Once the shared
layout PRs are merged, keep the team's Header, Footer, existing routes and
styles; mount `AuthLoginPage` at `/login` inside the existing router and
wrap the shared layout in `AuthProvider`. The login form's submit button also uses the shared
`btn` class where present.

`/forgot-password` and `/register` link to temporary pages in the starter
router; the real flows belong to separate issues. Replace those temporary
routes with the team's implementations, rather than creating duplicates.

## Auth Context (#26)

`AuthProvider` exposes `user`, `accessToken`, `isAuthenticated`, `login`,
`refresh`, `logout` and `logoutFailed` through `useAuth()`.
`AuthLoginPage` connects the existing login form to the provider. Successful
login returns to an internal protected URL when present, otherwise to `/`.
`ProtectedRoute` is a React Router layout route using `Outlet`; unauthenticated
visitors are redirected to `/login`. Currently `/dashboard` and `/messages`
exercise this guard with placeholder content. Their real feature pages belong
to other issues.

### API contract (#21, #22)

- `POST /api/auth/login/` with `{email, password, remember}`:
  expects `{access, refresh, user: {id, email, role}}`.
- `POST /api/auth/refresh/` with `{refresh}`: expects `{access}`;
  if the backend rotates refresh tokens, an optional new `refresh` is accepted.
- `POST /api/auth/logout/` with `{refresh}`: expects successful revocation (204).

Access tokens must contain a future JWT `exp` claim. The frontend reads only
expiry for scheduling, not for signature verification or permissions. Backend
authentication and authorization remain mandatory for every protected API.
Refresh begins before expiry; duplicate refresh requests share one operation.
Invalid refresh, expiry or a refresh request failure clears the local session.
Explicit logout clears local state immediately and requests server revocation;
if revocation fails, a warning is shown. The API is responsible for final
revocation, rate limits and TTLs. Requests use a timeout/abort signal.
No role-based authorization is implied by the frontend route guard.

### Security and persistence choice

Both tokens are kept **in memory only** for this sprint's JSON-token contract.
No credentials, tokens or session data are written to localStorage,
sessionStorage, or JS-managed cookies. This reduces persistent exposure but
does not protect memory against malicious same-origin JavaScript. See
[OWASP Session Management guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

Remember me sends the boolean `remember` to the backend. Its duration is
decided by the server (the dev mock uses a longer refresh TTL when checked).
**Reloading/closing the page clears the in-memory session even with Remember
me checked.** Persistent re-login requires the backend to supply a Secure,
HttpOnly refresh cookie with suitable SameSite/CSRF protections. This is
intentionally not emulated by placing real refresh tokens in Web Storage.
Coordinate cookie-based persistence, cookie attributes, CORS/CSRF and
production HTTPS with the backend maintainers before extending this flow.
The current integration uses the documented JSON endpoint contract and has
not been verified against deployed #21/#22 implementations.

### Integrating the shared Header and routes

Wrap the existing router layout once; do not add nested BrowserRouters or
overwrite teammates' components.

```tsx
<BrowserRouter>
  <AuthProvider>
    <Header />
    <Routes>
      <Route path="/login" element={<AuthLoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/dashboard" element={<InvestorDashboard />} />
        <Route path="/messages" element={<Inbox />} />
      </Route>
      {/* preserve existing public routes */}
    </Routes>
    <Footer />
  </AuthProvider>
</BrowserRouter>
```

The temporary `AuthActions` nav demonstrates logged-in and logged-out behavior
in the starter app. Reuse it (or `useAuth()`) in the shared Header instead of
duplicating the nav. Keep the login page built in #25. On real API requests for
protected resources, use the current access token as a Bearer token; server
permissions still control access.

### Testing

`npm test` runs LoginPage regression tests and AuthProvider tests, including
fake timers for pre-expiry renewal, refresh failure, expiry, request
deduplication, token rotation, logout, stale async responses and route guards.
In dev mock mode, visit `/dashboard` while logged out; sign in with either demo
account; check that the destination restores, then use Logout. The mock's
access token TTL is 60 seconds. Mock tokens are intentionally not signed
server JWTs. Do not enable mock mode in production.
