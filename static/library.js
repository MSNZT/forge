"use strict";

customElements.define("forge-library",class extends HTMLElement {
  connectedCallback(){
    if(this.childElementCount)return;
    const input = E("input");
    input.placeholder = "Найти урок или задачу";
    input.type = "search";
    input.setAttribute("aria-label", input.placeholder);
    const groups = E("div","","courseGroups"),
      results = E("div", "", "results");
    const categories=[
      ["Основы разработки",["go","systems","linux","git","algo"]],
      ["Данные",["data","model","analytics"]],
      ["Сервисы и инфраструктура",["web","containers","ops","reliability"]],
      ["Архитектура и другие технологии",["design","events","python"]]
    ];
    const planned=new Set(categories.flatMap(([,keys])=>keys));
    const remaining=tracks.filter(t=>!planned.has(t.key)).map(t=>t.key);
    if(remaining.length)categories.push(["Остальные направления",remaining]);
    for(const [name,keys] of categories) {
      const group=E("section"), grid=E("div","","trackGrid");
      group.append(E("h3",name),grid);
      groups.append(group);
      for(const key of keys){
      const t=tracks.find(track=>track.key===key);
      if(!t)continue;
      const tasks = t.ids.flatMap(moduleByItems);
      const n = tasks.filter(done).length;
      const card = routing.link("", "/tracks/"+t.key, "trackCard");
      const badge = E("b", {
        go:"Go",systems:"CPU",linux:">_",data:"SQL",containers:"◫",algo:"[ ]",web:"//",
        design:"↳",model:"ER",analytics:"%",reliability:"↻",events:"⇄",ops:"↗",git:"±",python:"Py"
      }[t.key], "badge " + t.key);
      const title = E("div","","cardTitle");
      title.append(badge,E("h2", t.name),E("i","→"));
      const counts = E("div","","counts");
      counts.append(E("span", "Уроки · " + t.ids.length));
      if (!state.reading) counts.append(E("span", n + " / " + tasks.length + " заданий"));
      else counts.append(E("span", "Задания · " + tasks.length));
      card.append(title,E("p",t.description),counts);
      if (!state.reading) {
        const meter = E("progress");
        meter.max = tasks.length;
        meter.value = n;
        meter.setAttribute("aria-label",t.name);
        card.append(meter);
      }
      grid.append(card);
      }
    }
    input.oninput = () => {
      routing.rememberSearch(input.value);
      const q = input.value.trim().toLowerCase();
      groups.hidden = !!q;
      results.replaceChildren();
      if (!q) return;
      for(const t of tracks)if((t.name+" "+t.title).toLowerCase().includes(q))
        results.append(routing.link("Направление · "+t.name,"/tracks/"+t.key,"lessonLink"));
      for (const m of state.modules) {
        const hits = m.items.filter((t) => t.title.toLowerCase().includes(q));
        if (!hits.length && !(m.title+" "+m.summary).toLowerCase().includes(q) && q !== m.id)
          continue;
        results.append(lessonLink(m, trackFor(m).key, m.items.every(done)));
        for (const t of hits)
          results.append(
            routing.link(t.title,routing.taskPath(t),"hit"),
          );
      }
      if (!results.children.length)
        results.append(E("p", "Совпадений нет. Попробуй другое название."));
    };
    const header=E("div","","sectionTitle");
    header.append(E("h2","Направления"),input);
    results.setAttribute("aria-live","polite");
    this.append(header,results,groups);
  }
});
