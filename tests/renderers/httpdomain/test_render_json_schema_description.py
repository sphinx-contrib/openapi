"""OpenAPI spec renderer: render_json_schema_description."""

import copy
import textwrap

import pytest

from sphinxcontrib.openapi import renderers


def textify(generator):
    return "\n".join(generator)


@pytest.mark.parametrize("req_or_res", ["req", "res"])
@pytest.mark.parametrize("reverse", [False, True])
def test_all_of_required_constraints(testrenderer, oas_fragment, req_or_res, reverse):
    """allOf accumulates required names at every object level without mutation."""

    schema = oas_fragment("""
        type: object
        required: [own, profile]
        properties:
          own:
            type: string
          profile:
            type: object
            required: [first]
            properties:
              first:
                type: string
        allOf:
          - required: [name, profile]
            properties:
              name:
                type: [string, "null"]
              profile:
                required: [last]
                properties:
                  last:
                    type: string
          - required: [id, name]
            properties:
              id:
                type: integer
              name:
                type: [string, "null"]
        """)
    if reverse:
        schema["allOf"].reverse()
    original_schema = copy.deepcopy(schema)
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    for name, schema_type in [
        ("own", "string"),
        ("profile", "object"),
        ("profile.first", "string"),
        ("profile.last", "string"),
        ("name", "string, null"),
        ("id", "integer"),
    ]:
        assert f":{req_or_res}jsonobj {name}: {schema_type}, required" in markup
    assert markup.count(", required") == 6
    assert schema == original_schema
    assert (
        textify(testrenderer.render_json_schema_description(schema, req_or_res))
        == markup
    )


@pytest.mark.parametrize("req_or_res", ["req", "res"])
@pytest.mark.parametrize("as_array", [False, True])
def test_nested_all_of_required_constraints(testrenderer, req_or_res, as_array):
    """Nested conjunctions retain requirements, including within array items."""

    schema = {
        "allOf": [
            {
                "allOf": [
                    {
                        "type": "object",
                        "required": ["first"],
                        "properties": {"first": {"type": "string"}},
                    }
                ]
            },
            {
                "allOf": [
                    {
                        "type": "object",
                        "required": ["last"],
                        "properties": {"last": {"type": "string"}},
                    }
                ]
            },
        ]
    }
    if as_array:
        schema = {"type": "array", "items": schema}
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    type_directive = "jsonarrtype" if as_array else "jsonobj"
    assert f":{req_or_res}{type_directive} first: string, required" in markup
    assert f":{req_or_res}{type_directive} last: string, required" in markup


@pytest.mark.parametrize("req_or_res", ["req", "res"])
@pytest.mark.parametrize("combining_keyword", ["allOf", "oneOf", "anyOf"])
@pytest.mark.parametrize(
    "field_schema, name, schema_type",
    [
        ({"type": "string"}, "field", "string"),
        (
            {"type": "object", "properties": {"name": {"type": "string"}}},
            "field",
            "object",
        ),
        ({"type": "array", "items": {"type": "string"}}, "field[]", "string"),
    ],
)
def test_required_composed_property(
    testrenderer, req_or_res, combining_keyword, field_schema, name, schema_type
):
    """A property's required marker survives composition and array traversal."""

    schema = {
        "type": "object",
        "required": ["field"],
        "properties": {
            "field": {combining_keyword: [copy.deepcopy(field_schema)]},
            "optional": {combining_keyword: [copy.deepcopy(field_schema)]},
        },
    }
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    assert f":{req_or_res}jsonobj {name}: {schema_type}, required" in markup
    optional_name = "optional[]" if name.endswith("[]") else "optional"
    assert f":{req_or_res}jsonobj {optional_name}: {schema_type}" in markup
    assert markup.count(", required") == 1


@pytest.mark.parametrize("req_or_res", ["req", "res"])
def test_all_of_nested_property_constraints(testrenderer, req_or_res):
    """Conjunctions on the same nested property accumulate rather than replace."""

    schema = {
        "type": "object",
        "required": ["profile"],
        "allOf": [
            {
                "properties": {
                    "profile": {
                        "allOf": [
                            {
                                "type": "object",
                                "required": ["first"],
                                "properties": {"first": {"type": "string"}},
                            }
                        ]
                    }
                }
            },
            {
                "properties": {
                    "profile": {
                        "allOf": [
                            {
                                "type": "object",
                                "required": ["last"],
                                "properties": {"last": {"type": "string"}},
                            }
                        ]
                    }
                }
            },
        ],
    }
    original_schema = copy.deepcopy(schema)
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    assert f":{req_or_res}jsonobj profile: object, required" in markup
    assert f":{req_or_res}jsonobj profile.first: string, required" in markup
    assert f":{req_or_res}jsonobj profile.last: string, required" in markup
    assert schema == original_schema


@pytest.mark.parametrize("req_or_res", ["req", "res"])
def test_nested_all_of_false_schema(testrenderer, req_or_res):
    """Flattening nested allOf must retain the meaning of false subschemas."""

    schema = {
        "allOf": [
            {"allOf": [False]},
            {"type": "object", "properties": {"name": {"type": "string"}}},
        ]
    }
    assert (
        textify(testrenderer.render_json_schema_description(schema, req_or_res)) == ""
    )


@pytest.mark.parametrize("req_or_res", ["req", "res"])
@pytest.mark.parametrize(
    "schema",
    [
        True,
        False,
        {"type": "array"},
        {"type": "array", "items": True},
        {"type": "array", "items": False},
        {"type": ["string", "null"]},
        {"allOf": [False, {"type": "object"}]},
    ],
)
def test_openapi31_schema_without_fields(testrenderer, schema, req_or_res):
    assert (
        textify(testrenderer.render_json_schema_description(schema, req_or_res)) == ""
    )


@pytest.mark.parametrize("req_or_res", ["req", "res"])
@pytest.mark.parametrize(
    "keyword, boolean", [("oneOf", False), ("anyOf", False), ("allOf", True)]
)
def test_openapi31_boolean_composition(testrenderer, req_or_res, keyword, boolean):
    schema = {
        keyword: [
            boolean,
            {
                "type": "object",
                "properties": {"name": {"type": "string"}, "any": True, "never": False},
            },
        ]
    }
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    assert markup == f":{req_or_res}json name:\n:{req_or_res}jsonobj name: string"


@pytest.mark.parametrize("req_or_res", ["req", "res"])
def test_openapi31_nullable_array_fields(testrenderer, req_or_res):
    schema = {
        "type": ["null", "array"],
        "items": {
            "type": ["null", "object"],
            "properties": {"name": {"type": "string"}},
        },
    }
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    assert (
        markup == f":{req_or_res}jsonarr name:\n:{req_or_res}jsonarrtype name: string"
    )


@pytest.mark.parametrize("req_or_res", ["req", "res"])
def test_openapi31_nullable_field_markers(testrenderer, req_or_res):
    schema = {
        "type": ["object", "null"],
        "required": ["date"],
        "properties": {
            "date": {"type": ["string", "null"], "format": "date"},
            "data": {
                "type": ["object", "null"],
                "properties": {"name": {"type": "string"}},
            },
            "values": {"type": ["array", "null"]},
        },
    }
    markup = textify(testrenderer.render_json_schema_description(schema, req_or_res))
    assert markup == textwrap.dedent(
        f"""\
        :{req_or_res}json date:
        :{req_or_res}jsonobj date: string:date, null, required
        :{req_or_res}json data:
        :{req_or_res}jsonobj data: object, null
        :{req_or_res}json data.name:
        :{req_or_res}jsonobj data.name: string
        :{req_or_res}json values:
        :{req_or_res}jsonobj values: array, null
        """.rstrip()
    )
    assert schema["properties"]["date"]["type"] == ["string", "null"]


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_root_object(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON object in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  prop_a:
                    type: string
                  prop_b:
                    type: object
                    properties:
                      eggs:
                        type: boolean
                  prop_c:
                    type: number
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} prop_a:
        :{typedirective} prop_a: string
        :{directive} prop_b:
        :{typedirective} prop_b: object
        :{directive} prop_b.eggs:
        :{typedirective} prop_b.eggs: boolean
        :{directive} prop_c:
        :{typedirective} prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjsonarr", "reqjsonarrtype", id="req"),
        pytest.param("res", "resjsonarr", "resjsonarrtype", id="res"),
    ],
)
def test_render_json_schema_description_root_array(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON array in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: array
                items:
                  type: object
                  properties:
                    prop:
                      type: string
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} prop:
        :{typedirective} prop: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
@pytest.mark.parametrize(
    ["schema_type"],
    [
        pytest.param("null"),
        pytest.param("boolean"),
        pytest.param("number"),
        pytest.param("string"),
        pytest.param("integer"),
    ],
)
def test_render_json_schema_description_root_unsupported(
    testrenderer, oas_fragment, schema_type, req_or_res, directive, typedirective
):
    """JSON schema description is not generated for unsupported type in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment(f"""
                type: {schema_type}
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        """\
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_root_any_of_object(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for anyOf JSON object in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                anyOf:
                  - type: object
                    properties:
                      prop_a:
                        type: string
                      prop_b:
                        type: number
                  - type: object
                    properties:
                      prop_c:
                        type: object
                        properties:
                          eggs:
                            type: boolean
                """),
            req_or_res,
        )
    )
    assert "**anyOf alternative 1**" in markup
    assert f":{typedirective} prop_a: string" in markup
    assert f":{typedirective} prop_b: number" in markup
    assert "**anyOf alternative 2**" in markup
    assert f":{typedirective} prop_c.eggs: boolean" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjsonarr", "reqjsonarrtype", id="req"),
        pytest.param("res", "resjsonarr", "resjsonarrtype", id="res"),
    ],
)
def test_render_json_schema_description_root_any_of_array(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for anyOf JSON array in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                anyOf:
                  - type: array
                    items:
                      type: object
                      properties:
                        prop:
                          type: string
                  - type: array
                    items:
                      type: object
                      properties:
                        prop:
                          type: number
                """),
            req_or_res,
        )
    )
    first, second = markup.split("**anyOf alternative 2**")
    assert "**anyOf alternative 1**" in first
    assert f":{typedirective} prop: string" in first
    assert f":{typedirective} prop: number" in second


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
@pytest.mark.parametrize(
    ["schema_type"],
    [
        pytest.param("null"),
        pytest.param("boolean"),
        pytest.param("number"),
        pytest.param("string"),
        pytest.param("integer"),
    ],
)
def test_render_json_schema_description_root_any_of_primitive(
    testrenderer, oas_fragment, schema_type, req_or_res, directive, typedirective
):
    """JSON schema description is generated for anyOf a primitive type in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment(f"""
                anyOf:
                  - type: "{schema_type}"
                  - type: object
                """),
            req_or_res,
        )
    )
    assert f"**anyOf alternative 1**\n\n{schema_type}" in markup
    assert "**anyOf alternative 2**\n\nobject" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_root_one_of_object(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for oneOf JSON object in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                oneOf:
                  - type: object
                    properties:
                      prop_a:
                        type: string
                      prop_b:
                        type: number
                  - type: object
                    properties:
                      prop_c:
                        type: object
                        properties:
                          eggs:
                            type: boolean
                """),
            req_or_res,
        )
    )
    assert "**oneOf alternative 1**" in markup
    assert f":{typedirective} prop_a: string" in markup
    assert f":{typedirective} prop_b: number" in markup
    assert "**oneOf alternative 2**" in markup
    assert f":{typedirective} prop_c.eggs: boolean" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjsonarr", "reqjsonarrtype", id="req"),
        pytest.param("res", "resjsonarr", "resjsonarrtype", id="res"),
    ],
)
def test_render_json_schema_description_root_one_of_array(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for oneOf JSON array in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                oneOf:
                  - type: array
                    items:
                      type: object
                      properties:
                        prop:
                          type: string
                  - type: array
                    items:
                      type: object
                      properties:
                        prop:
                          type: number
                """),
            req_or_res,
        )
    )
    first, second = markup.split("**oneOf alternative 2**")
    assert "**oneOf alternative 1**" in first
    assert f":{typedirective} prop: string" in first
    assert f":{typedirective} prop: number" in second


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
@pytest.mark.parametrize(
    ["schema_type"],
    [
        pytest.param("null"),
        pytest.param("boolean"),
        pytest.param("number"),
        pytest.param("string"),
        pytest.param("integer"),
    ],
)
def test_render_json_schema_description_root_one_of_primitive(
    testrenderer, oas_fragment, schema_type, req_or_res, directive, typedirective
):
    """JSON schema description is generated for oneOf a primitive type in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment(f"""
                oneOf:
                  - type: "{schema_type}"
                  - type: object
                """),
            req_or_res,
        )
    )
    assert f"**oneOf alternative 1**\n\n{schema_type}" in markup
    assert "**oneOf alternative 2**\n\nobject" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_root_all_of_object(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for allOf in root."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                allOf:
                  - properties:
                      name:
                        properties:
                          first:
                            type: string
                      age:
                        type: integer
                  - properties:
                      name:
                        properties:
                          last:
                            type: string
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} name:
        :{typedirective} name: object
        :{directive} name.first:
        :{typedirective} name.first: string
        :{directive} name.last:
        :{typedirective} name.last: string
        :{directive} age:
        :{typedirective} age: integer
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
@pytest.mark.parametrize(
    ["schema_type"],
    [
        pytest.param("null"),
        pytest.param("boolean"),
        pytest.param("number"),
        pytest.param("string"),
        pytest.param("integer"),
    ],
)
def test_render_json_schema_description_primitive(
    testrenderer, oas_fragment, schema_type, req_or_res, directive, typedirective
):
    """JSON schema description is generated for primitive types."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment(f"""
                type: object
                properties:
                  some_key:
                    type: "{schema_type}"
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} some_key:
        :{typedirective} some_key: {schema_type}
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_object(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON object."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    type: object
                    properties:
                      prop_a:
                        type: string
                      prop_b:
                        type: object
                        properties:
                          eggs:
                            type: boolean
                      prop_c:
                        type: number
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        :{typedirective} root: object
        :{directive} root.prop_a:
        :{typedirective} root.prop_a: string
        :{directive} root.prop_b:
        :{typedirective} root.prop_b: object
        :{directive} root.prop_b.eggs:
        :{typedirective} root.prop_b.eggs: boolean
        :{directive} root.prop_c:
        :{typedirective} root.prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_object_implicit(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for implicit JSON object."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    properties:
                      prop_a:
                        type: string
                      prop_b:
                        properties:
                          eggs:
                            type: boolean
                      prop_c:
                        type: number
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        :{typedirective} root: object
        :{directive} root.prop_a:
        :{typedirective} root.prop_a: string
        :{directive} root.prop_b:
        :{typedirective} root.prop_b: object
        :{directive} root.prop_b.eggs:
        :{typedirective} root.prop_b.eggs: boolean
        :{directive} root.prop_c:
        :{typedirective} root.prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_array(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON array."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    type: array
                    items:
                      type: object
                      properties:
                        prop_a:
                          type: string
                        prop_b:
                          type: array
                          items:
                            type: number
                        prop_c:
                          type: number
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root[]:
        :{typedirective} root[]: object
        :{directive} root[].prop_a:
        :{typedirective} root[].prop_a: string
        :{directive} root[].prop_b[]:
        :{typedirective} root[].prop_b[]: number
        :{directive} root[].prop_c:
        :{typedirective} root[].prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_array_implicit(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for implicit JSON array."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    items:
                      type: object
                      properties:
                        prop_a:
                          type: string
                        prop_b:
                          items:
                            type: number
                        prop_c:
                          type: number
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root[]:
        :{typedirective} root[]: object
        :{directive} root[].prop_a:
        :{typedirective} root[].prop_a: string
        :{directive} root[].prop_b[]:
        :{typedirective} root[].prop_b[]: number
        :{directive} root[].prop_c:
        :{typedirective} root[].prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_format(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for formatted types."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  created_at:
                    type: string
                    format: date-time
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} created_at:
        :{typedirective} created_at: string:date-time
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_deprecated(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated with deprecated marker."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  created_at:
                    type: string
                    deprecated: true
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} created_at:
        :{typedirective} created_at: string, deprecated
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_required(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON object w/ required marker."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    type: object
                    properties:
                      prop_a:
                        type: string
                      prop_b:
                        type: object
                        properties:
                          eggs:
                            type: boolean
                        required: [eggs]
                      prop_c:
                        type: number
                    required: [prop_a]
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        :{typedirective} root: object
        :{directive} root.prop_a:
        :{typedirective} root.prop_a: string, required
        :{directive} root.prop_b:
        :{typedirective} root.prop_b: object
        :{directive} root.prop_b.eggs:
        :{typedirective} root.prop_b.eggs: boolean, required
        :{directive} root.prop_c:
        :{typedirective} root.prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_deprecated_and_required(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON object w/ deprecated & required markers."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    type: object
                    properties:
                      prop_a:
                        type: string
                      prop_b:
                        type: object
                        properties:
                          eggs:
                            type: boolean
                            deprecated: true
                        required: [eggs]
                      prop_c:
                        type: number
                    required: [prop_a]
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        :{typedirective} root: object
        :{directive} root.prop_a:
        :{typedirective} root.prop_a: string, required
        :{directive} root.prop_b:
        :{typedirective} root.prop_b: object
        :{directive} root.prop_b.eggs:
        :{typedirective} root.prop_b.eggs: boolean, deprecated, required
        :{directive} root.prop_c:
        :{typedirective} root.prop_c: number
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_description(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated with description."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                description: a resource representation
                properties:
                  created_at:
                    type: string
                    description: a resource creation time
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} created_at:
           a resource creation time
        :{typedirective} created_at: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_description_commonmark_default(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated with CommonMark description by default."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                description: a resource representation
                properties:
                  created_at:
                    type: string
                    description: a `resource` creation __time__
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} created_at:
           a ``resource`` creation **time**
        :{typedirective} created_at: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_description_commonmark(
    fakestate, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated with CommonMark description."""

    testrenderer = renderers.HttpdomainRenderer(fakestate, {"markup": "commonmark"})
    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                description: a resource representation
                properties:
                  created_at:
                    type: string
                    description: a `resource` creation __time__
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} created_at:
           a ``resource`` creation **time**
        :{typedirective} created_at: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_description_restructuredtext(
    fakestate, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated with reStructuredText description."""

    testrenderer = renderers.HttpdomainRenderer(
        fakestate, {"markup": "restructuredtext"}
    )
    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                description: a resource representation
                properties:
                  created_at:
                    type: string
                    description: a `resource` creation __time__
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} created_at:
           a `resource` creation __time__
        :{typedirective} created_at: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_any_of(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for anyOf."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  some_key:
                    anyOf:
                      - type: integer
                      - type: string
                """),
            req_or_res,
        )
    )
    assert f":{directive} some_key (anyOf alternative 1):" in markup
    assert f":{typedirective} some_key (anyOf alternative 1): integer" in markup
    assert f":{directive} some_key (anyOf alternative 2):" in markup
    assert f":{typedirective} some_key (anyOf alternative 2): string" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_one_of(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for oneOf."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  some_key:
                    oneOf:
                      - type: integer
                      - type: string
                """),
            req_or_res,
        )
    )
    assert f":{directive} some_key (oneOf alternative 1):" in markup
    assert f":{typedirective} some_key (oneOf alternative 1): integer" in markup
    assert f":{directive} some_key (oneOf alternative 2):" in markup
    assert f":{typedirective} some_key (oneOf alternative 2): string" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_all_of(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for allOf."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  person:
                    allOf:
                      - properties:
                          name:
                            properties:
                              first:
                                type: string
                          age:
                            type: integer
                      - properties:
                          name:
                            properties:
                              last:
                                type: string
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} person:
        :{typedirective} person: object
        :{directive} person.name:
        :{typedirective} person.name: object
        :{directive} person.name.first:
        :{typedirective} person.name.first: string
        :{directive} person.name.last:
        :{typedirective} person.name.last: string
        :{directive} person.age:
        :{typedirective} person.age: integer
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_all_of_logical_impossible(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for allOf that is logical impossible."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  some_key:
                    allOf:
                      - type: integer
                      - type: string
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} some_key:
        :{typedirective} some_key: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_any_of_shared_type(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for anyOf w/ shared 'type'."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  some_key:
                    type: string
                    anyOf:
                      - minLength: 3
                      - maxLength: 5
                """),
            req_or_res,
        )
    )
    assert f":{directive} some_key (anyOf alternative 1):" in markup
    assert f":{typedirective} some_key (anyOf alternative 1): string" in markup
    assert f":{directive} some_key (anyOf alternative 2):" in markup
    assert f":{typedirective} some_key (anyOf alternative 2): string" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_one_of_shared_type(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for oneOf w/ shared 'type'."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  some_key:
                    type: string
                    oneOf:
                      - minLength: 3
                      - maxLength: 5
                """),
            req_or_res,
        )
    )
    assert f":{directive} some_key (oneOf alternative 1):" in markup
    assert f":{typedirective} some_key (oneOf alternative 1): string" in markup
    assert f":{directive} some_key (oneOf alternative 2):" in markup
    assert f":{typedirective} some_key (oneOf alternative 2): string" in markup


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_all_of_shared_type(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for allOf w/ shared 'type'."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  some_key:
                    type: string
                    allOf:
                      - minLength: 3
                      - maxLength: 5
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} some_key:
        :{typedirective} some_key: string
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_not(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON *not*."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    not:
                      type: boolean
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_enum(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON enum."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    type: string
                    enum:
                      - foo
                      - bar
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        :{typedirective} root: string:enum
        """.rstrip()
    )


@pytest.mark.parametrize(
    ["req_or_res", "directive", "typedirective"],
    [
        pytest.param("req", "reqjson", "reqjsonobj", id="req"),
        pytest.param("res", "resjson", "resjsonobj", id="res"),
    ],
)
def test_render_json_schema_description_enum_wo_type(
    testrenderer, oas_fragment, req_or_res, directive, typedirective
):
    """JSON schema description is generated for JSON enum wo/ type."""

    markup = textify(
        testrenderer.render_json_schema_description(
            oas_fragment("""
                type: object
                properties:
                  root:
                    enum:
                      - foo
                      - bar
                """),
            req_or_res,
        )
    )
    assert markup == textwrap.dedent(
        f"""\
        :{directive} root:
        :{typedirective} root: enum
        """.rstrip()
    )


def test_render_root_array_item_alternatives(testrenderer, oas_fragment):
    schema = oas_fragment("""
        type: array
        items:
          type: object
          required: [id]
          properties:
            id: {type: integer}
          oneOf:
            - false
            - required: [name]
              properties:
                name: {type: string}
            - required: [url]
              properties:
                url: {type: string}
        """)
    markup = textify(testrenderer.render_json_schema_description(schema, "req"))
    first, second = markup.split("**oneOf alternative 3**")
    assert "**oneOf alternative 1**" not in markup
    assert first.startswith("\n**oneOf alternative 2**")
    assert ":reqjsonarrtype id: integer, required" in first
    assert ":reqjsonarrtype name: string, required" in first
    assert ":reqjsonarrtype id: integer, required" in second
    assert ":reqjsonarrtype url: string, required" in second
    assert "name:" not in second
    assert "url:" not in first


def test_render_nested_alternatives(testrenderer, oas_fragment):
    schema = oas_fragment("""
        type: object
        required: [value]
        properties:
          value:
            oneOf:
              - type: object
                required: [nested]
                properties:
                  nested:
                    anyOf:
                      - type: string
                      - type: integer
              - type: boolean
        """)
    markup = textify(testrenderer.render_json_schema_description(schema, "req"))
    assert ":reqjsonobj value (oneOf alternative 1): object, required" in markup
    assert ":reqjsonobj value (oneOf alternative 2): boolean, required" in markup
    for index, kind in enumerate(("string", "integer"), 1):
        assert (
            ":reqjsonobj value (oneOf alternative 1)."
            f"nested (anyOf alternative {index}): {kind}, required" in markup
        )
