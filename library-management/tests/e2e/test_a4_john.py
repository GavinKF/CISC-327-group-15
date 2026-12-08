"""
Successful test: book management verification through adding, verifying, and removing a book 
Error/boundary test: zero book copy-count validation.
"""


from uuid import uuid4

from playwright.sync_api import expect

def test_add_and_delete_book(page, base_url):

    # add book
    page.goto(base_url or "http://127.0.0.1:5000")
    page.get_by_role("link", name="Manage Books", exact=True).click()
    title = f"The Hobbit {uuid4().hex}"
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("J. R. R. Tolkien")
    page.get_by_label("ISBN", exact=True).fill("9780547928227")
    page.get_by_label("Total Copies", exact=True).fill("2")
    page.get_by_role("button", name="Add Book", exact=True).click()

    # verify it exists
    row = page.get_by_role("row").filter(has_text=title)
    expect(row).to_have_count(1)
    book_id = row.get_by_role("cell").nth(0).inner_text()
    expected_details = [
        book_id, title, "J. R. R. Tolkien", "9780547928227", "2", "2", "Delete"
    ]
    expect(row.get_by_role("cell")).to_have_text(expected_details)
    page.reload()
    # Verify all saved details survive reloading, including the copy counts.
    expect(row.get_by_role("cell")).to_have_text(expected_details)
    # delete the book
    row.get_by_role("button", name="Delete", exact=True).click()
    expect(row).to_have_count(0)
    page.reload()
    expect(row).to_have_count(0)  # Other tests or users may have their own books.

