"use strict";
// The toolbar is part of the window, outside the selectable source text.
function codeWindow(pre, payload, commands) {
  const frame = element("div", "", "codeWindow");
  const bar = element("div", "", "snippetBar");
  bar.append(element("span", pre.dataset.lang || "Код"));
  const label = commands ? "Скопировать команды" : "Скопировать код";
  let timer, manual;
  const copy = button("Скопировать", async () => {
    clearTimeout(timer);
    try {
      await navigator.clipboard.writeText(payload);
      manual?.remove();
      copy.textContent = "Скопировано";
      copy.classList.add("copied");
    } catch {
      // Clipboard access may be disabled. Never select prompts or output.
      if (!manual) {
        manual = element("textarea", "", "manualCopy");
        manual.readOnly = true;
        manual.value = payload;
        manual.setAttribute("aria-label", "Выделенный текст для копирования");
        manual.onblur = () => manual.remove();
      }
      frame.append(manual);
      manual.focus();
      manual.select();
      copy.textContent = "Нажми ⌘C / Ctrl+C";
    }
    timer = setTimeout(() => {
      copy.textContent = "Скопировать";
      copy.classList.remove("copied");
    }, 2000);
  }, "copyCode");
  copy.type = "button";
  copy.title = label;
  copy.setAttribute("aria-label", label);
  copy.setAttribute("aria-live", "polite");
  bar.append(copy);
  pre.replaceWith(frame);
  frame.append(bar, pre);
}

// Tokenize text nodes only. Never interpret lesson contents as HTML.
function colorExamples(root, m) {
  const commands = /^(?:cmp|flock|rmdir|trap|read|exit|nginx|pwd|cd|ls|stat|ln|umask|exec|gzip|truncate|sha256sum|du|df|timeout|mktemp|tr|cut|cat|echo|printf|mkdir|touch|cp|mv|rm|diff|git|curl|docker|kubectl|go|psql|pg_dump|pg_restore|createdb|sqlite3|redis-cli|chmod|chown|ps|tar|find|grep|awk|sed|sort|uniq|sleep|kill|wait|nano|whoami|head|tail|readlink|set|export|bash|sh|id|wc|jq|true|false|test|ss|ip|env|python3?|pip|make|k6)$/;
  const operator = /\d+>&\d+|\d+>>?(?![=>])|>>=|<<=|&\^=|\.\.\.|>=|<=|!=|==|:=|\+=|-=|\*=|\/=|%=|\+\+|--|<-|=>|>>|<<|&&|\|\||&\^|[>|<=!;+*%&\/×÷−≤≥≠-]/;
  const tokens = new RegExp([
    /\.\/(?:release|inspect|incident|run)\b|"[^"\n]*"|'[^'\n]*'|https?:\/\/[^\s;]+|\/\/.*|\$[?!\w]+|(?<!\w)--?[A-Za-z][\w-]*|\b\d+(?:\.\d+)?\b/.source,
    operator.source, /[\w.]+|\s+|./.source
  ].join("|"), "gu");
  function paint(node,line) {
    for(const word of line.match(tokens) || []) {
      const cls = (commands.test(word) || word.startsWith("./")) ? "command" :
        /^['"]/.test(word) ? "literal" : /^--?\w/.test(word) ? "flag" :
        (word.startsWith("$") || (!/^[a-zA-Z_.]/.test(word) && operator.test(word) && !word.startsWith("//"))) ? "operator" :
        /^(rate|increase|histogram_quantile|thresholds|readinessProbe|httpGet|periodSeconds|failureThreshold|export|default|function|const|workdir|entrypoint|copy|cmd|run|env|services|image|command|environment|spec|selector|ports|targetPort|replicas|strategy|rollingUpdate|maxSurge|maxUnavailable|location|proxy_set_header|client_max_body_size|default_type|root|always|proxy_pass|proxy_next_upstream|proxy_next_upstream_tries|add_header|func|bool|switch|fallthrough|const|append|len|cap|copy|rpc|message|service|returns|return|package|import|var|int|string|if|else|for|range|defer|case|continue|break|chan|interface|map|nil|type|struct|select|from|where|left|right|inner|outer|join|on|and|or|in|is|asc|desc|coalesce|values|order|by|group|as|limit|with|distinct|explain|analyze|buffers|format|index|include|begin|commit|rollback|savepoint|vacuum|release|returning|update|delete|create|table|primary|key|references|update|insert|into|null|not|check|unique|having|count|avg|sum|filter|def|class|async|await|assert|except|try|finally|raise|yield|None|True|False|lambda)$/i.test(word) ? "keyword" :
        /^\d+(?:\.\d+)?$/.test(word) ? "number" : word.startsWith("//") ? "comment" : "";
      node.append(cls ? element("span",word,"tok-"+cls) : document.createTextNode(word));
    }
  }
  for(const pre of root.querySelectorAll("pre")) {
    if (pre.closest(".codeWindow")) continue;
    const raw = pre.textContent;
    const file = pre.dataset.solution;
    const solution = file !== undefined;
    const language = solution ? (file ? ({
      go:"Go", py:"Python", sql:"SQL", js:"JavaScript", sh:"Bash", json:"JSON",
      conf:"Nginx", prom:m.id==="144"?"LogQL":"PromQL", yaml:"YAML", yml:"YAML"
    }[file.split(".").pop()] || file) : "Bash") : pre.dataset.lang;
    const primer = !!pre.closest(".primer");
    const transcript = pre.classList.contains("transcript") ||
      (primer && /^(?:student \/lab )?\$ /m.test(raw));
    const nginx = /^location\s/m.test(raw);
    const config = /^FROM\s/.test(raw) ? "Dockerfile" : /^(services|spec|readinessProbe):\s/.test(raw) ? "YAML" : "";
    const shell = transcript || /^\.\/(?:release|inspect|incident|run)\b/.test(raw) || /^(?:\(?[\w-]+\s+)?(?:docker|kubectl|curl|printf|git|psql|mkdir|cd|cat|ls|echo|go test)\b/m.test(raw) ||
      commands.test(raw.trim().split(/\s/)[0]) || (+m.id <= 16 && !pre.closest(".primer") && !pre.classList.contains("signature") && !/^(?:CREATE|SELECT|UPDATE|INSERT|DELETE) /i.test(raw));
    const sql = !/^select\s*\{/.test(raw.trim()) && /^(SELECT|WITH|CREATE|INSERT|ALTER|UPDATE|DELETE|EXPLAIN|BEGIN|VACUUM|ANALYZE|ROLLBACK|SAVEPOINT|RELEASE)\b/i.test(raw.trim());
    const observability=!primer && !sql && !shell &&
      (m.capstone || /^(sum(?:\s+by\s*\(|\()|histogram_quantile\()/.test(raw));
    const k6=!primer && /^(?:import http from |const cart = |thresholds:)/.test(raw);
    const formula = !language && !shell && !sql && !config && !nginx &&
      /^[\w()[\]. ,]+(?:[+*/×=<>≤≥÷−]| - )/.test(raw);
    const goSample=m.go && !transcript && !primer && /:=|\.WithLabelValues\(|\b(?:func|var|interface|map|struct)\b/.test(raw);
    if(!language && !formula && !k6 && !config && !goSample && !observability && !nginx && !shell && !sql && !((m.trace || m.algorithmSections) && !primer) && !/\b(func|return|SELECT|def|package|select|defer|type)\b/.test(raw)) continue;
    pre.classList.add("snippet");
    if(language) pre.dataset.lang=language;
    else if(config) pre.dataset.lang=config;
    else if(k6) pre.dataset.lang="JavaScript";
    else if(observability) pre.dataset.lang=m.id==="144"?"LogQL":"PromQL";
    else if(nginx) pre.dataset.lang="Nginx";
    else if(sql) pre.dataset.lang="SQL";
    else if(goSample) pre.dataset.lang="Go";
    else if(shell) pre.dataset.lang="Bash";
    else if(formula && !m.go) pre.dataset.lang="Выражение";
    else if((m.go || m.id==="88") && !pre.closest(".primer") && !/^SELECT/i.test(raw)) pre.dataset.lang="Go";
    const inputs = [];
    pre.replaceChildren();
    raw.split("\n").forEach((line,i)=>{
      if(i) pre.append("\n");
      const prompt = transcript && line.match(/^(student )?(\/lab )?\$(?: |$)/);
      if(transcript && !prompt) {
        pre.append(element("span",line,"tok-output"));
      } else {
        if(prompt) {
          pre.append(element("span",prompt[0].split("$")[0],"tok-user"), element("span","$","tok-prompt"));
          line=line.slice(prompt[0].length);
          if(line) { pre.append(" "); inputs.push(line); }
        }
        paint(pre,line);
      }
    });
    // Explanatory samples may include output. Only copy known command blocks.
    const plainShell = pre.dataset.lang==="Bash" && (primer ? ["02","04","08"].includes(m.id) :
      pre.dataset.commands === "true");
    const payload = solution ? raw : transcript ? inputs.join("\n") : plainShell ? raw : "";
    if (payload) codeWindow(pre, payload, solution ? !file : true);
  }
  root.querySelectorAll("p,summary,.primer h3,.reasoning h3,.taskUsage samp,li,dd").forEach(formatLessonText);
}

// Only group adjacent source text. Never reconstruct expressions from tokens:
// this keeps copy, selection, spacing and the original punctuation intact.
function lessonCodeRanges(text) {
  const ranges=[];
  const quoted=/^(?:"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|\x60[^\x60\n]+\x60)/;
  const close={"(":")","[":"]","{":"}"};
  const math=/^[а-яё]+(?=\s*(?:[+×*/÷≥≤=]|-(?=\s))\s*[\wа-яё(])/i;
  const ident=/^[а-яё]+/i;
  const sql=/^(?:SELECT|INSERT|CREATE|UPDATE|ORDER BY|GROUP BY|WITH|RETURNING|EXPLAIN)\b/i;
  let start=-1,end=0,stack=[],query=false;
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
      if(lhs||rhs)size=(lhs||rest.match(ident))[0].length;
      else {flush();i+=rest.match(ident)[0].length;continue;}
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

function formatLessonText(p){
  if(p.closest("pre,code,button,svg,textarea") || p.querySelector("code,button,input,svg"))return p;
  const walker=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
  const nodes=[];
  while(walker.nextNode())nodes.push(walker.currentNode);
  for(const node of nodes){
    if(node.parentElement.closest("a,strong,kbd,pre,code"))continue;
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
