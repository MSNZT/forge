// The bundled xterm and FitAddon are loaded before the UI in index.html.
// xterm owns its viewport and input composition for the entire browser session.
type Fit={fit:()=>void}
type Emulator={
  options:{fontSize:number};cols:number;rows:number
  open:(host:HTMLElement)=>void;loadAddon:(addon:Fit)=>void
  onData:(handler:(text:string)=>void)=>{dispose:()=>void}
  reset:()=>void;clear:()=>void;focus:()=>void;write:(data:Uint8Array)=>void;dispose:()=>void
}
type Dependencies={
  Terminal:new(options:{cursorBlink:boolean;fontSize:number;fontFamily:string;lineHeight:number
    scrollback:number;theme:Record<string,string>})=>Emulator
  FitAddon:new()=>Fit
  fontSize:number;onInput:()=>void;onOpen:()=>void;onClose:()=>void
}

export function mountTerminal(host:HTMLElement,p:Dependencies){
  const term=new p.Terminal({
    cursorBlink:true,fontSize:p.fontSize,fontFamily:"Menlo,Consolas,monospace",
    lineHeight:1.26,scrollback:4000,
    theme:{background:"#121926",foreground:"#e7edf7",cursor:"#91acf9"}
  })
  const fit=new p.FitAddon()
  term.loadAddon(fit)
  term.open(host)
  let socket:WebSocket|null=null
  function send(data:{input:string}|{cols:number;rows:number}){
    if(socket?.readyState===WebSocket.OPEN)socket.send(JSON.stringify(data))
  }
  function size(){
    if(!host.clientWidth||!host.clientHeight)return
    fit.fit()
    send({cols:term.cols,rows:term.rows})
  }
  const observer=new ResizeObserver(size)
  observer.observe(host)
  const subscription=term.onData(input=>{
    if(socket?.readyState!==WebSocket.OPEN)return
    p.onInput()
    for(let i=0;i<input.length;){
      let end=Math.min(i+4096,input.length)
      // Keep UTF-16 surrogate pairs together when pasting long text.
      if(end<input.length && /[\uD800-\uDBFF]/.test(input[end-1]))end--
      send({input:input.slice(i,end)})
      i=end
    }
  })
  function disconnect(){
    const old=socket
    socket=null
    old?.close()
  }
  function connect(token:string,run:string){
    disconnect()
    term.reset()
    const url=new URL("/term",location.href)
    url.protocol=location.protocol==="https:"?"wss:":"ws:"
    url.search=new URLSearchParams({key:token,run}).toString()
    const current=socket=new WebSocket(url)
    current.binaryType="arraybuffer"
    current.onopen=()=>{
      if(socket!==current)return
      p.onOpen()
      size()
    }
    current.onmessage=event=>{
      if(socket===current)term.write(new Uint8Array(event.data))
    }
    current.onclose=()=>{
      if(socket!==current)return
      socket=null
      p.onClose()
    }
  }
  return {term,size,connect,disconnect,
    get live(){return socket?.readyState===WebSocket.OPEN},
    get connecting(){return socket?.readyState===WebSocket.CONNECTING},
    dispose(){
      disconnect()
      observer.disconnect()
      subscription.dispose()
      term.dispose()
    }}
}
