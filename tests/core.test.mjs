import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {census} from '../census/build.mjs'
import {validateDirectory} from '../src/data.js'
import {esc,safeHref} from '../src/text.js'
import {encode} from '../src/state.js'
test('release revision is separate from supported census schema',()=>{
  const records=JSON.parse(readFileSync('data/facilities.json'))
  const geo=JSON.parse(readFileSync('data/geography.json'))
  const release=JSON.parse(readFileSync('version.json'))
  const value=census(records)
  assert.equal(value.version,release.version)
  assert.equal(value.schemaVersion,release.schemas.census)
  value.version='9.0.0'
  assert.equal(validateDirectory(records,value,geo).size,95)
  value.schemaVersion=99;assert.throws(()=>validateDirectory(records,value,geo))
})
test('undefined is empty and unsafe injected links are not rendered',()=>{
  assert.equal(esc(undefined),'');assert.equal(esc('<img onerror="x">'),'&lt;img onerror=&quot;x&quot;&gt;')
  assert.equal(safeHref('javascript:alert(1)'),'#')
})
test('Fabs scope survives URL encoding without URLSearchParams.size',()=>{
  assert.match(encode({stage:'Fabs',q:'laser',caps:new Set()}),/stage=Fabs/)
})
