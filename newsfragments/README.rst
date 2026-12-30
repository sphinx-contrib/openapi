Release note fragments
======================

Add a short reStructuredText fragment in this directory in the same commit as
any user-facing change. Describe the effect on users, not the implementation.
Internal changes that don't affect users can skip the fragment.

Name the file ``<issue>.<type>`` to link to a GitHub issue, or ``+<slug>.<type>``
if there is no issue. Use one of these types:

- ``feature`` for new functionality.
- ``bugfix`` for fixes.
- ``doc`` for notable documentation changes.
- ``removal`` for deprecations and removals.

For example, create ``newsfragments/+better-errors.bugfix`` with::

    tox -e changelog -- create +better-errors.bugfix \
        --content 'Report why an invalid OpenAPI document could not be loaded.'

Run ``tox -e changelog`` to preview the pending notes without changing any files.

Before tagging a release, replace ``X.Y.Z`` with the release version and run::

    tox -e changelog -- build --version X.Y.Z --yes

Towncrier inserts the new release above the existing entries in ``CHANGES`` and
stages the changelog and removal of the consumed fragments. Review the staged
changes and commit them before tagging the release.
