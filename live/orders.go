package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"sync/atomic"
	"time"
)

func main() {
	var ok, bad, active, peak atomic.Int64
	http.HandleFunc("/orders", func(w http.ResponseWriter, r *http.Request) {
		n := active.Add(1)
		defer active.Add(-1)
		for {
			m := peak.Load()
			if n <= m || peak.CompareAndSwap(m, n) {
				break
			}
		}
		time.Sleep(35 * time.Millisecond)
		fail := r.URL.Query().Get("fail") == "1"
		status := 200
		if fail {
			bad.Add(1)
			status = 503
		} else {
			ok.Add(1)
		}
		if f, e := os.OpenFile("access.log", os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600); e == nil {
			fmt.Fprintln(f, r.Method, status, r.Header.Get("X-Lab"))
			f.Close()
		}
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(status)
		if fail {
			fmt.Fprintln(w, `{"error":"unavailable"}`)
		} else {
			fmt.Fprintln(w, `{"id":42}`)
		}
	})
	http.HandleFunc("/metrics", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/plain; version=0.0.4")
		fmt.Fprintf(w, "# TYPE shop_requests_total counter\nshop_requests_total{code=\"200\"} %d\nshop_requests_total{code=\"503\"} %d\n# TYPE shop_peak gauge\nshop_peak %d\n", ok.Load(), bad.Load(), peak.Load())
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:8088", nil))
}
