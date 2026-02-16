## Persistent vs. Pooling connection strategy.

Alright—let’s do some conceptual spelunking before we start wiring things up. The words “persistent” and “pooled” sound like synonyms, but in database-land they describe two very different strategies for handling connections.

---

## Persistent Connections (Django’s built-in)

* **What it is:** When a web request comes in, Django grabs a database connection. If `CONN_MAX_AGE > 0`, Django doesn’t close it after the request—it keeps it open and reuses it for the next request (from that same process/thread).
* **Analogy:** Imagine a clerk at a service desk. Instead of going home after helping one customer, they stay at the counter and help the next person who shows up.
* **Pros:**

  * Very low overhead for reusing connections.
  * Easy: built into Django.
* **Cons:**

  * No central pool—each Django worker process has its own “stash” of persistent connections. If you run 10 Gunicorn workers, each may keep its own persistent connection(s).
  * Doesn’t manage concurrency well if your app has lots of short-lived requests. You might end up with too many idle connections open in Postgres.

---

## Connection Pooling

* **What it is:** Instead of each worker clinging to its own connection, there’s a pool of reusable connections managed by a pooler. Workers check out a connection, use it briefly, then return it to the pool for someone else.
* **Analogy:** Think of a library’s stack of shared laptops. Patrons check one out, use it, then hand it back for the next person.
* **Pros:**

  * Much better for handling lots of concurrent requests without blowing up Postgres’s max connection limit.
  * Can cap the number of total connections (`MAX_CONNS`).
  * Pools can recycle connections to avoid long-lived stale ones.
* **Cons:**

  * Slightly more moving parts.
  * Django doesn’t do this natively—you need either an external pooler (pgBouncer) or a third-party engine library.

---

## Libraries: `django.db.backends.postgresql` vs `django-postgrespool2`

### `django.db.backends.postgresql`

* **The stock engine** that ships with Django.
* Implements persistent connections via `CONN_MAX_AGE`.
* No connection pooling logic. Each Django worker manages its own connections.
* Good enough for smaller setups or apps where Postgres can tolerate a handful of long-lived connections.

### `django-postgrespool2`

* A drop-in replacement backend: you change the `ENGINE` to `'django_postgrespool2'`.
* Wraps `psycopg2` with a **connection pool** (powered by `sqlalchemy.pool` internally).
* Lets you tune pool behavior with `DATABASE_POOL_ARGS`. For example:

  ```python
  DATABASE_POOL_ARGS = {
      "max_overflow": 10,
      "pool_size": 20,
      "recycle": 300,      # seconds before recycling a connection
      "timeout": 30,       # seconds to wait for a connection before raising
  }
  ```
* Manages a shared pool across your Django app, reducing idle connections.
* Especially helpful when your deployment spawns many Django workers but your Postgres server has a strict connection cap.

---

## So when to use what?

* **If your app is small/medium, Postgres isn’t under connection pressure:** stick with `CONN_MAX_AGE` and the built-in backend. It’s simpler, fewer moving parts.
* **If you’re scaling to many workers or have connection limits:** use `django-postgrespool2` (or an external pooler like pgBouncer). That way, you cap connections and get controlled reuse.

---

Want me to show you a sample Django settings block that uses `django-postgrespool2` with reasonable defaults (pool size, recycle, timeout) so you can drop it in and tune later?
