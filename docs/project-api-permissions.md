# Project API permissions (#96)

| Action | Allowed access |
| --- | --- |
| Create | An authenticated, active user with their own StartupProfile. The server binds the new project to that profile. |
| Update or delete | The startup owner or a StartupProjectAdmin for that startup. An authenticated user editing another startup's project without that role gets HTTP 403. |
| List or retrieve a public project | Everyone, including anonymous visitors and investors. |
| List or retrieve a private or unlisted project | An authenticated, active owner, admin of the owning startup, or explicit viewer of that project. |

Ownership follows StartupProfile.user. A user's current role and Django staff flag
do not grant project access. Each StartupProjectAdmin record applies to one
startup. Membership in Project.viewers grants read access to one project only.
Knowing the URL of an unlisted project grants no access.

## DRF integration

Use ProjectAccessMixin from projects.permissions before ModelViewSet in the
project CRUD viewset. Keep the standard get_object() permission checks.
The mixin filters list responses because DRF skips per-object checks on lists.
Publication rules can further narrow the base queryset.

Use an explicit serializer field list. Keep startup read-only and omit viewers.
A create request may include the caller's own startup ID in the startup field.
Omit startup on updates. The API rejects startup_id and viewers in write payloads.
Manage grants separately from project CRUD.
