package worker

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"net/http"
	"strings"
	"sync/atomic"
	"time"
)

type Config struct {
	ServiceName string
	Owner       string
	CostCenter  string
	Interval    time.Duration
}

type Worker struct {
	cfg       Config
	logger    *slog.Logger
	ready     atomic.Bool
	processed atomic.Uint64
	failed    atomic.Uint64
	inflight  atomic.Int64
}

func New(cfg Config, logger *slog.Logger) *Worker {
	if logger == nil {
		logger = slog.Default()
	}
	if cfg.Interval <= 0 {
		cfg.Interval = 5 * time.Second
	}
	w := &Worker{cfg: cfg, logger: logger}
	w.ready.Store(true)
	return w
}

func (w *Worker) SetReady(ready bool) {
	w.ready.Store(ready)
}

func (w *Worker) ProcessJob(ctx context.Context, jobID string, fn func(context.Context) error) error {
	w.inflight.Add(1)
	defer w.inflight.Add(-1)

	if err := fn(ctx); err != nil {
		w.failed.Add(1)
		w.logger.Error("job_failed", "service", w.cfg.ServiceName, "job_id", jobID, "error", err)
		return err
	}
	w.processed.Add(1)
	w.logger.Info("job_processed", "service", w.cfg.ServiceName, "job_id", jobID)
	return nil
}

func (w *Worker) Run(ctx context.Context) {
	ticker := time.NewTicker(w.cfg.Interval)
	defer ticker.Stop()

	var seq uint64
	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			seq++
			_ = w.ProcessJob(ctx, fmt.Sprintf("heartbeat-%d", seq), func(context.Context) error {
				return nil
			})
		}
	}
}

func (w *Worker) AdminHandler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(rw http.ResponseWriter, _ *http.Request) {
		rw.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(rw).Encode(map[string]string{
			"status":  "ok",
			"service": w.cfg.ServiceName,
		})
	})
	mux.HandleFunc("GET /readyz", func(rw http.ResponseWriter, _ *http.Request) {
		rw.Header().Set("Content-Type", "application/json")
		if !w.ready.Load() {
			rw.WriteHeader(http.StatusServiceUnavailable)
			_ = json.NewEncoder(rw).Encode(map[string]string{
				"status":  "not_ready",
				"service": w.cfg.ServiceName,
			})
			return
		}
		_ = json.NewEncoder(rw).Encode(map[string]string{
			"status":  "ready",
			"service": w.cfg.ServiceName,
		})
	})
	mux.HandleFunc("GET /metrics", w.handleMetrics)
	return mux
}

func (w *Worker) handleMetrics(rw http.ResponseWriter, _ *http.Request) {
	rw.Header().Set("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
	var b strings.Builder
	b.WriteString("# HELP service_info Static metadata about the Golden Path worker.\n")
	b.WriteString("# TYPE service_info gauge\n")
	fmt.Fprintf(&b, "service_info{service=%q,owner=%q,cost_center=%q,role=\"worker\"} 1\n",
		w.cfg.ServiceName, w.cfg.Owner, w.cfg.CostCenter)

	b.WriteString("# HELP worker_jobs_processed_total Total successfully processed background jobs.\n")
	b.WriteString("# TYPE worker_jobs_processed_total counter\n")
	fmt.Fprintf(&b, "worker_jobs_processed_total{service=%q} %d\n", w.cfg.ServiceName, w.processed.Load())

	b.WriteString("# HELP worker_jobs_failed_total Total failed background jobs.\n")
	b.WriteString("# TYPE worker_jobs_failed_total counter\n")
	fmt.Fprintf(&b, "worker_jobs_failed_total{service=%q} %d\n", w.cfg.ServiceName, w.failed.Load())

	b.WriteString("# HELP worker_jobs_inflight Currently executing background jobs.\n")
	b.WriteString("# TYPE worker_jobs_inflight gauge\n")
	fmt.Fprintf(&b, "worker_jobs_inflight{service=%q} %d\n", w.cfg.ServiceName, w.inflight.Load())

	_, _ = rw.Write([]byte(b.String()))
}
