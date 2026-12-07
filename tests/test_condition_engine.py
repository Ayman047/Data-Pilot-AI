import itertools
import pandas as pd
import pytest
from analysis.condition_engine import apply_conditions
from backend.agent.condition_schema import FilterSpec


def cmp(col, op, value):
    return dict(kind='comparison', column=col, operator=op, value=value)

def group(op, *children):
    return dict(kind='boolean', operator=op, children=list(children))

@pytest.mark.parametrize('op,fn', [('=',lambda x,y:x==y),('!=',lambda x,y:x!=y),('>',lambda x,y:x>y),('<',lambda x,y:x<y),('>=',lambda x,y:x>=y),('<=',lambda x,y:x<=y)])
@pytest.mark.parametrize('threshold', [-3,0,2.5,10])
@pytest.mark.parametrize('join', ['and','or'])
def test_combinations(op, fn, threshold, join):
    df = pd.DataFrame(list(itertools.product([-3,0,2.5,10,None], ['A','B',None])), columns=['measure','region'])
    before = df.copy(deep=True)
    spec = {'condition':group(join,cmp('measure',op,threshold),cmp('region','=','A'))}
    expected = []
    for i,r in df.iterrows():
        a = pd.notna(r.measure) and fn(r.measure,threshold)
        b = r.region == 'A'
        if (a and b) if join == 'and' else (a or b):
            expected.append(i)
    actual = apply_conditions(df,spec)
    pd.testing.assert_frame_equal(actual,df.loc[expected])
    pd.testing.assert_frame_equal(df,before)

@pytest.mark.parametrize('condition', [cmp('unknown','=',1),cmp('x','=',True),cmp('x','=', '1'),cmp('x','>',float('inf')),group('and',cmp('x','=',1)),cmp('x','bad',1)])
def test_rejections(condition):
    with pytest.raises(ValueError):
        apply_conditions(pd.DataFrame({'x':[1,2]}),{'condition':condition})

def test_nested_null_and_duplicates():
    df=pd.DataFrame({'x':[1,1,None,3], 'y':['A','A','B',None]},index=[0,0,1,2])
    condition=group('or',group('and',cmp('x','>=',1),cmp('x','<=',2)),dict(kind='null',column='x',is_null=True))
    pd.testing.assert_frame_equal(apply_conditions(df,{'condition':condition}),df.iloc[:3])

def test_depth_limit():
    c=cmp('x','=',1)
    for _ in range(6): c=group('and',c,cmp('x','=',2))
    with pytest.raises(ValueError): FilterSpec.model_validate({'condition':c})

def test_empty_and_copy():
    df=pd.DataFrame({'x':[1,2]})
    assert apply_conditions(df,{'condition':cmp('x','>',9)}).empty
    out=apply_conditions(df,{'condition':cmp('x','>',0)})
    out.iloc[0,0]=99
    assert df.iloc[0,0]==1
