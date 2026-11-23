import pathlib
import os

import pytest

from sphinxcontrib.openapi import renderers


@pytest.fixture
def rendered_spec(fakestate, testspec):
    name, spec = testspec
    renderer = renderers.HttpdomainRenderer(fakestate, {})
    markup = "\n".join(renderer.render_restructuredtext_markup(spec))
    return name, markup.rstrip("\n") + "\n"


@pytest.fixture(scope="function")
def rendered():
    return pathlib.Path(os.path.dirname(__file__), "rendered")


@pytest.mark.regenerate_rendered_specs
def test_generate(rendered_spec, rendered):
    testspec_name, rendered_markup = rendered_spec

    rendered.joinpath(os.path.dirname(testspec_name)).mkdir(parents=True, exist_ok=True)
    rendered.joinpath(testspec_name + ".rst").write_text(rendered_markup)


def test_render(rendered_spec, rendered):
    testspec_name, rendered_markup = rendered_spec

    # if this is our first time encountering the test, write the response
    if not os.path.exists(rendered.joinpath(testspec_name + ".rst")):
        with rendered.joinpath(testspec_name + ".rst").open("w") as fh:
            fh.write(rendered_markup)

    assert rendered_markup == rendered.joinpath(testspec_name + ".rst").read_text()
