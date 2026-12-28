type checkedBody struct {
    io.Reader
    closed bool
}

func (b *checkedBody) Close() error {
    b.closed = true
    return nil
}

type checkedTransport struct {
    last *checkedBody
    calls int
    failure error
}

func (tr *checkedTransport) RoundTrip(req *http.Request) (*http.Response, error) {
    tr.calls++
    if tr.failure != nil {
        return nil, tr.failure
    }
    if tr.last != nil && !tr.last.closed {
        return nil, errors.New("закрой Body до следующей попытки")
    }
    tr.last = &checkedBody{Reader: strings.NewReader("catalog")}
    code := http.StatusServiceUnavailable
    if tr.calls == 2 {
        code = http.StatusOK
    }
    return &http.Response{StatusCode:code, Body:tr.last, Request:req}, nil
}
