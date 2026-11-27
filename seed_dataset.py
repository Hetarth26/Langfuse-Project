from dotenv import load_dotenv
load_dotenv()

from langfuse import get_client

langfuse = get_client()
name = "bug-severity"

langfuse.create_dataset(name=name, description="Bug report -> expected severity")

# difficulty: "clear" = obvious answer, "borderline" = judgement call / tests gaps in the prompt
items = [
    # --- Original 4 (same IDs, so re-running updates rather than duplicates) ---
    {"id": "bug-1", "input": {"report": "Payment page crashes for all users on checkout"}, "expected_output": "Critical", "metadata": {"difficulty": "clear"}},
    {"id": "bug-2", "input": {"report": "Typo in footer copyright text"}, "expected_output": "Low", "metadata": {"difficulty": "clear"}},
    {"id": "bug-3", "input": {"report": "Export to CSV fails for reports over 10k rows"}, "expected_output": "High", "metadata": {"difficulty": "clear"}},
    {"id": "bug-4", "input": {"report": "Tooltip overlaps button on Safari only"}, "expected_output": "Medium", "metadata": {"difficulty": "borderline"}},

    # --- Clear cases ---
    {"id": "bug-5", "input": {"report": "No users can log in after the latest deploy"}, "expected_output": "Critical", "metadata": {"difficulty": "clear"}},
    {"id": "bug-6", "input": {"report": "Company logo is 2px off-centre on the homepage"}, "expected_output": "Low", "metadata": {"difficulty": "clear"}},
    {"id": "bug-7", "input": {"report": "PDF invoice download fails for all users and there is no other way to get invoices"}, "expected_output": "High", "metadata": {"difficulty": "clear"}},
    {"id": "bug-8", "input": {"report": "Date picker doesn't open in Firefox, but users can type the date manually"}, "expected_output": "Medium", "metadata": {"difficulty": "clear"}},
    {"id": "bug-9", "input": {"report": "Help text uses US spelling 'color' instead of 'colour'"}, "expected_output": "Low", "metadata": {"difficulty": "clear"}},
    {"id": "bug-10", "input": {"report": "In dark mode, body text is grey on dark grey and hard to read"}, "expected_output": "Medium", "metadata": {"difficulty": "clear"}},
    {"id": "bug-11", "input": {"report": "Footer links open in the same tab instead of a new tab"}, "expected_output": "Low", "metadata": {"difficulty": "clear"}},

    # --- Borderline cases (expect some failures - that's the point) ---
    {"id": "bug-12", "input": {"report": "Users can see other customers' order history by changing the order ID in the URL"}, "expected_output": "Critical", "metadata": {"difficulty": "borderline", "why": "security - prompt has no security rule"}},
    {"id": "bug-13", "input": {"report": "Customer is charged twice if they double-click the Pay button"}, "expected_output": "Critical", "metadata": {"difficulty": "borderline", "why": "payments, but not 'many users'"}},
    {"id": "bug-14", "input": {"report": "Checkout button is hidden behind the cookie banner on mobile Safari and cannot be tapped"}, "expected_output": "Critical", "metadata": {"difficulty": "borderline", "why": "browser-specific UI issue that blocks payments"}},
    {"id": "bug-15", "input": {"report": "Password reset emails are not being sent"}, "expected_output": "High", "metadata": {"difficulty": "borderline", "why": "locks out some users - High or Critical?"}},
    {"id": "bug-16", "input": {"report": "App crashes on launch on Android 9 only (about 2% of users)"}, "expected_output": "High", "metadata": {"difficulty": "borderline", "why": "total failure but small user group"}},
    {"id": "bug-17", "input": {"report": "Terms and conditions show the refund limit as £500 instead of £50"}, "expected_output": "High", "metadata": {"difficulty": "borderline", "why": "looks like a typo, but has legal/financial impact"}},
    {"id": "bug-18", "input": {"report": "Search results take 8 seconds to load, but are correct"}, "expected_output": "Medium", "metadata": {"difficulty": "borderline", "why": "performance - prompt has no performance rule"}},
    {"id": "bug-19", "input": {"report": "Notification badge count is sometimes off by one"}, "expected_output": "Medium", "metadata": {"difficulty": "borderline", "why": "minor functional, not purely cosmetic"}},
]

for item in items:
    langfuse.create_dataset_item(dataset_name=name, **item)

langfuse.flush()
print(f"Created/updated dataset '{name}' with {len(items)} items")