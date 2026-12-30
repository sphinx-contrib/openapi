"""OpenAPI spec renderer."""

import collections
import collections.abc
import copy
import functools
import http.client
import json
import re
from urllib.parse import urlencode

import deepmerge
import docutils.parsers.rst.directives as directives
import requests
import sphinx.util.logging as logging
import sphinx_mdinclude

from sphinxcontrib.openapi import _lib2to3 as lib2to3, utils
from sphinxcontrib.openapi.renderers import abc
from sphinxcontrib.openapi.schema_utils import NoExampleError, example_from_schema

CaseInsensitiveDict = requests.structures.CaseInsensitiveDict


logger = logging.getLogger(__name__)


def indented(generator, indent=3):
    for item in generator:
        if item:
            item = " " * indent + item
        yield item


def _split_option(value):
    """Parse a whitespace delimited option value into a list of tokens."""

    # An option may be passed with no value at all, in which case docutils
    # hands over 'None' instead of a string. Since every option parsed here
    # takes one or more values, and since an empty one would silently turn
    # 'response-examples-for' into "no examples at all", let's reject it. The
    # 'ValueError' is turned into a directive error by docutils.
    tokens = (value or "").split()
    if not tokens:
        raise ValueError("expected one or more whitespace delimited values")
    return tokens


def _option_tokens(value):
    return _split_option(value) if isinstance(value, str) else value


def _iterinorder(iterable, order_by, key=lambda x: x, case_sensitive=False):
    """Iterate over iterable in a given order."""

    order_by = collections.defaultdict(
        # Assume default priority is `Infinity` which means the lowest one.
        # This value is effectively used if there's no corresponding value in a
        # given 'order_by' array.
        lambda: float("Inf"),
        # Passed 'order_by' may be 'None' which means *do not reorder, use
        # natural order*. In order to avoid special cases in the code, we're
        # simply falling back to an empty 'order_by' array since it effectively
        # means *assume every item in 'iterable' has equal priority*.
        ((value, i) for i, value in enumerate(order_by or [])),
    )
    yield from sorted(
        iterable,
        key=lambda value: order_by[
            key(value) if case_sensitive else key(value).lower()
        ],
    )


def _format_example(content_type, value, *, literal=False):
    mimetype = content_type.split(";", 1)[0].strip().lower()
    if mimetype == "application/x-www-form-urlencoded" and isinstance(value, dict):
        # Use the default form representation: repeat the key for array items.
        return urlencode(
            [
                (name, item if isinstance(item, str) else json.dumps(item))
                for name, field in value.items()
                for item in (field if isinstance(field, list) else [field])
            ]
        )
    if isinstance(value, str):
        # Explicit legacy strings may be preformatted payloads. Generated
        # values and schema examples arrays instead supply literal values.
        if not _is_json_mimetype(mimetype) or (value and not literal):
            return value
    return json.dumps(value, indent=2)


def _iterexamples(media_types, example_preference, examples_from_schemas):
    """Yield formatted example bodies in media type preference order."""

    for content_type in _iterinorder(media_types, example_preference):
        media_type = media_types[content_type]
        schema = media_type.get("schema")
        schema_type = schema.get("type") if isinstance(schema, dict) else None
        literal = schema_type == "string" or (
            isinstance(schema_type, list) and "string" in schema_type
        )

        # Media-level examples take precedence over schema examples.
        for example in (media_type.get("examples") or {}).values():
            if "externalValue" in example:
                url = example["externalValue"]
                if not url.startswith(("http://", "https://")):
                    logger.warning("Not supported protocol in 'externalValue': %s", url)
                    continue

                try:
                    response = requests.get(url)
                    response.raise_for_status()
                except Exception:
                    logger.error("Cannot retrieve example from: '%s'", url)
                    continue

                # Fetched payloads are already serialized, even when empty.
                yield content_type, response.text
                break
            if "value" in example:
                yield (
                    content_type,
                    _format_example(content_type, example["value"], literal=literal),
                )
                break
        else:
            # No named example supplied a value. A falsey value still counts
            # as supplied, so test for keys rather than truthiness.
            if "example" in media_type:
                value = media_type["example"]
            elif isinstance(schema, dict) and "example" in schema:
                value = schema["example"]
            elif "schema" in media_type and (
                examples_from_schemas
                or (isinstance(schema, dict) and schema.get("examples"))
            ):
                try:
                    value = example_from_schema(schema)
                except NoExampleError:
                    continue
                literal = True
            else:
                continue

            yield content_type, _format_example(content_type, value, literal=literal)


def _get_markers_from_object(oas_object, schema):
    """Retrieve a bunch of OAS object markers."""

    markers = []
    if isinstance(schema, bool):
        schema = {}

    schema_type = _get_schema_type(schema)
    if schema_type:
        schema_types = schema_type if isinstance(schema_type, list) else [schema_type]
        for item_type in schema_types:
            if item_type != "null" and schema.get("format"):
                item_type = f"{item_type}:{schema['format']}"
            elif item_type != "null" and schema.get("enum"):
                item_type = f"{item_type}:enum"
            markers.append(item_type)
    elif schema.get("enum"):
        markers.append("enum")

    if oas_object.get("required"):
        markers.append("required")

    if oas_object.get("deprecated"):
        markers.append("deprecated")

    if schema.get("deprecated"):
        markers.append("deprecated")

    return markers


def _is_json_mimetype(mimetype):
    """Returns 'True' if a given mimetype implies JSON data."""

    return any(
        [
            mimetype == "application/json",
            mimetype.startswith("application/") and mimetype.endswith("+json"),
        ]
    )


def _is_2xx_status(status_code):
    """Returns 'True' if a given status code is one of successful."""

    return str(status_code).startswith("2")


def _get_schema_type(schema):
    """Retrieve schema type either by reading 'type' or guessing."""

    if isinstance(schema, bool):
        return None

    # There are a lot of OpenAPI specs out there that may lack 'type' property
    # in their schemas. I fount no explanations on what is expected behaviour
    # in this case neither in OpenAPI nor in JSON Schema specifications. Thus
    # let's assume what everyone assumes, and try to guess schema type at least
    # for two most popular types: 'object' and 'array'.
    if "type" not in schema:
        if "properties" in schema:
            schema_type = "object"
        elif "items" in schema:
            schema_type = "array"
        else:
            schema_type = None
    else:
        schema_type = schema["type"]
    return schema_type


def _get_single_schema_type(schema):
    """Choose a type to traverse without discarding the other type markers."""

    schema_type = _get_schema_type(schema)
    if isinstance(schema_type, list):
        return next(
            (item_type for item_type in schema_type if item_type != "null"), "null"
        )
    return schema_type


def _merge_schema_lists(merger, path, base, nxt):
    # allOf is conjunctive: every required property and nested allOf constraint
    # remains applicable. Other lists retain the existing override policy.
    if path and path[-1] == "required":
        return list(dict.fromkeys(base + nxt))
    if path and path[-1] == "allOf":
        return base + nxt
    return nxt


_merge_mappings = deepmerge.Merger(
    [
        (collections.abc.Mapping, deepmerge.strategy.dict.DictStrategies("merge")),
        (list, [_merge_schema_lists]),
    ],
    ["override"],
    ["override"],
).merge


def _flag_or_bool(argument):
    if argument is None:
        return True
    val = str(argument).strip().lower()
    if val in ("true", "yes", "1"):
        return True
    if val in ("false", "no", "0"):
        return False
    raise ValueError(f"Invalid boolean value: {argument}")


class HttpdomainRenderer(abc.RestructuredTextRenderer):
    """Render OpenAPI v3 using `sphinxcontrib-httpdomain` extension."""

    _markup_converters = {
        "commonmark": sphinx_mdinclude.convert,
        "restructuredtext": lambda x: x,
    }
    _response_examples_for = {"200", "201", "202", "2XX"}
    _request_parameters_order = ["header", "path", "query", "cookie"]

    option_spec = {
        "info": directives.flag,
        "markup": functools.partial(directives.choice, values=_markup_converters),
        "format": str,
        "http-methods-order": _split_option,
        "security": directives.flag,
        "response-examples-for": _split_option,
        "request-parameters-order": _split_option,
        "example-preference": _split_option,
        "request-example-preference": _split_option,
        "response-example-preference": _split_option,
        "generate-examples-from-schemas": _flag_or_bool,
        "no-json-schema-description": _flag_or_bool,
        "request": _flag_or_bool,
        "examples": _flag_or_bool,
        "paths": _split_option,
        "include": _split_option,
        "exclude": _split_option,
        "methods": _split_option,
        "group": directives.flag,
    }

    def __init__(self, state, options):
        super().__init__(state, options)

        markup = options.get("markup")
        if "format" in options:
            # Keep the notice visible in build output without making -W fail.
            logger.info(
                "OpenAPI: The :format: option is deprecated; use :markup: instead "
                "(commonmark for markdown, restructuredtext for rst)."
            )
            if markup is None:
                fmt = str(options["format"]).strip().lower()
                if fmt == "markdown":
                    markup = "commonmark"
                elif fmt in ("rst", "restructuredtext"):
                    markup = "restructuredtext"
        self._convert_markup = self._markup_converters[markup or "commonmark"]
        self._security = None
        self._security_schemes = {}
        self._http_methods_order = [
            http_method.lower()
            for http_method in _option_tokens(options.get("http-methods-order", []))
        ]
        response_examples_for = _option_tokens(options.get("response-examples-for"))
        if response_examples_for is not None:
            self._response_examples_for = {str(code) for code in response_examples_for}
        elif options.get("examples"):
            self._response_examples_for = None

        self._request_parameters_order = [
            parameter_type.lower()
            for parameter_type in _option_tokens(
                options.get("request-parameters-order", self._request_parameters_order)
            )
        ]
        self._example_preference = _option_tokens(options.get("example-preference"))
        self._request_example_preference = _option_tokens(
            options.get("request-example-preference", self._example_preference)
        )
        self._response_example_preference = _option_tokens(
            options.get("response-example-preference", self._example_preference)
        )
        self._render_examples = bool(options.get("examples", True))
        self._generate_example_from_schema = bool(
            options.get(
                "generate-examples-from-schemas", options.get("examples", False)
            )
        )
        self._json_schema_description = not options.get(
            "no-json-schema-description", False
        )
        self._request_json_schema_description = (
            self._json_schema_description and options.get("request", True)
        )

    def render_restructuredtext_markup(self, spec):
        """Spec render entry point."""
        utils.normalize_spec(spec, **self._options)

        self._security = spec.get("security")
        self._security_schemes = spec.get("components", {}).get("securitySchemes", {})
        if spec.get("swagger") == "2.0":
            self._security_schemes = spec.get("securityDefinitions", {})
            spec = lib2to3.convert(spec)
        if "info" in self._options:
            yield from self.render_info(spec.get("info", {}))
        yield from self.render_paths(spec.get("paths", {}), tags=spec.get("tags") or ())
        for name, path in spec.get("webhooks", {}).items():
            yield ""
            yield f".. admonition:: Webhook: {name}"
            yield ""
            yield "   The API provider sends this request to the webhook receiver URL."
            yield "   The webhook name is not an API path;"
            yield "   ``{webhook_url}`` is a placeholder."
            yield ""
            for endpoint, method, operation in self._iter_path_operations(
                "{webhook_url}", path, utils.HTTP_METHODS
            ):
                yield from indented(
                    self.render_operation(endpoint, method, operation, outbound=True)
                )
                yield ""

    def render_info(self, info):
        if title := info.get("title"):
            yield f".. rubric:: {' '.join(title.split())}"
            yield ""
        if description := info.get("description"):
            yield from self._convert_markup(description).strip().splitlines()
            yield ""

    def render_paths(self, paths, *, tags=()):
        """Render OAS paths item."""

        operations = self._iter_operations(paths)
        # Docutils stores a valueless flag as None.
        if self._options.get("group", False) is False:
            yield from self._render_operations(operations)
            return

        groups = {tag["name"]: [] for tag in tags}
        for endpoint, method, operation in operations:
            operation_tags = operation.get("tags") or ()
            tag = operation_tags[0] if operation_tags else None
            groups.setdefault(tag, []).append((endpoint, method, operation))

        for tag, group in groups.items():
            if not group:
                continue
            title = " ".join((tag or "").split()) or "default"
            yield title
            yield "=" * len(title)
            yield ""
            yield from self._render_operations(group)

    def _render_operations(self, operations):
        for endpoint, method, operation in operations:
            yield from self.render_operation(endpoint, method, operation)
            yield ""

    def _iter_operations(self, paths):
        if "paths" in self._options:
            expected_paths = set(_option_tokens(self._options["paths"]))
            if missing_paths := expected_paths.difference(paths):
                missing = ", ".join(sorted(missing_paths))
                raise ValueError(
                    f"One or more paths are not defined in the spec: {missing}."
                )
            paths_to_render = [path for path in paths if path in expected_paths]
        elif "include" in self._options:
            patterns = [
                re.compile(pattern)
                for pattern in _option_tokens(self._options["include"])
            ]
            paths_to_render = list(
                dict.fromkeys(
                    path
                    for pattern in patterns
                    for path in paths
                    if pattern.match(path)
                )
            )
        else:
            paths_to_render = list(paths)

        if "exclude" in self._options:
            patterns = [
                re.compile(pattern)
                for pattern in _option_tokens(self._options["exclude"])
            ]
            paths_to_render = [
                path
                for path in paths_to_render
                if not any(pattern.match(path) for pattern in patterns)
            ]

        allowed_methods = utils.HTTP_METHODS
        if "methods" in self._options:
            allowed_methods = allowed_methods.intersection(
                method.lower() for method in _option_tokens(self._options["methods"])
            )

        for endpoint in paths_to_render:
            yield from self._iter_path_operations(
                endpoint, paths[endpoint], allowed_methods
            )

    def _iter_path_operations(self, endpoint, path, allowed_methods):
        """Yield operations with their own Path Item parameter inheritance."""
        common_parameters = path.get("parameters", [])
        methods = [
            method
            for method in path
            if isinstance(method, str) and method.lower() in allowed_methods
        ]
        for method in _iterinorder(methods, self._http_methods_order):
            operation = copy.deepcopy(path[method])
            parameters = operation.get("parameters", [])
            parameter_ids = {(p["name"], p["in"]) for p in parameters}
            operation["parameters"] = [
                p
                for p in common_parameters
                if (p["name"], p["in"]) not in parameter_ids
            ] + parameters
            yield endpoint, method, operation

    def render_operation(self, endpoint, method, operation, *, outbound=False):
        """Render OAS operation item."""

        directive_method = f"openapi-{method}" if outbound else method
        yield f".. http:{directive_method}:: {endpoint}"

        if operation.get("deprecated"):
            yield "   :deprecated:"
        yield ""

        if operation.get("summary"):
            yield f"   **{' '.join(operation['summary'].split())}**"
            yield ""

        if operation.get("description"):
            yield from indented(
                self._convert_markup(operation["description"]).strip().splitlines()
            )
            yield ""

        if "security" in self._options:
            yield from indented(
                self.render_security(operation.get("security", self._security))
            )

        parameters = operation.get("parameters", [])
        yield from indented(self.render_parameters(parameters))
        if "requestBody" in operation:
            body = self.render_request_body(operation["requestBody"], endpoint, method)
            first = next(body)
            # Keep body fields in the parameter field list, but separate blocks.
            if parameters and first and not first.startswith(":"):
                yield ""
            yield from indented((first,))
            yield from indented(body)
        yield from indented(self.render_responses(operation.get("responses", {})))
        for name, callback in operation.get("callbacks", {}).items():
            yield ""
            yield f"   .. admonition:: Callback: {name}"
            yield ""
            yield "      The API provider sends this request to the callback URL."
            yield ""
            for expression, path in callback.items():
                if not isinstance(expression, str) or expression.startswith("x-"):
                    continue
                for (
                    endpoint,
                    callback_method,
                    callback_operation,
                ) in self._iter_path_operations(expression, path, utils.HTTP_METHODS):
                    yield from indented(
                        self.render_operation(
                            endpoint, callback_method, callback_operation, outbound=True
                        ),
                        6,
                    )
                    yield ""

    def render_security(self, requirements):
        if requirements is None:
            return

        yield "**Security**"
        yield ""
        if not requirements:
            yield "No authentication required."
        elif len(requirements) > 1:
            yield "Any one of the following options satisfies the security requirement."
            yield ""
        for requirement in requirements:
            if not requirement:
                yield "* No authentication required."
                continue

            schemes = []
            for name, scopes in requirement.items():
                scheme = self._security_schemes.get(name, {})
                label = f"``{name}``"
                if scheme.get("type") == "http" and scheme.get("scheme"):
                    label += f" (HTTP ``{scheme['scheme']}``)"
                elif scheme.get("type") == "apiKey" and scheme.get("name"):
                    label += f" (``{scheme['name']}`` {scheme['in']})"
                if scopes:
                    label += " with scopes " + ", ".join(f"``{x}``" for x in scopes)
                schemes.append(label)
            yield "* " + " and ".join(schemes)
        yield ""

    def render_parameters(self, parameters):
        """Render OAS operation's parameters."""

        for parameter in _iterinorder(
            parameters, self._request_parameters_order, key=lambda value: value["in"]
        ):
            yield from self.render_parameter(parameter)

    def render_parameter(self, parameter):
        """Render OAS operation's parameter."""

        kinds = CaseInsensitiveDict(
            {"path": "param", "query": "queryparam", "header": "reqheader"}
        )
        schema = parameter.get("schema", {})

        if "content" in parameter:
            # According to OpenAPI v3 spec, 'content' in this case may
            # have one and only one entry. Hence casting its values to
            # list is not expensive and should be acceptable.
            schema = next(iter(parameter["content"].values())).get("schema", {})

        if parameter["in"] not in kinds:
            logger.warning(
                "OpenAPI spec contains parameter '%s' (in: '%s') that cannot "
                "be rendererd.",
                parameter["name"],
                parameter["in"],
            )
            return

        yield f":{kinds[parameter['in']]} {parameter['name']}:"

        if parameter.get("description"):
            yield from indented(
                self._convert_markup(parameter["description"]).strip().splitlines()
            )

        markers = _get_markers_from_object(parameter, schema)
        if markers:
            markers = ", ".join(markers)
            yield f":{kinds[parameter['in']]}type {parameter['name']}: {markers}"

    def render_request_body(self, request_body, endpoint, method):
        """Render OAS operation's requestBody."""

        if self._request_json_schema_description:
            content = request_body["content"]
            for media_type, representation in content.items():
                yield from self.render_request_schema(
                    media_type, representation.get("schema"), len(content) > 1
                )

        yield from self.render_request_body_example(request_body, endpoint, method)
        yield ""

    def render_request_schema(self, media_type, schema, multiple):
        is_json = _is_json_mimetype(media_type)
        fields = (
            list(self.render_json_schema_description(schema, "req"))
            if is_json and isinstance(schema, dict)
            else []
        )
        has_type_array = isinstance(schema, dict) and isinstance(
            schema.get("type"), list
        )
        if (
            multiple
            or not is_json
            or has_type_array
            or (isinstance(schema, dict) and not fields)
        ):
            yield ""
            yield f"**Request body** (``{media_type}``)"
            yield ""

        if not isinstance(schema, dict):
            return

        if fields:
            if has_type_array:
                yield ", ".join(
                    f"``{marker}``" for marker in _get_markers_from_object({}, schema)
                )
                yield ""
            yield from fields
        elif (
            media_type.split(";", 1)[0].strip().lower()
            in {
                "application/x-www-form-urlencoded",
                "multipart/form-data",
            }
            and "properties" in schema
        ):
            required = set(schema.get("required", []))
            for name, field in schema["properties"].items():
                yield f":form {name}:"
                markers = _get_markers_from_object(
                    {"required": name in required},
                    field if isinstance(field, dict) else {},
                )
                if markers:
                    yield "   " + ", ".join(f"``{marker}``" for marker in markers)
                if isinstance(field, dict) and field.get("description"):
                    if markers:
                        yield ""
                    yield from indented(
                        self._convert_markup(field["description"]).strip().splitlines()
                    )
        else:
            markers = _get_markers_from_object({}, schema)
            if markers:
                yield ", ".join(f"``{marker}``" for marker in markers)
                yield ""
            if schema.get("description"):
                description = self._convert_markup(schema["description"]).strip()
                yield from description.splitlines()

        yield ""

    def render_request_body_example(self, request_body, endpoint, method):
        """Render OAS operation's requestBody's example."""

        if not self._render_examples:
            return

        content_type, example = next(
            _iterexamples(
                request_body["content"],
                self._request_example_preference,
                self._generate_example_from_schema,
            ),
            (None, None),
        )

        if content_type is not None:
            yield ".. sourcecode:: http"
            yield ""
            yield f"   {method.upper()} {endpoint} HTTP/1.1"
            yield f"   Content-Type: {content_type}"
            yield ""
            yield from indented(example.splitlines())

    def render_responses(self, responses):
        """Render OAS operation's responses."""

        bodies = [
            (status, media_type, representation.get("schema"))
            for status, response in responses.items()
            if self._json_schema_description and _is_2xx_status(status)
            for media_type, representation in response.get("content", {}).items()
        ]
        if len(bodies) == 1 and _is_json_mimetype(bodies[0][1]):
            schema = bodies[0][2]
            if isinstance(schema, dict) and _get_schema_type(schema) in (
                "object",
                "array",
                None,
            ):
                yield from self.render_json_schema_description(schema, "res")
                yield ""
                bodies = []
            elif schema is None:
                bodies = []

        for status_code, response in responses.items():
            status_code = str(status_code)
            if status_code.startswith("x-"):
                continue
            yield from self.render_response(status_code, response)

        for status, media_type, schema in bodies:
            yield ""
            yield from self.render_response_schema(status, media_type, schema)

    def render_response_schema(self, status, media_type, schema):
        yield f"**Response {status}** (``{media_type}``)"
        if not isinstance(schema, dict):
            return
        yield ""

        if schema.get("description"):
            description = self._convert_markup(schema["description"]).strip()
            yield from description.splitlines()
            yield ""

        fields = list(self.render_json_schema_description(schema, "res"))
        if not fields or isinstance(schema.get("type"), list):
            markers = _get_markers_from_object({}, schema)
            if markers:
                yield ", ".join(f"``{marker}``" for marker in markers)
                if fields:
                    yield ""
        yield from fields

    def render_response(self, status_code, response):
        """Render OAS operation's response."""

        status_code = str(status_code)
        # httpdomain's statuscode field requires a numeric HTTP status role.
        # OpenAPI's fallback and range keys are not individual status codes.
        field = (
            "response" if utils.is_special_response_code(status_code) else "statuscode"
        )
        yield f":{field} {status_code}:"
        yield from indented(
            self._convert_markup(response["description"]).strip().splitlines()
        )

        if (
            self._render_examples
            and "content" in response
            and (
                self._response_examples_for is None
                or status_code in self._response_examples_for
            )
        ):
            yield ""
            yield from indented(
                self.render_response_example(response["content"], status_code)
            )

        if "headers" in response:
            yield ""

            for header_name, header_value in response["headers"].items():
                # According to OpenAPI v3 specification, if a response header
                # is defined with the name 'Content-Type', it shall be ignored.
                if header_name.lower() == "content-type":
                    continue

                yield f":resheader {header_name}:"

                if header_value.get("description"):
                    yield from indented(
                        self._convert_markup(header_value["description"])
                        .strip()
                        .splitlines()
                    )

                schema = header_value.get("schema", {})
                if "content" in header_value:
                    # According to OpenAPI v3 spec, 'content' in this case may
                    # have one and only one entry. Hence casting its values to
                    # list is not expensive and should be acceptable.
                    schema = next(iter(header_value["content"].values())).get(
                        "schema", {}
                    )

                markers = _get_markers_from_object(header_value, schema)
                if markers:
                    markers = ", ".join(markers)
                    yield f":resheadertype {header_name}: {markers}"

    def render_response_example(self, media_type, status_code):
        if not self._render_examples:
            return

        # OpenAPI 3.0 spec may contain more than one response media type, and
        # each media type may contain more than one example. Rendering all
        # invariants normally is not an option because the result will be hard
        # to read and follow. The best option we can go with at this moment is
        # to render first found example of either response media type. Users
        # should control what to render by putting recommended example first in
        # the list.
        content_type, example = next(
            _iterexamples(
                media_type,
                self._response_example_preference,
                self._generate_example_from_schema,
            ),
            (None, None),
        )

        if content_type is not None:
            # According to OpenAPI v3 spec, status code may be a special value
            # - "default". It's not quite clear what to render in this case.
            # One possible option is to avoid rendering status code at all.
            # This option, however, suffers from broken code highlighting
            # because Pygments relies on the snippet to start with HTTP
            # protocol line. That said, probably the best we can do at the
            # moment is to render some generic status.
            if status_code == "default":
                status_code = "000"
                status_text = "Reason-Phrase"
            else:
                # According to OpenAPI v3 spec, status code may define a range
                # of response codes. Since we're talking about rendered example
                # here, we may show either code from range, but for the sake of
                # simplicity let's pick the first one.
                status_code = status_code.replace("XX", "00")
                status_text = http.client.responses.get(int(status_code), "-")

            yield ".. sourcecode:: http"
            yield ""
            yield f"   HTTP/1.1 {status_code} {status_text}"
            yield f"   Content-Type: {content_type}"
            yield ""
            yield from indented(example.splitlines())

    def render_json_schema_description(self, schema, req_or_res):
        """Render JSON schema's description."""

        def _resolve_combining_schema(schema):
            if isinstance(schema, bool):
                return schema

            if "allOf" in schema:
                # Since the item is represented by all schemas from the array,
                # the best we can do is to render them all at once
                # sequentially. Please note, the only way the end result will
                # ever make sense is when all schemas from the array are of
                # object type.
                merged_schema = copy.deepcopy(schema)
                for item in merged_schema.pop("allOf"):
                    item = _resolve_combining_schema(item)
                    if item is False:
                        return False
                    if item is True:
                        continue
                    # A merged branch can supply mappings that later branches
                    # update in place. Do not retain references into the spec.
                    merged_schema = _merge_mappings(merged_schema, copy.deepcopy(item))
                return merged_schema

            elif "not" in schema:
                # Eh.. do nothing because I have no idea what can we do.
                return {}

            return schema

        def _variants(schema):
            if not isinstance(schema, dict):
                return []
            for keyword in ("oneOf", "anyOf"):
                if keyword in schema:
                    common = {
                        key: value for key, value in schema.items() if key != keyword
                    }
                    return [
                        (
                            f"{keyword} alternative {index}",
                            _merge_mappings(
                                copy.deepcopy(common),
                                copy.deepcopy(item if isinstance(item, dict) else {}),
                            ),
                        )
                        for index, item in enumerate(schema[keyword], 1)
                        if item is not False
                    ]
            return []

        def _traverse_schema(schema, name, is_required=False):
            if isinstance(schema, dict) and "not" in schema:
                yield name, {}, is_required
                return
            schema = _resolve_combining_schema(schema)
            if isinstance(schema, bool):
                return

            if {"oneOf", "anyOf"} & schema.keys():
                variants = _variants(schema)
                for label, variant in variants:
                    variant_name = f"{name} ({label})" if len(variants) > 1 else name
                    if variant:
                        yield from _traverse_schema(variant, variant_name, is_required)
                    else:
                        yield variant_name, {}, is_required
                return

            schema_type = _get_single_schema_type(schema)
            if schema_type == "object":
                if name:
                    yield name, schema, is_required

                required = set(schema.get("required", []))

                for key, value in schema.get("properties", {}).items():
                    # In case of the first recursion call, when 'name' is an
                    # empty string, we should go with 'key' only in order to
                    # avoid leading dot at the beginning.
                    yield from _traverse_schema(
                        value,
                        f"{name}.{key}" if name else key,
                        is_required=key in required,
                    )

            elif schema_type == "array":
                if name and (
                    isinstance(schema.get("type"), list) or "items" not in schema
                ):
                    yield name, schema, is_required
                yield from _traverse_schema(
                    schema.get("items", True), f"{name}[]", is_required=is_required
                )

            elif "enum" in schema or schema_type is not None:
                yield name, schema, is_required

        schema = _resolve_combining_schema(schema)
        schema_type = _get_single_schema_type(schema)
        variants = _variants(schema)
        if schema_type == "array" and not variants and isinstance(schema, dict):
            items = _resolve_combining_schema(schema.get("items", {}))
            variants = [
                (label, {**schema, "items": item}) for label, item in _variants(items)
            ]
        if variants:
            if len(variants) > 1:
                yield ""
            for label, variant in variants:
                fields = list(self.render_json_schema_description(variant, req_or_res))
                if len(variants) > 1:
                    yield f"**{label}**"
                    yield ""
                    if not fields:
                        item = (
                            variant.get("items", {})
                            if _get_single_schema_type(variant) == "array"
                            else variant
                        )
                        markers = _get_markers_from_object({}, item)
                        yield ", ".join(markers) if markers else "Any value"
                yield from fields
                if len(variants) > 1:
                    yield ""
            return

        # On root level, httpdomain supports only 'object' and 'array' response
        # types. If it's something else, let's do not even try to render it.
        if schema_type not in {"object", "array"}:
            return

        # According to httpdomain's documentation, 'reqjsonobj' is an alias for
        # 'reqjson'. However, since the same name is passed as a type directive
        # internally, it actually can be used to specify its type. The same
        # goes for 'resjsonobj'.
        directives_map = {
            "req": {
                "object": ("reqjson", "reqjsonobj"),
                "array": ("reqjsonarr", "reqjsonarrtype"),
            },
            "res": {
                "object": ("resjson", "resjsonobj"),
                "array": ("resjsonarr", "resjsonarrtype"),
            },
        }

        # These httpdomain's fields always expect either JSON Object or JSON
        # Array. No primitive types are allowed as input.
        directive, typedirective = directives_map[req_or_res][schema_type]

        # Since we use JSON array specific httpdomain directives if a schema
        # we're about to render is an array, there's no need to render that
        # array in the first place.
        if schema_type == "array":
            schema = _resolve_combining_schema(schema.get("items", True))

            # Even if a root element is an array, its items must not be
            # primitive types to produce fields.
            if _get_single_schema_type(schema) not in {"object", "array"}:
                return

        for name, schema, is_required in _traverse_schema(schema, ""):
            yield f":{directive} {name}:"

            if schema.get("description"):
                yield from indented(
                    self._convert_markup(schema["description"]).strip().splitlines()
                )

            markers = _get_markers_from_object({}, schema)

            if is_required:
                markers.append("required")

            if markers:
                markers = ", ".join(markers)
                yield f":{typedirective} {name}: {markers}"
