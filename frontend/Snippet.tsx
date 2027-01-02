import {createContext,useContext,useLayoutEffect,useRef,useState,type ReactNode} from "react"
import {SQLExample} from "./SQLExample"
import {program,GoPlayground,type Runner} from "./GoPlayground"
type Lesson={id:string;sqlExamples?:string[];theoryView?:boolean;runExample?:Runner;go?:boolean;capstone?:boolean;trace?:unknown;algorithmSections?:unknown}

export const CodeLesson=createContext<Lesson>({id:""})
function CopyWindow({children,payload,shell,language}:{children:ReactNode;payload:string;shell:boolean;language?:string}){
  const [status,set]=useState<"idle"|"pending"|"manual"|"done">("idle")
  const button=useRef<HTMLButtonElement>(null)
  const manual=useRef<HTMLTextAreaElement>(null)
  useLayoutEffect(()=>{
    if(status==="manual"){
      manual.current?.focus({preventScroll:true})
      manual.current?.select()
    }
    if(status!=="done")return
    const id=window.setTimeout(()=>set("idle"),2000)
    return ()=>window.clearTimeout(id)
  },[status])
  async function copy(){
    if(status==="pending")return
    set("pending")
    try{await navigator.clipboard.writeText(payload);set("done")}
    catch{set("manual")}
  }
  const label=shell?"Скопировать команды":"Скопировать код"
  return <div className="codeWindow">
    <div className="snippetBar"><span>{language||"Код"}</span>
      <button ref={button} type="button" aria-busy={status==="pending"} className={status==="done"?"copyCode copied":"copyCode"}
        title={label} aria-label={label} aria-live="polite" disabled={status==="pending"} onClick={copy}>
        {status==="done"?"Скопировано":status==="manual"?"Нажми ⌘C / Ctrl+C":"Скопировать"}
      </button>
    </div>
    {children}
    {status==="manual"&&<textarea className="manualCopy" aria-label="Выделенный текст для копирования"
      readOnly ref={manual} value={payload} onBlur={()=>set("idle")}
      onKeyDown={e=>{
        if(e.key==="Escape"){
          e.stopPropagation()
          button.current?.focus({preventScroll:true})
        }
      }}/>}
  </div>
}

type Props={children:string;className?:string;primer?:boolean;"data-lang"?:string;"data-solution"?:string;"data-commands"?:string}
  const commands = /^(?:cmp|flock|rmdir|trap|read|exit|nginx|pwd|cd|ls|stat|ln|umask|exec|gzip|truncate|sha256sum|du|df|timeout|mktemp|tr|cut|cat|echo|printf|mkdir|touch|cp|mv|rm|diff|git|curl|docker|kubectl|go|psql|pg_dump|pg_restore|createdb|sqlite3|redis-cli|chmod|chown|ps|tar|find|grep|awk|sed|sort|uniq|sleep|kill|wait|nano|whoami|head|tail|readlink|set|export|bash|sh|id|wc|jq|true|false|test|ss|ip|env|python3?|pip|make|k6)$/;
  const operator = /\d+>&\d+|\d+>>?(?![=>])|>>=|<<=|&\^=|\.\.\.|>=|<=|!=|==|:=|\+=|-=|\*=|\/=|%=|\+\+|--|<-|=>|>>|<<|&&|\|\||&\^|[>|<=!;+*%&\/×÷−≤≥≠-]/;
  const tokens = new RegExp([
    /\.\/(?:release|inspect|incident|run)\b|"[^"\n]*"|'[^'\n]*'|https?:\/\/[^\s;]+|\/\/.*|\$[?!\w]+|(?<!\w)--?[A-Za-z][\w-]*|\b\d+(?:\.\d+)?\b/.source,
    operator.source, /[\w.]+|\s+|./.source
  ].join("|"), "gu");
export function Snippet({children:raw,primer=false,className,...attrs}:Props){
  const m=useContext(CodeLesson)
  const parts:ReactNode[]=[]
  function token(value:string,kind:string){
    parts.push(kind?<span key={parts.length} className={"tok-"+kind}>{value}</span>:value)
  }
  function paint(line:string){
    for(const word of line.match(tokens) || []) {
      const cls = (commands.test(word) || word.startsWith("./")) ? "command" :
        /^['"]/.test(word) ? "literal" : /^--?\w/.test(word) ? "flag" :
        (word.startsWith("$") || (!/^[a-zA-Z_.]/.test(word) && operator.test(word) && !word.startsWith("//"))) ? "operator" :
        /^(rate|increase|histogram_quantile|thresholds|readinessProbe|httpGet|periodSeconds|failureThreshold|export|default|function|const|workdir|entrypoint|copy|cmd|run|env|services|image|command|environment|spec|selector|ports|targetPort|replicas|strategy|rollingUpdate|maxSurge|maxUnavailable|location|proxy_set_header|client_max_body_size|default_type|root|always|proxy_pass|proxy_next_upstream|proxy_next_upstream_tries|add_header|func|bool|switch|fallthrough|const|append|len|cap|copy|rpc|message|service|returns|return|package|import|var|int|string|if|else|for|range|defer|case|continue|break|chan|interface|map|nil|type|struct|select|from|where|left|right|inner|outer|join|on|and|or|in|is|asc|desc|coalesce|values|order|by|group|as|limit|with|distinct|explain|analyze|buffers|format|index|include|begin|commit|rollback|savepoint|vacuum|release|returning|update|delete|create|table|primary|key|references|update|insert|into|null|not|check|unique|having|count|avg|sum|filter|def|class|async|await|assert|except|try|finally|raise|yield|None|True|False|lambda)$/i.test(word) ? "keyword" :
        /^\d+(?:\.\d+)?$/.test(word) ? "number" : word.startsWith("//") ? "comment" : "";
      token(word,cls)
    }
  }
  const file=attrs["data-solution"]
  const solution = file !== undefined;
  const language = solution ? (file ? (({
    go:"Go", py:"Python", sql:"SQL", js:"JavaScript", sh:"Bash", json:"JSON",
    conf:"Nginx", prom:m.id==="144"?"LogQL":"PromQL", yaml:"YAML", yml:"YAML"
  } as Record<string,string>)[file.split(".").pop()!] || file) : "Bash") : attrs["data-lang"];
  const transcript = className==="transcript" ||
    (primer && /^(?:student \/lab )?\$ /m.test(raw));
  const nginx = /^location\s/m.test(raw);
  const config = /^FROM\s/.test(raw) ? "Dockerfile" : /^(services|spec|readinessProbe):\s/.test(raw) ? "YAML" : "";
  const shell = transcript || /^\.\/(?:release|inspect|incident|run)\b/.test(raw) || /^(?:\(?[\w-]+\s+)?(?:docker|kubectl|curl|printf|git|psql|mkdir|cd|cat|ls|echo|go test)\b/m.test(raw) ||
    commands.test(raw.trim().split(/\s/)[0]) || (+m.id <= 16 && !primer && className!=="signature" && !/^(?:CREATE|SELECT|UPDATE|INSERT|DELETE) /i.test(raw));
  const sql = !/^select\s*\{/.test(raw.trim()) && /^(SELECT|WITH|CREATE|INSERT|ALTER|UPDATE|DELETE|EXPLAIN|BEGIN|VACUUM|ANALYZE|ROLLBACK|SAVEPOINT|RELEASE)\b/i.test(raw.trim());
  const observability=!primer && !sql && !shell &&
    (m.capstone || /^(sum(?:\s+by\s*\(|\()|histogram_quantile\()/.test(raw));
  const k6=!primer && /^(?:import http from |const cart = |thresholds:)/.test(raw);
  const formula = !language && !shell && !sql && !config && !nginx &&
    /^[\w()[\]. ,]+(?:[+*/×=<>≤≥÷−]| - )/.test(raw);
  const goSample=m.go && !transcript && !primer && /:=|\.WithLabelValues\(|\b(?:func|var|interface|map|struct)\b/.test(raw);
  if(!language && !formula && !k6 && !config && !goSample && !observability && !nginx && !shell && !sql && !((m.trace || m.algorithmSections) && !primer) && !/\b(func|return|SELECT|def|package|select|defer|type)\b/.test(raw)) return <pre className={className} {...attrs}>{raw}</pre>;
  let lang:string|undefined;
  if(language) lang=language;
  else if(config) lang=config;
  else if(k6) lang="JavaScript";
  else if(observability) lang=m.id==="144"?"LogQL":"PromQL";
  else if(nginx) lang="Nginx";
  else if(sql) lang="SQL";
  else if(goSample) lang="Go";
  else if(shell) lang="Bash";
  else if(formula && !m.go) lang="Выражение";
  else if((m.go || m.id==="88") && !primer && !/^SELECT/i.test(raw)) lang="Go";
  const inputs:string[] = [];
  raw.split("\n").forEach((line,i)=>{
    if(i) parts.push("\n");
    const prompt = transcript && line.match(/^(student )?(\/lab )?\$(?: |$)/);
    if(transcript && !prompt) {
      token(line,"output");
    } else {
      if(prompt) {
        token(prompt[0].split("$")[0],"user");token("$","prompt");
        line=line.slice(prompt[0].length);
        if(line) { parts.push(" "); inputs.push(line); }
      }
      paint(line);
    }
  });
  // Explanatory samples may include output. Only copy known command blocks.
  const plainShell = lang==="Bash" && (primer ? ["02","04","08"].includes(m.id) :
    attrs["data-commands"] === "true");
  const payload = solution ? raw : transcript ? inputs.join("\n") : plainShell ? raw : "";
  const block=<pre {...attrs} className={className?className+" snippet":"snippet"} data-lang={lang}>{parts}</pre>
  if(m.theoryView&&!solution&&!transcript){
    if(!primer&&lang==="SQL"&&m.sqlExamples?.includes(raw)&&m.runExample)
      return <>{block}<SQLExample key={raw} source={raw} run={m.runExample}/></>
    const source=!primer&&program(m.id,raw)
    if(source)return <>{block}<GoPlayground key={source} source={source} run={m.runExample}/></>
    const hint=primer?"":m.id==="88"&&raw.includes("example.test/cafe/internal/menu")?"Файл main.go учебного кафе. Для запуска обоих пакетов используй блок Bash ниже.":lang==="Go"&&/\b(func|return|var|defer|type|package|import|go|for|select)\b|:=/.test(raw)
      ? "Фрагмент Go для разбора. Он зависит от окружающего кода. Оставь шаблон задания без изменений."
      :lang==="SQL"?"Пример SQL. Сверь имена таблиц и столбцов со схемой задания перед выполнением."
      :lang==="Dockerfile"?"Инструкции для Dockerfile. В терминале выполняют docker build из каталога сборки."
      :lang==="YAML"?"Фрагмент конфигурации YAML. Путь к файлу и способ применения указаны в задании."
      :lang==="Nginx"?"Блок конфигурации Nginx для разбора. Для задания используй его собственный шаблон."
      :lang==="PromQL"||lang==="LogQL"?"Запрос для Explore в Grafana при наличии подключённого источника данных.":""
    if(hint)return <>{block}<small className="snippetNote">{hint}</small></>
  }
  return payload?<CopyWindow language={lang} payload={payload} shell={!solution||!file}>{block}</CopyWindow>:block
}
