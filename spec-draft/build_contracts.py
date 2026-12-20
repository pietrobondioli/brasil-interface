"""Builds spec-draft contracts from the behaviour docs. Rule text is copied from rules.*.md; cases are the doc example rows. Proposed for spec/domains/<d>/contract.json (feedback F1). Run: python3 -I spec-draft/build_contracts.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SOURCES = set(json.load(open(ROOT/'spec/catalog/sources.json'))['sources'] if isinstance(json.load(open(ROOT/'spec/catalog/sources.json'))['sources'], dict) else [s['id'] for s in json.load(open(ROOT/'spec/catalog/sources.json'))['sources']])

def rules_from_docs(d):
    out = {}
    for lang, f in (('pt-BR', 'rules.pt-br.md'), ('en', 'rules.en.md')):
        for line in (ROOT/'spec/domains'/d/f).read_text().splitlines():
            m = re.match(r'^\| `(%s\.R\d+)` \| (.*)$' % re.escape(d), line)
            if not m: continue
            cells = [c.strip() for c in m.group(2).split(' | ')]
            cells[-1] = cells[-1].rstrip(' |')
            stmt, applies, src, prov, status = cells[0], cells[1], cells[2], cells[3], cells[4]
            r = out.setdefault(m.group(1), {'id': m.group(1), 'text': {}})
            r['text'][lang] = stmt
            if lang == 'en':
                ids = [i for i in re.findall(r'`([a-z0-9-]+)`', src) if i in SOURCES]
                st = status if status in ('read', 'cited', 'unconfirmed') else 'read'
                r['provenance'] = prov if prov in ('official','consensus','convention','model') else 'convention'
                r['sources'] = [{'id': i, 'locator': src, 'status': st} for i in ids]
                r['appliesTo'] = applies
    return out

def T(pt, en): return {'pt-BR': pt, 'en': en}
TS = lambda: 'string'

def ws(target, inputs, weights, value, mp, char='digit', mod=11, mapWhen=None):
    d = {'type':'weighted-sum','target':target,'inputs':inputs,'charValue':char,'weights':weights,'productTransform':'none','modulus':mod,'value':value,'map':mp}
    if mapWhen: d['mapWhen'] = mapWhen
    return d

FUZZ = {'lengths':[0,20],'classes':['digits','separators','letters','lowercase','whitespace','unicode-digits','near-valid']}
def fn(kind, summary, params, returns, rules, errors, options=None, lean=None):
    f = {'kind':kind,'summary':summary,'params':params,'returns':{'type':returns},'rules':rules,'errors':errors}
    if options: f['options'] = options
    if lean: f['oracle'] = {'lean': lean, 'fuzz': FUZZ}
    return f
V = [{'name':'value','type':'string'}]
FORMATTED = [{'name':'formatted','type':'bool','default':False}]

class Cases:
    def __init__(s, d): s.d=d; s.n={}; s.items=[]
    def add(s, op, args, expect, rules, source, options=None, tags=None):
        fid=f'{s.d}.{op}'; s.n[fid]=s.n.get(fid,0)+1
        c={'id':f'{fid}.{s.n[fid]:04d}','fn':fid,'args':args}
        if options: c['options']=options
        c['expect']=expect; c['rules']=rules; c['source']=source
        if tags: c['tags']=tags
        s.items.append(c)
def sec(doc, loc): return {'kind':'secondary','doc':doc,'locator':loc}
def off(doc, loc): return {'kind':'official','doc':doc,'locator':loc}
def der(rule): return {'kind':'derived','rule':rule}
def conv(rule): return {'kind':'convention','rule':rule}
R=lambda v:{'returns':v}; E=lambda k:{'error':{'kind':k}}
GEN = lambda fnid, n=200: {'satisfies':{'fn':fnid,'repeat':n}}

def common_norm(c, op_valid, op_parse, op_format, d, valid_canon, masked_variants, bad_sep, R1, R2):
    """Convention rows every identifier doc lists in Edge cases."""
    c.add(op_valid, [''], R(False), [R1], conv('C-NORM-2'))
    c.add(op_valid, ['   '], R(False), [R1], conv('C-NORM-2'))
    for v in masked_variants: c.add(op_valid, [v], R(True), [R2], conv('C-NORM-3'), tags=['masked'])
    c.add(op_valid, [bad_sep], R(False), [R2], conv('C-NORM-3'))
    c.add(op_valid, [' '+valid_canon+' '], R(True), [R2], conv('C-NORM-2'), tags=['whitespace'])
    c.add(op_valid, ['　'+valid_canon], R(True), [R2], conv('C-NORM-2'), tags=['whitespace'])
    c.add(op_valid, [valid_canon[:3]+' '+valid_canon[3:]], R(False), [R2], conv('C-NORM-3'), tags=['whitespace'])
    fw = ''.join(chr(ord(ch)+0xFEE0) if ch.isdigit() else ch for ch in valid_canon)
    c.add(op_valid, [fw], R(False), [R1], conv('C-NORM-4'), tags=['unicode-digits'])
    ar = ''.join(chr(ord(ch)-48+0x0660) if ch.isdigit() else ch for ch in valid_canon)
    c.add(op_valid, [ar], R(False), [R1], conv('C-NORM-4'), tags=['unicode-digits'])
    c.add(op_valid, [valid_canon + ' '*250], R(False), [R1], conv('C-NORM-8'), tags=['length-cap'])
    c.add(op_valid, [52998224725], R(False), [R1], conv('C-NORM-1'), tags=['dynamic-only'])
    if op_parse:
        c.add(op_parse, [''], E('invalid_input'), [R1], conv('C-NORM-2'))
        c.add(op_parse, [52998224725], E('invalid_input'), [R1], conv('C-NORM-1'), tags=['dynamic-only'])
        c.add(op_parse, [valid_canon + ' '*250], E('invalid_input'), [R1], conv('C-NORM-8'), tags=['length-cap'])
    if op_format:
        c.add(op_format, ['   '], E('invalid_input'), [R1], conv('C-NORM-2'))

def write(d, contract):
    p = ROOT/'spec-draft/domains'/d; p.mkdir(parents=True, exist_ok=True)
    (p/'contract.json').write_text(json.dumps(contract, ensure_ascii=False, indent=1)+'\n')

def base(d, title, summary, prov, norm, types, rules, functions, cases):
    rr = rules_from_docs(d)
    for r in rules.get('descriptors', {}):
        rr[r]['descriptor'] = rules['descriptors'][r]
    for r in rules.get('docOnly', []): rr[r]['docOnly'] = True
    for r in rr.values(): r.pop('appliesTo', None)
    return {'$schema':'../../../spec/schema/contract.schema.json','domain':d,'status':'draft','specVersion':'0.1.0',
            'title':title,'summary':summary,'provenance':prov,'normalisation':norm,'types':types,
            'rules':sorted(rr.values(), key=lambda r:int(r['id'].split('.R')[1])),'functions':functions,'cases':cases.items}

COMP = {'10':'0','11':'0'}
# ---------------- CPF ----------------
c = Cases('cpf')
for v,s in [('111.444.777-35','s1 = 162, s2 = 204'),('280.012.389-38','s1 = 162, s2 = 201'),('145.382.206-20','s1 = 185, s2 = 220'),('123.456.789-09','s1 = 210, s2 = 255')]:
    c.add('isValid',[v],R(True),['cpf.R1','cpf.R2','cpf.R3','cpf.R4','cpf.R5'],sec('dr-a1','section A1, worked example ('+s+')'))
c.add('isValid',['529.982.247-25'],R(True),['cpf.R3','cpf.R4'],der('cpf.R3'))
c.add('isValid',['00000000191'],R(True),['cpf.R1','cpf.R3','cpf.R4'],der('cpf.R4'))
c.add('isValid',['52998224726'],R(False),['cpf.R4'],der('cpf.R4'))
c.add('isValid',['12345678900'],R(False),['cpf.R3'],der('cpf.R3'))
c.add('isValid',['11111111111'],R(False),['cpf.R5'],sec('dr-a1','section A1, all-same rule'))
c.add('isValid',['00000000000'],R(False),['cpf.R5'],sec('dr-a1','section A1, all-same rule'))
c.add('isValid',['5299822472'],R(False),['cpf.R1'],conv('C-NORM-7'))
c.add('isValid',['529982247250'],R(False),['cpf.R1'],conv('C-NORM-7'))
c.add('isValid',['191'],R(False),['cpf.R1'],conv('C-NORM-7'))
c.add('isValid',['529.982.247-2a'],R(False),['cpf.R1'],der('cpf.R1'))
c.add('isValid',['529.982.247-2A'],R(False),['cpf.R1'],der('cpf.R1'))
c.add('isValid',['00000000604'],R(True),['cpf.R11'],{'kind':'model','generator':'lean-cpf-model witness'})
c.add('isValid',['10000000604'],R(True),['cpf.R11'],{'kind':'model','generator':'lean-cpf-model witness'})
c.add('isValid',['95917961700'],R(True),['cpf.R11'],{'kind':'model','generator':'lean-cpf-model witness'})
c.add('isValid',['95917061700'],R(True),['cpf.R11'],{'kind':'model','generator':'lean-cpf-model witness'})
common_norm(c,'isValid','parse','format','cpf','52998224725',['52998224725',' 529.982.247-25 ','529 982 247 25','529.982247-25','529.982.247-25'],'529/982/247-25','cpf.R1','cpf.R2')
c.add('format',['52998224725'],R('529.982.247-25'),['cpf.R7'],der('cpf.R7'))
c.add('format',['12345678900'],R('123.456.789-00'),['cpf.R7'],conv('C-SIG-2'))
c.add('format',['529.982.247-25'],R('529.982.247-25'),['cpf.R7'],der('cpf.R7'))
c.add('format',['52998224725'],R('***.982.247-**'),['cpf.R8'],off('lei-15321-2025','art. 163'),options={'obfuscate':True})
c.add('format',['5299822472'],E('invalid_input'),['cpf.R1'],conv('C-NORM-7'))
c.add('format',['529/982/247-25'],E('invalid_input'),['cpf.R2'],conv('C-NORM-3'))
c.add('parse',['529.982.247-25'],R('52998224725'),['cpf.R9'],conv('C-NORM-6'))
c.add('parse',['12345678900'],R('12345678900'),['cpf.R9'],conv('C-SIG-2'))
c.add('parse',['529982247'],E('invalid_input'),['cpf.R1'],conv('C-NORM-7'))
c.add('parse',['529.982.247-2a'],E('invalid_input'),['cpf.R1'],der('cpf.R1'))
c.add('generate',[],GEN('cpf.isValid'),['cpf.R10'],conv('C-SIG-5'))
c.add('generate',[],{'matches':'^[0-9]{11}$'},['cpf.R10'],conv('C-NORM-6'))
c.add('generate',[],GEN('cpf.isValid'),['cpf.R10'],conv('C-SIG-5'),options={'formatted':True})
c.add('generate',[],{'matches':'^[0-9]{3}\\.[0-9]{3}\\.[0-9]{3}-[0-9]{2}$'},['cpf.R10'],conv('C-SIG-5'),options={'formatted':True})
c.add('format',['52998224725'],{'roundTrip':{'via':['cpf.format','cpf.parse']}},['cpf.R7','cpf.R9'],conv('C-SIG-3'))
c.add('getInfo',['529.982.247-25'],R({'fiscalRegion':'7','states':['ES','RJ']}),['cpf.R6'],der('cpf.R6'))
c.add('getInfo',['111.444.777-35'],R({'fiscalRegion':'7','states':['ES','RJ']}),['cpf.R6'],der('cpf.R6'))
c.add('getInfo',['00000000191'],R({'fiscalRegion':'1','states':['DF','GO','MS','MT','TO']}),['cpf.R6'],der('cpf.R6'))
c.add('getInfo',['145.382.206-20'],R({'fiscalRegion':'6','states':['MG']}),['cpf.R6'],der('cpf.R6'))
c.add('getInfo',['52998224726'],E('invalid_check_digit'),['cpf.R4'],conv('C-SIG-6'))
c.add('getInfo',['11111111111'],E('invalid_check_digit'),['cpf.R5'],conv('C-SIG-6'))
c.add('getInfo',['5299822472'],E('invalid_input'),['cpf.R1'],conv('C-SIG-6'))
cpf = base('cpf', T('CPF','CPF'), T('Cadastro de Pessoas Físicas da Receita Federal: 11 dígitos, 2 dígitos verificadores.','Receita Federal number for a natural person: 11 digits, 2 check digits.'),'consensus',
  {'separators':['.','-',' '],'alphabet':'digits','case':'none','length':[11],'padding':None,'mask':'ddd.ddd.ddd-dd','rejectAllSame':{'rule':'cpf.R5'}},
  {'CpfInfo':{'fiscalRegion':'string','states':'list<uf>'}},
  {'descriptors':{'cpf.R3':ws(10,list(range(1,10)),[10,9,8,7,6,5,4,3,2],'complement',COMP),
                  'cpf.R4':ws(11,list(range(1,11)),[11,10,9,8,7,6,5,4,3,2],'complement',COMP)},'docOnly':['cpf.R11']},
  {'isValid':fn('predicate',T('Diz se o valor é um CPF válido.','Tells whether the value is a valid CPF.'),V,'bool',['cpf.R1','cpf.R2','cpf.R3','cpf.R4','cpf.R5'],[],lean='Brasil.Cpf.isValid'),
   'format':fn('format',T('Formata como 000.000.000-00.','Formats as 000.000.000-00.'),V,'string',['cpf.R1','cpf.R2','cpf.R7','cpf.R8'],['invalid_input'],options=[{'name':'obfuscate','type':'bool','default':False,'rule':'cpf.R8'}]),
   'parse':fn('parse',T('Devolve a forma canônica (11 dígitos).','Returns the canonical form (11 digits).'),V,'string',['cpf.R1','cpf.R2','cpf.R9'],['invalid_input']),
   'generate':fn('generate',T('Gera um CPF válido. Só para dados de teste.','Generates a valid CPF. Test data only.'),[],'string',['cpf.R10'],[],options=FORMATTED),
   'getInfo':fn('inspect',T('Região fiscal (9º dígito) de um CPF válido.','Fiscal region (9th digit) of a valid CPF.'),V,'record<CpfInfo>',['cpf.R6'],['invalid_input','invalid_check_digit'])}, c)
write('cpf', cpf)

# ---------------- CNPJ ----------------
c = Cases('cnpj')
c.add('isValid',['12.ABC.345/01DE-35'],R(True),['cnpj.R1','cnpj.R4','cnpj.R5','cnpj.R6','cnpj.R7'],off('rfb-faq-cnpj-alfa','Q14 (sums 459, 424)'))
c.add('isValid',['12.345.678/000A-08'],R(True),['cnpj.R5','cnpj.R6','cnpj.R7'],off('rfb-faq-cnpj-alfa','Q23/Q24'))
c.add('isValid',['00.000.000/E08G-12'],R(True),['cnpj.R5','cnpj.R6'],sec('dr-a1','section A2, issued 31/07/2026'))
c.add('isValid',['11.222.333/0001-81'],R(True),['cnpj.R8','cnpj.R5','cnpj.R6'],der('cnpj.R6'))
c.add('isValid',['AA.345.678/0003-86'],R(True),['cnpj.R5','cnpj.R6','cnpj.R7'],der('cnpj.R6'))
c.add('isValid',['12abc34501de35'],R(True),['cnpj.R3'],conv('C-NORM-5'),tags=['lowercase'])
c.add('isValid',['12ABC34501DE3'],R(False),['cnpj.R1'],conv('C-NORM-7'))
c.add('isValid',['12ABC34501DE350'],R(False),['cnpj.R1'],conv('C-NORM-7'))
c.add('isValid',['12ABC34501DEA5'],R(False),['cnpj.R1'],conv('C-NORM-3'))
c.add('isValid',['12.ABC.345/01DE-36'],R(False),['cnpj.R6'],der('cnpj.R6'))
c.add('isValid',['11222333000182'],R(False),['cnpj.R6'],der('cnpj.R6'))
c.add('isValid',['61.222.333/0001-50'],R(True),['cnpj.R13'],der('cnpj.R13'))
c.add('isValid',['A1.222.333/0001-50'],R(True),['cnpj.R13'],der('cnpj.R13'))
c.add('isValid',['00.000.000/0001-91'],R(True),['cnpj.R5','cnpj.R6'],der('cnpj.R6'))
c.add('isValid',['12/ABC/345-01DE35'],R(True),['cnpj.R2'],conv('C-NORM-3'))
c.add('isValid',['12_ABC_34501DE35'],R(False),['cnpj.R2'],conv('C-NORM-3'))
c.add('isValid',['12abç34501DE35'],R(False),['cnpj.R3'],conv('C-NORM-5'))
c.add('isValid',['12ABC34501DE35'],R(True),['cnpj.R7'],conv('C-NORM-6'))
common_norm(c,'isValid','parse','format','cnpj','12ABC34501DE35',[' 12.ABC.345/01DE-35 ','12ABC.34501DE35','12.ABC.345/01DE-35'],'12_ABC_345/01DE-35','cnpj.R1','cnpj.R2')
c.add('format',['12ABC34501DE35'],R('12.ABC.345/01DE-35'),['cnpj.R9'],der('cnpj.R9'))
c.add('format',['12.ABC.345/01DE-35'],R('12.ABC.345/01DE-35'),['cnpj.R9'],der('cnpj.R9'))
c.add('format',['12abc34501de35'],R('12.ABC.345/01DE-35'),['cnpj.R3','cnpj.R9'],conv('C-NORM-5'))
c.add('format',['12ABC34501DE36'],R('12.ABC.345/01DE-36'),['cnpj.R9'],conv('C-SIG-2'))
c.add('format',['12ABC34501DE'],E('invalid_input'),['cnpj.R1'],conv('C-NORM-7'))
c.add('format',['12ABC34501DEA5'],E('invalid_input'),['cnpj.R1'],conv('C-NORM-3'))
c.add('parse',['12ABC34501DE35'],R('12ABC34501DE35'),['cnpj.R10'],conv('C-NORM-6'))
c.add('parse',['12abc34501de35'],R('12ABC34501DE35'),['cnpj.R3','cnpj.R10'],conv('C-NORM-5'))
c.add('parse',['12.ABC.345/01DE-35'],R('12ABC34501DE35'),['cnpj.R10'],conv('C-NORM-6'))
c.add('parse',['12ABC34501DE3'],E('invalid_input'),['cnpj.R1'],conv('C-NORM-7'))
c.add('format',['12ABC34501DE35'],{'roundTrip':{'via':['cnpj.format','cnpj.parse']}},['cnpj.R9','cnpj.R10'],conv('C-SIG-3'))
c.add('generate',[],GEN('cnpj.isValid'),['cnpj.R11'],conv('C-SIG-5'))
c.add('generate',[],{'matches':'^[0-9A-Z]{12}[0-9]{2}$'},['cnpj.R11'],conv('C-NORM-6'))
c.add('generate',[],GEN('cnpj.isValid'),['cnpj.R11'],conv('C-SIG-5'),options={'formatted':True})
c.add('generate',[],{'matches':'^[0-9A-Z]{2}\\.[0-9A-Z]{3}\\.[0-9A-Z]{3}/[0-9A-Z]{4}-[0-9]{2}$'},['cnpj.R11','cnpj.R9'],conv('C-SIG-5'),options={'formatted':True})
c.add('getInfo',['12ABC34501DE35'],R({'root':'12ABC345','branch':'01DE','checkDigits':'35'}),['cnpj.R12'],der('cnpj.R12'))
c.add('getInfo',['11.222.333/0001-81'],R({'root':'11222333','branch':'0001','checkDigits':'81'}),['cnpj.R12'],der('cnpj.R12'))
c.add('getInfo',['12ABC34501DE36'],E('invalid_check_digit'),['cnpj.R6'],conv('C-SIG-6'))
c.add('getInfo',['12ABC34501DE3'],E('invalid_input'),['cnpj.R1'],conv('C-SIG-6'))
W1=[5,4,3,2,9,8,7,6,5,4,3,2]; W2=[6]+W1
cnpj = base('cnpj', T('CNPJ','CNPJ'), T('Cadastro Nacional da Pessoa Jurídica: 14 caracteres, alfanumérico desde julho de 2026.','Receita Federal number for a legal entity: 14 characters, alphanumeric since July 2026.'),'consensus',
  {'separators':['.','/','-',' '],'alphabet':'alnum-upper','positionAlphabet':{'13-14':'digits'},'case':'upper','length':[14],'padding':None,'mask':'dd.ddd.ddd/dddd-dd'},
  {'CnpjInfo':{'root':'string','branch':'string','checkDigits':'string'}},
  {'descriptors':{'cnpj.R5':ws(13,list(range(1,13)),W1,'complement',COMP,char='ascii-minus-48'),
                  'cnpj.R6':ws(14,list(range(1,14)),W2,'complement',COMP,char='ascii-minus-48')},'docOnly':['cnpj.R13']},
  {'isValid':fn('predicate',T('Diz se o valor é um CNPJ válido (numérico ou alfanumérico).','Tells whether the value is a valid CNPJ (numeric or alphanumeric).'),V,'bool',['cnpj.R1','cnpj.R2','cnpj.R3','cnpj.R4','cnpj.R5','cnpj.R6','cnpj.R7'],[],lean='Brasil.Cnpj.isValid'),
   'format':fn('format',T('Formata como AA.AAA.AAA/AAAA-DD.','Formats as AA.AAA.AAA/AAAA-DD.'),V,'string',['cnpj.R1','cnpj.R2','cnpj.R3','cnpj.R9'],['invalid_input']),
   'parse':fn('parse',T('Devolve a forma canônica (14 caracteres, maiúsculas).','Returns the canonical form (14 characters, upper case).'),V,'string',['cnpj.R1','cnpj.R2','cnpj.R3','cnpj.R10'],['invalid_input']),
   'generate':fn('generate',T('Gera um CNPJ alfanumérico válido. Só para dados de teste.','Generates a valid alphanumeric CNPJ. Test data only.'),[],'string',['cnpj.R11'],[],options=FORMATTED),
   'getInfo':fn('inspect',T('Separa raiz, ordem e dígitos verificadores de um CNPJ válido.','Splits a valid CNPJ into root, branch and check digits.'),V,'record<CnpjInfo>',['cnpj.R12'],['invalid_input','invalid_check_digit'])}, c)
write('cnpj', cnpj)

# ---------------- PIS ----------------
c = Cases('pis')
for v,loc in [('100.27230.88-8','s = 135, r = 3'),('012.34567.89-7','s = 202, r = 4'),('120.12345.67-2','s = 119, r = 9'),('133.33333.33-2','s = 141, r = 9'),('170.33259.50-4','s = 150, r = 7')]:
    c.add('isValid',[v],R(True),['pis.R1','pis.R3','pis.R4','pis.R5'],sec('dr-a6','section A6 example ('+loc+')'))
for v in ['13333333332','00000000140','00000000060','12345678900','10000000008','11111111116','98765432103']:
    c.add('isValid',[v],R(True),['pis.R3','pis.R4','pis.R5'],der('pis.R4'))
c.add('isValid',['00000000000'],R(False),['pis.R6'],conv('DEC-62'))
c.add('isValid',['11111111111'],R(False),['pis.R5'],der('pis.R5'))
c.add('isValid',['10027230889'],R(False),['pis.R5'],der('pis.R5'))
c.add('isValid',['1002723088'],R(False),['pis.R1'],conv('C-NORM-7'))
c.add('isValid',['100272308880'],R(False),['pis.R1'],conv('C-NORM-7'))
c.add('isValid',['1002723088A'],R(False),['pis.R1'],der('pis.R1'))
common_norm(c,'isValid','parse','format','pis','10027230888',['10027230888',' 100.27230.88-8 ','100 27230 88 8'],'100/27230/88-8','pis.R1','pis.R2')
c.add('format',['10027230888'],R('100.27230.88-8'),['pis.R7'],der('pis.R7'))
c.add('format',['12345678901'],R('123.45678.90-1'),['pis.R7'],conv('C-SIG-2'))
c.add('format',['00000000000'],R('000.00000.00-0'),['pis.R7'],conv('C-SIG-2'))
c.add('format',['1002723088'],E('invalid_input'),['pis.R1'],conv('C-NORM-7'))
c.add('parse',['100.27230.88-8'],R('10027230888'),['pis.R8'],conv('C-NORM-6'))
c.add('parse',['1002723088'],E('invalid_input'),['pis.R1'],conv('C-NORM-7'))
c.add('format',['10027230888'],{'roundTrip':{'via':['pis.format','pis.parse']}},['pis.R7','pis.R8'],conv('C-SIG-3'))
c.add('generate',[],GEN('pis.isValid'),['pis.R9'],conv('C-SIG-5'))
c.add('generate',[],{'matches':'^[0-9]{11}$'},['pis.R9'],conv('C-NORM-6'))
c.add('generate',[],GEN('pis.isValid'),['pis.R9'],conv('C-SIG-5'),options={'formatted':True})
c.add('generate',[],{'matches':'^[0-9]{3}\\.[0-9]{5}\\.[0-9]{2}-[0-9]$'},['pis.R9'],conv('C-SIG-5'),options={'formatted':True})
PW=[3,2,9,8,7,6,5,4,3,2]
pis = base('pis', T('PIS/PASEP','PIS/PASEP'), T('Número PIS/PASEP/NIT do trabalhador: 11 dígitos, 1 dígito verificador.','Worker PIS/PASEP/NIT number: 11 digits, 1 check digit.'),'official',
  {'separators':['.','-',' '],'alphabet':'digits','case':'none','length':[11],'padding':None,'mask':'ddd.ddddd.dd-d','rejectAllSame':{'rule':'pis.R6'}},
  {},
  {'descriptors':{'pis.R4':ws(11,list(range(1,11)),PW,'complement',COMP)}},
  {'isValid':fn('predicate',T('Diz se o valor é um PIS/PASEP válido.','Tells whether the value is a valid PIS/PASEP.'),V,'bool',['pis.R1','pis.R2','pis.R3','pis.R4','pis.R5','pis.R6'],[],lean='Brasil.Pis.isValid'),
   'format':fn('format',T('Formata como 000.00000.00-0.','Formats as 000.00000.00-0.'),V,'string',['pis.R1','pis.R2','pis.R7'],['invalid_input']),
   'parse':fn('parse',T('Devolve a forma canônica (11 dígitos).','Returns the canonical form (11 digits).'),V,'string',['pis.R1','pis.R2','pis.R8'],['invalid_input']),
   'generate':fn('generate',T('Gera um PIS válido. Só para dados de teste.','Generates a valid PIS. Test data only.'),[],'string',['pis.R9'],[],options=FORMATTED)}, c)
write('pis', pis)

# ---------------- CNH ----------------
c = Cases('cnh')
for v,loc in [('62472927637','s1 = 212, s2 = 238'),('54321987682','s1 = 195, s2 = 255'),('98765432109','s1 = 285, s2 = 165'),('01234567807','s1 = 120, s2 = 240'),('32771318490','s1 = 174, s2 = 186')]:
    c.add('isValid',[v],R(True),['cnh.R4','cnh.R5','cnh.R7'],sec('dr-a3','section A3 item 2 ('+loc+')'))
c.add('isValid',['00000018200'],R(True),['cnh.R4','cnh.R5'],der('cnh.R5'))
c.add('isValid',['62472927630'],R(False),['cnh.R5'],der('cnh.R5'))
c.add('isValid',['98765432100'],R(False),['cnh.R5'],der('cnh.R5'))
c.add('isValid',['00000000000'],R(False),['cnh.R6'],der('cnh.R6'))
c.add('isValid',['11111111111'],R(False),['cnh.R6'],der('cnh.R6'))
c.add('isValid',['6247292763'],R(False),['cnh.R1'],conv('C-NORM-7'))
c.add('isValid',['624729276370'],R(False),['cnh.R1'],conv('C-NORM-7'))
c.add('isValid',['6247292763A'],R(False),['cnh.R2'],conv('C-NORM-3'))
c.add('isValid',['62472927637','x'][:1],R(True),['cnh.R7'],conv('C-NORM-6'))
common_norm(c,'isValid','parse',None,'cnh','62472927637',['62472 927637',' 62472927637 '],'624.729.276-37','cnh.R1','cnh.R3')
c.add('parse',['62472 927637'],R('62472927637'),['cnh.R10'],conv('C-NORM-6'))
c.add('parse',['6247292763'],E('invalid_input'),['cnh.R1'],conv('C-NORM-7'))
c.add('parse',['624.729.276-37'],E('invalid_input'),['cnh.R3'],conv('C-NORM-3'))
c.add('generate',[],GEN('cnh.isValid'),['cnh.R11'],conv('C-SIG-5'))
c.add('generate',[],{'matches':'^[0-9]{11}$'},['cnh.R11'],conv('C-NORM-6'))
c.add('format',['62472927637'],E('unsupported'),['cnh.R9'],conv('DEC-43'))
cnh = base('cnh', T('CNH','CNH'), T('Número de registro nacional da CNH: 11 posições, 2 dígitos verificadores.','National driver licence registration number: 11 positions, 2 check digits.'),'consensus',
  {'separators':[' '],'alphabet':'digits','case':'none','length':[11],'padding':None,'mask':None,'rejectAllSame':{'rule':'cnh.R6'}},
  {},
  {'descriptors':{'cnh.R4':{'type':'custom','lean':'Brasil.Cnh.checkDigits','steps':{'pt-BR':[rules_from_docs('cnh')['cnh.R4']['text']['pt-BR']],'en':[rules_from_docs('cnh')['cnh.R4']['text']['en']]}},
                  'cnh.R5':{'type':'custom','lean':'Brasil.Cnh.checkDigits','steps':{'pt-BR':[rules_from_docs('cnh')['cnh.R5']['text']['pt-BR']],'en':[rules_from_docs('cnh')['cnh.R5']['text']['en']]}}},'docOnly':['cnh.R8']},
  {'isValid':fn('predicate',T('Diz se o valor é um número de CNH válido.','Tells whether the value is a valid CNH number.'),V,'bool',['cnh.R1','cnh.R2','cnh.R3','cnh.R4','cnh.R5','cnh.R6','cnh.R7'],[],lean='Brasil.Cnh.isValid'),
   'format':fn('format',T('Sem máscara definida por fonte (DEC-43): levanta unsupported.','No sourced mask (DEC-43): raises unsupported.'),V,'string',['cnh.R9'],['unsupported']),
   'parse':fn('parse',T('Devolve a forma canônica (11 dígitos).','Returns the canonical form (11 digits).'),V,'string',['cnh.R1','cnh.R2','cnh.R3','cnh.R10'],['invalid_input']),
   'generate':fn('generate',T('Gera uma CNH válida. Só para dados de teste.','Generates a valid CNH. Test data only.'),[],'string',['cnh.R11'],[])}, c)
write('cnh', cnh)

# ---------------- voterId ----------------
c = Cases('voterId')
for v,loc in [('102345670388','item 1 (s1 = 195, s2 = 96)'),('004356870906','item 1 (s1 = 230, s2 = 72)'),('100000010116','item 1 (s1 = 11, s2 = 17)'),('100000080281','item 2 (s1 = 74, s2 = 88)')]:
    for m in (None,'permissive','strict'):
        c.add('isValid',[v],R(True),['voterId.R5','voterId.R6','voterId.R7','voterId.R8'],sec('dr-a4','section A4 '+loc),options={'mode':m} if m else None)
for v in ['100000010108','100000080280']:
    c.add('isValid',[v],R(True),['voterId.R7'],der('voterId.R7'))
    c.add('isValid',[v],R(True),['voterId.R7'],der('voterId.R7'),options={'mode':'permissive'})
    c.add('isValid',[v],R(False),['voterId.R7'],der('voterId.R7'),options={'mode':'strict'})
c.add('isValid',['100000010302'],R(True),['voterId.R7'],der('voterId.R7'))
c.add('isValid',['100000010302'],R(True),['voterId.R7'],der('voterId.R7'),options={'mode':'strict'})
c.add('isValid',['102345670389'],R(False),['voterId.R6'],der('voterId.R6'))
c.add('isValid',['102345672984'],R(False),['voterId.R4'],der('voterId.R4'))
c.add('isValid',['102345670088'],R(False),['voterId.R4'],der('voterId.R4'))
c.add('isValid',['102345672887'],R(True),['voterId.R3'],der('voterId.R3'))
c.add('isValid',['1023456703888'],R(False),['voterId.R9'],conv('DEC-60'))
c.add('isValid',['10234567038'],R(False),['voterId.R1'],conv('C-NORM-7'))
c.add('isValid',['10234567038A'],R(False),['voterId.R2'],conv('C-NORM-3'))
c.add('isValid',['102345670388'],E('invalid_argument'),['voterId.R8'],conv('C-OPT-2'),options={'mode':'loose'},tags=['bad-option-value'])
c.add('isValid',['garbage'],E('invalid_argument'),['voterId.R8'],conv('C-ERR-1'),options={'mode':'loose'},tags=['bad-option-value'])
common_norm(c,'isValid','parse',None,'voterId','102345670388',['1023 4567 0388',' 102345670388 '],'1023.4567.0388','voterId.R1','voterId.R2')
c.add('isValid',['1023-4567-0388'],R(False),['voterId.R2'],conv('C-NORM-3'))
c.add('getInfo',['102345670388'],R({'uf':'RJ'}),['voterId.R10'],der('voterId.R10'))
c.add('getInfo',['004356870906'],R({'uf':'SC'}),['voterId.R10'],der('voterId.R10'))
c.add('getInfo',['102345672887'],R({'uf':'Exterior'}),['voterId.R10'],der('voterId.R10'))
c.add('getInfo',['102345670389'],E('invalid_check_digit'),['voterId.R11'],conv('C-SIG-6'))
c.add('getInfo',['10234567038'],E('invalid_input'),['voterId.R11'],conv('C-SIG-6'))
c.add('getInfo',['102345672984'],E('invalid_input'),['voterId.R11'],conv('C-SIG-6'),tags=['open-point'])
c.add('parse',['1023 4567 0388'],R('102345670388'),['voterId.R12'],conv('C-NORM-3'))
c.add('parse',['102345672984'],R('102345672984'),['voterId.R12'],conv('C-SIG-2'))
c.add('parse',['10234567038'],E('invalid_input'),['voterId.R1'],conv('C-NORM-7'))
c.add('generate',[],GEN('voterId.isValid'),['voterId.R14'],conv('C-SIG-5'))
c.add('generate',[],{'matches':'^[0-9]{12}$'},['voterId.R14'],conv('C-NORM-6'))
c.add('format',['102345670388'],E('unsupported'),['voterId.R13'],conv('DEC-43'))
VMAP={'10':'0'}
VWHEN=[{'if':{'positions':[9,10],'in':['01','02']},'map':{'0':{'strict':'1','permissive':['0','1']}}}]
voter = base('voterId', T('Título de eleitor','Voter ID (título de eleitor)'), T('Número de inscrição eleitoral: 12 dígitos (sequência, UF, 2 DVs).','Voter registration number: 12 digits (sequence, UF, 2 check digits).'),'consensus',
  {'separators':[' '],'alphabet':'digits','case':'none','length':[12],'padding':None,'mask':None},
  {'VoterIdInfo':{'uf':'string'}},
  {'descriptors':{'voterId.R5':ws(11,list(range(1,9)),[2,3,4,5,6,7,8,9],'remainder',VMAP,mapWhen=VWHEN),
                  'voterId.R6':ws(12,[9,10,11],[7,8,9],'remainder',VMAP,mapWhen=VWHEN)}},
  {'isValid':fn('predicate',T('Diz se o valor é um título de eleitor válido.','Tells whether the value is a valid voter ID.'),V,'bool',['voterId.R1','voterId.R2','voterId.R3','voterId.R4','voterId.R5','voterId.R6','voterId.R7','voterId.R8','voterId.R9'],['invalid_argument'],options=[{'name':'mode','type':'enum<permissive,strict>','default':'permissive','rule':'voterId.R7'}],lean='Brasil.VoterId.isValid'),
   'format':fn('format',T('Sem máscara definida por fonte (DEC-43): levanta unsupported.','No sourced mask (DEC-43): raises unsupported.'),V,'string',['voterId.R13'],['unsupported']),
   'parse':fn('parse',T('Devolve a forma canônica (12 dígitos).','Returns the canonical form (12 digits).'),V,'string',['voterId.R1','voterId.R2','voterId.R12'],['invalid_input']),
   'generate':fn('generate',T('Gera um título válido no modo strict. Só para dados de teste.','Generates a voter ID valid in strict mode. Test data only.'),[],'string',['voterId.R14'],[]),
   'getInfo':fn('inspect',T('UF de emissão de um título válido.','UF of issue of a valid voter ID.'),V,'record<VoterIdInfo>',['voterId.R10','voterId.R11'],['invalid_input','invalid_check_digit'])}, c)
voter['constraints']=[{'positions':[9,10],'in':['%02d'%i for i in range(1,29)],'rule':'voterId.R4'}]
write('voterId', voter)

# ---------------- RENAVAM ----------------
c = Cases('renavam')
for v,loc in [('63977791104','s = 304, r = 4'),('72176426415','s = 204, r = 5'),('00639884962','s = 284, r = 2'),('12345678900','s = 231'),('00012345679','s = 112, r = 9')]:
    c.add('isValid',[v],R(True),['renavam.R1','renavam.R5','renavam.R6','renavam.R7'],sec('dr-a9','section A9 example ('+loc+')'))
c.add('isValid',['00000000060'],R(True),['renavam.R6'],der('renavam.R6'))
c.add('isValid',['123456789'],R(True),['renavam.R3'],der('renavam.R3'))
c.add('isValid',['639777911'],R(False),['renavam.R3','renavam.R7'],der('renavam.R3'))
c.add('isValid',['6397779110'],R(False),['renavam.R4'],conv('C-NORM-7'))
c.add('isValid',['639777911044'],R(False),['renavam.R4'],conv('C-NORM-7'))
c.add('isValid',['63977791105'],R(False),['renavam.R7'],der('renavam.R7'))
c.add('isValid',['11111111111'],R(False),['renavam.R7'],der('renavam.R7'))
c.add('isValid',['00000000000'],R(True),['renavam.R5','renavam.R6','renavam.R7'],der('renavam.R7'))
c.add('isValid',['6397-7791104'],R(False),['renavam.R2'],conv('C-NORM-3'))
c.add('isValid',['1234 56789'],R(True),['renavam.R2','renavam.R3'],der('renavam.R3'))
common_norm(c,'isValid',None,None,'renavam','63977791104',[' 6397 7791 104 '],'6397.7791104','renavam.R4','renavam.R2')
c.add('generate',[],GEN('renavam.isValid'),['renavam.R8'],conv('C-SIG-5'))
c.add('generate',[],{'matches':'^[0-9]{11}$'},['renavam.R8'],conv('C-NORM-6'))
ren = base('renavam', T('RENAVAM','RENAVAM'), T('Código RENAVAM do veículo: 11 dígitos (9 históricos com zeros à esquerda).','Vehicle RENAVAM code: 11 digits (historical 9-digit codes are left-padded).'),'consensus',
  {'separators':[' '],'alphabet':'digits','case':'none','length':[9,11],'padding':{'from':[9],'to':11,'rule':'renavam.R3'},'mask':None},
  {},
  {'descriptors':{'renavam.R6':ws(11,list(range(1,11)),PW,'times10-remainder',{'10':'0'})}},
  {'isValid':fn('predicate',T('Diz se o valor é um RENAVAM válido.','Tells whether the value is a valid RENAVAM.'),V,'bool',['renavam.R1','renavam.R2','renavam.R3','renavam.R4','renavam.R5','renavam.R6','renavam.R7'],[],lean='Brasil.Renavam.isValid'),
   'generate':fn('generate',T('Gera um RENAVAM válido de 11 dígitos. Só para dados de teste.','Generates a valid 11-digit RENAVAM. Test data only.'),[],'string',['renavam.R8'],[])}, c)
write('renavam', ren)
print('ok')
