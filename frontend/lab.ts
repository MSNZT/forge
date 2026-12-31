// The same script is embedded in the offline edition. No runtime dependencies.
type LabStep = Readonly<{title:string; href:string; done:boolean; current:boolean}>
type Guidance = Readonly<{note:string; hint:string; hintExample?:string; answer:string; file?:string}>
type Decorate = (root: HTMLElement) => void

class LabSteps extends HTMLElement {
  set steps(steps: readonly LabStep[]) {
    const current = steps.findIndex(step => step.current)
    if(current < 0) return
    const caption = document.createElement("span")
    caption.textContent = "Задание " + (current+1) + " из " + steps.length
    const list = document.createElement("div")
    list.setAttribute("role","navigation")
    list.setAttribute("aria-label","Задания урока")
    steps.forEach((step,i) => {
      const link=document.createElement("a")
      link.href=(location.protocol==="file:"?"#":"")+step.href
      link.dataset.forge=step.href
      link.textContent=String(i+1)
      link.classList.toggle("passed",step.done)
      link.title=step.title
      link.setAttribute("aria-label", (i+1)+". "+step.title+(step.done?" · выполнено":""))
      if(step.current)link.setAttribute("aria-current","step")
      list.append(link)
    })
    this.replaceChildren(caption,list)
  }
}
customElements.define("lab-steps",LabSteps)

class LabGuidance extends HTMLElement {
  render(data:Guidance, solved:boolean, decorate:Decorate) {
    this.className="clues"
    const solution=document.createElement("section")
    solution.className="workedAnswer"
    const title=document.createElement("h3")
    title.textContent="Эталонное решение"
    const source=document.createElement("pre")
    source.textContent=data.answer
    source.dataset.solution=data.file || ""
    solution.append(title,source)
    if(solved){this.replaceChildren(solution);return}
    const help=document.createElement("button")
    const reveal=document.createElement("button")
    help.className=reveal.className="thinkAction"
    help.textContent="Подсказка"
    reveal.textContent="Показать эталон"
    const steps=[data.note,data.hint,data.hintExample].filter((v): v is string=>!!v)
    const notes=document.createElement("div")
    notes.setAttribute("aria-live","polite")
    let index=0
    help.onclick=()=>{
      const next=document.createElement("p")
      next.className=index===0?"taskReason":"taskHint"
      next.textContent=steps[index++]
      notes.append(next)
      decorate(notes)
      if(index===steps.length)help.remove()
      else help.textContent=index===1?"Показать подход":"Разобрать пример"
    }
    reveal.onclick=()=>{reveal.replaceWith(solution);decorate(solution)}
    this.replaceChildren(notes,help,reveal)
  }
}
customElements.define("lab-guidance",LabGuidance)
