# Plan: record the final URL after redirects in the archive metadata

Report 11 §10.1; maintainer decision 2026-12-15 ("record the final URL after redirects in the
archive metadata for every connector, going forward only"). **Plan only. Waiting for approval.**

## 1. Why

`fetch()` follows redirects (`follow_redirects=True`), but the archive envelope records only the
URL that was requested. A redirect to a different locale can change a price.

- **Example:** Wise sends the NZ→TOP and NZ→WST requests to a US-locale page.
- **Today it is invisible** unless the page itself happens to say so. Wise does, through its
  canonical link (CLAIMS I11).

## 2. The change

One function in `collect/archive.py`, plus tests. No connector changes.

1. **`fetch_and_archive()`** passes two extra fields from the `httpx.Response` it already holds
   to `archive_bytes()`:
   - `final_url`: `str(resp.url)`, the URL the body was actually served from.
   - `redirects`: one entry per hop in `resp.history`, in order. Each entry holds the hop's
     URL, its status code and its `Location` header, as sent. A request with no redirect
     gives `[]`.
2. **`archive_bytes()`** takes these as optional keyword arguments, defaulting to `None`, and
   writes them into the envelope beside `url`. Callers that are not fetches leave them out, so
   those envelopes are unchanged. These callers are the 2023 audit ingest, the NRBT historical
   backfill and `archive_failure()`.
3. **Every new fetch writes both keys, even without a redirect.** In that case `final_url`
   equals `url` and `redirects` is `[]`. So a missing key means "archived before this change",
   never "no redirect".
4. **`FetchResult`** gains `final_url` (default `None`), so a connector *could* use it later. No
   connector reads it in this change.

## 3. What does not change

- **Hashes and paths:** `raw_payload_sha256` is over the body only, so hashes and archive paths
  are unchanged.
- **Existing archive files:** none is rewritten. It is going forward only, and `archive/` is
  append-only.
- **Contracts:** no schema field, no observation column, no methodology text. The envelope is
  not described in the schema or in METHODOLOGY. So there is no version bump, and §4 condition
  4 holds.
- **The Wise `status_detail` canonical note** (wise v0.1.1) stays as it is.
- **Fetching behaviour:** no extra requests, no new dependency.
- **Bodies of intermediate redirect responses** are not archived. They are usually empty or a
  one-line stub, and archiving them would add files of a new kind.

## 4. A limit to know about

`archive_bytes()` does not rewrite a file that already exists. So if byte-identical content is
fetched twice on the same day, the first envelope wins: its `url`, `fetched_at` and, from now
on, its `final_url` and `redirects`. This is how the envelope already behaves. The body is the
same in both cases, so the price cannot differ. Only the recorded route could. Changing this
would mean rewriting archive files, which is not allowed.

## 5. Tests (`tests/test_archive.py`)

`fetch()` gets an optional `transport` argument, used only by tests, so that tests can use an
`httpx.MockTransport`. The default is unchanged.

- A 301 → 200 chain: the envelope has the requested `url`, `final_url` = the target, and
  `redirects` with one hop (URL, 301, Location).
- A two-hop chain (302 → 307 → 200): both hops in order.
- No redirect: `final_url == url` and `redirects == []`.
- `FetchResult.final_url` matches the envelope.
- `archive_failure()` and a direct `archive_bytes()` call without the new arguments: the
  envelope has neither key, unchanged from today.
- The existing golden tests keep passing against historical archives, which have no new keys.

## 6. Checks before pushing

1. Full pytest on Python 3.12, with exit status 0.
2. `python -m normalise.validate --strict`.
3. `git diff --stat` shows only `collect/archive.py` and `tests/test_archive.py`, and nothing
   under `archive/`, `store/`, `release/` or `.github/`.
4. One local dry run against Wise NZD→TOP, written to a temporary archive root, not the
   repository. It should show `final_url` on the US-locale address that matches the canonical
   link in `status_detail`. **This is one real request.** I will skip it if you prefer, and rely
   on the first scheduled run instead.

## 7. After pushing

- **Confirm on the next scheduled run:**
  - every new archive file of that run has both keys;
  - Wise NZD files show the redirect;
  - other connectors show `redirects: []`, or any redirect they turn out to have.
- **Record what it finds** in CLAIMS I11 (Wise) and in a short note in the status file. Any
  connector found to be redirected without anyone knowing becomes its own item for you.

## 8. One commit, one push

`collect: record final URL and redirect chain in the archive envelope`. It qualifies under §4
(existing files only; tests and validate must pass). I will still wait for your approval of this
plan before writing it.

## Questions

1. Step 6.4, the local dry run (one real request to Wise): do it, or rely on the first
   scheduled run? **I recommend relying on the scheduled run.** The mocked tests cover the
   logic, and the scheduled run is the place that matters.
2. Should a later change add a row-level field (for example `served_url`) so that analysis does
   not need to open archives? That needs a schema bump (v0.7). **I recommend not now.** Revisit
   if a redirect is ever found to change a price.
