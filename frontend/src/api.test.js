import {test} from 'node:test';
import assert from 'node:assert/strict';
import {query,safeLink,detailMessage,request} from './api.js';
test('query preserves false and escapes input',()=>assert.equal(query({a:false,b:'',c:'a&b'}),'?a=false&c=a%26b'));
test('external URLs allow only HTTP(S)',()=>{assert.equal(safeLink('javascript:alert(1)'),null);assert.equal(safeLink('https://example.com/job'),'https://example.com/job');});
test('validation errors readable',()=>assert.equal(detailMessage([{loc:['body','email'],msg:'Invalid'}]),'body.email: Invalid'));
test('auth and JSON body sent',async()=>{const old=globalThis.fetch;try{globalThis.fetch=async(url,opt)=>{assert.equal(opt.headers.Authorization,'Bearer test');assert.equal(opt.body,'{"job_id":4}');return new Response('{"saved":true}');};assert.deepEqual(await request('/saved-jobs',{token:'test',method:'POST',body:{job_id:4}}),{saved:true});}finally{globalThis.fetch=old;}});
test('provider error is retained',async()=>{const old=globalThis.fetch;try{globalThis.fetch=async()=>new Response('{"detail":"Career agent provider HTTP 429"}',{status:503});await assert.rejects(request('/chat'),e=>e.status===503&&e.message.includes('429'));}finally{globalThis.fetch=old;}});
