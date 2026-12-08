"""E2E tests for Assignment 4 (Gavin, Member A).

Successful test: check out a book through the Loans page, verify the loan and
the reduced availability, return it, and verify the return date and restored
availability.
Boundary test: a single-copy book that is already lent cannot be checked out by
a second member; the error is shown and nothing changes.

Each test creates its own book and members through the web UI (unique names), so
the tests do not depend on each other or on existing in-memory data.
"""
from datetime import date, timedelta
from uuid import uuid4

from playwright.sync_api import Page, expect

DEFAULT_URL = "http://127.0.0.1:5000"


# ---------- helpers (all through the web UI) ----------

def add_book(page: Page, base: str, title: str, copies: int) -> str:
    """Add a book on the Books page and return its ID from the table."""
    page.goto(f"{base}/ui/books")
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("Frank Herbert")
    page.get_by_label("ISBN", exact=True).fill("9780441013593")
    page.get_by_label("Total Copies", exact=True).fill(str(copies))
    page.get_by_role("button", name="Add Book", exact=True).click()
    row = page.get_by_role("row").filter(has_text=title)
    expect(row).to_have_count(1)
    return row.get_by_role("cell").nth(0).inner_text()


def add_member(page: Page, base: str, name: str) -> str:
    """Register a member on the Members page and return their ID."""
    page.goto(f"{base}/ui/members")
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Email", exact=True).fill(f"{name.replace(' ', '.').lower()}@example.com")
    page.get_by_role("button", name="Add Member", exact=True).click()
    row = page.get_by_role("row").filter(has_text=name)
    expect(row).to_have_count(1)
    return row.get_by_role("cell").nth(0).inner_text()


def check_out(page: Page, base: str, book_id: str, member_id: str):
    page.goto(f"{base}/ui/loans")
    page.get_by_label("Book ID", exact=True).fill(book_id)
    page.get_by_label("Member ID", exact=True).fill(member_id)
    page.get_by_role("button", name="Check Out", exact=True).click()


def loan_rows(page: Page, book_id: str):
    """Rows of the Loans table whose Book ID column equals book_id exactly."""
    return page.locator("tr").filter(
        has=page.locator("td:nth-child(2)").get_by_text(book_id, exact=True))


def availability(page: Page, base: str, title: str):
    """The Available cell of this book on the Books page."""
    page.goto(f"{base}/ui/books")
    return page.get_by_role("row").filter(has_text=title).get_by_role("cell").nth(5)


# ---------- tests ----------

def test_check_out_and_return_book(page: Page, base_url):
    base = base_url or DEFAULT_URL
    title = f"Dune {uuid4().hex}"
    book_id = add_book(page, base, title, copies=2)
    member_id = add_member(page, base, f"Alice {uuid4().hex[:8]}")
    today = date.today()

    # Check out the book on the Loans page.
    check_out(page, base, book_id, member_id)

    # The loan appears with the right member, dates and no return date yet.
    loan = loan_rows(page, book_id)
    expect(loan).to_have_count(1)
    cells = loan.get_by_role("cell")
    expect(cells.nth(2)).to_have_text(member_id)
    expect(cells.nth(3)).to_have_text(today.isoformat())
    expect(cells.nth(4)).to_have_text((today + timedelta(days=14)).isoformat())
    expect(cells.nth(5)).to_have_text("-")
    expect(loan.get_by_role("button", name="Return")).to_be_visible()

    # One of the two copies is now out.
    expect(availability(page, base, title)).to_have_text("1")

    # Return the book from the Loans page.
    page.goto(f"{base}/ui/loans")
    loan.get_by_role("button", name="Return", exact=True).click()

    # The loan now shows today's return date and can no longer be returned.
    expect(loan.get_by_role("cell").nth(5)).to_have_text(today.isoformat())
    expect(loan.get_by_role("button", name="Return")).to_have_count(0)

    # Both copies are available again, and this persists after a reload.
    expect(availability(page, base, title)).to_have_text("2")
    page.reload()
    expect(page.get_by_role("row").filter(has_text=title).get_by_role("cell").nth(5)).to_have_text("2")


def test_single_copy_cannot_be_lent_to_second_member(page: Page, base_url):
    base = base_url or DEFAULT_URL
    title = f"Emma {uuid4().hex}"
    book_id = add_book(page, base, title, copies=1)
    first = add_member(page, base, f"Alice {uuid4().hex[:8]}")
    second = add_member(page, base, f"Bob {uuid4().hex[:8]}")

    # The first member borrows the only copy.
    check_out(page, base, book_id, first)
    expect(loan_rows(page, book_id)).to_have_count(1)

    # The second member tries to borrow the same book: boundary of zero copies.
    check_out(page, base, book_id, second)
    expect(page.locator("body")).to_have_text("No copies available; place a hold instead")

    # The loan list is unchanged: still exactly one loan, held by the first member.
    page.goto(f"{base}/ui/loans")
    loans = loan_rows(page, book_id)
    expect(loans).to_have_count(1)
    expect(loans.get_by_role("cell").nth(2)).to_have_text(first)

    # Availability stays at zero; it never goes negative.
    expect(availability(page, base, title)).to_have_text("0")
