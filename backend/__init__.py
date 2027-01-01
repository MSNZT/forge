"""Load lab declarations in curriculum order."""

from importlib import import_module

from .spec import modules, tasks

__all__ = ["modules", "tasks"]
for section in (
    "ops",
    "database",
    "delivery",
    "proxy",
    "shift",
    "platform",
    "observe",
    "kubernetes",
    "quality",
    "incidents",
    "foundation",
    "git_workshop",
    "go_project",
    "modeling",
    "rental",
    "press",
    "design_assessment",
    "analytics",
    "isolation",
    "first_sql",
    "storage",
    "storefront",
    "release_intro",
    "service_path",
    "pg_workshop",
    "checkout",
    "projects",
    "shifts_extra",
):
    import_module("." + section, __name__)
for m in modules:
    m.pop("init")
