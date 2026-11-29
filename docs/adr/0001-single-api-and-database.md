# Use one API deployment and persistent SQLite

**Status:** Accepted in Q18

FoodA serves one fictional restaurant and needs atomic order submission, a fresh-checkout startup, and durable feedback reuse. Use one FastAPI application and SQLite on a named volume, with a React + Vite client and Docker Compose in the same repo.

| Considered option | Trade-off |
| --- | --- |
| SQLite and one API instance | Few moving parts, local startup, transactional writes, and one volume to manage. Deploy with persistent storage and keep a single API instance. |
| Managed Postgres | Makes separate database lifecycle and multiple API instances easier. Adds provisioning and local dependency management before the prototype needs either. |

Decide again if deployment requires multiple API instances or separate database operations. Record and run migrations from the first schema.
