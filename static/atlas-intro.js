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
      formatLessonText(feedback);
    };
    return choice;
  });
  reasoning.append(node("h3",x.prompt),...options,feedback);
  wrap.append(reasoning);
  return wrap;
}
