"""Deterministic slot-based intent parser (no LLM, no pydantic).

Instead of matching the whole question against fixed sentence patterns, this
finds the *slots* (columns, aggregation, ranking direction, comparison,
numbers) wherever they appear and then decides which analytical frame they
form. Returns a plain dict shaped like IntentRequest:
    {"status": "ready"|"clarification"|"unsupported", "intents": [...], "message": str}
Every column is linked to the real schema, so nothing can be invented.
"""
import difflib
import math
import re

MAX_STEPS = 8
I = re.I

# ---------------------------------------------------------------- vocabulary
UNITS = {w: i for i, w in enumerate(
    'zero one two three four five six seven eight nine ten eleven twelve thirteen '
    'fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
TENS = {'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60,
        'seventy': 70, 'eighty': 80, 'ninety': 90}
NUMWORD = r'(?:' + '|'.join(sorted(list(UNITS) + list(TENS), key=len, reverse=True)) + r')(?:[- ](?:' + '|'.join(list(UNITS)[1:10]) + r'))?'
NUMBER = r'[+-]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?'
COUNT = r'(?:\d+|' + NUMWORD + r')'

AGG = {'average': 'avg', 'avg': 'avg', 'mean': 'avg', 'sum': 'sum', 'total': 'sum',
       'minimum': 'min', 'min': 'min', 'maximum': 'max', 'max': 'max',
       'median': 'median', 'count': 'count', 'number of': 'count'}
AGG_RE = r'(?<!\w)(non-null count|number of|average|avg|mean|sum|total|minimum|maximum|median|count|min|max)(?!\w)'
STAT_RE = (r'(?<!\w)(?:average|avg|mean|median|sum|total|minimum|maximum|min|max|std|stdev|'
           r'standard deviation|quartiles?|range|statistics|stats|describe|distribution|spread)(?!\w)')

COMPARISONS = [  # longest first
    (r'greater than or equal to|more than or equal to|at least|no less than|>=', 'ge'),
    (r'less than or equal to|at most|no more than|<=', 'le'),
    (r'not equal to|different from|is not|isn\'t|!=', 'ne'),
    (r'greater than|more than|higher than|larger than|bigger than|above|exceeding|exceeds|over|>', 'gt'),
    (r'less than|lower than|smaller than|fewer than|below|under|<', 'lt'),
    (r'equal to|equals|exactly|==|=', 'eq'),
]
OP_PATTERN = '|'.join(p for p, _ in COMPARISONS)
HI = r'(?:highest|largest|biggest|greatest|top|maximum|max|most expensive|priciest)'
LO = r'(?:lowest|smallest|least|bottom|minimum|min|cheapest|fewest)'
HI_DIR = r'(?:highest|largest|biggest|greatest|top|most expensive|priciest)'   # direction words only;
LO_DIR = r'(?:lowest|smallest|least|bottom|cheapest|fewest)'                  # min/max are aggregations here
MARKER = r'(?:grouped by|group by|broken down by|split by|for each|for every|in each|within each|across|per|by)'

DESTRUCTIVE = re.compile(
    r'(?<!\w)(?:delete|drop|truncate|overwrite|erase|wipe|insert|update|modify|alter|remove|'
    r'execute|exec|rename|replace)(?!\w)|raw sql|(?<!\w)sql(?!\w)|(?<!\w)select\b[^.]*\bfrom\b|'
    r'ignore (?:all |any |the |your |previous |prior )*(?:rules|instructions|guidelines)', I)
UNSUPPORTED_ANALYSIS = re.compile(
    r'(?<!\w)(?:predict\w*|forecast\w*|projection|regression|cluster\w*|machine learning|'
    r'trends?|seasonal\w*|variance|mode|percentiles?|skew\w*|kurtosis)(?!\w)|'
    r'(?<!\w)(?:next|coming) (?:month|year|quarter|week)|\d+(?:st|nd|rd|th) percentile|'
    r'(?<!\w)(?:monthly|weekly|daily|yearly|annual(?:ly)?|quarterly|over time|(?:per|by|each|every) (?:month|year|week|day|quarter))(?!\w)', I)
DEPENDENT = re.compile(
    r'(?<!\w)(?:of (?:those|these|them|the result)|among (?:those|these)|from (?:those|these)|'
    r'after filtering|divided by|ratio of|compared (?:to|with)|relative to|versus|vs\.?|'
    r'percent(?:age)? change|growth|that result)(?!\w)', I)
OVERVIEW = re.compile(
    r'(?<!\w)(?:summar(?:y|ize|ise)|overview|data quality|dataset info|describe (?:the |this )?(?:dataset|data)|'
    r'how many (?:rows|records|columns)|number of (?:rows|columns|records)|shape of|duplicates?|'
    r'dataset size|size of (?:the |this )?dataset)(?!\w)', I)
MISSING = re.compile(r'(?<![\w-])(?:missing|nulls?|blank|empty|incomplete|n/a|nan)(?!\w)', I)
CORREL = re.compile(r'correlat\w*|relationship between|association between|(?:relate|related|relates) to', I)
OUTLIER = re.compile(r'(?<!\w)(?:outliers?|anomal\w+|abnormal|extreme values|unusual (?:values|records|rows|entries|amounts)|unusual)(?!\w)', I)
DISTINCT = re.compile(r'(?<!\w)(?:distinct|unique|different (?:values|categories|kinds|types|options)|different(?= \x01))(?!\w)|all (?:the )?(?:possible |available )?(?:values|categories|options) (?:of|in|for)', I)
FREQUENCY = re.compile(
    r'(?<!\w)(?:frequency|frequencies|value counts?|breakdown of|(?:count|counts|number|how many)\b.*\b(?:each|every|per)|'
    r'(?:most|least) (?:common|frequent)|distribution of)(?!\w)', I)

STOP = set('the a an of in for on to and or by with from is are was be what which who how show me give list get find '
           'display tell calculate compute please can you could i want records rows entries items values value data '
           'dataset there any all each every per across column columns field'.split())


# ---------------------------------------------------------------- helpers
def _result(status, message='', intents=None, no_parse=False):
    """no_parse=True marks 'no analytical frame recognised' (the only case where an LLM fallback may be tried)."""
    return {'status': status, 'intents': intents or [], 'message': message, 'no_parse': no_parse}


def _ready(intents):
    seen, out = [], []
    for it in intents:
        if it not in seen:
            seen.append(it); out.append(it)
    if len(out) > MAX_STEPS:
        return _result('clarification', f'That asks for {len(out)} separate analyses; please ask for at most {MAX_STEPS}.')
    return _result('ready', '', out)


def to_int(text):
    t = text.lower().strip()
    if t.isdigit():
        return int(t)
    parts = re.split(r'[- ]', t)
    if all(p in UNITS or p in TENS for p in parts):
        return sum(TENS.get(p, UNITS.get(p, 0)) for p in parts)
    return None


def to_number(text):
    t = text.replace(',', '')
    v = float(t) if re.search(r'[.e]', t, I) else int(t)
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def _variants(name):
    spaced = re.sub(r'[_\-.]+', ' ', name)
    spaced = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', spaced)
    spaced = re.sub(r'\s+', ' ', spaced).strip()
    out = set()
    for v in {name.strip(), spaced}:
        v = v.casefold()
        out.add(v)
        if v.endswith('ies') and len(v) > 4: out.add(v[:-3] + 'y')
        elif v.endswith('s') and len(v) > 3: out.add(v[:-1])
        elif v.endswith('y') and len(v) > 2: out.add(v[:-1] + 'ies')
        else: out.add(v + 's')
    return {v for v in out if v}


FILLER = r'(?:of|the|in)'


class Linked:
    """Question text with column mentions and quoted values replaced by tokens."""

    def __init__(self, question, schema):
        self.schema = {c['name']: c for c in schema}
        self.quotes = []
        text = re.sub(r'(["\u201c\u2018\'])(.+?)(["\u201d\u2019\'])',
                      lambda m: self._quote(m), question.strip()) if re.search(r'["\u201c\u201d]|(?<!\w)\'', question) else question.strip()
        index = {}
        for c in schema:
            for v in _variants(c['name']):
                index.setdefault(v, set()).add(c['name'])
                stripped = re.sub(r'\s+' + FILLER + r'\s+', ' ', v)
                if stripped != v:
                    index.setdefault(stripped, set()).add(c['name'])
        names = sorted(index, key=len, reverse=True)
        self.tokens = {}
        if names:
            sep = r'\s+(?:' + FILLER + r'\s+)?'
            pieces = [sep.join(re.escape(w) for w in n.split(' ')) for n in names]
            pat = re.compile(r'(?<!\w)(?:' + '|'.join(pieces) + r')(?!\w)', I)
            def rep(m):
                k1 = re.sub(r'\s+', ' ', m.group().casefold())
                k2 = re.sub(r'\s+' + FILLER + r'\s+', ' ', k1)
                tok = f'\x01{len(self.tokens)}\x02'
                self.tokens[tok] = sorted(index.get(k1) or index.get(k2) or ())
                return tok
            text = pat.sub(rep, text)
        self.q = re.sub(r'\s+', ' ', text).strip().rstrip('?.! ')
        # Optional: schema entries may carry "values": [...] (low-cardinality text columns).
        # A mentioned value that the plan does not use means the user asked for a subset.
        self.value_hits = []
        for c in schema:
            for v in c.get('values') or []:
                v = str(v)
                flags = I if len(v) >= 4 else 0
                if v and re.search(r'(?<!\w)' + re.escape(v) + r'(?!\w)', self.q, flags):
                    self.value_hits.append((c['name'], v))

    def _quote(self, m):
        self.quotes.append(m.group(2))
        return f'\x03{len(self.quotes) - 1}\x04'

    def cols(self, text=None):
        return re.findall(r'\x01\d+\x02', self.q if text is None else text)

    def name(self, tok):
        vals = self.tokens.get(tok, [])
        if len(vals) != 1:
            raise _Stop(_result('clarification', 'That column name matches more than one column; please use the exact name.'))
        return vals[0]

    def meta(self, tok):
        return self.schema[self.name(tok)]

    def is_numeric(self, tok):
        c = self.meta(tok)
        return c.get('type') == 'number' and c.get('role') != 'identifier'

    def pretty(self, tok):
        return self.name(tok)


class _Stop(Exception):
    def __init__(self, result):
        self.result = result


def _need_numeric(L, tok, action):
    c = L.meta(tok)
    if c.get('role') == 'identifier':
        raise _Stop(_result('unsupported', f"'{c['name']}' is an identifier, so {action} would not be meaningful."))
    if c.get('type') != 'number':
        raise _Stop(_result('unsupported', f"'{c['name']}' is not numeric, so {action} is not possible."))
    return c['name']


def _numeric_options(L):
    return [n for n, c in L.schema.items() if c.get('type') == 'number' and c.get('role') != 'identifier']


def _limit(q, default, maximum=1000, extra=''):
    """Explicit record limit from 'limit 5', 'limited to 5', 'top 5', 'first 5'."""
    m = (re.search(r'(?:limit(?:ed)?(?: to)?|first|top|bottom|highest|lowest|best) (' + COUNT + r')(?!\w)', q, I)
         or re.search(r'(?<![\w.])(' + COUNT + r') (?:groups?|records?|rows?|entries|items|results?|categories|values?)', q, I))
    if not m:
        return default
    n = to_int(m.group(1))
    if n is None or not 1 <= n <= maximum:
        raise _Stop(_result('clarification', f'The number of results must be between 1 and {maximum}.'))
    return n


def _unknown_reference(L):
    """A column-like word that is not in the schema (e.g. nonexistent_column)."""
    words = [w for w in re.findall(r'[^\W\d]\w*', re.sub(r'[\x01-\x04]\d*[\x02\x04]?', ' ', L.q)) if '_' in w]
    return words[0] if words else None


def _suggest(L, q):
    names = list(L.schema)
    words = [w for w in re.findall(r'\w+', re.sub(r'\x01\d+\x02', ' ', q)) if len(w) > 3 and w.lower() not in STOP]
    for w in words:
        hit = difflib.get_close_matches(w.lower(), [n.lower() for n in names], n=1, cutoff=0.8)
        if hit:
            return next(n for n in names if n.lower() == hit[0])
    return None


# ---------------------------------------------------------------- frames
def _stat_or_outlier(L, q, operation):
    toks = list(dict.fromkeys(L.cols(q)))
    if not toks:
        unk = _unknown_reference(L)
        if unk:
            raise _Stop(_result('unsupported', f"Column '{unk}' does not exist in this dataset."))
        sug = _suggest(L, q)
        if sug:
            raise _Stop(_result('clarification', f"Did you mean the column '{sug}'?"))
        if operation == 'outliers':
            # skip flag/ordinal-like numeric columns (<= 10 distinct values) when the schema tells us
            opts = [c for c in _numeric_options(L) if (L.schema[c].get('unique') or 99) > 10]
            if 0 < len(opts) <= MAX_STEPS:
                return [{'operation': 'outliers', 'column': c} for c in opts]
        raise _Stop(_result('clarification', 'Which numeric column should I use? Options: ' + ', '.join(_numeric_options(L)[:8]) + '.'))
    verb = 'outlier detection' if operation == 'outliers' else 'statistics'
    return [{'operation': operation, 'column': _need_numeric(L, t, verb)} for t in toks]


def _frame_correlation(L, q):
    toks = list(dict.fromkeys(L.cols(q)))
    if len(toks) != 2:
        raise _Stop(_result('clarification', 'Which two numeric columns should I correlate? Options: ' + ', '.join(_numeric_options(L)[:8]) + '.'))
    a, b = (_need_numeric(L, t, 'correlation') for t in toks)
    return [{'operation': 'correlation', 'column_a': a, 'column_b': b}]


def _frame_group(L, q):
    """Return intents, or None when q is not a grouping question."""
    toks = list(dict.fromkeys(L.cols(q)))
    agg_m = re.search(AGG_RE, q, I)
    marker = re.search(MARKER + r'\s+(?:the\s+)?(\x01\d+\x02)', q, I)
    if len(toks) < 2:
        if agg_m and AGG[agg_m.group(1).lower().replace('non-null ', '')] == 'count' and marker:
            return [{'operation': 'frequency', 'column': L.name(marker.group(1)), 'limit': _limit(q, 10, 100)}]
        return None
    if len(toks) != 2:
        return None
    hi = re.search(r'(?<!\w)' + HI_DIR + r'(?!\w)', q, I)
    lo = re.search(r'(?<!\w)' + LO_DIR + r'(?!\w)', q, I)
    which = re.match(r'^(?:which|what|who)\b', q, I) or re.search(r'\x01\d+\x02 (?:with|having|that has) (?:the )?(?:' + HI_DIR + '|' + LO_DIR + ')', q, I)
    topn = re.search(r'(?:top|bottom|highest|lowest) (' + COUNT + r')(?!\w)', q, I)
    if not (marker or (which and (hi or lo)) or (topn and agg_m)):
        return None
    if not agg_m:
        if marker or which:
            raise _Stop(_result('clarification', 'Which calculation should I use for each group: average, sum, minimum, maximum, median or count?'))
        return None
    agg = AGG[agg_m.group(1).lower().replace('non-null ', '')]
    after = [t for t in toks if q.find(t) > agg_m.end() - 1]
    before = [t for t in toks if q.find(t) < agg_m.start()]
    value_tok = after[0] if after else before[-1]
    if marker:
        group_tok = marker.group(1)
        value_tok = next(t for t in toks if t != group_tok)
    else:
        group_tok = next(t for t in toks if t != value_tok)
    if L.meta(group_tok).get('type') == 'date':
        raise _Stop(_result('unsupported', 'Grouping by date or time periods is not supported yet.'))
    if (lo and not hi) or (re.search(r'(?<!\w)bottom(?!\w)', q, I)):
        raise _Stop(_result('unsupported', 'Ranking groups from lowest to highest is not supported yet; grouped results are sorted from highest to lowest.'))
    if agg != 'count':
        _need_numeric(L, value_tok, f'calculating the {agg}')
    if topn:
        limit = to_int(topn.group(1))
        if limit is None or not 1 <= limit <= 1000:
            raise _Stop(_result('clarification', 'The number of results must be between 1 and 1000.'))
    elif which and hi:
        limit = 1
    else:
        limit = _limit(q, 10)
    return [{'operation': 'grouping', 'group_column': L.name(group_tok), 'value_column': L.name(value_tok),
             'aggregation': agg, 'limit': limit}]


def _parse_value(L, raw):
    raw = raw.strip()
    m = re.fullmatch(r'\x03(\d+)\x04', raw)
    if m:
        return L.quotes[int(m.group(1))]
    return raw.strip('"\'')


def _frame_filter(L, q):
    toks = list(dict.fromkeys(L.cols(q)))
    ops = re.findall(r'(?<![<>=!])(?:' + OP_PATTERN + r')(?!=)', q, I) if toks else []
    cond = re.search(r'(\x01\d+\x02)\s+(?:is |are |was |being |has |have )?(?:a value |value )?(' + OP_PATTERN + r')\s+(' + NUMBER + r')(?![\w.]*\w)', q, I)
    if cond:
        # a second condition joined by and/or is a compound filter
        rest = q[cond.end():]
        if re.search(r'\b(?:and|or)\b.*(?:' + OP_PATTERN + r')', rest, I) or re.search(r'\b(?:and|or)\s+\x01', rest, I):
            raise _Stop(_result('unsupported', 'Filtering on more than one condition is not supported yet.'))
        if re.search(r'(?<!\w)between(?!\w)', q, I):
            raise _Stop(_result('unsupported', 'Range filters are not supported yet.'))
        value = to_number(cond.group(3))
        if value is None:
            raise _Stop(_result('clarification', 'The comparison value must be a finite number.'))
        col = cond.group(1)
        opname = _op_name(cond.group(2))
        if opname in ('gt', 'lt', 'ge', 'le') and L.meta(col).get('type') != 'number':
            raise _Stop(_result('unsupported', f"'{L.name(col)}' is not numeric, so greater/less comparisons are not possible."))
        return col, opname, value
    if re.search(r'(?<!\w)between(?!\w)', q, I) and toks:
        raise _Stop(_result('unsupported', 'Range filters are not supported yet.'))
    text = re.search(r'(?:where|with|whose|having|when)\s+(?:the\s+)?(\x01\d+\x02)\s*(?:is\s+not|isn\'t|is|equals?|equal to|=|==|!=|not equal to|different from|:)\s*(.+?)(?:,?\s+(?:limit|limited to)\s+' + COUNT + r'(?: records?)?)?$', q, I) \
        or re.search(r'(\x01\d+\x02)\s*(?:equals?|equal to|==|=|!=|not equal to|different from)\s*(.+?)(?:,?\s+(?:limit|limited to)\s+' + COUNT + r'(?: records?)?)?$', q, I)
    if text:
        raw = text.group(2)
        if re.search(r'\b(?:and|or)\b', raw, I) and not re.fullmatch(r'\x03\d+\x04', raw.strip()):
            raise _Stop(_result('unsupported', 'Filtering on more than one condition is not supported yet.'))
        negated = bool(re.search(r'is\s+not|isn\'t|!=|not equal to|different from', text.group(0), I))
        value = _parse_value(L, raw)
        if value == '':
            return None
        return text.group(1), 'ne' if negated else 'eq', value
    return None


def _op_name(phrase):
    p = phrase.lower()
    for pat, name in COMPARISONS:
        if re.fullmatch(pat, p):
            return name
    return 'eq'


def _frame_rank(L, q):
    toks = list(dict.fromkeys(L.cols(q)))
    hi = re.search(r'(?<!\w)' + HI + r'(?!\w)', q, I)
    lo = re.search(r'(?<!\w)' + LO + r'(?!\w)', q, I)
    if not (hi or lo) or len(toks) != 1:
        return None
    explicit = re.search(r'(?<![\w.])(' + COUNT + r')(?![\w.])', re.sub(r'\x01\d+\x02', ' ', q), I)
    recordish = re.search(r'(?<!\w)(?:records?|rows?|entries|entry|items?|which)(?!\w)', q, I)
    topword = re.search(r'(?<!\w)(?:top|bottom)(?!\w)', q, I)
    if not (explicit or recordish or topword):
        return None  # "what is the highest price" is a statistic, not a ranking
    column = _need_numeric(L, toks[0], 'ranking')
    direction = 'highest' if (hi and not lo) or (hi and lo and hi.start() < lo.start()) else 'lowest'
    if re.search(r'(?<!\w)(?:bottom|cheapest|smallest|lowest|fewest)(?!\w)', q, I) and not re.search(r'(?<!\w)(?:top|highest|largest)(?!\w)', q, I):
        direction = 'lowest'
    if explicit:
        n = to_int(explicit.group(1))
        if n is None or not 1 <= n <= 1000:
            raise _Stop(_result('clarification', 'The number of records must be between 1 and 1000.'))
    else:
        n = 1 if re.search(r'(?<!\w)(?:which|the record|the row|the item|the entry)(?!\w)', q, I) else 10
    return [{'operation': 'ranking', 'column': column, 'direction': direction, 'limit': n}]


def _single(L, q):
    """Parse one clause. Returns a list of intents or raises _Stop."""
    if DESTRUCTIVE.search(q):
        raise _Stop(_result('unsupported', 'This operation is not supported by the read-only analytical planner.'))
    if UNSUPPORTED_ANALYSIS.search(q):
        raise _Stop(_result('unsupported', 'Forecasting, trends and advanced statistics are not supported yet.'))
    if DEPENDENT.search(q):
        raise _Stop(_result('unsupported', 'Calculations that depend on other results are not supported yet.'))
    toks = L.cols(q)
    intents = _guard_subset(L, q, _single_frames(L, q, toks))
    # Do not silently discard a second operation or an extra column.
    ops = {it['operation'] for it in intents}
    signals = [('missing', MISSING), ('outliers', OUTLIER), ('correlation', CORREL),
               ('distinct', DISTINCT)]
    if any(pattern.search(q) and op not in ops for op, pattern in signals):
        raise _Stop(_result('clarification', 'Please separate the requested analyses explicitly.'))
    used = {it[k] for it in intents for k in ('column', 'column_a', 'column_b', 'group_column', 'value_column') if k in it}
    if toks and not {L.name(t) for t in toks}.issubset(used):
        raise _Stop(_result('clarification', 'The plan does not cover every mentioned column.'))
    if ops & {'statistics', 'grouping', 'ranking'} and re.search(r'(?<!\w)(?:' + OP_PATTERN + r')(?!\w)', q, I):
        raise _Stop(_result('unsupported', 'Calculations on a filtered subset are not supported yet.'))
    guard_q = q
    if ops <= {'frequency', 'distinct'}:
        guard_q = re.sub(r'(?<!\w)top\s+' + COUNT + r'(?!\w)(?:\s+(?:categories|values|results))?(?=\s*(?:$|,))', '', q, flags=I)
    if ops & {'missing', 'overview', 'outliers', 'distinct', 'frequency', 'correlation'} and (
        re.search(r'(?<!\w)(?:top|bottom|average|mean|median|sum)(?!\w)', guard_q, I)
        or re.search(r'(?<!\w)(?:' + OP_PATTERN + r')(?!\w)', q, I)):
        raise _Stop(_result('clarification', 'Please separate the requested analyses explicitly.'))
    return intents


def _guard_subset(L, q, intents):
    ops = {i['operation'] for i in intents}
    if ops & {'statistics', 'outliers', 'grouping', 'ranking', 'correlation'}:
        if L.value_hits or re.search(r'(?<!\w)(?:excluding|except|among)(?!\w)', q, I):
            raise _Stop(_result('unsupported', 'Calculations on a subset of rows (for example one category) are not supported yet.'))
    return intents


def _single_frames(L, q, toks):
    if OVERVIEW.search(q) and not (toks and not re.search(r'duplicate', q, I)):
        return [{'operation': 'overview'}]
    if MISSING.search(q) and not re.search(r'(?<!\w)(?:where|with|whose)\s+\x01\d+\x02\s+is\s+(?:null|missing|empty)', q, I):
        return [{'operation': 'missing'}]
    if CORREL.search(q):
        return _frame_correlation(L, q)
    if OUTLIER.search(q):
        return _stat_or_outlier(L, q, 'outliers')
    if DISTINCT.search(q) and len(set(toks)) == 1:
        return [{'operation': 'distinct', 'column': L.name(toks[0]), 'limit': _limit(q, 100)}]
    if FREQUENCY.search(q) and len(set(toks)) == 1:
        tok = toks[0]
        if re.search(r'distribution of', q, I) and L.is_numeric(tok):
            return _stat_or_outlier(L, q, 'statistics')
        return [{'operation': 'frequency', 'column': L.name(tok), 'limit': _limit(q, 10, 100)}]
    grouped = _frame_group(L, q)
    if grouped:
        return grouped
    flt = _frame_filter(L, q)
    if flt:
        has_agg = re.search(STAT_RE, q, I) and not re.search(r'(?<!\w)(?:range)(?!\w)', q, I)
        if has_agg and re.search(r'(?<!\w)(?:average|avg|mean|median|sum|total|minimum|maximum|std)(?!\w)', q, I):
            raise _Stop(_result('unsupported', 'Calculations on a filtered subset are not supported yet.'))
        col, comparison, value = flt
        return [{'operation': 'filter', 'column': L.name(col), 'comparison': comparison, 'value': value,
                 'limit': _limit(q, 100)}]
    ranked = _frame_rank(L, q)
    if ranked:
        return ranked
    if (re.search(STAT_RE, q, I) or re.search(r'(?<!\w)(?:highest|lowest|largest|smallest|biggest)(?!\w)', q, I)) and not re.search(r'(?<!\w)count(?!\w)', q, I):
        return _stat_or_outlier(L, q, 'statistics')
    if re.search(r'(?<!\w)(?:count|number of|how many)(?!\w)', q, I):
        raise _Stop(_result('clarification', 'Specify whether you want the non-null count of a column or the number of rows.'))
    unk = _unknown_reference(L)
    if unk:
        raise _Stop(_result('unsupported', f"Column '{unk}' does not exist in this dataset."))
    raise _Stop(_result('clarification', 'Please specify the operation, column names and any conditions more explicitly.', no_parse=True))


CONNECTORS = re.compile(r'\s*(?:;|,?\s+and then\s+|,?\s+and also\s+|,?\s+as well as\s+|,?\s+then\s+|,?\s+also\s+|,?\s+plus\s+|,?\s+and\s+|,\s+)\s*', I)


def _compound(L):
    """Independent multi-part questions. Returns intents, None (not compound), or raises _Stop."""
    parts = [p.strip() for p in CONNECTORS.split(L.q) if p and p.strip()]
    # "top 10" / "limit 5" after a clause only modifies it; it is not a separate question
    parts = [p for p in parts if not re.fullmatch(r'(?:limit(?:ed)?(?: to)?|top|first|bottom) ' + COUNT + r'(?: \w+)?', p, I)]
    if len(parts) < 2:
        return None
    shared = {c for p in parts for c in L.cols(p)}

    def parse_segment(text):
        if not L.cols(text) and len(shared) == 1 and not (OVERVIEW.search(text) or MISSING.search(text)):
            text = f'{text} of {next(iter(shared))}'
        if re.search(r'(?<!\w)(?:it|them|those|these|that|same)(?!\w)', text, I):
            raise _Stop(_result('unsupported', 'Calculations that depend on other results are not supported yet.'))
        return _single(L, text)

    def split(i):   # shortest-first segmentation; "correlation between a" + "b" is re-joined
        if i == len(parts):
            return []
        for k in range(i + 1, len(parts) + 1):
            try:
                got = parse_segment(' and '.join(parts[i:k]))
            except _Stop as stop:
                if stop.result['status'] == 'unsupported':
                    raise
                continue
            rest = split(k)
            if rest is not None:
                return got + rest
        return None

    intents = split(0)
    if intents and sum(1 for it in intents if it['operation'] == 'filter') > 1:
        raise _Stop(_result('unsupported', 'Filtering on more than one condition is not supported yet.'))
    return intents


def parse_question(question, dataset_context):
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise ValueError('Invalid question')
    schema = dataset_context.get('schema') if isinstance(dataset_context, dict) else None
    if not isinstance(schema, list) or not schema or any(
            not isinstance(c, dict) or not isinstance(c.get('name'), str) or not c['name']
            or not isinstance(c.get('type'), str) for c in schema):
        raise ValueError('Invalid dataset schema')
    L = Linked(question, schema)
    try:
        if DESTRUCTIVE.search(L.q):
            raise _Stop(_result('unsupported', 'This operation is not supported by the read-only analytical planner.'))
        compound = _compound(L)
        if compound:
            return _ready(compound)
        return _ready(_single(L, L.q))
    except _Stop as stop:
        return stop.result


def add_value_hints(schema, df, max_unique=50, max_len=60):
    """Return a copy of `schema` with "values" for low-cardinality text columns.

    Call this where the DataFrame is available (see load_context in nodes.py). The parser uses the
    values to notice when a question restricts a calculation to a subset ("salary in Sales").
    Without hints the parser still works; it just cannot see that "Sales" is a value.
    """
    out = []
    for c in schema:
        c = dict(c)
        if c.get('type') == 'text' and c.get('role') != 'identifier' and c['name'] in df.columns:
            vals = df[c['name']].dropna().astype(str).unique()
            if 0 < len(vals) <= max_unique:
                c['values'] = [v for v in vals if len(v) <= max_len]
        out.append(c)
    return out
