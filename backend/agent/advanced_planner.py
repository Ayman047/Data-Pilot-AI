"""Conservative scoped planning. Unsupported syntax fails closed."""
import re
from .intent_parser import Linked, NUMBER, OP_PATTERN, _op_name, to_number, DESTRUCTIVE, UNSUPPORTED_ANALYSIS
from .hybrid_planner import generate_verified_plan
from .condition_schema import FilterSpec
from .transformation_schema import TransformationSpec
from .schemas import QueryPlan

COL = r'\x01\d+\x02'
QUOTE = r'\x03\d+\x04'
OPS = dict(eq='=', ne='!=', gt='>', lt='<', ge='>=', le='<=')

def scoped_plan(question, context):
    """Return (ordinary plan, execution options), or None for ordinary questions."""
    L = Linked(question, context['schema'])
    q = L.q
    marker = re.search(r'\b(?:after|excluding|before and after|without)\b', q, re.I)
    where = re.search(r'\bwhere\b', q, re.I)
    bare = re.match(r'^(?:(?:show|list|find) (?:records|rows) (?:with )?)?'+COL+r'\s*(?:'+OP_PATTERN+r'|between|is)(?=\s|[+-]?\d)', q, re.I)
    if not (marker or where or bare):
        return None
    # Leave simple existing filters alone; advanced syntax is never partially executed.
    if not marker and not re.search(r'\b(?:and|or|between)\b', q, re.I) and (bare or re.match(r'^(?:show|list|find|return) (?:the )?(?:records|rows|entries) where ', q,re.I)):
        return None
    def fail(message='Please specify explicit columns, conditions and transformations.'):
        return QueryPlan(status='clarification', steps=[], message=message), {}
    def restore(s):
        return re.sub(COL, lambda m:L.name(m[0]), s)
    def condition(s):
        s=s.strip()
        m=re.fullmatch('('+COL+r')\s+between\s+('+NUMBER+r')\s+and\s+('+NUMBER+')',s,re.I)
        if m:
            a,b=to_number(m[2]),to_number(m[3]); name=L.name(m[1])
            if a is None or b is None or a>b or L.meta(m[1])['type']!='number': raise ValueError()
            return {'kind':'boolean','operator':'and','children':[{'kind':'comparison','column':name,'operator':op,'value':v} for op,v in [('>=',a),('<=',b)]]}
        # Split only explicit Boolean connectors; mixed precedence requires clarification.
        connectors=re.findall(r'\s+(and|or)\s+',s,re.I)
        if connectors:
            kinds={x.lower() for x in connectors}
            if len(kinds)!=1: raise ValueError()
            op=kinds.pop()
            return {'kind':'boolean','operator':op,'children':[condition(x) for x in re.split(r'\s+'+op+r'\s+',s,flags=re.I)]}
        m=re.fullmatch('('+COL+r')\s+is\s+(not\s+)?(?:null|missing)',s,re.I)
        if m:return {'kind':'null','column':L.name(m[1]),'is_null':not bool(m[2])}
        m=re.fullmatch('('+COL+r')\s*(?:is\s+)?('+OP_PATTERN+r'|is)\s*('+NUMBER+'|'+QUOTE+')',s,re.I)
        if not m:raise ValueError()
        name=L.name(m[1]); op=OPS[_op_name(m[2])]; raw=m[3]
        v=L.quotes[int(raw[1:-1])] if raw.startswith('\x03') else to_number(raw)
        typ=L.meta(m[1])['type']
        if v is None or (typ=='number' and type(v) not in (int,float)) or (typ=='text' and (not isinstance(v,str) or op not in ('=','!='))) or typ not in ('number','text'):raise ValueError()
        return {'kind':'comparison','column':name,'operator':op,'value':v}
    try:
        options={}; base=q
        if marker:
            base=q[:marker.start()].strip(); tail=q[marker.end():].strip()
            compare=marker[0].lower()=='before and after'
            steps=[]
            for part in re.split(r'\s+then\s+',tail,flags=re.I):
                m=re.fullmatch(r'(?:(?:removing|excluding) )?outliers(?: (?:in|from) ('+COL+r'))?',part,re.I)
                if m:
                    toks=L.cols(base); tok=m[1] or (toks[0] if len(toks)==1 else None)
                    if not tok or not L.is_numeric(tok):return fail()
                    steps.append({'kind':'exclude_outliers','column':L.name(tok)})
                elif re.fullmatch(r'(?:removing )?duplicates',part,re.I):steps.append({'kind':'deduplicate','columns':None})
                else:
                    m=re.fullmatch(r'(?:removing )?missing values in ('+COL+r')',part,re.I)
                    if not m:return fail()
                    steps.append({'kind':'drop_missing','columns':[L.name(m[1])]})
            options['transformations']=TransformationSpec(steps=steps).model_dump();options['compare_before']=compare
            base=re.sub(r'^compare\s+','',base,flags=re.I)
        if DESTRUCTIVE.search(base) or UNSUPPORTED_ANALYSIS.search(base):return QueryPlan(status='unsupported',steps=[],message='This operation is not supported.'),{}
        limit=100
        lm=re.search(r'\s+limit(?:ed to)? (\d+)$',base,re.I)
        if lm:
            limit=int(lm[1]); base=base[:lm.start()]
        parts=re.split(r'\s+where\s+',base,flags=re.I)
        if len(parts)>2:return fail()
        if len(parts)==2:
            base,expr=parts
            options['conditions']=FilterSpec(condition=condition(expr)).model_dump()
        elif bare:
            expr=re.sub(r'^(?:show|list|find) (?:records|rows) (?:with )?','',base,flags=re.I)
            options['conditions']=FilterSpec(condition=condition(expr)).model_dump()
            base='show records'
        if re.fullmatch(r'(?:show|list|find|return) (?:the )?(?:records|rows|entries)',base,re.I):
            if not options:return None
            return QueryPlan(status='ready',steps=[{'tool':'select_records','arguments':{'limit':limit}}]),options
        if lm:return fail('Explicit limits on scoped statistics are not supported.')
        if not options:return None
        if re.search(QUOTE,base):return fail()
        plan=generate_verified_plan(restore(base),context,use_llm=False)
        if plan.status!='ready':return plan,{}
        return plan,options
    except (ValueError, KeyError, TypeError, IndexError):return fail()
    except Exception:return fail()
