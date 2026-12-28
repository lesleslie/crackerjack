"""Simplified test to verify the canonical instruction file exists and is preserved."""

from pathlib import Path

EXPECTED_INSTRUCTION_FILES = [
    "AGENTS.md",
]

ARCHIVE_KEYWORDS = [
    "plan", "implementation", "action", "remediation",
    "COMPLETE", "ANALYSIS", "PROGRESS", "STATUS", "SUMMARY",
]


def test_all_instruction_files_exist():
    """Test that all expected instruction files exist at project root."""
    root = Path.cwd()
    missing_files = []

    for filename in EXPECTED_INSTRUCTION_FILES:
        file_path = root / filename
        if not file_path.exists():
            missing_files.append(filename)

    if missing_files:
        raise AssertionError(f"Missing instruction files: {', '.join(missing_files)}")

    # All files exist
    assert all((root / fname).exists() for fname in EXPECTED_INSTRUCTION_FILES)


def test_files_dont_have_archive_keywords():
    """Test that files with archive keywords are not at project root."""
    root = Path.cwd()
    issues = []

    for filename in root.glob("CLAUDE_*.md"):
        # Check if filename contains archive keywords (case-insensitive)
        name_lower = filename.name.lower()
        has_archive_keyword = any(keyword in name_lower for keyword in ARCHIVE_KEYWORDS)
        if has_archive_keyword:
            issues.append(
                f"{filename} contains archive keyword and should be in docs/archive/"
            )

    if issues:
        raise AssertionError("Files with archive keywords at root:\n" + "\n".join(issues))

    # No files with archive keywords at root
    assert not any(
        keyword.lower() in Path(name).name.lower()
        for keyword in ARCHIVE_KEYWORDS
        for name in root.glob("CLAUDE_*.md")
    )


if __name__ == "__main__":
    test_all_instruction_files_exist()
    test_files_dont_have_archive_keywords()
    print("✅ All CLAUDE preservation tests passed!")
