from pathlib import Path
from cc_utils.diff_generator import generate_unified_diff, read_text_if_exists

def test_generate_unified_diff_new_file():
    diff = generate_unified_diff(None, "print('hi')\n", "sandbox/hello.py")
    assert diff.startswith("--- a/sandbox/hello.py\n+++ b/sandbox/hello.py\n")
    assert "@@" in diff
    assert "+print('hi')" in diff

def test_generate_unified_diff_modify():
    old = "x = 1\n"
    new = "x = 2\n"
    diff = generate_unified_diff(old, new, "mod.py")
    assert "-x = 1" in diff and "+x = 2" in diff

def test_generate_unified_diff_empty_to_empty():
    """Test that identical empty files produce no diff"""
    diff = generate_unified_diff("", "", "empty.py")
    assert diff == ""

def test_generate_unified_diff_delete_file():
    """Test removing all content (delete file scenario)"""
    diff = generate_unified_diff("some content\n", "", "deleted.py")
    assert "--- a/deleted.py" in diff
    assert "+++ b/deleted.py" in diff
    assert "-some content" in diff

def test_generate_unified_diff_no_changes():
    """Test identical files produce no diff"""
    content = "def hello():\n    print('world')\n"
    diff = generate_unified_diff(content, content, "same.py")
    assert diff == ""

def test_read_text_if_exists_missing_file():
    """Test that read_text_if_exists returns None for missing files"""
    result = read_text_if_exists(Path("nonexistent_file.txt"))
    assert result is None

def test_read_text_if_exists_existing_file():
    """Test that read_text_if_exists reads existing files"""
    # Use a file we know exists - the test file itself
    result = read_text_if_exists(Path(__file__))
    assert result is not None
    assert "test_generate_unified_diff_new_file" in result