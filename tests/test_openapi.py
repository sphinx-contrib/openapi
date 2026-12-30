"""
tests.test_openapi
------------------

Tests some stuff of ``sphinxcontrib.openapi`` module.

:copyright: (c) 2016, Ihor Kalnytskyi.
:license: BSD, see LICENSE for details.
"""

import html
import json
import os
import pathlib
import textwrap
import collections
from unittest import mock

import py
import pytest

from sphinxcontrib.openapi import __main__, renderers
from sphinxcontrib.openapi import openapi20
from sphinxcontrib.openapi import utils


class TestOpenApi2HttpDomain:
    def test_basic(self):
        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "paths": {
                        "/resources/{kind}": {
                            "get": {
                                "summary": "List Resources",
                                "description": "~ some useful description ~",
                                "parameters": [
                                    {
                                        "name": "kind",
                                        "in": "path",
                                        "type": "string",
                                        "description": "Kind of resource to list.",
                                    },
                                    {
                                        "name": "limit",
                                        "in": "query",
                                        "type": "integer",
                                        "description": "Show up to `limit` entries.",
                                    },
                                    {
                                        "name": "If-None-Match",
                                        "in": "header",
                                        "type": "string",
                                        "description": "Last known resource ETag.",
                                    },
                                ],
                                "responses": {
                                    "200": {
                                        "description": "An array of resources.",
                                        "headers": {
                                            "ETag": {
                                                "description": "Resource ETag.",
                                                "type": "string",
                                            },
                                        },
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources/{kind}
               :synopsis: List Resources

               **List Resources**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.
               :query integer limit:
                  Show up to `limit` entries.
               :status 200:
                  An array of resources.
               :reqheader If-None-Match:
                  Last known resource ETag.
               :resheader ETag:
                  Resource ETag.
        """).lstrip()
        )

    def test_groups(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"group": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "tags": [
                        {"name": "tags"},
                        {"name": "pets"},
                    ],
                    "paths": collections.OrderedDict(
                        [
                            (
                                "/",
                                {
                                    "get": {
                                        "summary": "Index",
                                        "description": "~ some useful description ~",
                                        "responses": {
                                            "200": {
                                                "description": "Index",
                                                "content": {
                                                    "application/json": {
                                                        "pets": "https://example.com/api/pets",
                                                        "tags": "https://example.com/api/tags",
                                                    }
                                                },
                                            },
                                        },
                                    },
                                },
                            ),
                            (
                                "/pets",
                                {
                                    "get": {
                                        "summary": "List Pets",
                                        "description": "~ some useful description ~",
                                        "responses": {
                                            "200": {
                                                "description": "Pets",
                                                "content": {
                                                    "application/json": [
                                                        {"example": '{"foo": "bar"}'},
                                                    ],
                                                },
                                            },
                                        },
                                        "tags": [
                                            "pets",
                                        ],
                                    },
                                },
                            ),
                            (
                                "/pets/{name}",
                                {
                                    "get": {
                                        "summary": "Show Pet",
                                        "description": "~ some useful description ~",
                                        "parameters": [
                                            {
                                                "name": "name",
                                                "in": "path",
                                                "type": "string",
                                                "description": "Name of pet.",
                                            },
                                        ],
                                        "responses": {
                                            "200": {
                                                "description": "A Pet",
                                                "content": {
                                                    "application/json": {
                                                        "example": '{"foo": "bar"}'
                                                    }
                                                },
                                            },
                                        },
                                        "tags": [
                                            "pets",
                                        ],
                                    },
                                },
                            ),
                            (
                                "/tags",
                                {
                                    "get": {
                                        "summary": "List Tags",
                                        "description": "~ some useful description ~",
                                        "responses": {
                                            "200": {
                                                "description": "Tags",
                                                "content": {
                                                    "application/json": [
                                                        {"example": '{"foo": "bar"}'},
                                                    ],
                                                },
                                            },
                                        },
                                        "tags": [
                                            "tags",
                                            "pets",
                                        ],
                                    },
                                },
                            ),
                        ]
                    ),
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            tags
            ====

            .. http:get:: /tags
               :synopsis: List Tags

               **List Tags**

               ~ some useful description ~

               :status 200:
                  Tags

            pets
            ====

            .. http:get:: /pets
               :synopsis: List Pets

               **List Pets**

               ~ some useful description ~

               :status 200:
                  Pets

            .. http:get:: /pets/{name}
               :synopsis: Show Pet

               **Show Pet**

               ~ some useful description ~

               :param string name:
                  Name of pet.
               :status 200:
                  A Pet

            default
            =======

            .. http:get:: /
               :synopsis: Index

               **Index**

               ~ some useful description ~

               :status 200:
                  Index
        """).lstrip()
        )

    def test_two_resources(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            }
        }
        spec["paths"]["/resource_b"] = {
            "post": {
                "description": "resource b",
                "responses": {
                    "404": {"description": "error"},
                },
            }
        }

        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(renderer.render_restructuredtext_markup(spec))
        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resource_a
               :synopsis: null

               resource a

               :status 200:
                  ok

            .. http:post:: /resource_b
               :synopsis: null

               resource b

               :status 404:
                  error
        """).lstrip()
        )

    def test_path_option(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            }
        }
        spec["paths"]["/resource_b"] = {
            "post": {
                "description": "resource b",
                "responses": {
                    "404": {"description": "error"},
                },
            }
        }

        renderer = renderers.HttpdomainOldRenderer(
            None,
            {
                "paths": [
                    "/resource_a",
                ]
            },
        )
        text = "\n".join(renderer.render_restructuredtext_markup(spec))
        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resource_a
               :synopsis: null

               resource a

               :status 200:
                  ok
        """).lstrip()
        )

    def test_include_option(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            }
        }
        spec["paths"]["/resource_b"] = {
            "post": {
                "description": "resource b",
                "responses": {
                    "404": {"description": "error"},
                },
            }
        }

        renderer = renderers.HttpdomainOldRenderer(
            None,
            {
                "include": [
                    "/resource",
                ]
            },
        )
        text = "\n".join(renderer.render_restructuredtext_markup(spec))
        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resource_a
               :synopsis: null

               resource a

               :status 200:
                  ok

            .. http:post:: /resource_b
               :synopsis: null

               resource b

               :status 404:
                  error
        """).lstrip()
        )

    def test_exclude_option(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            }
        }
        spec["paths"]["/resource_b"] = {
            "post": {
                "description": "resource b",
                "responses": {
                    "404": {"description": "error"},
                },
            }
        }

        renderer = renderers.HttpdomainOldRenderer(
            None,
            {
                "exclude": [
                    "/.*_a",
                ]
            },
        )
        text = "\n".join(renderer.render_restructuredtext_markup(spec))
        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /resource_b
               :synopsis: null

               resource b

               :status 404:
                  error
        """).lstrip()
        )

    def test_method_option(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            },
            "post": {
                "description": "resource a",
                "responses": {
                    "201": {"description": "ok"},
                },
            },
            "put": {
                "description": "resource a",
                "responses": {
                    "404": {"description": "error"},
                },
            },
        }

        renderer = renderers.HttpdomainOldRenderer(
            None,
            {
                "methods": ["post"],
                "paths": ["/resource_a"],
            },
        )
        text = "\n".join(renderer.render_restructuredtext_markup(spec))

        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /resource_a
               :synopsis: null

               resource a

               :status 201:
                  ok
        """).lstrip()
        )

    def test_root_parameters(self):
        spec = {"paths": {}}
        spec["paths"]["/resources/{name}"] = collections.OrderedDict()

        spec["paths"]["/resources/{name}"]["parameters"] = [
            {
                "name": "name",
                "in": "path",
                "type": "string",
                "description": "The name of the resource.",
            }
        ]
        spec["paths"]["/resources/{name}"]["get"] = {
            "summary": "Fetch a Resource",
            "description": "~ some useful description ~",
            "responses": {
                "200": {
                    "description": "The fetched resource.",
                },
            },
        }
        spec["paths"]["/resources/{name}"]["put"] = {
            "summary": "Modify a Resource",
            "description": "~ some useful description ~",
            "responses": {
                "200": {
                    "description": "The modified resource.",
                },
            },
        }

        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(renderer.render_restructuredtext_markup(spec))

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources/{name}
               :synopsis: Fetch a Resource

               **Fetch a Resource**

               ~ some useful description ~

               :param string name:
                  The name of the resource.
               :status 200:
                  The fetched resource.

            .. http:put:: /resources/{name}
               :synopsis: Modify a Resource

               **Modify a Resource**

               ~ some useful description ~

               :param string name:
                  The name of the resource.
               :status 200:
                  The modified resource.
        """).lstrip()
        )

    def test_path_invalid(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            }
        }
        spec["paths"]["/resource_b"] = {
            "post": {
                "description": "resource b",
                "responses": {
                    "404": {"description": "error"},
                },
            }
        }

        renderer = renderers.HttpdomainOldRenderer(
            None,
            {
                "paths": [
                    "/resource_a",
                    "/resource_invalid_name",
                ]
            },
        )

        with pytest.raises(ValueError) as exc:
            "\n".join(renderer.render_restructuredtext_markup(spec))

        assert str(exc.value) == (
            "One or more paths are not defined in the spec: /resource_invalid_name."
        )

    def test_unicode_is_allowed(self):
        spec = {
            "paths": {
                "/resource_a": {
                    "get": {
                        "description": "\u041f",
                        "responses": {"200": {"description": "ok"}},
                    }
                }
            }
        }

        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(renderer.render_restructuredtext_markup(spec))

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resource_a
               :synopsis: null

               \u041f

               :status 200:
                  ok
        """).lstrip()
        )

    def test_json_in_out(self):
        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "definitions": {
                        "CreateResourceSchema": {
                            "additionalProperties": False,
                            "properties": {
                                "string_field": {
                                    "type": "string",
                                    "description": "some input string",
                                },
                                "int_field": {
                                    "default": 1,
                                    "type": "integer",
                                },
                            },
                            "required": ["string_field"],
                            "title": "CreateResourceSchema",
                            "type": "object",
                        },
                        "ResourceSchema": {
                            "properties": {
                                "string_field": {
                                    "type": "string",
                                    "description": "some output string",
                                },
                                "int_field": {
                                    "type": "integer",
                                },
                            },
                            "required": ["string_field"],
                            "title": "ResourceSchema",
                            "type": "object",
                        },
                        "Error": {
                            "properties": {
                                "errors": {"type": "object"},
                                "message": {"type": "string"},
                            },
                            "required": ["message"],
                            "title": "Error",
                            "type": "object",
                        },
                    },
                    "paths": {
                        "/resources": {
                            "post": {
                                "description": "~ some useful description ~",
                                "parameters": [
                                    {
                                        "in": "body",
                                        "name": "CreateResourceSchema",
                                        "required": True,
                                        "schema": {
                                            "$ref": "#/definitions/CreateResourceSchema"
                                        },
                                    },
                                ],
                                "responses": {
                                    "201": {
                                        "description": "~ some useful description ~",
                                        "schema": {
                                            "$ref": "#/definitions/ResourceSchema"
                                        },
                                    },
                                    "default": {
                                        "description": "~ some useful description ~",
                                        "schema": {"$ref": "#/definitions/Error"},
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )

        text2 = textwrap.dedent("""
            .. http:post:: /resources
               :synopsis: null

               ~ some useful description ~


               :<json integer int_field:
               :<json string string_field: some input string (required)

               :status 201:
                  ~ some useful description ~
               :response default:
                  ~ some useful description ~

               :>json integer int_field:
               :>json string string_field: some output string (required)

        """).lstrip()
        assert text == text2


@pytest.mark.parametrize("version", ["3.0.3", "3.1.0"])
@pytest.mark.parametrize("as_array", [False, True])
def test_read_only_request_example(version, as_array):
    schema = {
        "type": "object",
        "properties": {"id": {"type": "integer", "readOnly": True}},
    }
    if as_array:
        schema = {"type": "array", "items": schema}
    content = {"application/json": {"schema": schema}}
    operation = {
        "summary": "Create",
        "requestBody": {"content": content},
        "responses": {"200": {"description": "OK", "content": content}},
    }
    spec = {"openapi": version, "paths": {"/items": {"post": operation}}}
    renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
    text = "\n".join(renderer.render_restructuredtext_markup(spec))
    request, response = text.split("HTTP/1.1 200 OK")
    assert '"id"' not in request
    assert "{}" in request
    assert '"id"' in response


class TestOpenApi3HttpDomain:
    def test_basic(self):
        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources/{kind}": {
                            "get": {
                                "summary": "List Resources",
                                "description": "~ some useful description ~",
                                "parameters": [
                                    {
                                        "name": "kind",
                                        "in": "path",
                                        "schema": {"type": "string"},
                                        "description": "Kind of resource to list.",
                                    },
                                    {
                                        "name": "limit",
                                        "in": "query",
                                        "schema": {"type": "integer"},
                                        "description": "Show up to `limit` entries.",
                                    },
                                    {
                                        "name": "If-None-Match",
                                        "in": "header",
                                        "schema": {"type": "string"},
                                        "description": "Last known resource ETag.",
                                    },
                                ],
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "example": '{"foo2": "bar2"}'
                                        }
                                    }
                                },
                                "responses": {
                                    "200": {
                                        "description": "An array of resources.",
                                        "content": {
                                            "application/json": {
                                                "example": '{"foo": "bar"}'
                                            }
                                        },
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources/{kind}
               :synopsis: List Resources

               **List Resources**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.
               :query integer limit:
                  Show up to `limit` entries.
               :status 200:
                  An array of resources.
               :reqheader If-None-Match:
                  Last known resource ETag.
        """).lstrip()
        )

    def test_request_body(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"request": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/things": {
                            "post": {
                                "summary": "Create Thing",
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "type": "object",
                                                "properties": {
                                                    "name": {"type": "string"},
                                                },
                                            },
                                        },
                                    },
                                },
                                "responses": {
                                    "200": {
                                        "description": "A thing created.",
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /things
               :synopsis: Create Thing

               **Create Thing**

               **Request body:**

               .. sourcecode:: json

                  {
                    "name":{
                      "type":"string"
                    }
                  }

               :status 200:
                  A thing created.
        """).lstrip()
        )

    def test_rfc7807(self):
        # Fix order to have a reliable test
        pb_example = collections.OrderedDict()
        pb_example["type"] = "string"
        pb_example["title"] = "string"
        pb_example["status"] = 1
        pb_example["detail"] = "string"
        pb_example["instance"] = "string"
        renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/problem": {
                            "post": {
                                "summary": "Problem",
                                "description": "~ some useful description ~",
                                "requestBody": {
                                    "content": {
                                        "application/problem+json": {
                                            "example": pb_example
                                        }
                                    }
                                },
                                "responses": {
                                    "200": {
                                        "description": "An array of resources.",
                                        "content": {
                                            "application/json": {
                                                "example": '{"foo": "bar"}'
                                            }
                                        },
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /problem
               :synopsis: Problem

               **Problem**

               ~ some useful description ~


               **Example request:**

               .. sourcecode:: http

                  POST /problem HTTP/1.1
                  Host: example.com
                  Content-Type: application/problem+json

                  {
                      "type": "string",
                      "title": "string",
                      "status": 1,
                      "detail": "string",
                      "instance": "string"
                  }

               :status 200:
                  An array of resources.

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     {"foo": "bar"}

        """).lstrip()
        )

    def test_groups(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"group": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "tags": [
                        {"name": "tags"},
                        {"name": "pets"},
                    ],
                    "paths": collections.OrderedDict(
                        [
                            (
                                "/",
                                {
                                    "get": {
                                        "summary": "Index",
                                        "description": "~ some useful description ~",
                                        "responses": {
                                            "200": {
                                                "description": "Index",
                                                "content": {
                                                    "application/json": {
                                                        "pets": "https://example.com/api/pets",
                                                        "tags": "https://example.com/api/tags",
                                                    }
                                                },
                                            },
                                        },
                                    },
                                },
                            ),
                            (
                                "/pets",
                                {
                                    "get": {
                                        "summary": "List Pets",
                                        "description": "~ some useful description ~",
                                        "responses": {
                                            "200": {
                                                "description": "Pets",
                                                "content": {
                                                    "application/json": [
                                                        {"example": '{"foo": "bar"}'},
                                                    ],
                                                },
                                            },
                                        },
                                        "tags": [
                                            "pets",
                                        ],
                                    },
                                },
                            ),
                            (
                                "/pets/{name}",
                                {
                                    "get": {
                                        "summary": "Show Pet",
                                        "description": "~ some useful description ~",
                                        "parameters": [
                                            {
                                                "name": "name",
                                                "in": "path",
                                                "schema": {"type": "string"},
                                                "description": "Name of pet.",
                                            },
                                        ],
                                        "responses": {
                                            "200": {
                                                "description": "A Pet",
                                                "content": {
                                                    "application/json": {
                                                        "example": '{"foo": "bar"}'
                                                    }
                                                },
                                            },
                                        },
                                        "tags": [
                                            "pets",
                                        ],
                                    },
                                },
                            ),
                            (
                                "/tags",
                                {
                                    "get": {
                                        "summary": "List Tags",
                                        "description": "~ some useful description ~",
                                        "responses": {
                                            "200": {
                                                "description": "Tags",
                                                "content": {
                                                    "application/json": [
                                                        {"example": '{"foo": "bar"}'},
                                                    ],
                                                },
                                            },
                                        },
                                        "tags": [
                                            "tags",
                                            "pets",
                                        ],
                                    },
                                },
                            ),
                        ]
                    ),
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            tags
            ====

            .. http:get:: /tags
               :synopsis: List Tags

               **List Tags**

               ~ some useful description ~

               :status 200:
                  Tags

            pets
            ====

            .. http:get:: /pets
               :synopsis: List Pets

               **List Pets**

               ~ some useful description ~

               :status 200:
                  Pets

            .. http:get:: /pets/{name}
               :synopsis: Show Pet

               **Show Pet**

               ~ some useful description ~

               :param string name:
                  Name of pet.
               :status 200:
                  A Pet

            default
            =======

            .. http:get:: /
               :synopsis: Index

               **Index**

               ~ some useful description ~

               :status 200:
                  Index
        """).lstrip()
        )

    def test_parameter_schema_without_type(self):
        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources/{kind}": {
                            "get": {
                                "summary": "List Resources",
                                "parameters": [
                                    {
                                        "name": "kind",
                                        "in": "path",
                                        "required": True,
                                        "schema": {"enum": ["a", "b"]},
                                    },
                                    {
                                        "name": "status",
                                        "in": "query",
                                        "schema": {"enum": ["PENDING", "TRUSTED"]},
                                    },
                                ],
                                "responses": {"200": {"description": "ok"}},
                            },
                        },
                    },
                }
            )
        )
        assert ":param kind:" in text
        assert ":query status:" in text

    def test_required_parameters(self):
        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources/{kind}": {
                            "get": {
                                "summary": "List Resources",
                                "description": "~ some useful description ~",
                                "parameters": [
                                    {
                                        "name": "kind",
                                        "in": "path",
                                        "schema": {"type": "string"},
                                        "description": "Kind of resource to list.",
                                    },
                                    {
                                        "name": "limit",
                                        "in": "query",
                                        "required": True,
                                        "schema": {"type": "integer"},
                                        "description": "Show up to `limit` entries.",
                                    },
                                    {
                                        "name": "If-None-Match",
                                        "in": "header",
                                        "required": True,
                                        "schema": {"type": "string"},
                                        "description": "Last known resource ETag.",
                                    },
                                ],
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "example": '{"foo2": "bar2"}'
                                        }
                                    }
                                },
                                "responses": {
                                    "200": {
                                        "description": "An array of resources.",
                                        "content": {
                                            "application/json": {
                                                "example": '{"foo": "bar"}'
                                            }
                                        },
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources/{kind}
               :synopsis: List Resources

               **List Resources**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.
               :query integer limit:
                  Show up to `limit` entries.
                  (Required)
               :status 200:
                  An array of resources.
               :reqheader If-None-Match:
                  Last known resource ETag.
                  (Required)
        """).lstrip()
        )

    def test_example_generation(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": collections.OrderedDict(
                        [
                            (
                                "/resources/",
                                collections.OrderedDict(
                                    [
                                        (
                                            "get",
                                            {
                                                "summary": "List Resources",
                                                "description": "~ some useful description ~",
                                                "parameters": [
                                                    {
                                                        "name": "kind",
                                                        "in": "path",
                                                        "schema": {"type": "string"},
                                                        "description": "Kind of resource to list.",
                                                    },
                                                    {
                                                        "name": "limit",
                                                        "in": "query",
                                                        "required": True,
                                                        "schema": {"type": "integer"},
                                                        "description": "Show up to `limit` entries.",
                                                    },
                                                    {
                                                        "name": "If-None-Match",
                                                        "in": "header",
                                                        "schema": {"type": "string"},
                                                        "description": "Last known resource ETag.",
                                                    },
                                                ],
                                                "responses": {
                                                    "200": {
                                                        "description": "An array of resources.",
                                                        "content": {
                                                            "application/json": {
                                                                "schema": {
                                                                    "type": "array",
                                                                    "items": {
                                                                        "$ref": "#/components/schemas/Resource",
                                                                    },
                                                                },
                                                            }
                                                        },
                                                    },
                                                },
                                            },
                                        ),
                                        (
                                            "post",
                                            {
                                                "summary": "Create Resource",
                                                "description": "~ some useful description ~",
                                                "parameters": [],
                                                "requestBody": {
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "$ref": "#/components/schemas/Resource",
                                                            },
                                                        }
                                                    }
                                                },
                                                "responses": {
                                                    "200": {
                                                        "description": "The created resource.",
                                                        "content": {
                                                            "application/json": {
                                                                "schema": {
                                                                    "$ref": "#/components/schemas/Resource",
                                                                },
                                                            }
                                                        },
                                                    },
                                                },
                                            },
                                        ),
                                    ]
                                ),
                            ),
                            (
                                "/resources/{kind}",
                                collections.OrderedDict(
                                    [
                                        (
                                            "get",
                                            {
                                                "summary": "Show Resource",
                                                "description": "~ some useful description ~",
                                                "parameters": [
                                                    {
                                                        "name": "kind",
                                                        "in": "path",
                                                        "schema": {"type": "string"},
                                                        "description": "Kind of resource to list.",
                                                    },
                                                ],
                                                "responses": {
                                                    "200": {
                                                        "description": "The created resource.",
                                                        "content": {
                                                            "application/json": {
                                                                "schema": {
                                                                    "$ref": "#/components/schemas/Resource",
                                                                },
                                                            }
                                                        },
                                                    },
                                                },
                                            },
                                        ),
                                        (
                                            "patch",
                                            {
                                                "summary": "Update Resource (partial)",
                                                "description": "~ some useful description ~",
                                                "parameters": [
                                                    {
                                                        "name": "kind",
                                                        "in": "path",
                                                        "schema": {"type": "string"},
                                                        "description": "Kind of resource to list.",
                                                    },
                                                ],
                                                "requestBody": {
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "$ref": "#/components/schemas/Resource",
                                                            },
                                                        }
                                                    }
                                                },
                                                "responses": {
                                                    "200": {
                                                        "description": "The created resource.",
                                                        "content": {
                                                            "application/json": {
                                                                "schema": {
                                                                    "$ref": "#/components/schemas/Resource",
                                                                },
                                                            }
                                                        },
                                                    },
                                                },
                                            },
                                        ),
                                    ]
                                ),
                            ),
                        ]
                    ),
                    "components": {
                        "schemas": {
                            "Resource": {
                                "type": "object",
                                "properties": collections.OrderedDict(
                                    [
                                        (
                                            "kind",
                                            {
                                                "title": "Kind",
                                                "type": "string",
                                                "readOnly": True,
                                            },
                                        ),
                                        (
                                            "description",
                                            {
                                                "title": "Description",
                                                "type": "string",
                                            },
                                        ),
                                        (
                                            "data",
                                            {
                                                "title": "Data",
                                                "type": "string",
                                                "format": "byte",
                                            },
                                        ),
                                    ]
                                ),
                            },
                        },
                    },
                }
            )
        )

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources/
               :synopsis: List Resources

               **List Resources**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.
               :query integer limit:
                  Show up to `limit` entries.
                  (Required)

               **Example request:**

               .. sourcecode:: http

                  GET /resources/?limit=1 HTTP/1.1
                  Host: example.com

               :status 200:
                  An array of resources.

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     [
                         {
                             "kind": "string",
                             "description": "string",
                             "data": "c3RyaW5n"
                         }
                     ]

               :reqheader If-None-Match:
                  Last known resource ETag.

            .. http:post:: /resources/
               :synopsis: Create Resource

               **Create Resource**

               ~ some useful description ~


               **Example request:**

               .. sourcecode:: http

                  POST /resources/ HTTP/1.1
                  Host: example.com
                  Content-Type: application/json

                  {
                      "description": "string",
                      "data": "c3RyaW5n"
                  }

               :status 200:
                  The created resource.

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     {
                         "kind": "string",
                         "description": "string",
                         "data": "c3RyaW5n"
                     }


            .. http:get:: /resources/{kind}
               :synopsis: Show Resource

               **Show Resource**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.

               **Example request:**

               .. sourcecode:: http

                  GET /resources/{kind} HTTP/1.1
                  Host: example.com

               :status 200:
                  The created resource.

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     {
                         "kind": "string",
                         "description": "string",
                         "data": "c3RyaW5n"
                     }


            .. http:patch:: /resources/{kind}
               :synopsis: Update Resource (partial)

               **Update Resource (partial)**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.

               **Example request:**

               .. sourcecode:: http

                  PATCH /resources/{kind} HTTP/1.1
                  Host: example.com
                  Content-Type: application/json

                  {
                      "description": "string",
                      "data": "c3RyaW5n"
                  }

               :status 200:
                  The created resource.

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     {
                         "kind": "string",
                         "description": "string",
                         "data": "c3RyaW5n"
                     }

        """).lstrip()
        )

    def test_get_example_with_explode(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": collections.OrderedDict(
                        [
                            (
                                "/resources/",
                                collections.OrderedDict(
                                    [
                                        (
                                            "get",
                                            {
                                                "summary": "List Resources",
                                                "description": "~ some useful description ~",
                                                "parameters": [
                                                    {
                                                        "name": "params",
                                                        "in": "query",
                                                        "required": True,
                                                        "schema": {
                                                            "type": "array",
                                                            "items": {"type": "string"},
                                                        },
                                                        "style": "form",
                                                        "explode": True,
                                                        "example": [
                                                            "p1",
                                                            "p2",
                                                        ],
                                                        "description": "List with explode set to True",
                                                    },
                                                    {
                                                        "name": "values",
                                                        "in": "query",
                                                        "required": True,
                                                        "schema": {
                                                            "type": "object",
                                                            "additionalProperties": True,
                                                        },
                                                        "style": "form",
                                                        "explode": True,
                                                        "example": collections.OrderedDict(
                                                            [
                                                                ("v1", "V1"),
                                                                ("v2", "V2"),
                                                            ]
                                                        ),
                                                        "description": "Dict with explode set to True",
                                                    },
                                                ],
                                                "responses": {
                                                    "200": {"description": "OK"},
                                                },
                                            },
                                        ),
                                    ]
                                ),
                            ),
                        ]
                    ),
                }
            )
        )

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources/
               :synopsis: List Resources

               **List Resources**

               ~ some useful description ~

               :query array params:
                  List with explode set to True
                  (Required)
               :query object values:
                  Dict with explode set to True
                  (Required)

               **Example request:**

               .. sourcecode:: http

                  GET /resources/?params=p1&params=p2&v1=V1&v2=V2 HTTP/1.1
                  Host: example.com

               :status 200:
                  OK
        """).lstrip()
        )

    def test_callback(self):
        renderer = renderers.HttpdomainOldRenderer(None, {})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources/{kind}": {
                            "post": {
                                "summary": "List Resources",
                                "description": "~ some useful description ~",
                                "parameters": [
                                    {
                                        "name": "kind",
                                        "in": "path",
                                        "schema": {"type": "string"},
                                        "description": "Kind of resource to list.",
                                    },
                                    {
                                        "name": "callback",
                                        "in": "query",
                                        "description": "the callback address",
                                        "required": False,
                                        "schema": {"type": "string", "format": "uri"},
                                        "example": "http://client.com/callback",
                                    },
                                ],
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "example": '{"foo2": "bar2"}'
                                        }
                                    }
                                },
                                "responses": {
                                    "202": {
                                        "description": "Something",
                                        "content": {
                                            "application/json": {
                                                "example": '{"foo": "bar"}'
                                            }
                                        },
                                    },
                                },
                                "callbacks": {
                                    "callback": {
                                        "${request.query.callback}": {
                                            "post": {
                                                "summary": "Response callback",
                                                "operationId": "sampleCB",
                                                "requestBody": {
                                                    "required": True,
                                                    "description": "Result",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "required": ["status"],
                                                                "properties": {
                                                                    "status": {
                                                                        "type": "string",
                                                                        "enum": [
                                                                            "OK",
                                                                            "ERROR",
                                                                        ],
                                                                    }
                                                                },
                                                            }
                                                        }
                                                    },
                                                },
                                                "responses": {
                                                    "200": {"description": "Success"}
                                                },
                                            }
                                        }
                                    }
                                },
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /resources/{kind}
               :synopsis: List Resources

               **List Resources**

               ~ some useful description ~

               :param string kind:
                  Kind of resource to list.
               :query string callback:
                  the callback address
               :status 202:
                  Something

               .. admonition:: Callback: callback

                  .. http:post:: ${request.query.callback}
                     :synopsis: Response callback

                     **Response callback**

                     :status 200:
                        Success

        """).lstrip()
        )

    def test_string_example(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources": {
                            "get": {
                                "summary": "Get resources",
                                "responses": {
                                    "200": {
                                        "description": "Something",
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "type": "string",
                                                    "example": '"A sample"',
                                                }
                                            }
                                        },
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources
               :synopsis: Get resources

               **Get resources**


               **Example request:**

               .. sourcecode:: http

                  GET /resources HTTP/1.1
                  Host: example.com

               :status 200:
                  Something

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     "A sample"

        """).lstrip()
        )

    def test_ref_example(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources": {
                            "get": {
                                "summary": "Get resources",
                                "responses": {
                                    "200": {
                                        "description": "Something",
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "$ref": "#/components/schemas/Data",
                                                }
                                            }
                                        },
                                    },
                                },
                            },
                        },
                    },
                    "components": {
                        "schemas": {
                            "Data": {
                                "type": "object",
                                "additionalProperties": True,
                                "example": {
                                    "prop1": "Sample 1",
                                },
                            }
                        }
                    },
                }
            )
        )

        assert (
            text
            == textwrap.dedent("""
            .. http:get:: /resources
               :synopsis: Get resources

               **Get resources**


               **Example request:**

               .. sourcecode:: http

                  GET /resources HTTP/1.1
                  Host: example.com

               :status 200:
                  Something

                  **Example response:**

                  .. sourcecode:: http

                     HTTP/1.1 200 OK
                     Content-Type: application/json

                     {
                         "prop1": "Sample 1"
                     }

        """).lstrip()
        )

    def test_method_option(self):
        spec = collections.defaultdict(collections.OrderedDict)
        spec["paths"]["/resource_a"] = {
            "get": {
                "description": "resource a",
                "responses": {
                    "200": {"description": "ok"},
                },
            },
            "post": {
                "description": "resource a",
                "responses": {
                    "201": {"description": "ok"},
                },
            },
            "put": {
                "description": "resource a",
                "responses": {
                    "404": {"description": "error"},
                },
            },
        }

        renderer = renderers.HttpdomainOldRenderer(
            None,
            {
                "methods": ["post"],
                "paths": ["/resource_a"],
            },
        )
        text = "\n".join(renderer.render_restructuredtext_markup(spec))

        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /resource_a
               :synopsis: null

               resource a

               :status 201:
                  ok
        """).lstrip()
        )

    def test_request_body_non_object(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"request": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/things": {
                            "post": {
                                "summary": "Create Thing",
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "schema": {"type": "string"},
                                        },
                                    },
                                },
                                "responses": {
                                    "200": {
                                        "description": "A thing created.",
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )
        assert "   **Request body:**" in text
        assert '"type":"string"' in text


class TestOpenApi31HttpDomain:
    def test_request_body(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"request": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.1.0",
                    "paths": {
                        "/things": {
                            "post": {
                                "summary": "Create Thing",
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "type": "object",
                                                "properties": {
                                                    "name": {"type": "string"},
                                                },
                                            },
                                        },
                                    },
                                },
                                "responses": {
                                    "200": {
                                        "description": "A thing created.",
                                    },
                                },
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /things
               :synopsis: Create Thing

               **Create Thing**

               **Request body:**

               .. sourcecode:: json

                  {
                    "name":{
                      "type":"string"
                    }
                  }

               :status 200:
                  A thing created.
        """).lstrip()
        )


def test_rebuild_after_spec_change(tmp_path, run_sphinx):
    """Rebuilding in the same process should pick up changes to the spec."""
    spec = tmp_path / "src" / "spec.yaml"
    original = (
        "openapi: 3.0.0\npaths:\n  /items:\n    get:\n      summary: List items\n"
        "      responses:\n        '200': {description: OK}\n"
    )
    spec.write_text(original, encoding="utf-8")
    app = run_sphinx("spec.yaml", return_app=True, warningiserror=True)
    assert "List items" in app.env.get_doctree("index").astext()

    spec.write_text(original.replace("List items", "Show items"), encoding="utf-8")
    # Make the dependency newer than the last build even on coarse filesystems.
    modified = spec.stat().st_mtime + 2
    os.utime(spec, (modified, modified))
    app = run_sphinx("spec.yaml", return_app=True, warningiserror=True)
    result = app.env.get_doctree("index").astext()
    assert "Show items" in result
    assert "List items" not in result


@pytest.mark.parametrize("entrypoint", ["directive", "cli-stdout", "cli-file"])
def test_relative_ref_in_spec_directory(
    tmp_path, run_sphinx, monkeypatch, capsys, entrypoint
):
    """Resolve references beside the spec even when its path contains a '#'."""
    folder = tmp_path / "src" / "api #1"
    folder.mkdir()
    (folder / "spec.yaml").write_text(
        "openapi: 3.0.0\npaths:\n  /items:\n    $ref: items.yaml\n", encoding="utf-8"
    )
    (folder / "items.yaml").write_text(
        "get:\n  summary: List items\n  responses:\n    '200': {description: OK}\n",
        encoding="utf-8",
    )

    if entrypoint == "directive":
        app = run_sphinx("api #1/spec.yaml", return_app=True, warningiserror=True)
        result = app.env.get_doctree("index").astext()
    else:
        monkeypatch.chdir(tmp_path / "src")
        output = tmp_path / "output.rst"
        to_file = entrypoint == "cli-file"
        if to_file:
            output.write_text("old output\n", encoding="utf-8")
        monkeypatch.setattr(
            "sys.argv",
            [
                "oas2rst",
                "-i",
                "api #1/spec.yaml",
                "-o",
                str(output) if to_file else "-",
            ],
        )
        __main__.main()
        if to_file:
            result = output.read_text(encoding="utf-8")
            assert "old output" not in result
        else:
            result = capsys.readouterr().out
        assert ".. http:get:: /items\n" in result

    assert "List items" in result


class TestResolveRefs:
    def test_ref_resolving(self):
        data = {
            "foo": {
                "a": 13,
                "b": {
                    "c": True,
                },
            },
            "bar": {"$ref": "#/foo/b"},
            "baz": [
                {"$ref": "#/foo/a"},
                {"$ref": "#/foo/b"},
                "batman",
            ],
        }

        assert utils._resolve_refs("", data) == {
            "foo": {
                "a": 13,
                "b": {
                    "c": True,
                },
            },
            "bar": {
                "c": True,
            },
            "baz": [
                13,
                {"c": True},
                "batman",
            ],
        }

    def test_relative_ref_resolving_on_fs(self):
        baseuri = pathlib.Path(__file__).absolute().as_uri()

        data = {
            "bar": {
                "$ref": "testdata/foo.json#/foo/b",
            },
            # check also JSON to YAML references:
            "baz": {
                "$ref": "testdata/foo.yaml#/foo",
            },
        }

        # import pdb
        # pdb.set_trace()
        assert utils._resolve_refs(baseuri, data) == {
            "bar": {
                "c": True,
            },
            "baz": {
                "a": 17,
                "b": 13,
            },
        }

    @mock.patch("requests.get")
    def test_relative_ref_resolving_remote(self, mock_get):
        baseuri = os.path.abspath(__file__)
        with open(
            os.path.join(os.path.dirname(baseuri), "testdata", "foo.json"),
            encoding="utf-8",
        ) as file:
            json_content = json.loads(file.read())
        with open(
            os.path.join(os.path.dirname(baseuri), "testdata", "foo.yaml"), "rb"
        ) as file:
            yaml_content = file.read()

        def get_side_effect(path):
            if path.endswith(".json"):
                return mock.Mock(json=mock.Mock(return_value=json_content))
            return mock.Mock(
                content=yaml_content, read=mock.Mock(side_effect=Exception)
            )

        mock_get.side_effect = get_side_effect

        data = {
            "bar": {
                "$ref": "testdata/foo.json#/foo/b",
            },
            # check also JSON to YAML references:
            "baz": {
                "$ref": "testdata/foo.yaml#/foo",
            },
        }
        assert utils._resolve_refs("https://some/remote/file", data) == {
            "bar": {
                "c": True,
            },
            "baz": {
                "a": 17,
                "b": 13,
            },
        }

    def test_noproperties(self):
        renderer = renderers.HttpdomainOldRenderer(None, {"examples": True})
        text = "\n".join(
            renderer.render_restructuredtext_markup(
                {
                    "openapi": "3.0.0",
                    "paths": {
                        "/resources": {
                            "post": {
                                "summary": "Create Resources",
                                "description": "~ some useful description ~",
                                "requestBody": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "$ref": "#/components/schemas/Resource",
                                            }
                                        }
                                    }
                                },
                                "responses": {
                                    "200": {
                                        "description": "Something",
                                    },
                                },
                            },
                        },
                    },
                    "components": {
                        "schemas": {
                            "Resource": {
                                "type": "object",
                                "additionalProperties": True,
                            },
                        },
                    },
                }
            )
        )
        assert (
            text
            == textwrap.dedent("""
            .. http:post:: /resources
               :synopsis: Create Resources

               **Create Resources**

               ~ some useful description ~


               **Example request:**

               .. sourcecode:: http

                  POST /resources HTTP/1.1
                  Host: example.com
                  Content-Type: application/json

                  {}

               :status 200:
                  Something
        """).lstrip()
        )


def test_openapi2_examples(tmpdir, run_sphinx):
    spec = os.path.join(
        os.path.abspath(os.path.dirname(__file__)),
        "examples",
        "v2.0",
        "json",
        "uber.json",
    )
    py.path.local(spec).copy(tmpdir.join("src", "test-spec.yml"))

    with pytest.raises(ValueError) as excinfo:
        run_sphinx("test-spec.yml", options={"examples": True})

    assert str(excinfo.value) == (
        "Rendering examples is not supported for OpenAPI v2.x specs."
    )


@pytest.mark.parametrize("render_examples", [False, True])
def test_openapi3_examples(tmpdir, run_sphinx, render_examples):
    spec = os.path.join(
        os.path.abspath(os.path.dirname(__file__)), "examples", "v3.0", "petstore.yaml"
    )
    py.path.local(spec).copy(tmpdir.join("src", "test-spec.yml"))
    run_sphinx("test-spec.yml", options={"examples": render_examples})

    rendered_html = tmpdir.join("out", "index.html").read_text("utf-8")

    assert ("<strong>Example response:</strong>" in rendered_html) == render_examples


@pytest.mark.parametrize("renderer", ["httpdomain:old", "httpdomain"])
@pytest.mark.parametrize("external", [False, True])
def test_openapi3_timestamp_examples(tmp_path, run_sphinx, renderer, external):
    src = tmp_path / "src"
    schema = textwrap.dedent("""\
        type: object
        properties:
          timestamp:
            type: string
            format: date-time
          date:
            type: string
            format: date
        example:
          timestamp: 2000-01-23T04:56:07.000+00:00
          date: 2000-01-23
        """)
    spec = textwrap.dedent("""\
        openapi: 3.0.1
        info:
          title: Timestamp examples
          version: 1.0.0
        paths:
          /test:
            get:
              responses:
                "200":
                  description: Successful operation
                  content:
                    application/json:
                      schema:
                        $ref: '%s'
        """)
    if external:
        (src / "response.yaml").write_text(schema, encoding="utf-8")
        spec = spec % "response.yaml"
    else:
        spec = (spec % "#/components/schemas/TestResponse") + (
            "components:\n  schemas:\n    TestResponse:\n"
            + textwrap.indent(schema, "      ")
        )
    (src / "test-spec.yaml").write_text(spec, encoding="utf-8")

    options = {"examples": True} if renderer == "httpdomain:old" else {}
    run_sphinx("test-spec.yaml", options=options, renderer=renderer)

    rendered_html = html.unescape(
        (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    )
    assert '"2000-01-23T04:56:07.000+00:00"' in rendered_html
    assert '"2000-01-23"' in rendered_html


@pytest.mark.parametrize("version", ["v2.0", "v3.0"])
@pytest.mark.parametrize("render_examples", [False, True])
def test_openapi_examples_compatibility(
    tmpdir, run_sphinx, get_testspec, version, render_examples
):
    """The new renderer honors legacy example flags in real directives."""
    spec = get_testspec(version, "petstore.yaml", resolve_refs=False)
    tmpdir.join("src", "test-spec.json").write_text(json.dumps(spec), encoding="utf-8")
    run_sphinx(
        "test-spec.json",
        options={"examples": render_examples},
        renderer="httpdomain",
    )

    rendered_html = tmpdir.join("out", "index.html").read_text("utf-8")
    assert ("highlight-http" in rendered_html) == render_examples
    # Schema descriptions remain available when examples are disabled.
    assert "Response JSON Array" in rendered_html


@pytest.mark.parametrize("renderer", ["httpdomain", "httpdomain:old"])
@pytest.mark.parametrize("version", ["3.0.3", "3.1.0"])
def test_openapi_response_code_ranges(tmpdir, run_sphinx, renderer, version):
    tmpdir.join("src", "test-spec.yaml").write_text(
        textwrap.dedent(f"""\
            openapi: {version}
            info:
              title: Status codes
              version: "1.0"
            paths:
              /test:
                get:
                  responses:
                    '200':
                      description: A successful response.
                    '4XX':
                      description: A client error.
                    default:
                      description: A fallback response.
            """),
        encoding="utf-8",
    )

    warnings = run_sphinx("test-spec.yaml", renderer=renderer)
    assert "HTTP status code must be an integer" not in warnings
    rendered_html = tmpdir.join("out", "index.html").read_text("utf-8")
    assert "4XX" in rendered_html
    assert "default" in rendered_html
    assert "A client error." in rendered_html
    assert "A fallback response." in rendered_html


def test_swagger_default_response():
    spec = {
        "swagger": "2.0",
        "paths": {
            "/test": {
                "get": {
                    "responses": {
                        200: {"description": "A successful response."},
                        "default": {"description": "A fallback response."},
                    }
                }
            }
        },
    }
    renderer = renderers.HttpdomainOldRenderer(None, {})
    markup = "\n".join(renderer.render_restructuredtext_markup(spec))
    assert ":status 200:" in markup
    assert ":response default:" in markup


class TestConvertJsonSchema:
    schema = {
        "type": "object",
        "required": ["name", "surprise"],
        "properties": {
            "name": {"type": "string", "description": "The name of user"},
            "alias": {
                "type": "array",
                "items": {"type": "string"},
                "description": "The list of user alias",
            },
            "id": {
                "type": "integer",
                "description": "the id of user",
                "readOnly": True,
            },
            "surprise": {"type": "string"},
            "secret": {"type": "string", "readOnly": True},
        },
    }

    result = list(openapi20.convert_json_schema(schema))

    def test_required_field_with_description(self):
        assert ":<json string name: The name of user (required)" in self.result

    def test_required_field_without_description(self):
        assert ":<json string surprise: (required)" in self.result

    def test_array_field(self):
        assert ":<json string alias[]:" in self.result

    def test_read_only_field_with_description(self):
        assert ":<json integer id: the id of user (read only)" in self.result

    def test_read_only_field_without_description(self):
        assert ":<json string secret: (read only)" in self.result

    def test_nested_schema(self):
        schema = {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string", "description": "The name of user"},
                "friends": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "readOnly": True},
                            "age": {"type": "integer"},
                        },
                    },
                    "description": "The list of user alias",
                },
                "id": {
                    "type": "integer",
                    "description": "the id of user",
                    "readOnly": True,
                },
                "car": {
                    "type": "object",
                    "properties": {
                        "provider": {"type": "string"},
                        "date": {"type": "string", "description": "The car of user"},
                    },
                },
                "meta": {
                    "type": "object",
                    "description": "free form metadata",
                },
            },
        }

        result = "\n".join(openapi20.convert_json_schema(schema))

        expected = textwrap.dedent(
            """
            :<json string car.date: The car of user
            :<json string car.provider:
            :<json integer friends[].age:
            :<json string friends[].name: (read only)
            :<json integer id: the id of user (read only)
            :<json object meta: free form metadata
            :<json string name: The name of user (required)""".strip("\n")
        )

        assert result == expected
