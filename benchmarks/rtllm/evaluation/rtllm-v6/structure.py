"""Проверка цепей двух DFF по lowered netlist; физический CDC не моделируется."""
def crossing_stages(module, source_clock, dest_clock, output_name, source_control=None):
    ports=module['ports']; cells=module['cells']
    if any(p not in ports for p in (source_clock,dest_clock,output_name)):
        return {'status':'inconclusive','reason':'expected_ports_unavailable'}
    srcclk=tuple(ports[source_clock]['bits']); dstclk=tuple(ports[dest_clock]['bits'])
    seq={}; back={}
    for name,c in cells.items():
        con=c['connections']; typ=c['type'].lower()
        if 'dff' in typ and 'D' in con and 'Q' in con:
            seq[name]={'d':set(con['D']),'q':set(con['Q']),'clock':tuple(con.get('CLK',con.get('C',[]))),
                       'control':set(b for p,bits in con.items() if p not in ('D','Q','CLK','C') for b in bits)}
        elif 'mem' not in typ:
            ins={b for p,bits in con.items() if c.get('port_directions',{}).get(p)=='input' for b in bits}
            for p,bits in con.items():
                if c.get('port_directions',{}).get(p)=='output':
                    for b in bits:back.setdefault(b,set()).update(ins)
    def cone(bits,through_ff=False):
        found=set(bits); work=list(bits)
        while work:
            b=work.pop(); extra=set(back.get(b,set()))
            if through_ff:
                for ff in seq.values():
                    if b in ff['q']:extra.update(ff['d']|ff['control'])
            for p in extra-found:found.add(p);work.append(p)
        return found
    src=[]
    for name,ff in seq.items():
        if ff['clock']!=srcclk:continue
        if source_control and not cone(ff['d']) & set(ports[source_control]['bits']):continue
        src.append(ff)
    sourcebits=set().union(*(ff['q'] for ff in src)) if src else set()
    relevant=cone(ports[output_name]['bits'],True)
    dst={n:ff for n,ff in seq.items() if ff['clock']==dstclk}
    def length(name,seen):
        if name in seen:return 0
        ff=dst[name]
        if cone(ff['d'])&sourcebits:return 1
        previous=[n for n,p in dst.items() if n!=name and ff['d'] and ff['d']<=p['q']]
        return max((1+length(n,seen|{name}) for n in previous if length(n,seen|{name})>0),default=0)
    lengths={n:length(n,set()) for n,ff in dst.items() if ff['q']&relevant}
    maximum=max(lengths.values(),default=0)
    # Наличие второй цепи не оправдывает использование первой ступени в логике флага.
    unsafe=[]
    for first in (n for n in lengths if lengths[n]==1):
        bits=dst[first]['q']
        if bits & cone(ports[output_name]['bits']):
            unsafe.append({'first_stage':first,'use':'combinational_output'})
        for other,ff in dst.items():
            if other==first or not ff['q']&relevant:continue
            if bits & cone(ff['d']|ff['control']) and not (ff['d'] and ff['d']<=bits):
                unsafe.append({'first_stage':first,'use':'logic_before_second_stage','consumer':other})
    return {'status':'fail' if unsafe else 'pass' if maximum>=2 else 'fail' if maximum==1 else 'inconclusive',
            'source_clock':source_clock,'destination_clock':dest_clock,'output':output_name,
            'max_observed_direct_dff_chain':maximum,'chains':lengths,'unsafe_first_stage_uses':unsafe,
            'scope':'direct register chain in lowered netlist; not physical metastability proof'}

def assess(netlist,case):
    m=netlist['modules'].get(case['target_module'])
    if m is None:return {'status':'inconclusive','reason':'top_module_missing'}
    title=case['title']
    if title=='asyn_fifo':
        checks=[crossing_stages(m,'rclk','wclk','wfull'),crossing_stages(m,'wclk','rclk','rempty')]
    elif title=='synchronizer':checks=[crossing_stages(m,'clk_a','clk_b','dataout','data_en')]
    else:return {'status':'not_applicable'}
    return {'status':'fail' if any(c['status']=='fail' for c in checks) else 'pass' if all(c['status']=='pass' for c in checks) else 'inconclusive','crossings':checks}
