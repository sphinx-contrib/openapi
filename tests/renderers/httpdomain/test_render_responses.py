"""OpenAPI spec renderer: render_responses."""

import textwrap

import pytest

from sphinxcontrib.openapi import renderers


def textify(generator):
    return "\n".join(generator)


def test_render_responses_no_items(testrenderer, oas_fragment):
    """No response definitions are rendered."""

    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                {}
                """)
        )
    )
    assert markup == ""


def test_render_responses_one_item(testrenderer, oas_fragment):
    """One usual response definition is rendered."""

    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                '200':
                  description: An evidence.
                """)
        )
    )
    assert markup == textwrap.dedent(
        """\
        :statuscode 200:
           An evidence.
        """.rstrip()
    )


def test_render_responses_one_item_status_code_int(testrenderer, oas_fragment):
    """One usual response definition is rendered even if status code is integer."""

    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                200:
                  description: An evidence.
                """)
        )
    )
    assert markup == textwrap.dedent(
        """\
        :statuscode 200:
           An evidence.
        """.rstrip()
    )


def test_render_responses_many_items(testrenderer, oas_fragment):
    """Many response definitions are rendered."""

    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                '200':
                  description: An evidence.
                '404':
                  description: An evidence not found.
                """)
        )
    )
    assert markup == textwrap.dedent(
        """\
        :statuscode 200:
           An evidence.
        :statuscode 404:
           An evidence not found.
        """.rstrip()
    )


def test_render_responses_ignores_vendor_extensions(testrenderer, oas_fragment):
    responses = oas_fragment("""
        200:
          description: Items returned.
          headers:
            x-request-id:
              description: Request identifier.
              schema:
                type: string
        x-internal: true
        x-notes:
          description: Hidden metadata.
        default:
          description: Unexpected response.
        """)

    assert textify(testrenderer.render_responses(responses)) == textwrap.dedent(
        """\
        :statuscode 200:
           Items returned.

        :resheader x-request-id:
           Request identifier.
        :resheadertype x-request-id: string
        :response default:
           Unexpected response.
        """.rstrip()
    )


@pytest.mark.parametrize(
    "content_type",
    [
        "application/json",
        "Application/JSON; charset=utf-8",
        "application/problem+json; charset=utf-8",
    ],
)
def test_render_responses_json_schema_description(
    testrenderer, oas_fragment, content_type
):
    """JSON schema description is rendered."""

    markup = textify(
        testrenderer.render_responses(
            oas_fragment(f"""
                '200':
                  description: An evidence.
                  content:
                    {content_type}:
                      schema:
                        properties:
                          foo:
                            type: string
                          bar:
                            type: integer
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        :resjson foo:
        :resjsonobj foo: string
        :resjson bar:
        :resjsonobj bar: integer

        :statuscode 200:
           An evidence.
        """)


def test_render_responses_json_schema_description_4xx(testrenderer, oas_fragment):
    """JSON schema description is rendered."""

    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                '400':
                  description: An evidence.
                  content:
                    application/json:
                      schema:
                        properties:
                          foo:
                            type: string
                          bar:
                            type: integer
                """)
        )
    )
    assert markup == textwrap.dedent(
        """\
        :statuscode 400:
           An evidence.
        """.rstrip()
    )


def test_render_responses_all_successful_bodies(testrenderer, oas_fragment):
    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                "200":
                  description: Download complete.
                  content:
                    application/json:
                      schema:
                        properties:
                          result:
                            type: string
                    text/csv:
                      schema:
                        type: string
                    application/openmetrics-text:
                      schema:
                        type: string
                    application/octet-stream:
                      schema:
                        type: string
                        format: binary
                "202":
                  description: Download queued.
                  content:
                    application/json:
                      schema:
                        properties:
                          task_url:
                            type: string
                "400":
                  description: An error.
                  content:
                    application/json:
                      schema:
                        properties:
                          error_only:
                            type: string
                """)
        )
    )
    assert "**Response 200** (``application/json``)\n\n:resjson result:" in markup
    assert "**Response 202** (``application/json``)\n\n:resjson task_url:" in markup
    assert "**Response 200** (``text/csv``)\n\n``string``" in markup
    assert "**Response 200** (``application/openmetrics-text``)" in markup
    assert (
        "**Response 200** (``application/octet-stream``)\n\n``string:binary``" in markup
    )
    assert "error_only" not in markup


def test_render_responses_json_schema_description_turned_off(fakestate, oas_fragment):
    """JSON schema description is not rendered b/c feature is off."""

    testrenderer = renderers.HttpdomainRenderer(
        fakestate,
        {"no-json-schema-description": True},
    )

    markup = textify(
        testrenderer.render_responses(
            oas_fragment("""
                '200':
                  description: An evidence.
                  content:
                    application/json:
                      schema:
                        properties:
                          foo:
                            type: string
                          bar:
                            type: integer
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        :statuscode 200:
           An evidence.
        """)
