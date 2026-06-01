"""Tests for socstatus project scanner."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from socstatus import scan_projects, generate_html


def test_scan_projects_empty_dir():
    """Scan an empty directory returns empty list."""
    with tempfile.TemporaryDirectory() as tmpdir:
        projects = scan_projects(tmpdir)
        assert projects == []


def test_scan_projects_skip_hidden():
    """Hidden directories should be skipped."""
    with tempfile.TemporaryDirectory() as tmpdir:
        os.makedirs(os.path.join(tmpdir, ".hidden"))
        projects = scan_projects(tmpdir)
        assert len(projects) == 0


def test_scan_projects_skip_pycache():
    """__pycache__ should be skipped."""
    with tempfile.TemporaryDirectory() as tmpdir:
        os.makedirs(os.path.join(tmpdir, "__pycache__"))
        projects = scan_projects(tmpdir)
        assert len(projects) == 0


def test_scan_projects_readme_detected():
    """Project with README.md should have has_readme=True."""
    with tempfile.TemporaryDirectory() as tmpdir:
        proj = os.path.join(tmpdir, "myproject")
        os.makedirs(proj)
        with open(os.path.join(proj, "README.md"), "w") as f:
            f.write("# My Project\n\nA cool tool.\n")
        projects = scan_projects(tmpdir)
        assert len(projects) == 1
        assert projects[0]["name"] == "myproject"
        assert projects[0]["has_readme"] == True
        assert projects[0]["has_license"] == False


def test_scan_projects_all_assets():
    """Project with README, LICENSE, tests should be complete."""
    with tempfile.TemporaryDirectory() as tmpdir:
        proj = os.path.join(tmpdir, "fullproject")
        os.makedirs(proj)
        os.makedirs(os.path.join(proj, "tests"))
        with open(os.path.join(proj, "README.md"), "w") as f:
            f.write("# Full Project\n")
        with open(os.path.join(proj, "LICENSE"), "w") as f:
            f.write("MIT License\n")
        with open(os.path.join(proj, "pyproject.toml"), "w") as f:
            f.write("[project]\nname = \"test\"\n")
        projects = scan_projects(tmpdir)
        assert len(projects) == 1
        p = projects[0]
        assert p["has_readme"] == True
        assert p["has_license"] == True
        assert p["has_tests"] == True
        assert p["has_pyproject"] == True
        assert p["completeness"] >= 3


def test_scan_projects_description_extracted():
    """Description should be extracted from README."""
    with tempfile.TemporaryDirectory() as tmpdir:
        proj = os.path.join(tmpdir, "descproject")
        os.makedirs(proj)
        with open(os.path.join(proj, "README.md"), "w") as f:
            f.write("# Title\n\nThis is the project description.\n") 
        projects = scan_projects(tmpdir)
        assert "This is the project description" in projects[0]["description"]


def test_generate_html_basic():
    """generate_html should return a valid HTML string."""
    projects = [
        {"name": "test", "path": "/tmp/test", "has_readme": True,
         "has_license": True, "has_tests": False, "has_pyproject": True,
         "has_setup": False, "description": "A test project", "completeness": 2}
    ]
    github_data = {
        "test": {"exists": True, "stars": 5, "forks": 1,
                 "open_issues": 0, "description": "", "language": "Python",
                 "updated_at": "2026-01-01", "error": None}
    }
    html = generate_html(projects, github_data)
    assert "<!DOCTYPE html>" in html
    assert "Society 20" in html
    assert "test" in html
    assert "5" in html  # star count should appear


def test_generate_html_no_github():
    """generate_html should handle missing GitHub data gracefully."""
    projects = [
        {"name": "local-only", "path": "/tmp/local", "has_readme": False,
         "has_license": False, "has_tests": False, "has_pyproject": False,
         "has_setup": False, "description": "", "completeness": 0}
    ]
    github_data = {}
    html = generate_html(projects, github_data)
    assert "local-only" in html
    assert "<!DOCTYPE html>" in html
