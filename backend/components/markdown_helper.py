import re

def normalize_pagebreak_comments(markdown_text: str) -> str:
    """
    Normalize and fill in missing PageBreak comments in Markdown.
    Uses the <!-- PageBreak --> comments in the markdown to add information about pages in the original PDF.

    Rules:
    - If a PageBreak comment has no filename/pages info, copy them from the next PageBreak that does,
        since the comments with filename/pages info are always after two pages.
    - The current PageBreak gets pages=X where X is the next PageBreak's start page.
    - The next PageBreak's range is adjusted to have start=end (so it's only one page).

    Example:
        <!-- PageBreak -->
        ...
        <!-- PageBreak: filename=file.pdf, pages=1-2 -->

    becomes:
        <!-- PageBreak: filename=file.pdf, pages=1 -->
        ...
        <!-- PageBreak: filename=file.pdf, pages=2 -->
    """

    # find PageBreak comments
    pattern = re.compile(r"<!--\s*PageBreak(?::\s*filename=.*?|)\s*-->")
    matches = list(pattern.finditer(markdown_text))

    if not matches:
        return markdown_text

    result = markdown_text

    # reverse iterate, so that text can be edited without messing up indices
    for i in range(len(matches) - 1):
        current_match = matches[i]
        next_match = matches[i + 1]

        current_comment = current_match.group(0)
        next_comment = next_match.group(0)

        # skip if current already has metadata
        if "filename=" in current_comment and "pages=" in current_comment:
            continue

        # try to extract filename and page range from the next comment
        next_meta_match = re.search(
            r"filename=([^,>]+),\s*pages=(\d+)(?:-(\d+))?", next_comment
        )
        if not next_meta_match:
            continue

        filename = next_meta_match.group(1).strip()
        start_page = int(next_meta_match.group(2))
        end_page = int(next_meta_match.group(3)) if next_meta_match.group(3) else start_page

        new_current = f"<!-- PageBreak: filename={filename}, pages={start_page} -->"
        new_next = f"<!-- PageBreak: filename={filename}, pages={end_page} -->"

        # replace both comments in text
        result = (
            result[:current_match.start()]
            + new_current
            + result[current_match.end():next_match.start()]
            + new_next
            + result[next_match.end():]
        )

        matches = list(pattern.finditer(result))

    return result

def normalize(text: str) -> str:
    """
    Remove completely empty lines (lines with only whitespace),
    but keep spacing and indentation intact.
    """
    # Remove lines that are empty or contain only spaces/tabs
    return re.sub(r'(?m)^\s*\n', '', text).strip()
