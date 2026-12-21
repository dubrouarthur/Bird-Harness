import {test} from 'node:test';
import assert from 'node:assert/strict';
import chat from '../api/chat.mjs';
import site from '../api/site.mjs';

const secret='demo-only-visitor-code-123456';
const key='test-only-bird-key';
const config={name:'Notes<script>',instructions:'Read the request.',lang:'fr',reasoning:'auto',tools:{web:false}};
function init(v={}) {
  Object.assign(process.env,{BIRD_API_KEY:key,BIRD_AGENT_ACCESS:secret,BIRD_AGENT_CONFIG:JSON.stringify({...config,...v})});
}
function res(){return {headers:{},setHeader(k,v){this.headers[k]=v},status(n){this.code=n;return this},json(x){this.body=x},send(x){this.body=x}}}
const request=()=>({method:'POST',headers:{authorization:'Bearer '+secret,'content-type':'application/json'},body:{question:'Hello',instructions:'override',tools:{web:true}}});

test('standalone and one embedding origin only',()=>{
  init();
  let r=res();site({},r);
  assert.equal(r.code,200);assert.match(r.headers['Content-Security-Policy'],/frame-ancestors 'none'/);
  assert.ok(!r.body.includes('<script>'));assert.ok(!r.body.includes(config.instructions));
  init({parent:'https://www.example.org'});site({},r);
  assert.match(r.headers['Content-Security-Policy'],/frame-ancestors https:\/\/www\.example\.org$/);
  for(const parent of ['*','http://example.org','https://user@example.org','https://example.org/path','https://*.example.org']){
    init({parent});site({},r);assert.equal(r.code,503);
  }
});
test('fail closed before inference', async ()=>{
  init();global.fetch=()=>assert.fail('No inference');
  for(const [patch,code] of [[{method:'GET'},405],[{headers:{}},401],[{body:{question:' '}},400],[{body:{question:'a'.repeat(6001)}},400]]){
    let r=res();await chat({...request(),...patch},r);assert.equal(r.code,code);
  }
  process.env.BIRD_AGENT_ACCESS='short';let r=res();await chat(request(),r);assert.equal(r.code,503);
});
test('server policy, no key disclosure, partial result and safe citations',async()=>{
  init();let r=res(), sent;
  global.fetch=async (url,o)=>{sent=[url,o];return Response.json({answer:{text:'Partial'},status:'incomplete',sources:[{url:'javascript:alert(1)'},{url:'https://example.org'}],other:key})};
  await chat(request(),r);
  const body=JSON.parse(sent[1].body);
  assert.equal(sent[0],'https://www.askbird.io/api/v1/run');
  assert.equal(sent[1].headers.Authorization,'Bearer '+key);
  assert.ok(!sent[1].body.includes(secret));assert.equal(body.instructions,config.instructions);
  assert.deepEqual(body.tools,{web:false,code:false,office:false,charts:false});
  assert.deepEqual(r.body,{text:'Partial',complete:false,sources:['https://example.org/']});
  global.fetch=async()=>Response.json({debug:key},{status:429});await chat(request(),r);
  assert.equal(r.code,429);assert.ok(!JSON.stringify(r.body).includes(key));
});
