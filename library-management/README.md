# Library Management System (LMS)

A small Flask REST API for tracking books, members, and loans. Data is stored
**in memory** (plain Python objects, no database) and is reset every time the
app restarts — this project is meant to run before you've covered databases.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete books and members, and check
books in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Books | `/ui/books` |
| Members | `/ui/members` |
| Loans | `/ui/loans` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Book**: `id, title, author, isbn, total_copies, available_copies`
- **Member**: `id, name, email, membership_date`
- **Loan**: `id, book_id, member_id, loan_date, due_date, return_date`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/books` | List all books |
| POST | `/books` | Create a book |
| GET | `/books/<id>` | Get one book |
| PUT | `/books/<id>` | Update a book |
| DELETE | `/books/<id>` | Delete a book |
| GET | `/members` | List all members |
| POST | `/members` | Create a member |
| GET | `/members/<id>` | Get one member |
| PUT | `/members/<id>` | Update a member |
| DELETE | `/members/<id>` | Delete a member |
| POST | `/loans` | Check out a book (`book_id`, `member_id`) |
| PUT | `/loans/<id>/return` | Return a loaned book; notifies the next member on hold (see below) |
| GET | `/loans?member_id=&book_id=` | Look up loans |
| PUT | `/loans/<id>/renew` | Renew a loan: due date becomes today + 7 days (409 if another member has a hold) |
| POST | `/reservations` | Place a hold on a book (`book_id`, `member_id`) |
| GET | `/reservations?book_id=&member_id=` | List holds, optionally filtered |
| GET | `/loans/<id>/fine` | Get the outstanding loan fine |
| PUT | `/loans/<id>/fine/settle` | Record full fine settlement after return (no body) |

### Checkout restrictions

API and web-form checkouts reject members with outstanding fines (HTTP 409).
Fines accrue at $0.25 per overdue day, stop growing on return, and remain
outstanding until settled. The API rejection includes `outstanding_fine`, the
member's total unpaid amount. Other members' fines do not affect checkout.
Returning an item alone does not clear its fine. Staff can record full settlement
using `PUT /loans/<id>/fine/settle`; the item must first be returned (otherwise
HTTP 409). Repeating settlement is harmless. Once every outstanding fine is
settled, checkout is allowed again. Partial payments and other penalties are
outside this feature. Settlement records share the application's in-memory
storage and reset on restart; this endpoint records settlement, not a payment
processor transaction.

### Holds

Holds are served in the order they were placed. A checkout (API or web form) is
refused with HTTP 409 when every available copy is held for members ahead in the
queue, or when no copies are available. When the member at the front of the queue
checks out the book, their hold is marked `fulfilled: true`. A loan cannot be
renewed (HTTP 409) while another member has a hold on the book; otherwise a
renewal sets the due date to 7 days from the day of renewal and can be repeated.

### Hold-available notifications

When a loan is returned (`PUT /loans/<id>/return` or the web form) and the book
has an active hold, the next member in the hold queue who has not been notified
yet receives a notification through `notification_service.send_notification()`
(a local simulator next to `run.py`; no real email is sent). The API response
includes `hold_notification`: `null` when no notification was due, otherwise
`{"reservation_id", "member_id", "sent"}`. If sending fails, the return still
succeeds, `sent` is `false`, and the reservation's `notified` stays `false` so
the member is tried again when the next copy is returned.

## Tests

Unit and API tests (no server needed; the E2E tests are skipped):

```bash
python -m pytest --ignore=tests/e2e
```

## Prerequisites

- Python 3.12 and the virtual environment from **Setup** (for running the app locally and the E2E tests)
- Docker Desktop (Windows/macOS) or Docker Engine (Linux); check with `docker --version`
- Playwright's Chromium browser for the E2E tests (see **E2E tests**)

## Docker

The image is defined by `Dockerfile` and `.dockerignore` in this folder. It uses
the official `python:3.12-slim` image, installs `requirements.txt`, copies only
`app/`, `run.py` and `notification_service.py`, and starts Flask on
`0.0.0.0` port **5000** so it can be reached from the host. It sets `TZ` to
Toronto time (EST/EDT) so dates such as loan and due dates match the library's
local date instead of the container's default UTC.

Run these from the `library-management/` folder:

```bash
docker build -t cisc327-a4 .                  # build the image
docker run --rm -p 5000:5000 cisc327-a4       # run it; open http://127.0.0.1:5000
```

Stop the container with **Ctrl+C** in the terminal that runs it. From another
terminal:

```bash
docker ps                      # find the container ID or name
docker stop <container_id>     # stop it; --rm on docker run removes it afterwards
```

**Exposed port:** 5000 (container) mapped to 5000 (host). Stop any local
`python run.py` first so port 5000 is free.

**Data does not persist.** The app keeps all data in memory, so every book,
member and loan is lost when the container stops; each `docker run` starts empty.

### Docker Hub

The image is published publicly at
[dalawnchair/cisc-327-group-15_container](https://hub.docker.com/r/dalawnchair/cisc-327-group-15_container),
so it can be pulled and run without building:

```bash
docker pull dalawnchair/cisc-327-group-15_container:1.1
docker run --rm -p 5000:5000 dalawnchair/cisc-327-group-15_container:1.1
```

To publish a new version (after `docker login`):

```bash
docker tag cisc327-a4 <dockerhub-username>/cisc-327-group-15_container:<version>
docker push <dockerhub-username>/cisc-327-group-15_container:<version>
```

## E2E tests (Playwright)

Installation:

```bash
pip install -r requirements.txt            # includes pytest-playwright
python -m playwright install chromium
```

| Member | Scenario | Workflow and expected result |
|---|---|---|
| John | Success | Add a book with two copies, verify its saved details after reloading, delete it, and verify it stays removed. |
| John | Invalid input | Submit a book with zero copies; verify browser validation blocks creation and the attempted book is absent. |
| Gavin | Success | Add a book and member, check out the book, verify its loan and reduced availability, return it, and verify its return date and restored availability. |
| Gavin | Boundary | Lend a single-copy book to one member, attempt checkout for another, and verify the error, unchanged loan list, and zero availability. |

Each test creates its own data with unique names, so the tests run independently
on a fresh or already-used server.

Running the tests: start the app in one terminal, either locally or in Docker:

```bash
python run.py                                  # local
docker run --rm -p 5000:5000 cisc327-a4        # or Docker (stop the local app first)
```

With the app running, in a second terminal:

```bash
source .venv/bin/activate
python -m pytest tests/e2e -v --headed
```

The default address is `http://127.0.0.1:5000`. To use another address, add
`--base-url http://127.0.0.1:5001`. The same unchanged tests are used for the
local and Docker runs.
