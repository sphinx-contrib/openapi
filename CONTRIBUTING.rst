Contributing
============

Before submitting a change:

#. Fetch the test fixtures with ``git submodule update --init --recursive``.
#. Run the tests with ``tox -e py``.
#. Run the linters with ``tox -e pre-commit`` or, if pre-commit is installed,
   ``pre-commit run --all-files``.
#. Verify that the docs build cleanly with ``tox -e docs``. Open
   ``docs/_build/index.html`` to preview it.
#. For any user-facing change, include a
   `release note fragment <newsfragments/README.rst>`_ in the same commit.

After fetching the fixtures, you can run the tests, linters, and documentation
build together with ``tox``.
