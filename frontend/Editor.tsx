import {memo, type ReactNode} from "react"
import {createRoot} from "react-dom/client"
import {flushSync} from "react-dom"

type EditorActions={
  task:()=>string|undefined
  reveal:()=>void
  draft:()=>void
  save:()=>void
}
const dictionaries = {
    go:"package import func return type struct interface var const if else switch case default break continue for range go defer select chan map error string int int64 uint byte rune bool float64 true false nil make append copy len cap delete panic recover close new any context.Context context.Background context.WithTimeout fmt.Println fmt.Sprintf fmt.Errorf errors.New errors.Is strings.TrimSpace strings.Split strings.Contains strconv.Atoi time.Second time.Now http.HandlerFunc http.Error http.StatusOK json.Marshal json.Unmarshal sync.Mutex sync.WaitGroup",
    sql:"SELECT FROM AS WHERE AND OR NOT IN IS NULL DISTINCT GROUP BY ORDER ASC DESC LIMIT OFFSET JOIN LEFT INNER ON HAVING COUNT SUM AVG MIN MAX COALESCE CASE WHEN THEN ELSE END CREATE TABLE PRIMARY KEY FOREIGN REFERENCES UNIQUE CHECK INSERT INTO VALUES UPDATE SET DELETE RETURNING WITH EXISTS FILTER PARTITION OVER EXPLAIN ANALYZE BUFFERS FORMAT JSON VACUUM BEGIN COMMIT ROLLBACK RELEASE SAVEPOINT TRANSACTION ISOLATION LEVEL REPEATABLE READ LOCK NOWAIT SHARE INDEX INCLUDE pg_blocking_pids pg_stat_activity pg_current_wal_flush_lsn pg_wal_lsn_diff",
    py:"import from def class return if elif else for in while break continue is and or not None True False try except finally raise assert async await with as pass len range enumerate str int dict list print isinstance",
    conf:"http server listen upstream location root try_files return proxy_pass proxy_set_header proxy_next_upstream proxy_next_upstream_tries proxy_read_timeout add_header always timeout error http_503",
    prom:"rate sum by histogram_quantile increase avg max min count le route code json status service checkout checkout_requests_total checkout_duration_seconds_bucket checkout_inflight checkout_outbox_pending checkout_projected_total checkout_reads_total",
    json:"true false null datasource uid type expr unit panels targets refId",
    js:"import export const default function from if return sleep check http get post options thresholds duration vus",
    sh:"if then else fi for do done case esac while exit echo printf test set export grep awk sed sort curl cat"
  };
const keywords = Object.fromEntries(Object.entries(dictionaries).map(([k,v])=>[k,new Set(v.split(" "))]));
const comments = {prom:"#",json:"//",js:"//",go:"//",sql:"--",py:"#",sh:"#",conf:"#" };
type Language=keyof typeof dictionaries
const Highlight=memo(function Highlight({value,language}:{value:string;language:Language}){
  const tokens:ReactNode[]=[]
  const piece = /\/\*[\s\S]*?(?:\*\/|$)|`[^`]*`?|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?|[a-zA-Z_]\w*|\d+(?:\.\d+)?|:=|==|!=|<=|>=|<-|&&|\|\||[+*/%=<>!-]|\s+|./gu;
    let token;
    while ((token=piece.exec(value))) {
      let word=token[0], cls="";
      if (value.startsWith(comments[language],token.index)) {
        const end=value.indexOf("\n",token.index);
        piece.lastIndex=end<0?value.length:end;
        word=value.slice(token.index,piece.lastIndex);
        cls="comment";
      } else if (word.startsWith("/*")) cls="comment";
      else if (/^["'`]/.test(word)) cls="literal";
      else if (/^\d/.test(word)) cls="number";
      else if (keywords[language].has(word) || (language==="sql" && keywords.sql.has(word.toUpperCase()))) cls="key";
      else if (/^[A-Za-z_]/.test(word) && /^\s*\(/.test(value.slice(piece.lastIndex,piece.lastIndex+10))) cls="call";
      else if (/^[A-Z]/.test(word)) cls="type";
      else if (/^[=:+*/%<>!&|-]/.test(word)) cls="op";
      tokens.push(cls?<span key={token.index} className={"syntax-"+cls}>{word}</span>:word)
    }
  return <pre aria-hidden="true">{tokens}{"\n"}</pre>
})

type View={value:string;language:Language;rows:string[];active:number;pick:(text:string)=>void}
function Editor({value,language,rows,active,pick}:View){
  return <>
    <form id="jumpLine" hidden>
      <label htmlFor="lineNumber">Строка</label>
      <input id="lineNumber" required type="number" min="1" step="1" inputMode="numeric"/>
      <span id="lineCount"/>
      <button type="submit">Перейти</button>
      <button id="cancelJump" type="button" aria-label="Закрыть переход к строке">×</button>
    </form>
    <section className="codeSurface">
      <samp aria-hidden="true">{value.split("\n").map((_,i)=>i+1).join("\n")+"\n"}</samp>
      <Highlight language={language} value={value}/>
      <textarea id="source" aria-label="Код решения" autoComplete="off" autoCapitalize="off"
        spellCheck={false} wrap="off" aria-describedby="codeInfo" aria-autocomplete="list"
        aria-controls="codeOptions" aria-activedescendant={rows.length?"suggest-"+active:undefined}/>
      <ul id="codeOptions" role="listbox" aria-label="Подсказки" hidden={!rows.length}>
        {rows.map((name,i)=><li key={name} id={"suggest-"+i} role="option" aria-selected={active===i}
          onPointerDown={e=>{e.preventDefault();pick(name)}}>{name}</li>)}
      </ul>
    </section>
    <small id="codeInfo">
      <button type="button" title="Перейти к строке (⌘G или Ctrl+G)" aria-keyshortcuts="Meta+G Control+G"/>
      <span>Ctrl + пробел · подсказки</span>
    </small>
    <div id="fileActions"/>
  </>
}

// Keep the native textarea uncontrolled to preserve selection, IME and the undo stack.
export function mountEditor(host:HTMLElement,actions:EditorActions){
  const root=createRoot(host)
  let language:Language="go",cached="",rows:string[]=[],active=0,prefix=""
  function paint(){
    flushSync(()=>root.render(<Editor language={language} value={cached} rows={rows}
      active={active} pick={name=>insert(name,prefix.length)}/>))
  }
  paint()
  const input=host.querySelector("textarea")!,layer=host.querySelector<HTMLElement>(".codeSurface")!
  const ink=host.querySelector("pre")!,numbers=host.querySelector("samp")!
  const list=host.querySelector("ul")!,jump=host.querySelector("form")!
  const field=host.querySelector("input")!,go=host.querySelector<HTMLButtonElement>("#codeInfo button")!
  function openJump(){
    close();
    jump.hidden=false;
    field.max=String(input.value.split("\n").length);
    host.querySelector("#lineCount")!.textContent="из "+field.max;
    field.value=String(position());
    field.focus();
    field.select();
  }
  function cancelJump(){jump.hidden=true;input.focus()}
  go.onclick=openJump;
  host.querySelector<HTMLButtonElement>("#cancelJump")!.onclick=cancelJump;
  jump.addEventListener("keydown",event=>{
    if(event.key==="Escape"){event.preventDefault();cancelJump()}
  });
  input.addEventListener("keydown",event=>{
    if((event.ctrlKey||event.metaKey)&&event.code==="KeyG"&&!event.isComposing){
      event.preventDefault();
      openJump();
    }
  });
  jump.onsubmit=event=>{
    event.preventDefault();
    const lines=input.value.split("\n"), index=field.valueAsNumber-1;
    if(!Object.hasOwn(lines,index))return;
    const start=index===0?0:lines.slice(0,index).join("\n").length+1;
    cancelJump();
    input.setSelectionRange(start,start);
    input.scrollTop=(index+.5)*parseFloat(getComputedStyle(input).lineHeight)-input.clientHeight/2+12;
    input.scrollLeft=0;
    position();scroll();
  };

  function scroll() {
    ink.scrollTop=input.scrollTop;
    ink.scrollLeft=input.scrollLeft;
    numbers.scrollTop=input.scrollTop;
  }
  function position() {
    const before=input.value.slice(0,input.selectionStart);
    const line=before.split("\n").length;
    const column=Array.from(before.slice(before.lastIndexOf("\n")+1)).length+1;
    go.textContent=(language==="prom"?(actions.task()==="144-missing"?"LogQL":"PromQL"):language==="go"?"Go":language==="conf"?"Nginx":language.toUpperCase())+"  ·  Стр. "+line+", ст. "+column;
    return line;
  }
  function close(){
    if(!rows.length)return
    rows=[]
    paint()
  }
  // Go uses one-based UTF-8 byte columns. Selection offsets are UTF-16.
  function goOffset(line:string, column:number) {
    const encoder=new TextEncoder();
    let bytes=1, offset=0;
    for(const char of line) {
      if(bytes===column) return offset;
      bytes+=encoder.encode(char).length;
      offset+=char.length;
    }
    return bytes===column ? offset : -1;
  }
  let linkedOutput:HTMLElement|null=null;
  function detachDiagnostics() {
    if(!linkedOutput) return;
    for(const link of linkedOutput.querySelectorAll(".goLocation"))
      link.replaceWith(link.textContent??"");
    linkedOutput=null;
  }
  function linkDiagnostics(output:HTMLElement, file:string) {
    detachDiagnostics();
    if(!file?.endsWith(".go") || language!=="go") return;
    const source=input.value, message=output.textContent??"";
    const lines=source.split("\n"), starts=[0];
    for(const line of lines) starts.push(starts.at(-1)!+line.length+1);
    const fragment=document.createDocumentFragment();
    let cursor=0;
    for(const match of message.matchAll(/(?:^|[\s(])((?:\.\/|\/lab\/)?([\w.-]+\.go):(\d+)(?::(\d+))?)(?=[:\s)]|$)/gm)) {
      const [,label,name,row,col]=match;
      const index=Number(row)-1;
      if(name!==file || !Object.hasOwn(lines,index)) continue;
      const delta=col ? goOffset(lines[index],Number(col)) : 0;
      if(delta<0) continue;
      const start=match.index!+match[0].length-label.length;
      const button=document.createElement("button");
      button.type="button";
      button.className="goLocation";
      button.textContent=label;
      button.title="Перейти к строке "+row+(col?", столбец "+col:"");
      button.onclick=()=>{
        if(input.value!==source) {detachDiagnostics();return}
        if(host.hidden) actions.reveal();
        close();
        input.focus();
        const pos=starts[index]+delta;
        input.setSelectionRange(pos,col ? pos : pos+lines[index].length);
        input.scrollTop=(index+.5)*parseFloat(getComputedStyle(input).lineHeight)-input.clientHeight/2+12;
        const measure=document.createElement("span");
        measure.textContent=lines[index].slice(0,delta);
        ink.append(measure);
        input.scrollLeft=measure.offsetWidth-input.clientWidth/2;
        measure.remove();
        position();
        scroll();
      };
      fragment.append(message.slice(cursor,start),button);
      cursor=start+label.length;
    }
    if(!cursor) return;
    fragment.append(message.slice(cursor));
    output.replaceChildren(fragment);
    linkedOutput=output;
  }
  function refresh(file?:string){
    if(file!==undefined){
      jump.hidden=true
      const ext=file.split(".").pop()||""
      language=Object.hasOwn(dictionaries,ext)?ext as Language:"sh"
    }
    if(file!==undefined||cached!==input.value){
      detachDiagnostics()
      cached=input.value
      rows=[]
      paint()
    }
    position();scroll();close()
  }
  function choose(){
    paint()
    const option=list.children[active] as HTMLElement
    if(option.offsetTop<list.scrollTop)list.scrollTop=option.offsetTop
    else if(option.offsetTop+option.offsetHeight>list.scrollTop+list.clientHeight)
      list.scrollTop=option.offsetTop+option.offsetHeight-list.clientHeight
  }
  function insert(text:string,replace=0) {
    const start=input.selectionStart-replace;
    input.focus();
    input.setSelectionRange(start,input.selectionEnd);
    if (!document.execCommand || !document.execCommand("insertText",false,text)) {
      input.setRangeText(text,start,input.selectionEnd,"end");
      input.dispatchEvent(new Event("input",{bubbles:true}));
    }
    refresh();
  }
  function suggest(force:boolean) {
    close();
    if(input.readOnly || input.selectionStart!==input.selectionEnd) return;
    const before=input.value.slice(0,input.selectionStart);
    prefix=before.match(/[A-Za-z_]\w*(?:\.\w*)?$/)?.[0]||"";
    if(!force && prefix.length<2) return;
    const names=input.value.match(/[A-Za-z_]\w*/g)||[];
    rows=[...new Set([...keywords[language],...names])].filter(s=>s!==prefix &&
      s.toLowerCase().startsWith(prefix.toLowerCase())).slice(0,6);
    if(!rows.length) return;
    active=0
    choose()
    const y=position()*parseFloat(getComputedStyle(input).lineHeight)+12-input.scrollTop;
    list.style.top=Math.max(0,y+list.offsetHeight>layer.clientHeight?y-list.offsetHeight-25:y)+"px";
  }
  input.addEventListener("scroll",scroll);
  input.addEventListener("input",e=>{
    refresh();
    actions.draft();
    if (e instanceof InputEvent && !e.isComposing && e.inputType==="insertText" && /[\w.]$/.test(e.data||"")) suggest(false);
  });
  input.addEventListener("keydown",e=>{
    if(e.isComposing||input.readOnly)return;
    const key=e.key;
    if(e.ctrlKey && e.code==="Space") {e.preventDefault();suggest(true);return}
    if(!list.hidden) {
      if(key==="ArrowDown"||key==="ArrowUp") {
        e.preventDefault();active=(active+(key==="ArrowDown"?1:-1)+rows.length)%rows.length;choose();return;
      }
      if(key==="Tab"&&!e.shiftKey) {
        e.preventDefault();insert(rows[active],prefix.length);return;
      }
      if(key==="Escape") {e.preventDefault();e.stopPropagation();close();return}
      if(!["Control","Shift"].includes(key))close();
    }
    if(key==="Tab"&&!e.shiftKey){e.preventDefault();insert("    ");return}
    if((e.metaKey||e.ctrlKey)&&(e.code==="KeyS"||key.toLowerCase()==="s")){e.preventDefault();actions.save();return}
    if(key==="Enter"&&!e.ctrlKey&&!e.metaKey) {
      const line=input.value.slice(0,input.selectionStart).split("\n").pop()!;
      const spaces=line.match(/^[ \t]*/)![0]+(/[{: ]$/.test(line.trimEnd())?"    ":"");
      e.preventDefault();insert("\n"+spaces);
    }
  },true);
  input.addEventListener("pointerdown",close);
  input.addEventListener("blur",close);
  input.addEventListener("keyup",position);
  input.addEventListener("click",position);
  const observer=new ResizeObserver(()=>{
    ink.style.width=input.clientWidth+"px";
    ink.style.height=input.clientHeight+"px";
    numbers.style.height=input.clientHeight+"px";
    scroll();
  })
  observer.observe(input)
  refresh()
  return {refreshSource:refresh,linkGoDiagnostics:linkDiagnostics,dispose(){
    observer.disconnect()
    detachDiagnostics()
    root.unmount()
  }}
}
