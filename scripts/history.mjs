// Keep reviewed edits separate from automated observations of external URLs.
import {execFileSync} from 'node:child_process'
import {writeFileSync} from 'node:fs'
const git=(...args)=>execFileSync('git',args,{encoding:'utf8',maxBuffer:8*1024*1024,stdio:['ignore','pipe','ignore']})
const log=git('log','-100','--format=%H%x09%cI%x09%s','--','facilities.json','data/facilities.json').trim().split('\n').reverse()
const history=[]
let before
for(const line of log){
 const [sha,at,subject]=line.split('\t')
 let raw;try{raw=git('show',sha+':data/facilities.json')}catch{raw=git('show',sha+':facilities.json')}
 const list=JSON.parse(raw)
 if(!Array.isArray(list)||!list.every(d=>d.id))continue
 const after=new Map(list.map(d=>[d.id,d]))
 if(before){
  const edits=[]
  for(const id of new Set([...before.keys(),...after.keys()])){
   const a=before.get(id), b=after.get(id)
   const fields=a&&b?[...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>JSON.stringify(a[k])!==JSON.stringify(b[k])):[]
   if(!a||!b||fields.length)edits.push({id,name:(b||a).name,action:!a?'added':!b?'removed':'updated',fields})
  }
  if(edits.length)history.unshift({sha,at,subject,edits})
 }
 before=after
}
writeFileSync('public/history.json',JSON.stringify(history))
console.log(history.length,'directory revisions after stable ID baseline')
