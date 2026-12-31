import {useLayoutEffect,useState} from "react"

export type Reading = {
  pane:HTMLElement
  headings:HTMLElement[]
  closeDrawer:()=>void
}

// Read layout only once per frame. Examples can grow after an interaction.
export function ReadingIndex({pane,headings,closeDrawer}:Reading){
  const [active,setActive]=useState(0)
  useLayoutEffect(()=>{
    let frame=0
    function measure(){
      frame=0
      if(!pane.clientHeight)return
      const top=pane.getBoundingClientRect().top+32
      let index=0
      for(let i=1;i<headings.length;i++){
        if(headings[i].getBoundingClientRect().top>top)break
        index=i
      }
      if(pane.scrollTop>0 && pane.scrollHeight-pane.scrollTop-pane.clientHeight<=2)
        index=headings.length-1
      setActive(index)
    }
    function schedule(){if(!frame)frame=requestAnimationFrame(measure)}
    const observer=new ResizeObserver(schedule)
    observer.observe(pane)
    for(const child of Array.from(pane.children))observer.observe(child)
    pane.addEventListener("scroll",schedule,{passive:true})
    schedule()
    return ()=>{
      pane.removeEventListener("scroll",schedule)
      observer.disconnect()
      cancelAnimationFrame(frame)
    }
  },[pane,headings])

  function jump(node:HTMLElement,index:number){
    closeDrawer()
    const offset=node.getBoundingClientRect().top-pane.getBoundingClientRect().top
    pane.scrollTop=index===0?0:pane.scrollTop+offset-18
    node.tabIndex=-1
    node.focus({preventScroll:true})
  }
  return <div className="readingIndex" role="group" aria-label="Разделы урока">
    {headings.map((node,i)=><button key={i} aria-current={active===i?"location":undefined}
      onClick={()=>jump(node,i)}>{i===0?"Начало урока":node.textContent}</button>)}
  </div>
}
