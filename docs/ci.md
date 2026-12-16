# CI

CI (GitHub Actions) автоматично перевіряє код при кожному pull request
і після кожного push у `main` та `develop`.

Налаштування: `.github/workflows/ci.yml` (workflow `CI`).

## Що перевіряється

| Job | Кроки |
|---|---|
| `Lint (pre-commit)` | isort, black, flake8 і end-of-file-fixer з `.pre-commit-config.yaml` — **лише для файлів, змінених у PR** |
| `Backend tests (pytest)` | `pip install -r requirements.txt -r requirements-dev.txt` → `manage.py check` → `pytest` |
| `Frontend build` | `npm ci` → `npm run lint` (ESLint) → `npm run build` (TypeScript + Vite) |

Jobs виконуються паралельно й незалежно: якщо впав один, інші все одно покажуть свій результат.

Лінтер перевіряє лише змінені файли, бо старий код у `develop` ще не приведений
до правил black/flake8. Змінили файл — він має пройти лінтер повністю.

## Де дивитися результат

- **У PR** — блок перевірок унизу сторінки (`CI / Lint (pre-commit)`, `CI / Backend tests (pytest)`, `CI / Frontend build`).
- **Усі запуски** — вкладка **Actions** у репозиторії.

## Як знайти помилку

1. У PR натисніть на червону перевірку.
2. Відкриється лог job. Крок, що впав, позначено червоним хрестиком, і він уже розгорнутий.
3. Кроки після нього пропущені (перекреслене коло), їх можна не дивитися.
4. Сама помилка — у кінці логу кроку. Рядок `Error: Process completed with exit code N` лише підсумовує її.

## Як читати помилки

### Лінтер (pre-commit)

Кожен хук друкує `Passed` або `Failed`. Під `Failed`:

- **black / isort / end-of-file-fixer** — хук сам переписав би файл; нижче показано diff (`-` було, `+` стане).
  Виправлення: запустити pre-commit локально (див. нижче) і закомітити зміни.
- **flake8** — рядки виду `users/views.py:1:1: F401 'django.shortcuts.render' imported but unused`:
  файл:рядок:символ, код правила, опис.

### pytest

Читайте знизу вгору:

```
FAILED project/tests.py::HealthCheckTests::test_health_check_returns_ok   ← файл і тест
project/tests.py:9: AssertionError                                       ← рядок
E       AssertionError: 404 != 200                                       ← отримали / очікували
```

- `exit code 1` — тести запустились, але якийсь не пройшов.
- `exit code 5` — тестів не знайдено (`collected 0 items`).

### Frontend

- `npm run lint` — помилки ESLint у форматі `файл  рядок:символ  error  опис  правило`.
- `npm run build` — помилки TypeScript виду `src/App.tsx(12,5): error TS2322: ...` (файл, рядок, символ).

## Як перевірити локально перед push

```bash
# лінтери (один раз: pip install pre-commit && pre-commit install —
# тоді вони запускатимуться самі при кожному commit)
pre-commit run --files <змінені файли>

# бекенд
pip install -r requirements.txt -r requirements-dev.txt
DJANGO_SECRET_KEY=local-test python manage.py check
DJANGO_SECRET_KEY=local-test pytest

# фронтенд
cd frontend
npm ci
npm run lint
npm run build
```

У PowerShell змінну задають так: `$env:DJANGO_SECRET_KEY = "local-test"`.

Якщо локально все зелене, а в CI ні — причина зазвичай у різниці середовищ
(CI працює на Linux, Python 3.12, Node 22).

## Як перезапустити

На сторінці запуску: **Re-run jobs → Re-run failed jobs**.
Це допомагає лише при випадкових збоях (мережа, тимчасова недоступність сервісу).
Якщо падає код, перезапуск нічого не змінить.

## Блокування merge

Щоб червоний CI не давав злити PR, адміністратор репозиторію додає ці перевірки
як обов'язкові: **Settings → Rules → Rulesets** (або **Branches**) → правило для
`develop` і `main` → **Require status checks to pass** → додати
`Lint (pre-commit)`, `Backend tests (pytest)`, `Frontend build`.

## Часті проблеми

| Що в лозі | Причина | Що зробити |
|---|---|---|
| `KeyError: 'DJANGO_SECRET_KEY'` | змінна не задана | локально задати `DJANGO_SECRET_KEY`; у CI вона вже є в `ci.yml` |
| `collected 0 items`, exit code 5 | pytest не знайшов тести | файл має називатися `tests.py`, `test_*.py` або `*_tests.py` |
| `black....Failed` з diff | файл не відформатований | `pre-commit run --files <файл>`, закомітити результат |
| `F401 ... imported but unused` | невикористаний імпорт | видалити імпорт |
| `npm ci` скаржиться на lock-файл | `package-lock.json` не збігається з `package.json` | `npm install` у `frontend/` і закомітити `package-lock.json` |
| кнопка merge неактивна | перевірки червоні або ще виконуються | дочекатися завершення й виправити помилку |
