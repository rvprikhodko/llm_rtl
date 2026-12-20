"""Структурные критерии сумматоров по иерархическому Yosys netlist.

Имена модулей и внутренних сигналов не являются доказательством.
Это проверка RTL-архитектуры до flatten и технологической оптимизации,
а не измерение задержки готовой схемы.
"""


def signature(module, width):
    ports = module.get('ports', {})
    operands = [n for n, p in ports.items() if p['direction'] == 'input' and len(p['bits']) == width]
    sums = [n for n, p in ports.items() if p['direction'] == 'output' and len(p['bits']) == width]
    carries_in = [n for n, p in ports.items() if p['direction'] == 'input' and len(p['bits']) == 1]
    carries_out = [n for n, p in ports.items() if p['direction'] == 'output' and len(p['bits']) == 1]
    if len(operands) != 2 or len(sums) != 1 or len(carries_in) != 1 or not carries_out:
        return None
    return {'operands': operands, 'sum': sums[0], 'cin': carries_in[0], 'couts': carries_out}


def bit_graph(module):
    back, drivers = {}, {}
    supported = True
    for name, cell in module.get('cells', {}).items():
        con = cell['connections']
        typ = cell['type']
        direction = cell.get('port_directions', {})
        for port, bits in con.items():
            if direction.get(port) != 'output':
                continue
            for i, bit in enumerate(bits):
                drivers[bit] = (name, cell, i)
                incoming = set()
                for inp, values in con.items():
                    if direction.get(inp) != 'input':
                        continue
                    if typ in ('$and', '$or', '$xor', '$xnor', '$not', '$pos'):
                        if i < len(values):
                            incoming.add(values[i])
                        elif values and cell.get('parameters', {}).get(inp + '_SIGNED', '').endswith('1'):
                            incoming.add(values[-1])
                    else:
                        incoming.update(values)
                back[bit] = incoming
        if typ not in ('$and', '$or', '$xor', '$xnor', '$not', '$pos', '$reduce_and', '$reduce_or', '$reduce_xor', '$logic_and', '$logic_or', '$logic_not'):
            supported = False
    return back, drivers, supported


def expanded(module, modules):
    """Раскрыть дочерние блоки внутри выбранного 16-битного блока."""
    import copy
    result = {'ports': copy.deepcopy(module['ports']), 'cells': {}}
    used = [b for p in module['ports'].values() for b in p['bits'] if isinstance(b, int)]
    used += [b for c in module.get('cells', {}).values() for bits in c['connections'].values() for b in bits if isinstance(b, int)]
    fresh = [max(used, default=1) + 1]
    def visit(current, mapping, prefix, seen):
        def mapped(bit):
            if not isinstance(bit, int):
                return bit
            if bit not in mapping:
                mapping[bit] = fresh[0]
                fresh[0] += 1
            return mapping[bit]
        for name, cell in current.get('cells', {}).items():
            typ = cell['type']
            con = {p: [mapped(b) for b in bits] for p, bits in cell['connections'].items()}
            if typ in modules:
                if typ in seen:
                    raise ValueError('Recursive module hierarchy')
                child = modules[typ]
                childmap = {}
                for p, port in child['ports'].items():
                    values = con.get(p, [])
                    for i, bit in enumerate(port['bits']):
                        if isinstance(bit, int) and i < len(values):
                            childmap[bit] = values[i]
                visit(child, childmap, prefix + name + '/', seen | {typ})
            else:
                primitive = copy.deepcopy(cell)
                primitive['connections'] = con
                result['cells'][prefix + name] = primitive
    allbits = {b for p in module['ports'].values() for b in p['bits'] if isinstance(b, int)}
    allbits |= {b for c in module.get('cells', {}).values() for bits in c['connections'].values() for b in bits if isinstance(b, int)}
    visit(module, {b: b for b in allbits}, '', set())
    return result


def lookahead(module, sig):
    ports = module['ports']
    a, b = [ports[n]['bits'] for n in sig['operands']]
    sums = ports[sig['sum']]['bits']
    cin = ports[sig['cin']]['bits'][0]
    back, drivers, supported = bit_graph(module)
    inputs = {bit for p in ports.values() if p['direction'] == 'input' for bit in p['bits']}

    def leaves(bit):
        seen, work, found = set(), [bit], set()
        while work:
            node = work.pop()
            if node in seen:
                continue
            seen.add(node)
            if node in inputs:
                found.add(node)
            elif node in back:
                work.extend(back[node])
        return found

    carry = []
    for i, sum_bit in enumerate(sums):
        driver = drivers.get(sum_bit)
        if not driver or driver[1]['type'] != '$xor':
            return {'status': 'inconclusive', 'reason': 'sum_xor_decomposition_unavailable', 'bit': i}
        _, cell, index = driver
        sides = []
        for port in ('A', 'B'):
            bits = cell['connections'].get(port, [])
            sides.append(bits[index] if index < len(bits) else '0')
        prop = [j for j, side in enumerate(sides) if leaves(side) == {a[i], b[i]}]
        if len(prop) != 1:
            return {'status': 'inconclusive', 'reason': 'bit_propagate_not_identified', 'bit': i}
        carry.append(sides[1 - prop[0]])
    if carry[0] != cin:
        return {'status': 'inconclusive', 'reason': 'carry_input_decomposition_unavailable'}
    if len(set(carry)) != len(carry):
        return {'status': 'inconclusive', 'reason': 'non_unique_carry_decomposition'}
    carried = {bit: i for i, bit in enumerate(carry)}
    dependencies = {}
    for i, start in enumerate(carry[1:], 1):
        seen, work, found = set(), list(back.get(start, [])), set()
        while work:
            bit = work.pop()
            if bit in seen:
                continue
            seen.add(bit)
            if bit in carried:
                found.add(carried[bit])
            elif bit not in inputs:
                work.extend(back.get(bit, []))
        dependencies[i] = sorted(found)
    serial = all(dependencies[i] == [i - 1] for i in range(1, len(carry)))
    if serial:
        return {'status': 'fail', 'reason': 'full_width_ripple_carry_in_required_cla', 'carry_dependencies': dependencies}
    if not supported:
        return {'status': 'inconclusive', 'reason': 'unsupported_cells_in_cla_proof', 'carry_dependencies': dependencies}
    if any(any(j >= i for j in deps) for i, deps in dependencies.items()):
        return {'status': 'inconclusive', 'reason': 'non_forward_carry_graph', 'carry_dependencies': dependencies}
    return {'status': 'pass', 'reason': 'observed_carry_lookahead_bypass', 'carry_dependencies': dependencies,
            'scope': 'Carry dependencies bypass previous-bit carry. No physical timing or fixed cell-name criterion.'}


def assess(netlist, case):
    modules = netlist.get('modules', {})
    top = modules.get(case['target_module'])
    if not top:
        return {'status': 'inconclusive', 'reason': 'top_missing'}
    width = 8 if case['id'] == 'RTLLM-GEN-008' else 16
    top_sums = [p['bits'] for p in top['ports'].values() if p['direction'] == 'output' and len(p['bits']) == 2 * width]
    if len(top_sums) != 1:
        return {'status': 'inconclusive', 'reason': 'top_sum_not_identified'}
    total = set(top_sums[0])
    blocks = []
    for name, cell in top.get('cells', {}).items():
        child = modules.get(cell['type'])
        if not child:
            continue
        sig = signature(child, width)
        if not sig:
            continue
        bits = cell['connections'].get(sig['sum'], [])
        if len(bits) == width and set(bits) <= total:
            blocks.append((name, cell, child, sig, set(bits)))
    pairs = [(a, b) for i, a in enumerate(blocks) for b in blocks[i + 1:]
             if not a[4] & b[4] and a[4] | b[4] == total]
    if not pairs:
        return {'status': 'fail', 'reason': 'required_two_half_width_instances_missing', 'width': width,
                'relevant_instances': [b[0] for b in blocks]}
    outcomes = []
    top_back, _, _ = bit_graph(top)
    def connected(bits, targets):
        seen, work = set(), list(bits)
        while work:
            bit = work.pop()
            if bit in targets:
                return True
            if bit in seen:
                continue
            seen.add(bit)
            work.extend(top_back.get(bit, []))
        return False
    for pair in pairs:
        chained = False
        for low, high in (pair, pair[::-1]):
            lo_carries = {bit for p in low[3]['couts'] for bit in low[1]['connections'][p]}
            if connected(high[1]['connections'][high[3]['cin']], lo_carries):
                chained = True
        if not chained:
            outcomes.append({'status': 'fail', 'reason': 'half_width_blocks_not_carry_chained'})
            continue
        checks = [lookahead(expanded(b[2], modules), b[3]) for b in pair] if width == 16 else [{'status': 'pass'} for b in pair]
        status = 'fail' if any(c['status'] == 'fail' for c in checks) else 'pass' if all(c['status'] == 'pass' for c in checks) else 'inconclusive'
        outcomes.append({'status': status, 'instances': [b[0] for b in pair], 'blocks': checks})
    chosen = next((o for o in outcomes if o['status'] == 'pass'), None)
    if chosen is None:
        chosen = next((o for o in outcomes if o['status'] == 'inconclusive'), outcomes[0])
    return {**chosen, 'scope': 'Required half-width hierarchy, relevant outputs, carry chain; CLA carry graph when required.'}
