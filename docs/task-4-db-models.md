# Initial domain models (issue #4)

## Model ownership and dependency

The `StartupProfile` model and the `Tag` model belong to issue #11
(`11-startups-list-api`). Issue #4 does not modify any file in `startups/`.
`Project` and `SavedStartup` refer to `startups.StartupProfile` through
foreign keys and depend on `startups.0001_initial`. Integrate issue #11 first
(or use a temporary local integration branch for joint testing). Do not
include issue #11's implementation in the issue #4 PR. Coordinate future
changes to the startup model, since its current location is a string
rather than the ERD's foreign key, and its field set differs from the ERD.

| App | Model | Table |
| --- | --- | --- |
| users | User | users |
| core | Industry | industries |
| core | Location | locations |
| investors | InvestorProfile | investor_profiles |
| investors | SavedStartup | saved_startups |
| projects | Project | projects |
| messages (app label forum_messages) | Message | messages |
| dashboard | Notification | notifications |

The project's initial ERD names a `saved_projects` table; issue #4 follows the
confirmed checklist and instead uses `SavedStartup`. Message and Notification
are included as required by the checklist; they are not shown in the initial
ERD. Reconcile the ERD at a later documentation update with the team.

## Design choices

- Email is the unique login identifier; Django password hashing and permission
  flags are retained. The `role` field is the current role (startup/investor);
  the same account may have both types of profile.
- Shared lookup data is stored in `core` so no feature app owns another app's
  industry/location data. The city and region pair is unique; industry names
  are unique. Referenced lookup data is protected from deletion.
- Websites are validated URL fields of up to 2048 characters. The investor's
  company logo is a storage path, not binary image data.
- Project funding amounts are non-negative decimals, team size is a positive
  small integer (nullable), and the project stage/status are explicit choices.
  Initial stages: idea, mvp, early_stage, growth. Initial statuses:
  draft, active, completed, archived. These values remain subject to BA review.
- Saving the same startup twice for one investor is prevented by a unique
  constraint. Message self-sending is prevented; inbox and notification
  queries have indexes. Notification kinds: message, interest, project_update.
- Descriptions, notes, and message bodies are text fields, intentionally not
  indexed with conventional B-tree indexes. Full-text search is outside scope.
- All models owned by issue #4 are registered in Django admin. No new
  public CRUD endpoints or business workflows are exposed by this change.

## Test data and QA

Use a **fresh local development database** because the project now sets
`AUTH_USER_MODEL = "users.User"`; previously migrated databases with the
default auth.User require a deliberate data migration or a separate new
database. Do not delete a shared or data-bearing database or Docker volume.

After #11 and #4 are integrated and the dependencies (including Pillow for
the #11 ImageField) are installed:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py loaddata task4_initial_data
python manage.py test users.tests core.tests investors.tests projects.tests messages.tests dashboard.tests
python manage.py createsuperuser
python manage.py runserver
```

Browse `/admin/`, `/admin/users/user/`,
`/admin/investors/investorprofile/`, and `/admin/projects/project/`
as the newly created superuser. The two example users have unusable passwords
and are non-staff; they cannot authenticate. The fixture uses demo-only
IDs (900001-900002) and is intended for an isolated dev/test database.
The startup fixture relies on the #11 model at commit 932ecb6.

The test labels are Python modules; the migration label for the `messages`
app is `forum_messages` to avoid a collision with Django's built-in messages app.

Verification: system check, migration consistency, initial migration, seven
fixture records, and 22 model/admin tests succeeded on SQLite using Django
6.1.4, the scaffold snapshot and the observed #11 model/migration contract.
Run the same checks on the actual combined repository using PostgreSQL.
