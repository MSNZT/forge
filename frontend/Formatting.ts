function element<K extends keyof HTMLElementTagNameMap>(tag:K,text:string,cls=""){
  const node=document.createElement(tag)
  node.className=cls
  node.textContent=text
  return node
}
export function formatProse(root:HTMLElement){
  root.querySelectorAll<HTMLElement>("p,summary,.primer h3,.reasoning h3,.taskUsage samp,li,dd").forEach(formatLessonText);
}

// Only group adjacent source text. Never reconstruct expressions from tokens:
// this keeps copy, selection, spacing and the original punctuation intact.
export function lessonCodeRanges(text:string) {
  const ranges:[number,number][]=[];
  const quoted=/^(?:"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|\x60[^\x60\n]+\x60)/;
  const close:Record<string,string>={"(":")","[":"]","{":"}"};
  const math=/^[а-яё]+(?=\s*(?:[+×*/÷≥≤=]|-(?=\s))\s*[\wа-яё(])/i;
  const ident=/^[а-яё]+/i;
  const sql=/^(?:SELECT|INSERT|CREATE|UPDATE|ORDER BY|GROUP BY|WITH|RETURNING|EXPLAIN)\b/i;
  let start=-1,end=0,stack:string[]=[],query=false;
  function flush() {
    if(start<0)return;
    const value=text.slice(start,end);
    // Standalone punctuation in prose isn't an expression.
    if(!/^[.,:;!?…-]$/.test(value) && !/^[()[\]{}]+$/.test(value))
      ranges.push([start,end]);
    start=-1;stack=[];query=false;
  }
  for(let i=0;i<text.length;){
    const c=text[i];
    if(c===" "||c==="\t"){i++;continue;}
    const rest=text.slice(i);
    let size=1;
    const literal=(c==='"'||c==="'"||c==="\x60") && rest.match(quoted);
    if(literal)size=literal[0].length;
    else if(rest.startsWith("..."))size=3;
    else if(c==="?" && text[i-1]==="$")size=1;
    else if(/[а-яё]/i.test(c)){
      // Russian operands occur in arithmetic explanations, too.
      const lhs=!/^(?:оператор[аы]?|знак[аи]?|символ[аы]?|команда|и|или|через|это|при|флаг|параметр)(?![а-яё])/i.test(rest) && rest.match(math);
      const rhs=start>=0 && /[+×*/÷≥≤=−-]$/.test(text.slice(start,end)) && /[\wа-яё]/i.test(text.slice(start,end-1));
      if(lhs||rhs)size=(lhs||rest.match(ident)!)[0].length;
      else {flush();i+=rest.match(ident)![0].length;continue;}
    } else if(close[c]) {
      if(/[а-яё]/i.test(text[i+1]||"") && !stack.length){flush();i++;continue;}
      stack.push(close[c]);
    } else if(c===stack.at(-1))stack.pop();
    else if(")]}".includes(c)){flush();i++;continue;}
    else if(c===","){
      if(!stack.length && !(query && /^\s*[\w*]/.test(rest.slice(1))) &&
        !(/\d/.test(text[i-1]||"") && /\d/.test(text[i+1]||""))){flush();i++;continue;}
    } else if(c==="."||c===":"||c==="?"||c===";"){
      if(!(stack.length || (c===":" && text[i+1]==="=") ||
           (c==="." && rest.startsWith("...")) ||
           /[\w./?~@#-]/.test(text[i+1]||"") ||
           (c===";" && /^\s*(?:[a-z]\w*|[0-9]+)\b/i.test(rest.slice(1))))){
        flush();i++;continue;
      }
    } else if(!/[\w$@#%|\\+*=!~&<>/^×÷−≤≥≠-]/.test(c)){
      flush();i++;continue;
    }
    if(start<0){start=i;query=sql.test(rest);}
    i+=size;
    end=i;
  }
  flush();
  return ranges;
}

export function formatLessonText(p:HTMLElement){
  if(p.closest("pre,code,button,svg,textarea") || p.querySelector("code,button,input,svg"))return p;
  const walker=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
  const nodes=[];
  while(walker.nextNode())nodes.push(walker.currentNode as Text);
  for(const node of nodes){
    if(node.parentElement?.closest("a,strong,kbd,pre,code"))continue;
    const value=node.data;
    const term = node===p.firstChild && p.matches(".lessonOpening > p:first-child") &&
      value.match(/^([А-ЯЁа-яё][^.,—=+*/]{1,35}) — /u);
    const prefix=term?term[1]:"", body=value.slice(prefix.length);
    const parts=lessonCodeRanges(body);
    if(!prefix&&!parts.length)continue;
    const result=document.createDocumentFragment();
    if(prefix)result.append(element("strong",prefix));
    let offset=0;
    for(const [a,b] of parts){
      result.append(body.slice(offset,a),element("code",body.slice(a,b)));
      offset=b;
    }
    result.append(body.slice(offset));
    node.replaceWith(result);
  }
  return p;
}
