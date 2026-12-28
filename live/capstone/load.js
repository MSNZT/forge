import http from "k6/http";
import {check, sleep} from "k6";
export const options = {vus:2,duration:"10s",thresholds:{http_req_failed:["rate<0.05"]}};
export default function(){
  const response=http.get("http://127.0.0.1:8080/orders/demo");
  check(response,{"заказ получен":r=>r.status===200});
  sleep(0.25);
}
