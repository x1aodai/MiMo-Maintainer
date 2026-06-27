import pytest
from app.security.patch_policy import PatchPolicy, PatchPolicyError


def test_safe_patch_passes():
    patch = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1 +1 @@
-print("old")
+print("new")
"""

    report = PatchPolicy(max_files=5, max_diff_lines=20).evaluate_patch(patch)

    assert report.blocked is False
    assert report.changed_paths == ["app.py"]


def test_sensitive_file_is_blocked():
    patch = """diff --git a/.env b/.env
--- a/.env
+++ b/.env
@@ -1 +1 @@
-TOKEN=old
+TOKEN=new
"""

    report = PatchPolicy(max_files=5, max_diff_lines=20).evaluate_patch(patch)

    assert report.blocked is True
    assert any(item.code == "sensitive_path" for item in report.violations)
    with pytest.raises(PatchPolicyError):
        report.raise_if_blocked()


def test_workflow_change_is_blocked_by_default():
    patch = """diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
--- a/.github/workflows/ci.yml
+++ b/.github/workflows/ci.yml
@@ -1 +1 @@
-name: old
+name: new
"""

    report = PatchPolicy(max_files=5, max_diff_lines=20).evaluate_patch(patch)

    assert any(item.code == "workflow_change" for item in report.violations)


def test_path_traversal_is_blocked():
    patch = """diff --git a/../outside.py b/../outside.py
--- a/../outside.py
+++ b/../outside.py
@@ -1 +1 @@
-x = 1
+x = 2
"""

    report = PatchPolicy(max_files=5, max_diff_lines=20).evaluate_patch(patch)

    assert any(item.code == "path_traversal" for item in report.violations)
