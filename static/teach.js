"use strict";
function lessonOpening(sections, experiments = {}) {
  const block = document.createElement("section");
  block.className = "lessonOpening";
  sections.forEach(([heading, ...paragraphs], index) => {
    if (heading) {
      const title = document.createElement("h3");
      title.textContent = heading;
      block.append(title);
    }
    for (const text of paragraphs) {
      const sample = text.match(/^>(\w+) ([\s\S]+)$/);
      const p = document.createElement(sample ? "pre" : "p");
      p.textContent = sample ? sample[2] : text;
      if (sample) p.dataset.lang = sample[1];
      block.append(p);
    }
    if(experiments[index]) block.append(experiments[index]());
  });
  return block;
}

function prediction(x) {
  const node = (tag, text, cls = "") => {
    const el = document.createElement(tag);
    el.className = cls;
    el.textContent = text;
    return el;
  };
  const wrap=node("div","","primer");
  const sample=node("pre",x.example);
  if(x.language) sample.dataset.lang=x.language;
  wrap.append(node("p",x.story),sample,node("p",x.walk));
  for (const [name,text] of x.bridges||[]) {
    const term=node("section","","concept");
    term.append(node("h3",name),node("p",text));
    wrap.append(term);
  }
  const reasoning=node("section","","reasoning");
  const feedback=node("p","");
  feedback.setAttribute("role","status");
  const options=x.options.map((label,i)=>{
    const choice=node("button",label,"thinkAction");
    choice.onclick=()=>{
      options.forEach((b,j)=>{b.disabled=true; b.classList.toggle("correct",j===x.correct);});
      feedback.textContent=(i===x.correct?"Верно. ":"Правильный ответ — "+x.options[x.correct]+". ")+x.why;
    };
    return choice;
  });
  reasoning.append(node("h3",x.prompt),...options,feedback);
  wrap.append(reasoning);
  return wrap;
}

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
  const operator = /\d+>&\d+|\d+>>?(?![=>])|>>=|<<=|&\^=|\.\.\.|>=|<=|!=|==|:=|\+=|-=|\*=|\/=|%=|\+\+|--|<-|=>|>>|<<|&&|\|\||&\^|[>|<=!;+*%&]/;
  const tokens = new RegExp([
    /\.\/(?:release|inspect|incident|run)\b|"[^"\n]*"|'[^'\n]*'|https?:\/\/[^\s;]+|\/\/.*|\$[?!\w]+|--?\w[\w-]*/.source,
    operator.source, /[\w.]+|\s+|./.source
  ].join("|"), "gu");
  function paint(node,line) {
    for(const word of line.match(tokens) || []) {
      const cls = (commands.test(word) || word.startsWith("./")) ? "command" :
        /^['"]/.test(word) ? "literal" : /^--?\w/.test(word) ? "flag" :
        (word.startsWith("$") || (!/^[a-zA-Z_.]/.test(word) && operator.test(word) && !word.startsWith("//"))) ? "operator" :
        /^(rate|increase|histogram_quantile|thresholds|readinessProbe|httpGet|periodSeconds|failureThreshold|export|default|function|const|workdir|entrypoint|copy|cmd|run|env|services|image|command|environment|spec|selector|ports|targetPort|replicas|strategy|rollingUpdate|maxSurge|maxUnavailable|location|proxy_set_header|client_max_body_size|default_type|root|always|proxy_pass|proxy_next_upstream|proxy_next_upstream_tries|add_header|func|bool|switch|fallthrough|const|append|len|cap|copy|rpc|message|service|returns|return|package|import|var|int|string|if|else|for|range|defer|case|continue|break|chan|interface|map|nil|type|struct|select|from|where|left|right|inner|outer|join|on|and|or|in|is|asc|desc|coalesce|values|order|by|group|as|limit|with|distinct|explain|analyze|buffers|format|index|include|begin|commit|rollback|savepoint|vacuum|release|returning|update|delete|create|table|primary|key|references|update|insert|into|null|not|check|unique|having|count|avg|sum|filter|def|class|async|await|assert|except|try|finally|raise|yield|None|True|False|lambda)$/i.test(word) ? "keyword" :
        /^\d+$/.test(word) ? "number" : word.startsWith("//") ? "comment" : "";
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
    const pythonSample = !primer && !shell && !sql && !solution &&
      ["19","20","23","24","25","26","27","28","29","30","33"].includes(m.id) &&
      /^(?:from |import |(?:async )?def |for |try:|conn\.execute\(|r\.set\(|\w+\s*=)/m.test(raw);
    const goSample=m.go && !transcript && !primer && /:=|\.WithLabelValues\(|\b(?:func|var|interface|map|struct)\b/.test(raw);
    if(!language && !pythonSample && !k6 && !config && !goSample && !observability && !nginx && !shell && !sql && !((m.trace || m.algorithmSections) && !primer) && !/\b(func|return|SELECT|def|package|select|defer|type)\b/.test(raw)) continue;
    pre.classList.add("snippet");
    if(language) pre.dataset.lang=language;
    else if(config) pre.dataset.lang=config;
    else if(pythonSample) pre.dataset.lang="Python";
    else if(k6) pre.dataset.lang="JavaScript";
    else if(observability) pre.dataset.lang=m.id==="144"?"LogQL":"PromQL";
    else if(nginx) pre.dataset.lang="Nginx";
    else if(sql) pre.dataset.lang="SQL";
    else if(goSample) pre.dataset.lang="Go";
    else if(shell) pre.dataset.lang="Bash";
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
  // Longer expressions must precede their one-character prefixes.
  const inline = new RegExp("(" + [
    /\b(?:go (?:test|build|run|mod|list|tool)\b(?: (?:-[\w-]+|\.\/cmd\/\w+|\.\/\.\.\.|\w+\.go|\.\w+|[0-9]+))*)/.source,
    /\b(?:runtime\/metrics|sync\/atomic|context|errors|fmt|sync|atomic|runtime|pprof|metrics|bufio|io|strconv|time|strings|slices|json|grpc|status|http|httptest|sql|redis|ctx|rows|db|tx|srv|res|r|t|w)\.[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?:\([\w, .&]*\))?/.source,
    /\b(?:[a-zA-Z_]\w*\.(?:go|mod|proto|sql)|nil|any|comparable|GOMAXPROCS|WaitGroup|CompareAndSwap|ReadFull|Scan|RowsAffected|QueryContext|QueryRowContext|ExecContext|BeginTx|Close|Commit|Rollback|Scan|WriteHeader|Shutdown|ServeHTTP|GOGC|alloc_space|inuse_space|allocs\/op|int64|uint64|Timeout|DeadlineExceeded|NOT_SERVING|SERVING)\b/.source,
    /\b(?:make\(\[\]\w+, (?:len\(\w+\)|\d+)(?:, \d+)?\)|make\(map\[\w+\]\w+\)|\w+\[[\w:]+\](?!\w)|map\[\w+\](?:\[\])?\w+|(?:len|cap|close|delete|append|copy|make)\([\w, .]*\))/.source,
    /student \/lab \$|\$\{[A-Za-z_]\w*(?::[-?][^}]+)?\}|\$[!?#@1-9]|\$|\/lab(?:\/[\w-]+(?:\.\w+)*)*|\[\d*\]\w+/.source,
    /\b(?:docker compose (?:config|restart|exec|up|stop|start|down|ps|logs)|docker (?:network (?:create|connect|disconnect|inspect)|volume (?:create|inspect)|inspect|exec|logs|ps|run|stop|start|build|tag|rm)|kubectl (?:rollout (?:history|status|undo)|get|describe|scale|expose))\b/.source,
    /\b(?:mkdir|rmdir|cp|mv|rm|chmod|touch|umask|ln|find|grep|cut|sort|uniq|awk|sed|tar|gzip|sha256sum|diff|cmp|stat|du|df|ps|kill|wait|trap|flock|timeout|exec|stdin|stderr|stdout|pipefail|PIPESTATUS|HEAD|COPY|FROM|RUN|USER|WORKDIR|ENTRYPOINT|CMD|HEALTHCHECK|ENV|ClusterIP|EndpointSlice|Ready|readinessProbe|livenessProbe|maxSurge|maxUnavailable)\b/.source,
    /\*\.\w+|(?:\/lab|\/proc|\/tmp)(?:\/[\w.-]+)+|\B\.dockerignore\b/.source,
    /\bgit (?:cherry-pick|bisect|merge-base|reflog|rev-parse|ls-remote|stash|diff --cached|status --short|add|commit|diff|status|log|init|show|restore|switch|merge|rebase|fetch|push|pull|reset|revert|branch|clone)\b/.source,
    /\b(?:O\([^()]+\)|BFS|DFS|LRU|BST|FIFO|LIFO|DSU|sort\.SearchInts|sort\.Search|list\.New|MoveToFront|PushFront|lowbit|pivot|trie|int64|rune|map|make|break|continue)(?!\w)/.source,
    /\b(?:runtime\/metrics|runtime\/pprof|sync\/atomic|CompareAndSwap|Unlock|Lock|WithCancelCause|WithTimeout|KindUint64|KindBad|netpoll|STW|GOMAXPROCS|GOMEMLIMIT|GOGC|RSS|CPU|GC|runtime|runnable|running|waiting|happens-before|pprof\.Do|pprof\.Labels|pprof|alloc_space|inuse_space|flat|cum|unsafe\.Sizeof|io\.Reader|io\.ReadFull|io\.EOF|bytes\.Reader|strconv\.AppendInt|errors\.As|errors\.Is|PostgreSQL|MEMORY USAGE|CONFIG GET|TTL|INCRBY|HGET|HSET|EXISTS|GET|SET|DEL|NX|EX|KEEPTTL|WRONGTYPE|RDB|AOF|MVCC|LSN|WAL|VACUUM|SAVEPOINT|ROLLBACK TO|SKIP LOCKED|NOWAIT|FOR UPDATE|HEAD|GC|GOGC|GOMEMLIMIT|GOMAXPROCS|pprof|gRPC|JWT|HTTP|SQL|SELECT|WHERE|JOIN|GROUP BY|ORDER BY|LIMIT|NULL|FROM|INSERT|UPDATE|DELETE|BEGIN|COMMIT|ROLLBACK|EXPLAIN ANALYZE|EXPLAIN|ANALYZE|Dockerfile|Pod|Deployment|Service|ReplicaSet|git|docker|kubectl|curl|jq|readlink|mktemp|pg_restore|pg_dump|pg_basebackup|psql|redis-cli|pwd|ls|cat|cd|echo|whoami|printf|go test|go vet|gofmt|return|int(?:32|64)?|func|panic|if|else if|else|true|false|bool|var|const|string|byte|rune|for|range|break|continue|switch|case|defer|chan|select|go|map|struct|interface|type|package|import|nil|error|make|append|copy|len|cap|solution\.go|where\.txt|greeting\.txt|Ctrl\+C|Tab|Enter)\b/.source,
    /(?<![\wа-яА-Я])--?[a-zA-Z][\w-]*(?=\s|$|[,.])/.source, operator.source.replace("!;",""), /(?<=\s)[\/-](?=\s)/.source
  ].join("|") + ")", "gu");
  for(const p of root.querySelectorAll("p,summary")) {
    if(p.children.length) continue;
    const value=p.textContent;
    const term = p.matches(".lessonOpening > p:first-child") && value.match(/^([^.,—]{2,36}) — /u);
    const pieces = value.slice(term ? term[1].length : 0).split(inline);
    if(term || pieces.length>1) {
      p.replaceChildren(...pieces.map((v,i)=> i%2 ? element("code",v) : v));
      if(term)p.prepend(element("strong",term[1]));
    }
  }
}

// A single tracked file. Branch switching, conflicts and untracked paths are outside this model.
function indexExperiment(){
  const lab=element("section","","indexLab");
  const values=element("div","","snapshots");
  const output=element("output","");
  output.setAttribute("aria-live","polite");
  let head=1,index=1,file=2,serial=2;
  const show=message=>{
    values.replaceChildren();
    for(const [name,value] of [["HEAD",head],["Индекс",index],["Файл",file]]){
      const cell=element("div","");
      cell.append(element("small",name),element("strong","v"+value));
      values.append(cell);
    }
    const status=(head===index?" ":"M")+(index===file?" ":"M");
    output.textContent=message+"\n"+(status.trim()?"git status --short → "+status+" version":"Рабочая папка чиста")+
      "\n"+(head===index?"Для коммита пока нет изменений.":"В коммит попадёт v"+index+".");
  };
  lab.append(element("h3","Какую версию сохранит Git?"),
    element("p","В модели один файл version. Подготовь v2 через add, измени файл ещё раз и сделай commit. Сравни три значения. Твой репозиторий в терминале останется без изменений."),values);
  for(const [label,action] of [
    ["Изменить файл",()=>{file=++serial;return "Обновился только файл."}],
    ["git add version",()=>{index=file;return "Файл скопирован в индекс."}],
    ["git commit -m update",()=>{if(index===head)return "Нечего коммитить.";head=index;return "Сохранён снимок v"+head+"."}],
    ["git restore --staged version",()=>{index=head;return "Индекс снова совпадает с HEAD."}],
    ["Сначала",()=>{head=index=1;file=serial=2;return "В файле уже есть правка."}]
  ])lab.append(button(label,()=>show(action()),"thinkAction"));
  lab.append(output);
  show("В файле уже есть правка.");
  return lab;
}
