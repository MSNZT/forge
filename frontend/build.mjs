import {stripTypeScriptTypes} from "node:module"
import {readFileSync, writeFileSync} from "node:fs"
const source=readFileSync(new URL("./lab.ts",import.meta.url),"utf8")
const js=stripTypeScriptTypes(source,{mode:"strip"})
writeFileSync(new URL("../static/lab.js",import.meta.url),"// Generated from frontend/lab.ts by node frontend/build.mjs\n"+js.replace(/ +$/gm,""))
