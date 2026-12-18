# CI

CI (GitHub Actions) автоматично перевіряє код у кожному pull request і після push у `main` та `develop`.
Налаштування лежать у `.github/workflows/ci.yml`.

## Що перевіряється

Три перевірки запускаються паралельно:

- **Lint**: isort, black, flake8 через pre-commit. Перевіряються лише файли, змінені в PR.
- **Backend tests**: встановлення залежностей, `manage.py check`, `pytest`.
- **Frontend build**: `npm ci`, `npm run lint`, `npm run build`.

Результат видно внизу сторінки PR, а всі запуски є на вкладці **Actions**.

Що шукати в лозі:

- **Lint**: black та isort показують diff. Запустіть pre-commit локально і закомітьте зміни. flake8 вказує файл, рядок і код правила (наприклад, `F401` означає невикористаний імпорт).
- **pytest**: знайдіть рядок `FAILED` з назвою тесту. Нижче, в `AssertionError`, видно, що отримали і що очікували.
- **Frontend**: ESLint і TypeScript вказують файл і рядок з помилкою.

Кнопка **Re-run failed jobs** допомагає лише при випадкових збоях (наприклад, мережі), а не при помилках у коді.

## Перевірка локально

```bash
# лінтери (один раз: pip install pre-commit)
pre-commit run --files <змінені файли>

# бекенд
pip install -r requirements.txt -r requirements-dev.txt
DJANGO_SECRET_KEY=local-test pytest

# фронтенд
cd frontend
npm ci
npm run lint
npm run build
```
## Часті проблеми

- `KeyError: 'DJANGO_SECRET_KEY'`: локально не задана змінна `DJANGO_SECRET_KEY`.
- `collected 0 items`: pytest не знайшов тести. Файл має називатися `tests.py` або `test_*.py`.
- `npm ci` скаржиться на lock-файл: виконайте `npm install` у `frontend/` і закомітьте `package-lock.json`.
