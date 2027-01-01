type Value=number|string
export type Graph={
  xy:[number,number][];edges:[number,number,number?][];labels:Value[]
  active:number;done:number[];sub?:Value[];directed?:boolean
}
export type Strip={label:string;items:Value[];bad:number[];good:number[];hot:number[]}
export type Frame={comment:string;rows:(Graph|Strip)[]}
export const config:Record<string,[string,string,string,string,string]>
export function trace(key:string,input:string):Frame[]
