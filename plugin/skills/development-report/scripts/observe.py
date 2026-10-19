"""Conservative AST observations; never imports sample code."""
import ast
from snapshot import InputError, digest, read


def observe(snapshot, criterion_ids, mappings, baseline):
    if not isinstance(mappings, list):
        raise InputError('invalid_mappings', 'mappings')
    allowed = {item['path']: item['sha256'] for item in snapshot.source_files}
    criteria = {item['id']: item for item in baseline['criteria']}
    indexed = {}
    for item in mappings:
        if not isinstance(item, dict) or set(item) != {'criterion_id', 'path', 'symbol', 'value_type', 'unit'}:
            raise InputError('invalid_mapping', 'mappings')
        cid = item['criterion_id']
        if not isinstance(cid, str) or cid not in criterion_ids or cid in indexed:
            raise InputError('mapping_criterion', 'mappings')
        if not isinstance(item['path'], str) or item['path'] not in allowed:
            raise InputError('mapping_path', cid)
        if not isinstance(item['symbol'], str) or not item['symbol'].isidentifier():
            raise InputError('mapping_symbol', cid)
        # A mapping cannot silently convert units or reinterpret a criterion's type.
        criterion = criteria[cid]
        if item['value_type'] != criterion['value_type'] or item['unit'] != criterion['unit']:
            raise InputError('mapping_type_unit', cid)
        indexed[cid] = item
    observations, evidence, payloads = [], [], {}
    for cid in criterion_ids:
        criterion = criteria[cid]
        obs = dict(criterion_id=cid, actual_value=None, value_type=criterion['value_type'],
                   unit=criterion['unit'], status='unavailable', method='python_ast_literal',
                   evidence_refs=[], reason='mapping_missing')
        item = indexed.get(cid)
        if item is not None:
            raw = read(snapshot.root / 'source' / item['path'], 'source')
            if digest(raw) != allowed[item['path']]:
                raise InputError('snapshot_changed', item['path'])
            try:
                source = raw.decode('utf-8')
                tree = ast.parse(source)
                definitions = [n for n in tree.body if isinstance(n, ast.Assign)
                               and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                               and n.targets[0].id == item['symbol']]
                stores = [n for n in ast.walk(tree) if isinstance(n, ast.Name)
                          and n.id == item['symbol'] and isinstance(n.ctx, (ast.Store, ast.Del))]
                bindings = [n for n in ast.walk(tree)
                            if (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                                and n.name == item['symbol'])
                            or (isinstance(n, ast.alias) and (n.asname or n.name.split('.')[0]) == item['symbol'])]
                if len(definitions) != 1 or len(stores) != 1 or bindings:
                    raise ValueError('unsupported_definition')
                node = definitions[0]
                wanted = {'integer': int, 'string': str}.get(item['value_type'])
                if not isinstance(node.value, ast.Constant) or wanted is None or type(node.value.value) is not wanted:
                    raise ValueError('unsupported_value')
                value = node.value.value
            except (UnicodeError, SyntaxError):
                obs['reason'] = 'source_unreadable'
            except ValueError as exc:
                obs['reason'] = str(exc)
            else:
                eid = f'source-{len(evidence) + 1}'
                location = f'evidence/{eid}.txt'
                excerpt = ''.join(source.splitlines(keepends=True)[node.lineno - 1:node.end_lineno]).encode('utf-8')
                payloads[location] = excerpt
                evidence.append(dict(id=eid, kind='source_excerpt', location=location,
                                     sha256=digest(excerpt), code_commit=snapshot.code_ref['commit'],
                                     criterion_ids=[cid], path=item['path'], file_hash=allowed[item['path']],
                                     start_line=node.lineno, end_line=node.end_lineno))
                obs.update(actual_value=value, status='observed', evidence_refs=[eid])
                obs.pop('reason')
        observations.append(obs)
    return observations, evidence, payloads
