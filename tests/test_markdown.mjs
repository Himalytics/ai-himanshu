import {test} from 'node:test';
import assert from 'node:assert/strict';
import {renderMarkdown} from '../static/markdown.js';
class Node{
 constructor(tag='',text=''){this.tagName=tag;this.value=text;this.children=[];this.ownerDocument=doc;}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(){this.children=[];this.value='';}
 set textContent(s){this.value=String(s);this.children=[];}
 get textContent(){return this.value+this.children.map(n=>n.textContent).join('');}
}
const doc={createElement:t=>new Node(t),createTextNode:t=>new Node('',t)};
const tags=n=>[n.tagName,...n.children.flatMap(tags)];
test('headings, emphasis, and bullets render as structural elements',()=>{
 const box=new Node('div');renderMarkdown(box,'### Results\n\n**80% Top-1** [S1].\n\n- Ten scenarios.\n- Academic prototype.');
 assert.deepEqual(tags(box).filter(Boolean),['div','h3','p','strong','ul','li','li']);
 assert(box.textContent.includes('80% Top-1 [S1].'));assert(!box.textContent.includes('**'));
});
test('model-supplied HTML and malicious links remain inert text',()=>{
 const box=new Node('div');const attack='<img src=x onerror=alert(1)>\n<script>alert(2)</script>\n[click](javascript:alert(3))';
 renderMarkdown(box,attack);assert(!tags(box).includes('img'));assert(!tags(box).includes('script'));assert(!tags(box).includes('a'));assert(box.textContent.includes('<script>'));
});
test('code blocks preserve content without HTML interpretation',()=>{
 const box=new Node('div');renderMarkdown(box,'```html\n<script>example</script>\n```');
 assert(tags(box).includes('pre'));assert(!tags(box).includes('script'));assert.equal(box.textContent,'<script>example</script>');
});
