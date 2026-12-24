"""Scripts that keep the repository's generated files honest.

``roadmap_progress.py`` regenerates the ROADMAP.md progress table, ``sync_readme.py``
regenerates README metrics and badge data, ``check_docs_links.py`` checks relative
documentation links and anchors, and ``check_action_pins.py`` checks workflow action pins.
The modules are a package so mypy and importers agree on one name for each
(``scripts.sync_readme`` and so on).
"""
