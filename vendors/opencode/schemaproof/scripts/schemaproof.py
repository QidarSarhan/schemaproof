#!/usr/bin/env python3
"""Offline OpenAPI compatibility checks and conservative client tracing (Python 3.8+)."""
import argparse
import difflib
import json
import os
import re
import stat
import sys


RULES = {
    'SS-01': ('error', 'Operation removed'),
    'SS-02': ('error', 'Response property removed'),
    'SS-03': ('error', 'Type or format changed'),
    'SS-04': ('error', 'Request became stricter'),
    'SS-05': ('error', 'Request enum narrowed'),
    'SS-06': ('error', 'Response presence or nullability weakened'),
    'SS-07': ('error', 'Success response removed'),
    'SS-08': ('warn', 'Union changed or response enum expanded'),
    'SS-09': ('error', 'Likely field rename'),
    'SS-10': ('error', 'Media type removed'),
    'SS-11': ('info', 'New deprecation'),
    'SS-12': ('info', 'Addition'),
    'SS-90': ('warn', 'Opaque construct'),
}
FIXES = {
    'SS-01': 'Restore the operation or version the endpoint.',
    'SS-02': 'Ship the field until clients have moved, or version the endpoint.',
    'SS-03': 'Preserve the existing type and format, or version the endpoint.',
    'SS-04': 'Keep inputs optional and no stricter than before until clients are ready.',
    'SS-05': 'Continue accepting the previous enum values and alternatives.',
    'SS-06': 'Preserve response presence and non-null guarantees.',
    'SS-07': 'Preserve the existing success status code.',
    'SS-08': 'Review client union handling and exhaustive switches.',
    'SS-09': 'Ship both field names until clients have migrated.',
    'SS-10': 'Continue serving or accepting the previous media type.',
    'SS-11': 'Publish a migration guide and removal timeline.',
    'SS-12': 'Document the new optional capability.',
    'SS-90': 'Bundle references locally and convert unsupported schemas to supported forms.',
}
DOCS = {key: title + '. ' + FIXES[key] for key, (_, title) in RULES.items()}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def yaml_error(line, detail):
    raise ValueError('unsupported YAML construct at line {}: {} ; convert with a YAML to JSON tool'.format(line, detail))


def uncomment(text):
    quote = None
    i = 0
    while i < len(text):
        char = text[i]
        if quote == '"' and char == '\\':
            i += 2
            continue
        if quote and char == quote:
            if quote == "'" and i + 1 < len(text) and text[i + 1] == "'":
                i += 2
                continue
            quote = None
        elif not quote and char in "\"'":
            quote = char
        elif not quote and char == '#' and (i == 0 or text[i - 1].isspace()):
            return text[:i].rstrip()
        i += 1
    return text.rstrip()


def split_yaml(text, delimiter, once=False):
    parts, start, depth, quote = [], 0, 0, None
    i = 0
    while i < len(text):
        c = text[i]
        if quote == '"' and c == '\\':
            i += 2
            continue
        if quote:
            if c == quote:
                if quote == "'" and i + 1 < len(text) and text[i + 1] == "'":
                    i += 2
                    continue
                quote = None
        elif c in "\"'":
            quote = c
        elif c in '[{':
            depth += 1
        elif c in ']}':
            depth -= 1
        elif c == delimiter and depth == 0:
            if delimiter != ':' or i + 1 == len(text) or text[i + 1].isspace():
                parts.append(text[start:i].strip())
                start = i + 1
                if once:
                    return parts + [text[start:].strip()]
        i += 1
    if quote or depth:
        raise ValueError('unbalanced YAML quotes or flow delimiters')
    return parts + [text[start:].strip()]


def scalar(text, line):
    try:
        return _scalar(text, line)
    except ValueError as error:
        if str(error).startswith('unsupported YAML'):
            raise
        yaml_error(line, str(error))


def _scalar(text, line):
    text = text.strip()
    if not text:
        return None
    if text[0] in '&*!|>@`%' or text == '<<':
        yaml_error(line, text)
    if text.startswith('"'):
        return json.loads(text)
    if text.startswith("'"):
        if not text.endswith("'") or len(text) < 2:
            yaml_error(line, 'unterminated quoted scalar')
        return text[1:-1].replace("''", "'")
    if text.startswith('['):
        if not text.endswith(']'):
            yaml_error(line, 'multiline flow sequence')
        items = split_yaml(text[1:-1], ',') if text[1:-1].strip() else []
        if items and not items[-1].strip():
            items.pop()
        return [scalar(v, line) for v in items]
    if text.startswith('{'):
        if not text.endswith('}'):
            yaml_error(line, 'multiline flow mapping')
        result = {}
        for entry in split_yaml(text[1:-1], ',') if text[1:-1].strip() else []:
            pair = split_yaml(entry, ':', True)
            if len(pair) != 2:
                yaml_error(line, 'invalid flow mapping')
            key = scalar(pair[0], line)
            if key == '<<':
                yaml_error(line, 'merge key')
            if key is None or isinstance(key, bool):
                yaml_error(line, 'non-string key; put it in quotes')
            if str(key) in result:
                yaml_error(line, 'duplicate key ' + str(key))
            result[str(key)] = scalar(pair[1], line)
        return result
    lowered = text.lower()
    if lowered in ('null', '~', 'true', 'false'):
        return {'null': None, '~': None, 'true': True, 'false': False}[lowered]
    if re.fullmatch(r'[-+]?\d+', text):
        return int(text)
    if re.fullmatch(r'[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?', text):
        return float(text)
    return text


def load_yaml(source):
    lines = source.splitlines()
    tokens = []
    i = 0
    while i < len(lines):
        raw, number = lines[i], i + 1
        prefix = raw[:len(raw) - len(raw.lstrip())]
        if '\t' in prefix:
            yaml_error(number, 'tab indentation')
        body = uncomment(raw.lstrip(' '))
        indent = len(raw) - len(raw.lstrip(' '))
        i += 1
        if not body:
            continue
        if body == '---' and number == 1:
            continue
        if body in ('---', '...') or body.startswith('%'):
            yaml_error(number, 'document directive')
        # Block contents are literal text, so YAML tokens within them are harmless.
        block = None
        indicator = re.search(r'(?:^|:\s+|^-\s+)([|>])([+-]\d?|\d[+-]?)?$', body)
        if indicator:
            style = indicator.group(1)
            chomp = indicator.group(2) or ''
            collected = []
            while i < len(lines):
                candidate = lines[i]
                if candidate.strip() and len(candidate) - len(candidate.lstrip(' ')) <= indent:
                    break
                collected.append(candidate)
                i += 1
            nonempty = [len(v) - len(v.lstrip(' ')) for v in collected if v.strip()]
            base = min(nonempty) if nonempty else indent + 1
            pieces = [v[base:] if v.strip() else '' for v in collected]
            block = ('\n' if style == '|' else ' ').join(pieces) + ('\n' if pieces and '-' not in chomp else '')
            body = body[:indicator.start(1)] + 'null'
        tokens.append((indent, body, number, block))

    def parse(index, level):
        sequence = tokens[index][1] == '-' or tokens[index][1].startswith('- ')
        result = [] if sequence else {}
        while index < len(tokens) and tokens[index][0] == level:
            _, body, number, block = tokens[index]
            is_item = body == '-' or body.startswith('- ')
            if sequence != is_item:
                yaml_error(number, 'mixed sequence and mapping')
            index += 1
            value_text = body[1:].strip() if sequence else body
            try:
                pair = split_yaml(value_text, ':', True)
            except ValueError as error:
                yaml_error(number, str(error))
            if len(pair) == 2:
                key = scalar(pair[0], number)
                if key == '<<':
                    yaml_error(number, 'merge key')
                if key is None or isinstance(key, bool):
                    yaml_error(number, 'non-string key; put it in quotes')
                if not sequence and str(key) in result:
                    yaml_error(number, 'duplicate key ' + str(key))
                target = {} if sequence else result
                value = block if block is not None else scalar(pair[1], number)
                if not pair[1] and index < len(tokens) and tokens[index][0] > level:
                    value, index = parse(index, tokens[index][0])
                target[str(key)] = value
                if sequence:
                    if index < len(tokens) and tokens[index][0] > level:
                        extra, index = parse(index, tokens[index][0])
                        if not isinstance(extra, dict):
                            yaml_error(number, 'sequence mapping continuation')
                        target.update(extra)
                    result.append(target)
            elif sequence:
                value = block if block is not None else scalar(value_text, number)
                if not value_text and index < len(tokens) and tokens[index][0] > level:
                    value, index = parse(index, tokens[index][0])
                result.append(value)
            else:
                yaml_error(number, 'expected mapping')
            if index < len(tokens) and tokens[index][0] > level:
                yaml_error(tokens[index][2], 'inconsistent indentation')
        return result, index

    if not tokens:
        return {}
    result, end = parse(0, tokens[0][0])
    if end != len(tokens):
        yaml_error(tokens[end][2], 'inconsistent indentation')
    return result


def _no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key in JSON: ' + key)
        result[key] = value
    return result


MAX_SPEC_BYTES = 20 * 1024 * 1024
MAX_CLIENT_BYTES = 1024 * 1024


def resolve_input(path, directory):
    target = os.path.realpath(path)
    if directory is not None:
        try:
            inside = os.path.commonpath((directory, target)) == directory
        except ValueError:  # Different drives on Windows.
            inside = False
        if not inside:
            raise ValueError('{}: resolves outside client directory {}'.format(path, directory))
    return target


def read_input(path, limit, directory=None):
    target = resolve_input(path, directory)
    expected = os.stat(target)
    if not stat.S_ISREG(expected.st_mode):
        raise ValueError('{}: expected a regular file'.format(path))
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0)
    flags |= getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(target, flags)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if (not stat.S_ISREG(opened.st_mode) or not os.path.samestat(expected, opened)
                or resolve_input(path, directory) != target):
            raise ValueError('{}: file changed while opening'.format(path))
        if opened.st_size > limit:
            raise ValueError('{}: exceeds the {} MiB size limit'.format(path, limit // (1024 * 1024)))
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError('{}: exceeds the {} MiB size limit'.format(path, limit // (1024 * 1024)))
    return data


def load_document(path):
    source = read_input(path, MAX_SPEC_BYTES).decode('utf-8-sig')
    extension = os.path.splitext(path)[1].lower()
    value = json.loads(source, object_pairs_hook=_no_duplicates) if extension == '.json' or (extension not in ('.yaml', '.yml') and source.lstrip().startswith('{')) else load_yaml(source)
    if not isinstance(value, dict) or not str(value.get('openapi', '')).startswith('3.'):
        raise ValueError('{}: expected an OpenAPI 3.x mapping'.format(path))
    return value


def merge_schema(first, second):
    """Combine two schemas the way allOf does: every constraint of both must hold."""
    result = dict(first)
    for key, value in second.items():
        if key == 'enum' and isinstance(result.get('enum'), list) and isinstance(value, list):
            allowed = set(canonical(v) for v in value)
            result['enum'] = [v for v in result['enum'] if canonical(v) in allowed]
        elif key == 'required' and isinstance(result.get('required'), list) and isinstance(value, list):
            result['required'] = sorted(set(result['required']) | set(value), key=str)
        elif key == 'properties' and isinstance(result.get('properties'), dict) and isinstance(value, dict):
            properties = dict(result['properties'])
            for name, child in value.items():
                if isinstance(properties.get(name), dict) and isinstance(child, dict):
                    properties[name] = merge_schema(properties[name], child)
                else:
                    properties[name] = child
            result['properties'] = properties
        else:
            result[key] = value
    return result


def unname(value):
    if isinstance(value, dict):
        return {k: unname(v) for k, v in value.items() if k != '_schema_name'}
    if isinstance(value, list):
        return [unname(v) for v in value]
    return value


MAX_EXPANSIONS = 200000


class Resolver:
    def __init__(self, document, warning):
        self.document = document
        self.warning = warning
        self.calls = 0

    def resolve(self, node, stack=()):
        self.calls += 1
        if self.calls > MAX_EXPANSIONS:
            raise ValueError('schema expansion too large (shared references multiply); simplify or bundle the spec')
        if not isinstance(node, dict):
            return {}
        node = dict(node)
        if '$ref' in node:
            ref = node.pop('$ref')
            if not isinstance(ref, str):
                raise ValueError('$ref must be a string')
            name = ref.rsplit('/', 1)[-1].replace('~1', '/').replace('~0', '~')
            if not ref.startswith('#'):
                self.warning(ref)
                return {'type': '__external__', '_schema_name': name}
            if ref in stack:
                return {'type': '__recursive__', 'name': name, '_schema_name': name}
            if ref != '#' and not ref.startswith('#/'):
                raise ValueError('invalid local reference: ' + ref)
            target = self.document
            try:
                for part in ref[2:].split('/') if ref != '#' else []:
                    part = part.replace('~1', '/').replace('~0', '~')
                    target = target[int(part)] if isinstance(target, list) else target[part]
            except (KeyError, IndexError, TypeError, ValueError):
                raise ValueError('unresolved local reference: ' + ref)
            merged = self.resolve(target, stack + (ref,))
            merged['_schema_name'] = name
            if not node:
                return merged
            merged.update(node)
            return self.resolve(merged, stack + (ref,))
        if 'allOf' in node:
            branches = node.pop('allOf')
            merged = {}
            for branch in list(branches) + [node]:
                merged = merge_schema(merged, self.resolve(branch, stack))
            node = merged
        # Resolve descendants while the reference stack is still active.
        if isinstance(node.get('properties'), dict):
            node['properties'] = {k: self.resolve(v, stack) for k, v in node['properties'].items()}
        for key in ('items', 'additionalProperties'):
            if isinstance(node.get(key), dict):
                node[key] = self.resolve(node[key], stack)
        for key in ('oneOf', 'anyOf'):
            if isinstance(node.get(key), list):
                node[key] = [self.resolve(v, stack) for v in node[key]]
        return node


BOUND_UP = ('maxLength', 'maxItems', 'maxProperties', 'maximum', 'exclusiveMaximum')
BOUND_DOWN = ('minLength', 'minItems', 'minProperties', 'minimum', 'exclusiveMinimum')
CONSTRAINTS = BOUND_UP + BOUND_DOWN + ('uniqueItems', 'pattern', 'multipleOf')


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def stricter(old, new):
    """Messages for constraints that a request now has to meet but did not before."""
    found = []
    for key in BOUND_UP + BOUND_DOWN:
        if key not in new:
            continue
        if key not in old:
            found.append('{} added'.format(key))
        elif number(old[key]) and number(new[key]):
            if (new[key] < old[key]) if key in BOUND_UP else (new[key] > old[key]):
                found.append('{} tightened'.format(key))
        elif old[key] != new[key]:
            found.append('{} changed'.format(key))
    if new.get('uniqueItems') is True and old.get('uniqueItems') is not True:
        found.append('uniqueItems added')
    for key in ('pattern', 'multipleOf'):
        if key in new and new[key] != old.get(key):
            found.append('{} changed or added'.format(key))
    if old.get('additionalProperties', True) is not False and new.get('additionalProperties') is False:
        found.append('additional properties no longer accepted')
    if old.get('items', True) is not False and new.get('items') is False:
        found.append('array items no longer accepted')
    return found


def flatten(schema, resolver, request=False):
    result = {}
    honor_nullable = str(resolver.document.get('openapi', '')).startswith('3.0')

    def entry(kind, node, required, name, synthetic=False, placeholder=False):
        constraints = {k: node[k] for k in CONSTRAINTS if k in node}
        for key in ('additionalProperties', 'items'):
            if isinstance(node.get(key), bool):
                constraints[key] = node[key]
        return {'type': kind, 'format': node.get('format'), 'required': bool(required),
                'nullable': False, 'enum': node.get('enum'), 'schema_name': name,
                'deprecated': bool(node.get('deprecated')), 'constraints': constraints,
                'synthetic': synthetic, 'placeholder': placeholder,
                'union': {k: unname(node[k]) for k in ('oneOf', 'anyOf') if k in node}}

    def walk(node, path, required, inherited, synthetic=False):
        node = resolver.resolve(node)
        name = node.get('_schema_name', inherited)
        kind = node.get('type', 'object' if 'properties' in node else None)
        nullable = honor_nullable and bool(node.get('nullable'))
        if isinstance(kind, list):
            nullable = nullable or 'null' in kind
            types = sorted(v for v in kind if v != 'null')
            kind = types[0] if len(types) == 1 else (types or 'null')
        result[path] = entry(kind, node, required, name, synthetic)
        result[path]['nullable'] = nullable
        if 'oneOf' in node or 'anyOf' in node:
            return
        properties = node.get('properties', {})
        for key, child in properties.items():
            walk(child, path + '.' + key if path else key, key in node.get('required', []), name)
        if request:
            # A required name with no property definition still constrains requests.
            for key in node.get('required', []):
                if isinstance(key, str) and key not in properties:
                    result[path + '.' + key if path else key] = entry(None, {}, True, name, False, True)
        if isinstance(node.get('items'), dict):
            walk(node['items'], path + '[]', True, name, True)
        if isinstance(node.get('additionalProperties'), dict):
            walk(node['additionalProperties'], path + '{}', True, name, True)

    walk(schema, '', False, None)
    return result


def field_name(path):
    return re.sub(r'(\[\]|\{\})+$', '', path.rsplit('.', 1)[-1])


def type_set(kind):
    if kind is None:
        return None
    return set(kind) if isinstance(kind, list) else {kind}


def type_break(x, y, request):
    if (x['type'], x['format']) == (y['type'], y['format']):
        return False
    if not request:
        return True
    old, new = type_set(x['type']), type_set(y['type'])
    if new is not None:
        accepted = set(new) | ({'integer'} if 'number' in new else set())
        if old is None or not old <= accepted:
            return True
    return bool(y['format']) and y['format'] != x['format']


def operations(document, externals=None):
    result = {}
    for path, item in document.get('paths', {}).items():
        # Path Item Objects may themselves be shared through local references.
        item = Resolver(document, (externals.append if externals is not None else (lambda ref: None))).resolve(item)
        for method, operation in item.items():
            if method.lower() in ('get', 'put', 'post', 'delete', 'patch', 'head', 'options', 'trace'):
                result[(method.upper(), re.sub(r'\{[^}]+\}', '{}', path))] = (method.upper() + ' ' + path, item, operation)
    return result


def success(code):
    return str(code).lower() == 'default' or bool(re.fullmatch(r'2[0-9xX]{2}', str(code)))


def compare(old, new, ignore=()):
    findings, additions = [], []
    ignored = set(ignore)

    def emit(rule, op, location, message, before=None, after=None, name=None, field=None):
        if rule in ignored:
            return
        record = dict(rule=rule, severity=RULES[rule][0], op=op, location=location,
                      message=message, old=before, new=after, schema_name=name, field=field)
        (additions if rule == 'SS-12' else findings).append(record)

    external_paths = []
    old_ops, new_ops = operations(old, external_paths), operations(new, external_paths)
    for ref in sorted(set(external_paths)):
        emit('SS-90', 'paths', '$ref', 'External path item reference skipped: ' + ref, ref, ref)
    if canonical(old.get('webhooks', {})) != canonical(new.get('webhooks', {})):
        emit('SS-90', 'webhooks', 'webhooks',
             'Webhooks changed; construct not compared.', old.get('webhooks', {}), new.get('webhooks', {}))
    for key in sorted(old_ops.keys() - new_ops.keys()):
        emit('SS-01', old_ops[key][0], 'operation', 'Operation removed.')
    for key in sorted(new_ops.keys() - old_ops.keys()):
        emit('SS-12', new_ops[key][0], 'operation', 'Operation added.')
    for key in sorted(old_ops.keys() & new_ops.keys()):
        op, old_item, a = old_ops[key]
        _, new_item, b = new_ops[key]
        seen = set()

        def warning(ref):
            if ref not in seen:
                seen.add(ref)
                emit('SS-90', op, '$ref', 'External reference skipped: ' + ref, ref, ref)

        ra, rb = Resolver(old, warning), Resolver(new, warning)
        a, b = ra.resolve(a), rb.resolve(b)
        # These constructs are not diffed semantically. Surface changes for review
        # rather than treating an unsupported comparison as a compatibility verdict.
        for construct, before, after in (
                ('security', a.get('security', old.get('security', [])),
                 b.get('security', new.get('security', []))),
                ('callbacks', a.get('callbacks', {}), b.get('callbacks', {}))):
            if canonical(before) != canonical(after):
                emit('SS-90', op, construct, construct.capitalize() +
                     ' changed; construct not compared.', before, after)
        if b.get('deprecated') and not a.get('deprecated'):
            emit('SS-11', op, 'operation', 'Operation newly deprecated.', False, True)

        def schemas(before, after, context, request, focused=True):
            left, right = flatten(before, ra, request), flatten(after, rb, request)

            def opaque(node):
                return node['type'] in ('__external__', '__recursive__') or bool(node['union'])

            def hidden(path, other):
                return any(opaque(node) and path != parent and
                           (not parent or path.startswith(parent + '.') or path.startswith(parent + '[]') or path.startswith(parent + '{}'))
                           for parent, node in other.items())

            # A reference or union boundary cannot establish removal of descendants.
            left = {path: node for path, node in left.items() if not hidden(path, right)}
            right = {path: node for path, node in right.items() if not hidden(path, left)}
            removed, added = set(left) - set(right), set(right) - set(left)
            paired = set()
            for path in sorted(removed):
                if not path or not focused or request:
                    continue
                field = field_name(path)
                parent = path.rsplit('.', 1)[0] if '.' in path else ''
                candidates = []
                for candidate in sorted(added - paired):
                    other_parent = candidate.rsplit('.', 1)[0] if '.' in candidate else ''
                    other = field_name(candidate)
                    normalize = lambda value: re.sub(r'[_-]', '', value.lower())
                    if parent == other_parent and left[path]['type'] == right[candidate]['type'] and (normalize(field) == normalize(other) or difflib.SequenceMatcher(None, field, other).ratio() >= .8):
                        candidates.append(candidate)
                if candidates:
                    candidate = candidates[0]
                    paired.add(candidate)
                    emit('SS-09', op, context + ': ' + path,
                         "Field '{}' removed; '{}' added (likely rename); clients break either way.".format(field, candidate.rsplit('.', 1)[-1]),
                         left[path], right[candidate], left[path]['schema_name'], field)
                else:
                    emit('SS-02', op, context + ': ' + path, "Field '{}' removed.".format(field), left[path], None, left[path]['schema_name'], field)
            for path in sorted(added - paired):
                if not path:
                    continue
                node = right[path]
                if node['synthetic']:
                    continue
                field = field_name(path)
                parent = path.rsplit('.', 1)[0] if '.' in path else ''
                breaking = request and node['required'] and not node['synthetic'] and parent in left
                rule = 'SS-04' if breaking else 'SS-12'
                emit(rule, op, context + ': ' + path, "Field '{}' added{}.".format(field, ' and required' if rule == 'SS-04' else ''), None, node, node['schema_name'], field)
            for path in sorted(left.keys() & right.keys()):
                x, y = left[path], right[path]
                field = field_name(path) if path else None
                location = context + (': ' + path if path else '')
                args = (x, y, x['schema_name'] or y['schema_name'], field)
                if not opaque(x) and not opaque(y) and not x['placeholder'] and not y['placeholder'] and type_break(x, y, request):
                    emit('SS-03', op, location, 'Type or format changed.', *args)
                if request and not x['required'] and y['required']:
                    emit('SS-04', op, location, 'Input became required.', *args)
                if request and x['nullable'] and not y['nullable']:
                    emit('SS-04', op, location, 'Input no longer accepts null.', *args)
                if not request and focused and ((x['required'] and not y['required']) or (not x['nullable'] and y['nullable'])):
                    emit('SS-06', op, location, 'Response presence or nullability guarantee weakened.', *args)
                xe, ye = x['enum'], y['enum']
                xs = set(canonical(v) for v in xe) if xe is not None else None
                ys = set(canonical(v) for v in ye) if ye is not None else None
                if request and ys is not None and (xs is None or xs - ys):
                    emit('SS-05', op, location, 'Accepted enum values narrowed.', *args)
                if not request and xs is not None and (ys is None or ys - xs):
                    emit('SS-08', op, location, 'Response enum values added.', *args)
                if request:
                    for note in stricter(x['constraints'], y['constraints']):
                        emit('SS-04', op, location, 'Input constraint tightened: {}.'.format(note), *args)
                if canonical(x['union']) != canonical(y['union']):
                    before_set = set(canonical(b) for group in x['union'].values() for b in group)
                    after_set = set(canonical(b) for group in y['union'].values() for b in group)
                    if request and before_set - after_set and len(after_set) < len(before_set):
                        emit('SS-05', op, location, 'Accepted oneOf/anyOf alternative removed.', *args)
                    elif before_set != after_set:
                        emit('SS-08', op, location, 'oneOf/anyOf changed (compared as opaque).', *args)
                if y['deprecated'] and not x['deprecated']:
                    emit('SS-11', op, location, 'Field newly deprecated.', *args)

        def parameters(item, operation, resolver, label):
            names = re.findall(r'\{([^}]+)\}', label.split(' ', 1)[1])
            result = {}
            for parameter in item.get('parameters', []) + operation.get('parameters', []):
                parameter = resolver.resolve(parameter)
                name = parameter.get('name')
                # A path parameter is identified by its position, so renaming {id} to {orderId} is not a change on the wire.
                key = (parameter.get('in'), names.index(name) if parameter.get('in') == 'path' and name in names else name)
                result[key] = parameter
            return result

        pa, pb = parameters(old_item, a, ra, old_ops[key][0]), parameters(new_item, b, rb, new_ops[key][0])
        for pkey in sorted(pa.keys() - pb.keys(), key=str):
            x = pa[pkey]
            emit('SS-90', op, 'parameter {} {}'.format(pkey[0], x.get('name')),
                 'Request parameter removed or relocated; construct not compared.', x, None)
        for pkey in sorted(pb, key=str):
            y = pb[pkey]
            context = 'parameter {} {}'.format(pkey[0], pb[pkey].get('name'))
            if pkey not in pa:
                if y.get('required'):
                    emit('SS-04', op, context, 'New required parameter.', None, y, None, y.get('name'))
                continue
            x = pa[pkey]
            if y.get('required') and not x.get('required'):
                emit('SS-04', op, context, 'Parameter became required.', x, y, None, y.get('name'))
            start = len(findings)
            schemas(x.get('schema', {}), y.get('schema', {}), context, True)
            for finding in findings[start:]:
                if finding['field'] is None:
                    finding['field'] = y.get('name')

        def media(x, y, context, request, focused=True):
            if not request and canonical(x.get('headers', {})) != canonical(y.get('headers', {})):
                emit('SS-90', op, context + ' headers',
                     'Response headers changed; construct not compared.', x.get('headers', {}), y.get('headers', {}))
            xc, yc = x.get('content', {}), y.get('content', {})
            for mime in sorted(xc.keys() - yc.keys()):
                emit('SS-10', op, context + ' ' + mime, 'Media type removed.', mime, None)
            for mime in sorted(xc.keys() & yc.keys()):
                schemas(xc[mime].get('schema', {}), yc[mime].get('schema', {}), context + ' ' + mime, request, focused)

        old_body = ra.resolve(a.get('requestBody', {}))
        new_body = rb.resolve(b.get('requestBody', {}))
        if new_body.get('required') and not old_body.get('required'):
            emit('SS-04', op, 'request body', 'Request body became required.', False, True)
        media(old_body, new_body, 'request body', True)
        ar = {str(k): v for k, v in a.get('responses', {}).items()}
        br = {str(k): v for k, v in b.get('responses', {}).items()}
        wildcards = {k.upper(): k for k in br if re.fullmatch(r'[1-5][xX]{2}', k)}
        for code in sorted(ar.keys() - br.keys()):
            if code.lower() == 'default' or not success(code):
                continue
            cover = wildcards.get(code[0] + 'XX')
            if cover:
                media(ra.resolve(ar[code]), rb.resolve(br[cover]), 'response ' + code, False, True)
            else:
                emit('SS-07', op, 'response ' + code, 'Success response status removed.', code, None)
        for code in sorted(ar.keys() & br.keys()):
            media(ra.resolve(ar[code]), rb.resolve(br[code]), 'response ' + code, False, success(code))
    # Avoid duplicate warnings produced by repeated references and preserve stable output.
    return {'findings': findings, 'additions': additions}


def model_name(name):
    name = (name or '').lower()
    return re.sub(r'(?:(?:model|dto|response|request|entity))+$', '', name)


def strip_line_comment(line):
    quote = None
    i = 0
    while i < len(line):
        char = line[i]
        if quote and char == '\\':
            i += 2
            continue
        if quote:
            if char == quote:
                quote = None
        elif char in "\"'`":
            quote = char
        elif line[i:i + 2] == '//':
            return line[:i]
        i += 1
    return line


def camel(name):
    parts = re.split(r'[_-]+', name)
    return parts[0] + ''.join(p[:1].upper() + p[1:] for p in parts[1:]) if len(parts) > 1 else name


def trace_clients(report, directories):
    eligible = [f for f in report['findings'] if f['rule'] in ('SS-02', 'SS-03', 'SS-05', 'SS-06', 'SS-09') and f['field'] and len(f['field']) >= 2]
    for finding in eligible:
        finding['clients'] = []
        finding['clients_more'] = 0
    hits = {}
    for directory in directories:
        if not os.path.isdir(directory):
            raise ValueError('client directory does not exist: ' + directory)
        scan_root = os.path.realpath(directory)
        for root, dirs, files in os.walk(scan_root):
            resolve_input(root, scan_root)
            dirs[:] = sorted(d for d in dirs if d not in ('node_modules', '.dart_tool', 'build', 'dist', '.git'))
            for filename in sorted(files):
                if os.path.splitext(filename)[1] not in ('.dart', '.ts', '.tsx', '.js'):
                    continue
                path = os.path.join(root, filename)
                text = read_input(path, MAX_CLIENT_BYTES, scan_root).decode('utf-8', errors='replace')
                # Block comments are blanked but keep their line breaks so line numbers stay true.
                text = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), text, flags=re.S)
                lines = [strip_line_comment(line) for line in text.splitlines()]
                owners, current = [], None
                for line in lines:
                    found = re.findall(r'\b(?:class|interface|type|enum|mixin)\s+(\w+)', line)
                    if found:
                        current = found[-1]
                    owners.append(current)
                generated = filename.endswith(('.g.dart', '.freezed.dart', '.gr.dart')) or '.generated.' in filename or 'generated' in os.path.relpath(path, scan_root).replace('\\', '/').split('/')[:-1]
                for finding in eligible:
                    field = finding['field']
                    wanted = model_name(finding['schema_name']) if finding['schema_name'] else None
                    names = [field] + [v for v in (camel(field),) if v != field]
                    alternatives = '|'.join(re.escape(n) for n in names)
                    quoted = re.compile(r"(['\"])(" + alternatives + r")\1")
                    declaration = re.compile(r'(?<!\w)(' + alternatives + r')\s*\??\s*:|\b(?:(?:final|late|var)\s+)*[\w<>?,\[\]]+\s+(' + alternatives + r')\s*[;=]')
                    member = re.compile(r'\.(' + alternatives + r')(?!\w)')
                    for number, line in enumerate(lines, 1):
                        high = bool(wanted) and owners[number - 1] is not None and model_name(owners[number - 1]) == wanted
                        found = quoted.search(line)
                        if found:
                            reason = "quoted key '{}'".format(found.group(2))
                        else:
                            found = declaration.search(line)
                            if found:
                                reason = 'property declaration ' + (found.group(1) or found.group(2))
                            else:
                                found = member.search(line) if high else None
                                reason = 'member access .' + found.group(1) if found else None
                        if reason:
                            hits.setdefault(id(finding), (finding, []))[1].append(dict(
                                path=os.path.relpath(path, scan_root).replace('\\', '/'), line=number,
                                confidence='high' if high else 'low', message=reason + (' (generated file)' if generated else ''),
                                generated=generated))
    for finding, found in hits.values():
        found.sort(key=lambda h: (h['generated'], h['path'], h['line']))
        finding['clients'] = [{k: v for k, v in h.items() if k != 'generated'} for h in found[:50]]
        finding['clients_more'] = max(0, len(found) - 50)


def counts(report):
    found = {severity: sum(f['severity'] == severity for f in report['findings']) for severity in ('error', 'warn', 'info')}
    found['info'] += len(report['additions'])
    return found


def render(report, output_format):
    if output_format == 'json':
        return json.dumps(report, indent=2, ensure_ascii=False)
    lines = []
    records = report['findings'] + report['additions']
    for finding in records:
        if output_format == 'markdown' and finding in report['additions'] and (not lines or '## additions' not in lines):
            lines.append('## additions')
        title = '{} {} {}'.format(finding['severity'].upper(), finding['rule'], finding['op'])
        lines.extend([('### ' if output_format == 'markdown' else '') + title,
                      '  ' + finding['location'], '  ' + finding['message']])
        for hit in finding.get('clients', []):
            lines.append('  [{}] {}:{}  {}'.format('CRITICAL' if hit['confidence'] == 'high' else 'POSSIBLE', hit['path'], hit['line'], hit['message']))
        if finding.get('clients_more'):
            lines.append('  ... and {} more'.format(finding['clients_more']))
        lines.append('  Fix: ' + FIXES[finding['rule']])
    for note in report.get('notes', []):
        lines.append('note: ' + note)
    c = counts(report)
    lines.append('schemaproof: {} breaking, {} warnings, {} info'.format(c['error'], c['warn'], c['info']))
    return '\n'.join(lines)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure') and not stream.isatty():
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    diff = sub.add_parser('diff')
    diff.add_argument('old')
    diff.add_argument('new')
    diff.add_argument('--client', nargs='+', action='append', default=[])
    diff.add_argument('--format', choices=('text', 'json', 'markdown'), default='text')
    diff.add_argument('--fail-on', choices=('breaking', 'warn', 'never'), default='breaking')
    diff.add_argument('--ignore', nargs='+', choices=sorted(RULES), default=[])
    sub.add_parser('rules')
    explain = sub.add_parser('explain')
    explain.add_argument('rule', choices=sorted(RULES))
    args = parser.parse_args(argv)
    try:
        if args.command == 'rules':
            print('\n'.join('{} {} {}'.format(k, *RULES[k]) for k in sorted(RULES)))
            return 0
        if args.command == 'explain':
            print('{}: {}\nFix: {}'.format(args.rule, DOCS[args.rule], FIXES[args.rule]))
            return 0
        report = compare(load_document(args.old), load_document(args.new), args.ignore)
        trace_clients(report, [directory for group in args.client for directory in group])
        print(render(report, args.format))
        c = counts(report)
        return int(args.fail_on != 'never' and (c['error'] > 0 or (args.fail_on == 'warn' and c['warn'] > 0)))
    except (ValueError, OSError, RecursionError, TypeError, KeyError, AttributeError) as error:
        print('schemaproof: input error: {}'.format(error), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
