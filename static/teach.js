"use strict";
function lessonOpening(sections) {
  const block = document.createElement("section");
  block.className = "lessonOpening";
  sections.forEach(([heading, ...paragraphs], index) => {
    const title = document.createElement(index ? "h3" : "h2");
    title.textContent = heading;
    block.append(title);
    for (const text of paragraphs) {
      const p = document.createElement("p");
      p.textContent = text;
      block.append(p);
    }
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
  wrap.append(node("h2",x.title),node("p",x.story),node("pre",x.example),node("p",x.walk));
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
  const commands = /^(?:nginx|pwd|cd|ls|stat|ln|umask|exec|gzip|truncate|sha256sum|du|df|timeout|mktemp|tr|cut|cat|echo|printf|mkdir|touch|cp|mv|rm|diff|git|curl|docker|kubectl|go|psql|pg_dump|pg_restore|createdb|sqlite3|redis-cli|chmod|chown|ps|tar|find|grep|awk|sed|sort|uniq|sleep|kill|wait|nano|whoami|head|tail|readlink|set|export|bash|sh|id|wc|jq|true|false|test|ss|ip|env|python3?|pip|make|k6)$/;
  const tokens = /\.\/(?:release|inspect|incident|run)\b|"[^"\n]*"|'[^'\n]*'|https?:\/\/[^\s;]+|\/\/.*|\$[?!\w]+|--?[\w-]+|[\w.]+|>>|&&|\|\||[>|<;]|\s+|./gu;
  function paint(node,line) {
    for(const word of line.match(tokens) || []) {
      const cls = (commands.test(word) || word.startsWith("./")) ? "command" :
        /^['"]/.test(word) ? "literal" : /^--?\w/.test(word) ? "flag" :
        /^[|><&;$]/.test(word) ? "operator" :
        /^(rate|increase|histogram_quantile|thresholds|readinessProbe|httpGet|periodSeconds|failureThreshold|export|default|function|const|workdir|entrypoint|copy|cmd|run|env|services|image|command|environment|spec|selector|ports|targetPort|replicas|strategy|rollingUpdate|maxSurge|maxUnavailable|location|proxy_set_header|client_max_body_size|default_type|root|always|proxy_pass|proxy_next_upstream|proxy_next_upstream_tries|add_header|func|return|package|import|var|int|string|if|else|for|range|defer|case|continue|break|chan|interface|map|nil|type|struct|select|from|where|left|right|inner|outer|join|on|and|or|in|is|asc|desc|coalesce|values|order|by|group|as|limit|with|distinct|explain|analyze|buffers|format|index|include|begin|commit|rollback|savepoint|vacuum|release|returning|update|delete|create|table|primary|key|references|update|insert|into|null|not|check|unique|having|count|avg|sum|filter|def|class|async|await|assert|except|try|finally|raise|yield|None|True|False|lambda)$/i.test(word) ? "keyword" :
        /^\d+$/.test(word) ? "number" : word.startsWith("//") ? "comment" : "";
      node.append(cls ? element("span",word,"tok-"+cls) : document.createTextNode(word));
    }
  }
  for(const pre of root.querySelectorAll("pre")) {
    if (pre.closest(".codeWindow")) continue;
    const raw = pre.textContent;
    const file = pre.dataset.solution;
    const solution = file !== undefined;
    const language = solution && (file ? ({
      go:"Go", py:"Python", sql:"SQL", js:"JavaScript", sh:"Bash", json:"JSON",
      conf:"Nginx", prom:m.id==="144"?"LogQL":"PromQL", yaml:"YAML", yml:"YAML"
    }[file.split(".").pop()] || file) : "Bash");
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
    if(!solution && !pythonSample && !k6 && !config && !goSample && !observability && !nginx && !shell && !sql && !((m.trace || m.algorithmSections) && !primer) && !/\b(func|return|SELECT|def|package|select|defer|type)\b/.test(raw)) continue;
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
  for(const p of root.querySelectorAll("p,summary")) {
    if(p.children.length) continue;
    const pieces = p.textContent.split(/(student \/lab \$|\$\{[A-Za-z_]\w*(?::[-?][^}]+)?\}|\$[?!1]|\$|\b(?:docker|kubectl|curl|jq|readlink|mktemp|pg_restore|redis-cli|pwd|ls|cat|cd|echo|whoami|return|int|func|panic|solution\.go|where\.txt|greeting\.txt|Ctrl\+C|Tab|Enter)\b|\/lab(?:\/[\w.-]+)*|>>?)/g);
    if(pieces.length>1) p.replaceChildren(...pieces.map((v,i)=> i%2 ? element("code",v) : v));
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
