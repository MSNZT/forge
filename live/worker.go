package main

import (
	"context"
	"encoding/json"
	"fmt"
	amqp "github.com/rabbitmq/amqp091-go"
	"github.com/twmb/franz-go/pkg/kgo"
	"os"
	"strconv"
	"strings"
	"time"
)

func must(e error) {
	if e != nil {
		panic(e)
	}
}
func log(s string) {
	f, e := os.OpenFile("worker.log", os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
	must(e)
	defer f.Close()
	fmt.Fprintln(f, s)
}
func main() {
	mode := os.Args[1]
	var cfg struct {
		Broker, Queue, Invalid, Topic string
		Offset                        int64
	}
	data, e := os.ReadFile("worker.json")
	must(e)
	must(json.Unmarshal(data, &cfg))
	values := []string{"job-17", "job-23", "job-41"}
	if cfg.Broker == "rabbit" {
		conn, e := amqp.Dial("amqp://guest:guest@127.0.0.1:5672/")
		must(e)
		defer conn.Close()
		c, e := conn.Channel()
		must(e)
		defer c.Close()
		if mode == "seed" {
			for _, q := range []string{"quarantine", "billing", "reports"} {
				var a amqp.Table
				if q == "billing" {
					a = amqp.Table{"x-dead-letter-exchange": "", "x-dead-letter-routing-key": "quarantine"}
				}
				_, e = c.QueueDeclare(q, false, false, false, false, a)
				must(e)
			}
			if cfg.Invalid == "requeue" {
				values = append([]string{"malformed"}, values...)
			}
			for _, v := range values {
				must(c.Publish("", "billing", false, false, amqp.Publishing{Body: []byte(v)}))
			}
			return
		}
		if mode == "inspect" || mode == "verify" {
			for _, q := range []string{"quarantine", "billing", "reports"} {
				info, e := c.QueueInspect(q)
				must(e)
				fmt.Printf("%s ready=%d\n", q, info.Messages)
				if mode == "verify" {
					n, _ := strconv.Atoi(os.Args[2])
					if q == "quarantine" && info.Messages != n || q != "quarantine" && info.Messages != 0 {
						os.Exit(1)
					}
				}
			}
			return
		}
		for i := 0; i < 8; i++ {
			d, ok, e := c.Get(cfg.Queue, false)
			must(e)
			if !ok {
				log("empty queue=" + cfg.Queue)
				return
			}
			if !strings.HasPrefix(string(d.Body), "job-") {
				log(fmt.Sprintf("invalid queue=%s redelivered=%v policy=%s", cfg.Queue, d.Redelivered, cfg.Invalid))
				must(d.Reject(cfg.Invalid != "dead"))
				continue
			}
			f, e := os.OpenFile("processed", os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
			must(e)
			_, e = fmt.Fprintln(f, string(d.Body))
			must(e)
			must(f.Close())
			must(d.Ack(false))
		}
		return
	}
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Second)
	defer cancel()
	stream := "invoices-" + os.Args[2]
	opts := []kgo.Opt{kgo.SeedBrokers("127.0.0.1:9092"), kgo.AllowAutoTopicCreation()}
	if mode == "seed" {
		p, e := kgo.NewClient(opts...)
		must(e)
		defer p.Close()
		for _, topic := range []string{stream, "archive-" + os.Args[2]} {
			for _, v := range values {
				if topic != stream {
					v = "outdated"
				}
				must(p.ProduceSync(ctx, &kgo.Record{Topic: topic, Value: []byte(v)}).FirstErr())
			}
			must(p.ProduceSync(ctx, &kgo.Record{Topic: topic, Value: []byte("end")}).FirstErr())
		}
		return
	}
	topic := cfg.Topic + "-" + os.Args[2]
	if mode == "inspect" {
		topic = stream
		cfg.Offset = 0
	}
	c, e := kgo.NewClient(append(opts, kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{topic: {0: kgo.NewOffset().At(cfg.Offset)}}))...)
	must(e)
	defer c.Close()
	var out []string
	for {
		f := c.PollRecords(ctx, 1)
		must(f.Err())
		r := f.Records()[0]
		line := fmt.Sprintf("topic=%s partition=0 offset=%d value=%s", topic, r.Offset, r.Value)
		if mode == "inspect" {
			fmt.Println(line)
		} else {
			log(line)
		}
		if string(r.Value) == "end" {
			break
		}
		out = append(out, string(r.Value))
	}
	if mode != "inspect" {
		must(os.WriteFile("processed", []byte(strings.Join(out, "\n")+"\n"), 0600))
	}
}
