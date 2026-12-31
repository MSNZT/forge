import {build} from "esbuild"
import {readFileSync} from "node:fs"
import {fileURLToPath} from "node:url"

const packages = ["react","react-dom","scheduler"]
const licenses = packages.map(name => readFileSync(new URL("./node_modules/"+name+"/LICENSE",import.meta.url),"utf8"))
await build({
  absWorkingDir:fileURLToPath(new URL(".",import.meta.url)),
  entryPoints:["lab.tsx"], outfile:"../static/lab.js",
  bundle:true, format:"iife", globalName:"ForgeTask", target:"es2022",
  minify:true, define:{"process.env.NODE_ENV":'"production"'},
  banner:{js:"/* Generated from frontend/lab.tsx. "+packages.join(", ")+"\n"+[...new Set(licenses)].join("\n")+"*/"}
})
