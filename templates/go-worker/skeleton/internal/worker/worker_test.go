package worker

import (
	"context"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func newTestWorker() *Worker {
	logger := slog.New(slog.NewJSONHandler(io.Discard, nil))
	return New(Config{
		ServiceName: "${{ values.service_name }}",
		Owner:       "${{ values.owner }}",
		CostCenter:  "${{ values.cost_center }}",
		Interval:    50 * time.Millisecond,
	}, logger)
}

func TestWorkerProcessesJobsAndExposesMetrics(t *testing.T) {
	w := newTestWorker()

	if err := w.ProcessJob(context.Background(), "job-1", func(context.Context) error { return nil }); err != nil {
		t.Fatalf("expected nil error, got %v", err)
	}
	if err := w.ProcessJob(context.Background(), "job-2", func(context.Context) error { return errors.New("boom") }); err == nil {
		t.Fatal("expected error for failing job")
	}

	rec := httptest.NewRecorder()
	w.AdminHandler().ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/metrics", nil))
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on /metrics, got %d", rec.Code)
	}
	body := rec.Body.String()
	for _, want := range []string{
		"worker_jobs_processed_total{service=\"${{ values.service_name }}\"} 1",
		"worker_jobs_failed_total{service=\"${{ values.service_name }}\"} 1",
		"worker_jobs_inflight{service=\"${{ values.service_name }}\"} 0",
	} {
		if !strings.Contains(body, want) {
			t.Fatalf("metrics missing %q:\n%s", want, body)
		}
	}
}

func TestWorkerProbesAndGracefulDrain(t *testing.T) {
	w := newTestWorker()
	h := w.AdminHandler()

	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/healthz", nil))
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on /healthz, got %d", rec.Code)
	}

	w.SetReady(false)
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/readyz", nil))
	if rec.Code != http.StatusServiceUnavailable {
		t.Fatalf("expected 503 on /readyz when draining, got %d", rec.Code)
	}
}
