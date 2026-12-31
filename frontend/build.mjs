import {build} from "esbuild"
import {readFileSync,writeFileSync} from "node:fs"
import {fileURLToPath} from "node:url"

const packages = ["react","react-dom","scheduler","lucide-react"]
const licenses = packages.map(name => readFileSync(new URL("./node_modules/"+name+"/LICENSE",import.meta.url),"utf8"))
await build({
  absWorkingDir:fileURLToPath(new URL(".",import.meta.url)),
  entryPoints:["lab.tsx"], outfile:"../static/lab.js",
  bundle:true, format:"iife", globalName:"ForgeTask", target:"es2022",
  minify:true, define:{"process.env.NODE_ENV":'"production"'},
  banner:{js:"/* Generated from frontend/lab.tsx. "+packages.join(", ")+"\n"+[...new Set(licenses)].join("\n")+"*/"}
})

// Embed the same local fonts in the portable edition without a network request.
const fonts=["rubik","jetbrains-mono"].map(name=>{
  const dir=new URL("./node_modules/@fontsource-variable/"+name+"/",import.meta.url)
  const license=readFileSync(new URL("LICENSE",dir),"utf8")
  const faces=readFileSync(new URL("index.css",dir),"utf8").match(/@font-face\s*\{[^}]+\}/g)
  return "/*"+license+"*/\n"+faces.filter(face=>/-(latin|cyrillic)-wght-normal/.test(face))
    .map(face=>face.replace(/url\(([^)]+)\)/,(_,file)=>
      "url(data:font/woff2;base64,"+readFileSync(new URL(file,dir)).toString("base64")+")"))
    .join("\n")
})
writeFileSync(new URL("../static/fonts.css",import.meta.url),fonts.join("\n"))
