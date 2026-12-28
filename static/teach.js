"use strict";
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
  reasoning.append(node("h3",x.prompt),node("p",x.options[x.correct]+". "+x.why));
  wrap.append(reasoning);
  return wrap;
}

// Tokenize text nodes only. Never interpret lesson contents as HTML.
function colorExamples(root, m) {
  const commands = /^(?:pwd|cd|ls|cat|echo|printf|mkdir|touch|cp|mv|rm|diff|git|curl|docker|kubectl|go|psql|pg_dump|pg_restore|createdb|sqlite3|redis-cli|chmod|chown|ps|tar|find|grep|awk|sed|sort|uniq|sleep|kill|wait|nano|whoami|head|tail|readlink|set|export|bash|sh|id|wc|jq|true|false|test|ss|ip|env|python3?|pip|make|k6)$/;
  const tokens = /\.\/release|"[^"\n]*"|'[^'\n]*'|https?:\/\/[^\s;]+|\/\/.*|\$[?!\w]+|--?[\w-]+|[\w.]+|>>|&&|\|\||[>|<;]|\s+|./gu;
  function paint(node,line) {
    for(const word of line.match(tokens) || []) {
      const cls = (commands.test(word) || word==="./release") ? "command" :
        /^['"]/.test(word) ? "literal" : /^--?\w/.test(word) ? "flag" :
        /^[|><&;$]/.test(word) ? "operator" :
        /^(location|proxy_pass|proxy_next_upstream|proxy_next_upstream_tries|add_header|func|return|package|import|var|int|string|if|else|for|range|type|struct|select|from|where|join|order|by|group|as|limit|with|distinct|explain|analyze|buffers|format|index|include|begin|commit|rollback|savepoint|vacuum|release|returning|update|delete|create|table|primary|key|references|update|insert|into|null|not|check|unique|having|count|avg|sum|filter|def|class)$/i.test(word) ? "keyword" :
        /^\d+$/.test(word) ? "number" : word.startsWith("//") ? "comment" : "";
      node.append(cls ? element("span",word,"tok-"+cls) : document.createTextNode(word));
    }
  }
  for(const pre of root.querySelectorAll("pre")) {
    const raw = pre.textContent;
    const primer = !!pre.closest(".primer");
    const transcript = pre.classList.contains("transcript") ||
      (primer && /^(?:student \/lab )?\$ /m.test(raw));
    const nginx = /^location\s/m.test(raw);
    const shell = transcript || raw.startsWith("./release ") || /^(?:\(?[\w-]+\s+)?(?:docker|kubectl|curl|printf|git|psql|mkdir|cd|cat|ls|echo|go test)\b/m.test(raw) ||
      commands.test(raw.trim().split(/\s/)[0]) || (+m.id <= 16 && !pre.closest(".primer") && !pre.classList.contains("signature") && !/^(?:CREATE|SELECT|UPDATE|INSERT|DELETE) /i.test(raw));
    const sql = /^(SELECT|WITH|CREATE|INSERT|ALTER|UPDATE|DELETE|EXPLAIN|BEGIN|VACUUM|ANALYZE|ROLLBACK|SAVEPOINT|RELEASE)\b/i.test(raw.trim());
    const observability=m.capstone && !primer && !sql && !shell;
    if(!observability && !nginx && !shell && !sql && !((m.trace || m.algorithmSections) && !primer) && !/\b(func|return|SELECT|def|package|select|defer|type)\b/.test(raw)) continue;
    pre.classList.add("snippet");
    if(observability) pre.dataset.lang=m.id==="144"?"LogQL":"PromQL";
    else if(nginx) pre.dataset.lang="Nginx";
    else if(sql) pre.dataset.lang="SQL";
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
    // Only copy commands from explicit transcripts or known shell-only blocks.
    const plainShell = shell && (primer ? ["02","04","08"].includes(m.id) :
      pre.dataset.commands === "true");
    const payload = transcript ? inputs.join("\n") : plainShell ? raw : "";
    if (payload) {
      const copy = button("Скопировать", async () => {
        try {
          await navigator.clipboard.writeText(payload);
          copy.textContent = "Скопировано";
        } catch {
          window.prompt("Скопируй команды",payload);
        }
        setTimeout(() => {copy.textContent = "Скопировать";},1600);
      },"copyCode");
      copy.setAttribute("aria-label","Скопировать команды без приглашения и вывода");
      pre.append(copy);
    }
  }
  for(const p of root.querySelectorAll("p,summary")) {
    if(p.children.length) continue;
    const pieces = p.textContent.split(/(student \/lab \$|\$\?|\$|\b(?:pwd|ls|cat|cd|echo|whoami|return|int|func|panic|solution\.go|where\.txt|greeting\.txt|Ctrl\+C|Tab|Enter)\b|\/lab(?:\/[\w.-]+)*|>>?)/g);
    if(pieces.length>1) p.replaceChildren(...pieces.map((v,i)=> i%2 ? element("code",v) : v));
  }
}
