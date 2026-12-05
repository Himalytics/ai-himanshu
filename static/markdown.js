/** A deliberately small renderer. Never interprets raw HTML or active links. */
export function renderMarkdown(container, input, doc = container.ownerDocument) {
  container.replaceChildren();
  const text=String(input??'').replace(/\r\n?/g,'\n');
  const lines=text.split('\n');
  const inline=(parent,value)=>{
    const pattern=/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g;
    let end=0;
    for(const match of value.matchAll(pattern)){
      if(match.index>end)parent.append(doc.createTextNode(value.slice(end,match.index)));
      const bold=match[0].startsWith('**');
      const node=doc.createElement(bold?'strong':'code');
      node.textContent=match[0].slice(bold?2:1,bold?-2:-1);
      parent.append(node);end=match.index+match[0].length;
    }
    if(end<value.length)parent.append(doc.createTextNode(value.slice(end)));
  };
  let paragraph=[],list=null,code=null;
  const flush=()=>{if(paragraph.length){const p=doc.createElement('p');inline(p,paragraph.join(' '));container.append(p);paragraph=[];}};
  for(const line of lines){
    if(/^\s*```/.test(line)){
      flush();list=null;
      if(code!==null){const pre=doc.createElement('pre'),c=doc.createElement('code');c.textContent=code.join('\n');pre.append(c);container.append(pre);code=null;}
      else code=[];
      continue;
    }
    if(code!==null){code.push(line);continue;}
    if(!line.trim()){flush();list=null;continue;}
    const heading=line.match(/^\s*(#{1,4})\s+(.+)$/);
    if(heading){flush();list=null;const h=doc.createElement(heading[1].length<=3?'h3':'h4');inline(h,heading[2]);container.append(h);continue;}
    const item=line.match(/^\s*(?:([-*])\s+|(\d+)\.\s+)(.+)$/);
    if(item){flush();const tag=item[2]?'ol':'ul';if(!list||list.tagName.toLowerCase()!==tag){list=doc.createElement(tag);container.append(list);}const li=doc.createElement('li');inline(li,item[3]);list.append(li);continue;}
    if(list)list=null;
    paragraph.push(line.trim());
  }
  flush();
  if(code!==null){const pre=doc.createElement('pre');pre.textContent=code.join('\n');container.append(pre);}
}
