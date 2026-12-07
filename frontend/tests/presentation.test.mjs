import {test} from 'node:test'
import assert from 'node:assert/strict'
import {chartData,recommendations,isExplore} from '../src/services/presentation.js'
test('missing values are not zero',()=>assert.deepEqual(chartData([{g:'a',v:null},{g:'a',v:4}], 'Bar','g','v','mean'),[{name:'a',value:4}]))
test('categorical count and special keys',()=>assert.deepEqual(chartData([{g:'__proto__'},{g:'__proto__'}],'Bar','g',undefined,'count'),[{name:'__proto__',value:2}]))
test('constant histogram',()=>assert.equal(chartData([{v:0},{v:null},{v:0}],'Histogram',null,'v','count')[0].value,2))
test('scatter excludes missing',()=>assert.deepEqual(chartData([{a:null,b:1},{a:0,b:2}],'Scatter','a','b','count'),[{x:0,y:2}]))
test('explore exact intent',()=>{assert.ok(isExplore('Explore dataset?'));assert.ok(!isExplore('Explore dataset salary > 5'))})
test('charts preserve before after evidence',()=>assert.deepEqual(recommendations([{status:'success',tool:'descriptive_statistics',result:{column:'x',mean:2},before_result:{mean:4}}])[0].data,[{name:'Before',value:4},{name:'After',value:2}]))
test('failed results excluded',()=>assert.deepEqual(recommendations([{status:'failed',tool:'category_frequency'}]),[]))
