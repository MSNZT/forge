set -eu
cp /opt/forge/go.mod /opt/forge/go.sum .
go build -o checkout checkout.go
./checkout >api.log 2>&1 </dev/null &
nginx -p "$PWD/" -c nginx.conf -e stderr >nginx.log 2>&1 </dev/null &
python3 lab.py init || { tail -12 api.log nginx.log; exit 1; }
python3 -u lab.py serve >monitor.log 2>&1 </dev/null &
for n in {1..40}; do
  if nc -z 127.0.0.1 8098; then exit 0; fi
  sleep .2
done
cat monitor.log
exit 1
