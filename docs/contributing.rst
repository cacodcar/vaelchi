Contributing
============

Use a fresh checkout with Python 3.12 or 3.13, stable Rust and Cargo.
Follow the repository's `contributor instructions
<https://github.com/cacodcar/vaelchi/blob/main/AGENTS.md>`_ before
editing tests or saved results.

.. code-block:: console

   git clone https://github.com/cacodcar/vaelchi.git
   cd vaelchi
   python -m venv .quality-venv
   source .quality-venv/bin/activate
   python -m pip install -c docs/_shared/constraints.txt -e '.[test,quality,docs]'
   git config --local core.hooksPath .githooks
   python tools/quality.py all

On Windows, activate the environment using
``.quality-venv\Scripts\activate``. For the full matrix, see
:doc:`QUALITY_GATES`.

Check the lessons
-----------------

Run these commands from the checkout using a POSIX shell. The examples
directory supplies the same bicycle module readers download.

.. code-block:: console

   python docs/_shared/check.py
   python docs/_tools/render_bicycle.py --check
   PYTHONPATH=examples python -m doctest docs/tutorials/*.rst docs/examples/*.rst docs/migration.rst
   python tools/quality.py docs

If the bicycle inputs change, regenerate figures and tables with
``python docs/_tools/render_bicycle.py`` and inspect both states in
the built HTML. The Sphinx build uses a disposable copy and leaves
notebook execution disabled. Run notebook experiments in separate
copies to preserve saved outputs.

See :doc:`QUALITY` and :doc:`validation/ahc/README` for earlier validation
records, :doc:`license` for attribution and :doc:`RELEASING` for the
release process.
