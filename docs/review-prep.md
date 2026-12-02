# Review preparation

1. **Why PBAC?** Permissions depend on the resource's membership, ownership, creator, assignee and current task state. The registry directs each action to an explicit predicate. The same engine checks all protected mutations and supplies UI permission flags.
2. **Why separate project membership?** A project can contain many users and users can join many projects. The unique project/user constraint prevents duplicates, while indexed membership queries scope the dashboard and search efficiently.
3. **How do assignments stay consistent?** Project-level row locks serialize assignment writes and membership changes. Removing a member clears their assignments in one transaction. Completion checks the proposed task data before committing.
4. **Why stateless JWT logout?** Tokens have a short, explicit expiry and the client discards them on logout. The approach keeps authentication simple. Immediate server-side revocation would require a persistent session or denylist store.
5. **Why explicit migrations and three application services?** Alembic controls schema evolution, PostgreSQL enforces relational constraints, FastAPI provides the API and Nginx serves the static React build. Compose handles startup ordering and data storage.
