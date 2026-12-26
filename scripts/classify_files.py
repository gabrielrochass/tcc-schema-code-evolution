"""Classify a changed file by its architectural role in a Django project.

`classify_file` is the current classifier. `classify_file_v1` is the original
one, kept only so that compute_metrics.py can show what the change did.
"""

import os
import re

DJANGO_LAYERS = ("model", "view", "template", "test", "admin", "serializer",
                 "form", "url")

TEST_SEGMENT = re.compile(r"^(tests?|testing|e2e|cypress|__tests__|specs?|.+_tests?|tests?_.+)$")
TEST_BASENAME = re.compile(
    r"^(tests?\.py|tests?_.*\.py|.*_tests?\.py|conftest\.py|.*\.(test|spec)\.[jt]sx?)$")
PY_LAYERS = [
    ("model", re.compile(r"^(.+_)?models?\.py$"), {"models"}),
    ("view", re.compile(r"^(.+_)?(views?|viewsets?)(_.+)?\.py$"), {"views", "viewsets"}),
    ("serializer", re.compile(r"^(.+_)?serializers?\.py$"), {"serializers"}),
    ("form", re.compile(r"^(.+_)?forms?\.py$"), {"forms"}),
    ("admin", re.compile(r"^.*admin\.py$"), {"admin"}),
    ("url", re.compile(r"^(.+_)?urls?(_.+)?\.py$"), {"urls"}),
]
TEMPLATE_EXT = (".html", ".jinja", ".jinja2", ".j2")
FRONTEND_EXT = (".js", ".jsx", ".ts", ".tsx", ".vue", ".css", ".scss", ".sass", ".less")


def classify_file(filepath):
    """Return the layer of a repository-relative path.

    Order matters: tests are checked before the Django layers, so
    `tests/views/test_x.py` is a test and not a view. Django layers other
    than templates require a `.py` file.
    """
    path = filepath.lower()
    *dirs, name = path.split("/")
    if "migrations" in dirs:
        return "migration"
    if TEST_BASENAME.match(name) or any(TEST_SEGMENT.match(d) for d in dirs):
        return "test"
    if "locale" in dirs or "locales" in dirs or name.endswith((".po", ".mo")):
        return "locale"
    if name.endswith(".py"):
        for layer, basename, segments in PY_LAYERS:
            if basename.match(name) or segments.intersection(dirs):
                return layer
        return "other_python"
    if "templates" in dirs or name.endswith(TEMPLATE_EXT):
        return "template"
    if "static" in dirs or name.endswith(FRONTEND_EXT):
        return "frontend"
    return "other"


def classify_file_v1(filepath):
    """Original classifier (December 2026). Do not use for new results."""
    if "/migrations/" in filepath:
        return "migration"
    bn = os.path.basename(filepath)
    if bn == "models.py" or "/models/" in filepath:
        return "model"
    if bn == "views.py" or "/views/" in filepath:
        return "view"
    if bn == "serializers.py" or "/serializers/" in filepath:
        return "serializer"
    if bn == "forms.py" or "/forms/" in filepath:
        return "form"
    if bn == "admin.py":
        return "admin"
    if "test" in filepath.lower():
        return "test"
    if bn == "urls.py":
        return "url"
    if filepath.endswith(".html"):
        return "template"
    if filepath.endswith(".py"):
        return "other_python"
    return "other"
