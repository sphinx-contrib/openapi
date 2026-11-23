"""OpenAPI spec renderer: render_restructuredtext_markup."""

import copy
import textwrap

import pytest

from sphinxcontrib.openapi import renderers


def textify(generator):
    return "\n".join(generator)


def test_oas2_minimal(testrenderer, oas_fragment):
    """Minimal OAS 2 can be rendered."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                swagger: "2.0"
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      responses:
                        '200':
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           :statuscode 200:
              a response description
        """)


def test_oas2_complete(testrenderer, oas_fragment):
    """Feature rich OAS 2 can be rendered."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                swagger: "2.0"
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      responses:
                        '200':
                          description: a response description
                  /{username}:
                    parameters:
                      - in: path
                        name: username
                        required: true
                        type: string
                    get:
                      tags:
                        - tag_a
                        - tag_b
                      summary: an operation summary
                      description: an operation description
                      externalDocs: https://docs.example.com/
                      operationId: myOperation
                      produces:
                        - application/json
                      parameters:
                        - in: header
                          name: token
                          type: string
                        - in: query
                          name: id
                          type: string
                      responses:
                        '200':
                          schema:
                            items:
                              format: int32
                              type: integer
                            type: array
                          description: a response description
                        '404':
                          description: a username not found
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           :statuscode 200:
              a response description

        .. http:get:: /{username}

           **an operation summary**

           an operation description

           :reqheader token:
           :reqheadertype token: string
           :param username:
           :paramtype username: string, required
           :queryparam id:
           :queryparamtype id: string

           :statuscode 200:
              a response description

           :statuscode 404:
              a username not found
        """)


def test_oas2_schema_example(testrenderer, oas_fragment):
    """Schema's 'example' property can be used in example snippets."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                swagger: "2.0"
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      produces:
                        - application/json
                      responses:
                        '200':
                          schema:
                            example: |
                              [
                                19,
                                84
                              ]
                            items:
                              format: int32
                              type: integer
                            type: array
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description


           :statuscode 200:
              a response description

              .. sourcecode:: http

                 HTTP/1.1 200 OK
                 Content-Type: application/json

                 [
                   19,
                   84
                 ]
        """)


def test_oas2_complete_generate_examples_from_schema(fakestate, oas_fragment):
    """Schema can be used to generate example snippets."""

    testrenderer = renderers.HttpdomainRenderer(
        fakestate,
        {"markup": "restructuredtext", "generate-examples-from-schemas": True},
    )
    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                swagger: "2.0"
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      produces:
                        - application/json
                      responses:
                        '200':
                          schema:
                            items:
                              format: int32
                              type: integer
                            type: array
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description


           :statuscode 200:
              a response description

              .. sourcecode:: http

                 HTTP/1.1 200 OK
                 Content-Type: application/json

                 [
                   1,
                   1
                 ]
        """)


def test_oas3_minimal(testrenderer, oas_fragment):
    """Minimal OAS 3 can be rendered."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      responses:
                        '200':
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           :statuscode 200:
              a response description
        """)


def test_oas3_complete(testrenderer, oas_fragment):
    """Feature rich OAS 3 can be rendered."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      responses:
                        '200':
                          description: a response description
                  /{username}:
                    parameters:
                      - in: path
                        name: username
                        schema:
                          type: string
                        required: true
                    get:
                      tags:
                        - tag_a
                        - tag_b
                      summary: an operation summary
                      description: an operation description
                      externalDocs: https://docs.example.com/
                      operationId: myOperation
                      parameters:
                        - in: header
                          name: token
                          schema:
                            type: string
                        - in: query
                          name: id
                          schema:
                            type: string
                      responses:
                        '200':
                          content:
                            application/json:
                              schema:
                                items:
                                  format: int32
                                  type: integer
                                type: array
                          description: a response description
                        '404':
                          description: a username not found
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           :statuscode 200:
              a response description

        .. http:get:: /{username}

           **an operation summary**

           an operation description

           :reqheader token:
           :reqheadertype token: string
           :param username:
           :paramtype username: string, required
           :queryparam id:
           :queryparamtype id: string

           :statuscode 200:
              a response description

           :statuscode 404:
              a username not found
        """)


def test_oas3_schema_example(testrenderer, oas_fragment):
    """Schema's 'example' property can be used in example snippets."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      responses:
                        '200':
                          content:
                            application/json:
                              schema:
                                example: |
                                  [
                                    19,
                                    84
                                  ]
                                items:
                                  format: int32
                                  type: integer
                                type: array
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description


           :statuscode 200:
              a response description

              .. sourcecode:: http

                 HTTP/1.1 200 OK
                 Content-Type: application/json

                 [
                   19,
                   84
                 ]
        """)


def test_oas3_generate_examples_from_schema(fakestate, oas_fragment):
    """Schema can be used to generate example snippets."""

    testrenderer = renderers.HttpdomainRenderer(
        fakestate,
        {"markup": "restructuredtext", "generate-examples-from-schemas": True},
    )
    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      responses:
                        '200':
                          content:
                            application/json:
                              schema:
                                items:
                                  format: int32
                                  type: integer
                                type: array
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description


           :statuscode 200:
              a response description

              .. sourcecode:: http

                 HTTP/1.1 200 OK
                 Content-Type: application/json

                 [
                   1,
                   1
                 ]
        """)


@pytest.mark.parametrize("version", ["3.0.3", "3.1.0"])
@pytest.mark.parametrize("combining_keyword", ["oneOf", "anyOf"])
def test_oas3_generate_array_item_examples(
    fakestate, oas_fragment, version, combining_keyword
):
    """Generated request and response arrays preserve explicit item examples."""

    spec = oas_fragment(f"""
        openapi: {version}
        info:
          title: An example spec
          version: "1.0"
        paths:
          /resources:
            post:
              requestBody:
                content: &content
                  application/json:
                    schema:
                      type: array
                      items:
                        example: 42
                        {combining_keyword}:
                          - type: integer
                          - type: string
              responses:
                '200':
                  description: A response.
                  content: *content
        """)
    renderer = renderers.HttpdomainRenderer(
        fakestate, {"generate-examples-from-schemas": True}
    )
    markup = textify(renderer.render_restructuredtext_markup(spec))
    assert "POST /resources HTTP/1.1" in markup
    assert "HTTP/1.1 200 OK" in markup
    assert [
        line.strip() for line in markup.splitlines() if line.strip() in {"42,", "42"}
    ] == ["42,", "42", "42,", "42"]


def test_oas3_generate_examples_from_schema_with_composed_property(
    fakestate, oas_fragment
):
    """Schema of a property composed with 'allOf' can be used to generate an example."""

    testrenderer = renderers.HttpdomainRenderer(
        fakestate,
        {"markup": "restructuredtext", "generate-examples-from-schemas": True},
    )
    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      responses:
                        '200':
                          content:
                            application/json:
                              schema:
                                type: object
                                properties:
                                  status:
                                    description: a property description
                                    allOf:
                                      - type: string
                                        enum:
                                          - PENDING
                                          - RUNNING
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description

           :resjson status:
              a property description
           :resjsonobj status: string:enum

           :statuscode 200:
              a response description

              .. sourcecode:: http

                 HTTP/1.1 200 OK
                 Content-Type: application/json

                 {
                   "status": "PENDING"
                 }
        """)


def test_oas3_request_body(testrenderer, oas_fragment):
    """Request body example is rendered."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      requestBody:
                        content:
                          application/json:
                            examples:
                              test:
                                value:
                                  foo: bar
                                  baz: 42
                      responses:
                        '200':
                          description: a response description
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description

           .. sourcecode:: http

              GET /test HTTP/1.1
              Content-Type: application/json

              {
                "foo": "bar",
                "baz": 42
              }

           :statuscode 200:
              a response description
        """)


def test_openapi31_skip_impossible_examples(fakestate, oas_fragment):
    spec = oas_fragment("""
        openapi: 3.1.0
        info:
          title: Example generation
          version: "1.0"
        paths:
          /resources:
            post:
              requestBody:
                content: &content
                  application/json:
                    schema: false
                  application/problem+json:
                    schema:
                      type: [array, 'null']
                      prefixItems:
                        - type: boolean
                        - type: 'null'
                      items: false
              responses:
                '200':
                  description: Generated content.
                  content: *content
                '201':
                  description: No example, but still described.
                  content:
                    application/json:
                      schema: false
        """)
    renderer = renderers.HttpdomainRenderer(
        fakestate, {"generate-examples-from-schemas": True}
    )

    markup = textify(renderer.render_restructuredtext_markup(spec))
    assert "POST /resources HTTP/1.1" in markup
    assert "HTTP/1.1 200 OK" in markup
    assert markup.count(".. sourcecode:: http") == 2
    assert markup.count("Content-Type: application/problem+json") == 2
    assert markup.count("true,") == 2
    assert "No example, but still described." in markup


def test_openapi31_operation_without_responses(testrenderer, oas_fragment):
    spec = oas_fragment("""
        openapi: 3.1.0
        info:
          title: Incomplete responses
          version: "1.0"
        paths:
          /resources:
            get:
              summary: List resources
        """)
    markup = textify(testrenderer.render_restructuredtext_markup(spec))
    assert ".. http:get:: /resources" in markup
    assert "**List resources**" in markup
    assert ":statuscode" not in markup


def test_request_example_separated_from_parameters(testrenderer, oas_fragment):
    operation = oas_fragment("""
        parameters:
          - name: q
            in: query
            schema: {type: string}
        requestBody:
          content:
            application/json:
              example: {name: Ada}
        responses:
          '200': {description: OK}
        """)
    markup = textify(testrenderer.render_operation("/resources", "post", operation))
    assert ":queryparamtype q: string\n\n   .. sourcecode:: http" in markup


def test_openapi31_nullable_body_descriptions(testrenderer, oas_fragment):
    spec = oas_fragment("""
        openapi: 3.1.0
        info:
          title: Nullable bodies
          version: "1.0"
        paths:
          /resources:
            post:
              requestBody:
                content:
                  application/json:
                    schema: &resource
                      type: [object, 'null']
                      properties:
                        name:
                          type: string
                        unrestricted: true
              responses:
                '200':
                  description: A response.
                  content:
                    application/json:
                      schema:
                        type: [array, 'null']
                        items: *resource
        """)

    markup = textify(testrenderer.render_restructuredtext_markup(spec))
    assert (
        "**Request body** (``application/json``)\n\n   ``object``, ``null``" in markup
    )
    assert ":reqjsonobj name: string" in markup
    assert "**Response 200** (``application/json``)\n\n   ``array``, ``null``" in markup
    assert ":resjsonarrtype name: string" in markup
    assert ".. sourcecode:: http" not in markup


def test_oas3_response_example_2xx(testrenderer, oas_fragment):
    """Response examples are rendered for 2XX status codes."""

    markup = textify(
        testrenderer.render_restructuredtext_markup(
            oas_fragment("""
                openapi: 3.0.3
                info:
                  title: An example spec
                  version: 1.0
                paths:
                  /test:
                    get:
                      description: an operation description
                      responses:
                        '200':
                          content:
                            application/json:
                              example: |
                                [
                                  19,
                                  84
                                ]
                          description: a response description
                        '404':
                          content:
                            application/json:
                              example: |
                                {
                                  "message": "an error message"
                                }
                          description: resource not found
                """)
        )
    )
    assert markup == textwrap.dedent("""\
        .. http:get:: /test

           an operation description

           :statuscode 200:
              a response description

              .. sourcecode:: http

                 HTTP/1.1 200 OK
                 Content-Type: application/json

                 [
                   19,
                   84
                 ]
           :statuscode 404:
              resource not found
        """)


@pytest.mark.parametrize("version", ["v2.0", "v3.0"])
def test_expanded_petstore_required_fields(testrenderer, get_testspec, version):
    markup = textify(
        testrenderer.render_restructuredtext_markup(
            get_testspec(version, "petstore-expanded.yaml")
        )
    )
    assert markup.count(":resjsonobj name: string, required") == 2
    assert markup.count(":resjsonobj id: integer:int64, required") == 2
    assert ":resjsonarrtype name: string, required" in markup
    assert ":resjsonarrtype id: integer:int64, required" in markup
    assert ":reqjsonobj name: string, required" in markup


@pytest.mark.parametrize("version", ["3.0.3", "3.1.0"])
@pytest.mark.parametrize(
    "metadata",
    [
        {"summary": "A path summary"},
        {"description": "A path description"},
        {"servers": [{"url": "https://example.com"}]},
        {"x-codegen-name": "customName"},
        {"x-amazon-apigateway-any-method": {"some": "config"}},
    ],
)
def test_path_metadata(testrenderer, version, metadata):
    """Path metadata is not normalized or rendered as an operation."""

    path = {
        **metadata,
        "get": {"responses": {"200": {"description": "A response."}}},
    }
    spec = {
        "openapi": version,
        "info": {"title": "An example API", "version": "1.0"},
        "paths": {"/resources": path},
    }
    original_metadata = copy.deepcopy(metadata)
    markup = textify(testrenderer.render_restructuredtext_markup(spec))
    assert {key: path[key] for key in metadata} == original_metadata
    expected = textwrap.dedent("""\
        .. http:get:: /resources

           :statuscode 200:
              A response.
        """)
    assert markup == expected


@pytest.mark.parametrize("version", ["2.0", "3.0.3", "3.1.0"])
def test_parameter_overrides(testrenderer, version):
    """Operations override parameters by both name and location."""

    def parameter(name, location, schema_type, description):
        result = {"name": name, "in": location, "description": description}
        schema = {"type": schema_type}
        if version == "2.0":
            result.update(schema)
        else:
            result["schema"] = schema
        if location == "path":
            result["required"] = True
        return result

    path = {
        "parameters": [
            parameter("id", "path", "string", "An inherited path parameter."),
            parameter("q", "query", "string", "An inherited query parameter."),
            parameter("q", "header", "string", "An inherited header parameter."),
        ],
        "get": {
            "parameters": [
                parameter("q", "query", "integer", "An overridden query parameter.")
            ],
            "responses": {"200": {"description": "A response."}},
        },
        "post": {"responses": {"201": {"description": "Another response."}}},
    }
    spec = {
        "swagger" if version == "2.0" else "openapi": version,
        "info": {"title": "An example API", "version": "1.0"},
        "paths": {"/resources/{id}": path},
    }
    # Exercise reference resolution before parameter identity is inspected.
    shared = path["parameters"][1]
    if version == "2.0":
        spec["parameters"] = {"query": shared}
        path["parameters"][1] = {"$ref": "#/parameters/query"}
    else:
        spec["components"] = {"parameters": {"query": shared}}
        path["parameters"][1] = {"$ref": "#/components/parameters/query"}

    markup = textify(testrenderer.render_restructuredtext_markup(spec))
    get_markup, post_markup = markup.split(".. http:post::")
    for operation_markup in (get_markup, post_markup):
        assert operation_markup.count(":param id:") == 1
        assert ":paramtype id: string, required" in operation_markup
        assert operation_markup.count(":reqheader q:") == 1
        assert "An inherited header parameter." in operation_markup
        assert operation_markup.count(":queryparam q:") == 1
    assert ":queryparamtype q: integer" in get_markup
    assert "An overridden query parameter." in get_markup
    assert "An inherited query parameter." not in get_markup
    assert ":queryparamtype q: string" in post_markup
    assert "An inherited query parameter." in post_markup
    assert "An overridden query parameter." not in post_markup
    # Reusing a spec must not accumulate inherited parameters.
    assert textify(testrenderer.render_restructuredtext_markup(spec)) == markup


def test_oas2_inherited_request_body(testrenderer):
    """Swagger body parameters must be inherited before conversion to OAS 3."""

    spec = {
        "swagger": "2.0",
        "info": {"title": "An example API", "version": "1.0"},
        "consumes": ["application/json"],
        "paths": {
            "/resources": {
                "x-codegen-name": "customName",
                "parameters": [
                    {
                        "name": "body",
                        "in": "body",
                        "required": True,
                        "schema": {
                            "type": "object",
                            "example": {"name": "An inherited body"},
                        },
                    }
                ],
                "post": {"responses": {"201": {"description": "A response."}}},
            },
        },
    }
    markup = textify(testrenderer.render_restructuredtext_markup(spec))
    assert "POST /resources HTTP/1.1" in markup
    assert '"name": "An inherited body"' in markup
    assert ":statuscode 201:" in markup


@pytest.mark.parametrize("provided_example", [False, True])
@pytest.mark.parametrize(
    "options, expected_codes, generated",
    [
        ({}, ["200"], False),
        ({"examples": True}, ["200", "400", "000"], True),
        ({"examples": False}, [], False),
        ({"generate-examples-from-schemas": True}, ["200"], True),
        (
            {"examples": True, "generate-examples-from-schemas": False},
            ["200", "400", "000"],
            False,
        ),
        ({"examples": False, "generate-examples-from-schemas": True}, [], False),
        ({"examples": True, "response-examples-for": "400"}, ["400"], True),
        ({"examples": True, "response-examples-for": []}, [], True),
    ],
)
def test_legacy_examples(
    fakestate, provided_example, options, expected_codes, generated
):
    media = {"schema": {"type": "object", "properties": {"name": {"type": "string"}}}}
    if provided_example:
        media["example"] = {"name": "A supplied example"}
    content = {"application/json": media}
    spec = {
        "openapi": "3.0.3",
        "info": {"title": "An example API", "version": "1.0"},
        "paths": {
            "/resources": {
                "post": {
                    "requestBody": {"content": content},
                    "responses": {
                        status: {"description": "A response.", "content": content}
                        for status in ("200", "400", "default")
                    },
                }
            }
        },
    }
    renderer = renderers.HttpdomainRenderer(fakestate, options)
    markup = textify(renderer.render_restructuredtext_markup(spec))
    render_examples = options.get("examples", True) and (provided_example or generated)
    assert ("POST /resources HTTP/1.1" in markup) == render_examples
    assert [
        line.split()[1]
        for line in markup.splitlines()
        if line.strip().startswith("HTTP/1.1")
    ] == (expected_codes if render_examples else [])
    assert ":reqjson name:" in markup
    assert ":resjson name:" in markup
    if render_examples:
        expected_value = "A supplied example" if provided_example else "string"
        assert f'"name": "{expected_value}"' in markup


@pytest.mark.parametrize(
    "options, request_hints, response_hints",
    [
        ({}, True, True),
        ({"request": True}, True, True),
        ({"request": False}, False, True),
        ({"no-json-schema-description": True}, False, False),
        ({"no-json-schema-description": False}, True, True),
        ({"request": True, "no-json-schema-description": True}, False, False),
    ],
)
def test_legacy_request(
    fakestate, oas_fragment, options, request_hints, response_hints
):
    spec = oas_fragment("""
        openapi: 3.0.3
        info:
          title: An example API
          version: "1.0"
        paths:
          /resources:
            post:
              requestBody:
                content:
                  application/json: &json
                    schema:
                      type: object
                      properties:
                        name:
                          type: string
                    example:
                      name: A supplied example
                  application/x-www-form-urlencoded:
                    schema:
                      type: object
                      properties:
                        name:
                          type: string
              responses:
                '200':
                  description: A response.
                  content:
                    application/json: *json
        """)
    renderer = renderers.HttpdomainRenderer(fakestate, options)
    markup = textify(renderer.render_restructuredtext_markup(spec))
    assert (":reqjson name:" in markup) == request_hints
    assert (":form name:" in markup) == request_hints
    assert (":resjson name:" in markup) == response_hints
    assert "POST /resources HTTP/1.1" in markup
    assert "HTTP/1.1 200 OK" in markup


def outbound_path():
    return {
        "summary": "Path metadata",
        "x-notes": "Path metadata",
        "parameters": [
            {"name": "token", "in": "header", "schema": {"type": "string"}},
            {"name": "trace", "in": "header", "schema": {"type": "string"}},
        ],
        "post": {
            "summary": "A notification",
            "parameters": [
                {"name": "token", "in": "header", "schema": {"type": "integer"}},
            ],
            "requestBody": {
                "content": {
                    "application/json": {
                        "schema": {
                            "$ref": "#/components/schemas/Event",
                        }
                    }
                }
            },
            "responses": {"202": {"description": "Notification accepted"}},
        },
    }


@pytest.mark.parametrize("group", [False, True])
@pytest.mark.parametrize("version", ["3.0.3", "3.1.0"])
def test_referenced_callbacks(fakestate, version, group):
    """Callbacks retain their own inheritance, references and payloads."""

    expression = "{$request.query.callbackUrl}/data"
    spec = {
        "openapi": version,
        "info": {"title": "Events", "version": "1"},
        "paths": {
            "/resources": {
                "get": {
                    "parameters": [
                        {"name": "parent", "in": "query", "schema": {"type": "string"}}
                    ],
                    "responses": {"200": {"description": "Subscribed"}},
                    "callbacks": {"onEvent": {"$ref": "#/components/callbacks/Event"}},
                }
            }
        },
    }
    spec["components"] = {
        "callbacks": {
            "Event": {expression: outbound_path(), "x-notes": "Callback metadata"}
        },
        "schemas": {
            "Event": {
                "type": "object",
                "required": ["active"],
                "properties": {"active": {"type": "boolean"}},
                "example": {"active": False},
            }
        },
    }
    renderer = renderers.HttpdomainRenderer(
        fakestate, {"group": group, "paths": ["/resources"], "methods": ["get"]}
    )
    markup = textify(renderer.render_restructuredtext_markup(spec))
    assert ".. admonition:: Callback: onEvent" in markup
    assert f".. http:openapi-post:: {expression}" in markup
    callback_markup = markup.split(".. admonition:: Callback: onEvent")[1]
    assert callback_markup.count(":reqheader token:") == 1
    assert ":reqheadertype token: integer" in callback_markup
    assert ":reqheader trace:" in callback_markup
    assert ":queryparam parent:" not in callback_markup
    assert ":reqjsonobj active: boolean, required" in callback_markup
    assert '"active": false' in callback_markup
    assert ":statuscode 202:" in callback_markup
    assert "Path metadata" not in markup
    assert "Callback metadata" not in markup
    assert textify(renderer.render_restructuredtext_markup(spec)) == markup
    filtered = renderers.HttpdomainRenderer(fakestate, {"exclude": ["/resources"]})
    assert textify(filtered.render_restructuredtext_markup(spec)) == ""


@pytest.mark.parametrize("group", [False, True])
@pytest.mark.parametrize("examples", [False, True])
@pytest.mark.parametrize("render_request", [False, True])
def test_referenced_webhook_only_spec(fakestate, group, examples, render_request):
    """Webhook-only specs render independently of incoming-path filters."""

    spec = {
        "openapi": "3.1.0",
        "info": {"title": "Events", "version": "1"},
        "webhooks": {"newEvent": {"$ref": "#/components/pathItems/Event"}},
        "components": {
            "pathItems": {"Event": outbound_path()},
            "schemas": {
                "Event": {
                    "type": "object",
                    "required": ["active"],
                    "properties": {"active": {"type": "boolean"}},
                    "example": {"active": False},
                }
            },
        },
    }
    renderer = renderers.HttpdomainRenderer(
        fakestate,
        {
            "group": group,
            "examples": examples,
            "request": render_request,
            "exclude": [".*"],
            "methods": ["get"],
        },
    )
    markup = textify(renderer.render_restructuredtext_markup(spec))
    assert ".. admonition:: Webhook: newEvent" in markup
    assert ".. http:openapi-post:: {webhook_url}" in markup
    assert ":reqheader token:" in markup
    assert ":reqheadertype token: integer" in markup
    assert ":reqheader trace:" in markup
    assert (":reqjsonobj active: boolean, required" in markup) == render_request
    assert ('"active": false' in markup) == examples
    assert ":statuscode 202:" in markup
    assert ".. http:post:: newEvent" not in markup
    assert "Path metadata" not in markup


def test_components_only_spec(testrenderer):
    """A valid components-only OAS 3.1 document has no operations to render."""

    assert (
        textify(
            testrenderer.render_restructuredtext_markup(
                {
                    "openapi": "3.1.0",
                    "info": {"title": "Models", "version": "1"},
                    "components": {"schemas": {"Event": {"type": "object"}}},
                }
            )
        )
        == ""
    )
