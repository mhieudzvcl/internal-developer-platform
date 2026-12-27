package server

import (
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func newTestServer() *Server {
	logger := slog.New(slog.NewJSONHandler(io.Discard, nil))
	return New(Config{
		ServiceName: "${{ values.service_name }}",
		Owner:       "${{ values.owner }}",
		CostCenter:  "${{ values.cost_center }}",
		Version:     "1.0.0-test",
	}, logger)
}

func TestHealthzAndReadyz(t *testing.T) {
	srv := newTestServer()
	handler := srv.Handler()

	req := httptest.NewRequest(http.MethodGet, "/healthz", nil)
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on /healthz, got %d", rec.Code)
	}

	req = httptest.NewRequest(http.MethodGet, "/readyz", nil)
	rec = httptest.NewRecorder()
	handler.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on /readyz, got %d", rec.Code)
	}

	srv.SetReady(false)
	req = httptest.NewRequest(http.MethodGet, "/readyz", nil)
	rec = httptest.NewRecorder()
	handler.ServeHTTP(rec, req)
	if rec.Code != http.StatusServiceUnavailable {
		t.Fatalf("expected 503 on /readyz after SetReady(false), got %d", rec.Code)
	}
}

func TestInfoEndpointAndTraceParentPropagation(t *testing.T) {
	srv := newTestServer()
	handler := srv.Handler()

	incomingTrace := "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
	req := httptest.NewRequest(http.MethodGet, "/api/v1/info", nil)
	req.Header.Set("traceparent", incomingTrace)
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on /api/v1/info, got %d", rec.Code)
	}
	if got := rec.Header().Get("traceparent"); got != incomingTrace {
		t.Fatalf("expected propagated traceparent %q, got %q", incomingTrace, got)
	}

	var body map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatalf("invalid json response: %v", err)
	}
	if body["service"] != "${{ values.service_name }}" {
		t.Fatalf("unexpected service name: %v", body["service"])
	}
	if body["cost_center"] != "${{ values.cost_center }}" {
		t.Fatalf("unexpected cost_center: %v", body["cost_center"])
	}
}

func TestPrometheusMetricsEndpoint(t *testing.T) {
	srv := newTestServer()
	handler := srv.Handler()

	// Trigger one request first so http_requests_total has a sample
	handler.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest(http.MethodGet, "/api/v1/info", nil))

	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/metrics", nil))

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on /metrics, got %d", rec.Code)
	}
	body := rec.Body.String()
	for _, expected := range []string{"service_info{", "http_requests_total{", "http_request_duration_seconds_sum{"} {
		if !strings.Contains(body, expected) {
			t.Fatalf("metrics output missing %q:\n%s", expected, body)
		}
	}
}
