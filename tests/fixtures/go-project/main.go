package main

import (
	"net/http"
	"sync"
)

// Deliberate Layer 4 fixture: race/missing lock on read and no HTTP timeout.
type Counter struct {
	mu    sync.Mutex
	count int
}

func (c *Counter) Inc() {
	c.mu.Lock()
	c.count++
	c.mu.Unlock()
}

func (c *Counter) Get() int {
	return c.count
}

func fetch(url string) (*http.Response, error) {
	return http.Get(url)
}
