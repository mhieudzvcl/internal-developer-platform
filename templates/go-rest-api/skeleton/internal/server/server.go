package server

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log/slog"
	"net/http"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type Config struct {
	ServiceName string
	Owner       string
	CostCenter  string
	Version     string
}

type metricKey struct {
	method string
	path   string
	status string
}

type Server struct {
	cfg     Config
	logger  *slog.Logger
	ready   atomic.Bool
	mu      sync.Mutex
	counts  map[metricKey]uint64
	durSum  map[metricKey]float64
	started time.Time
}

func New(cfg Config, logger *slog.Logger) *Server {
	if logger == nil {
		logger = slog.Default()
	}
	s := &Server{
		cfg:     cfg,
		logger:  logger,
		counts:  make(map[metricKey]uint64),
		durSum:  make(map[metricKey]float64),
		started: time.Now().UTC(),
	}
	s.ready.Store(true)
	return s
}

func (s *Server) SetReady(ready bool) {
	s.ready.Store(ready)
}

func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", s.handleHealthz)
	mux.HandleFunc("GET /readyz", s.handleReadyz)
	mux.HandleFunc("GET /metrics", s.handleMetrics)
	mux.HandleFunc("GET /api/v1/info", s.handleInfo)
	mux.HandleFunc("GET /", s.handleRoot)

	return s.observabilityMiddleware(mux)
}

type statusRecorder struct {
	http.ResponseWriter
	status int
}

func (r *statusRecorder) WriteHeader(code int) {
	r.status = code
	r.ResponseWriter.WriteHeader(code)
}

func generateTraceParent() string {
	var traceID [16]byte
	var spanID [8]byte
	_, _ = rand.Read(traceID[:])
	_, _ = rand.Read(spanID[:])
	return fmt.Sprintf("00-%s-%s-01", hex.EncodeToString(traceID[:]), hex.EncodeToString(spanID[:]))
}

func (s *Server) observabilityMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()

		traceParent := r.Header.Get("traceparent")
		if traceParent == "" {
			traceParent = generateTraceParent()
		}
		w.Header().Set("traceparent", traceParent)

		rec := &statusRecorder{ResponseWriter: w, status: http.StatusOK}
		next.ServeHTTP(rec, r)

		duration := time.Since(start).Seconds()
		key := metricKey{
			method: r.Method,
			path:   r.URL.Path,
			status: strconv.Itoa(rec.status),
		}

		s.mu.Lock()
		s.counts[key]++
		s.durSum[key] += duration
		s.mu.Unlock()

		if r.URL.Path != "/healthz" && r.URL.Path != "/readyz" && r.URL.Path != "/metrics" {
			s.logger.Info("http_request",
				"method", r.Method,
				"path", r.URL.Path,
				"status", rec.status,
				"duration_ms", duration*1000,
				"traceparent", traceParent,
			)
		}
	})
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}

func (s *Server) handleHealthz(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{
		"status":  "ok",
		"service": s.cfg.ServiceName,
	})
}

func (s *Server) handleReadyz(w http.ResponseWriter, _ *http.Request) {
	if !s.ready.Load() {
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{
			"status":  "not_ready",
			"service": s.cfg.ServiceName,
		})
		return
	}
	writeJSON(w, http.StatusOK, map[string]string{
		"status":  "ready",
		"service": s.cfg.ServiceName,
	})
}

func (s *Server) handleInfo(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]any{
		"service":     s.cfg.ServiceName,
		"owner":       s.cfg.Owner,
		"cost_center": s.cfg.CostCenter,
		"version":     s.cfg.Version,
		"platform":    "DevForge-IDP",
		"started_at":  s.started.Format(time.RFC3339),
	})
}

func (s *Server) handleRoot(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{
		"message": fmt.Sprintf("Welcome to %s (DevForge Golden Path)", s.cfg.ServiceName),
	})
}

func (s *Server) handleMetrics(w http.ResponseWriter, _ *http.Request) {
	w.Header().Set("Content-Type", "text/plain; version=0.0.4; charset=utf-8")

	var b strings.Builder
	b.WriteString("# HELP service_info Static metadata about the Golden Path service.\n")
	b.WriteString("# TYPE service_info gauge\n")
	fmt.Fprintf(&b, "service_info{service=%q,owner=%q,cost_center=%q,version=%q} 1\n",
		s.cfg.ServiceName, s.cfg.Owner, s.cfg.CostCenter, s.cfg.Version)

	b.WriteString("# HELP http_requests_total Total HTTP requests handled by the service.\n")
	b.WriteString("# TYPE http_requests_total counter\n")

	s.mu.Lock()
	for k, count := range s.counts {
		fmt.Fprintf(&b, "http_requests_total{service=%q,method=%q,path=%q,status=%q} %d\n",
			s.cfg.ServiceName, k.method, k.path, k.status, count)
	}
	b.WriteString("# HELP http_request_duration_seconds_sum Cumulative HTTP request duration in seconds.\n")
	b.WriteString("# TYPE http_request_duration_seconds_sum counter\n")
	for k, sum := range s.durSum {
		fmt.Fprintf(&b, "http_request_duration_seconds_sum{service=%q,method=%q,path=%q,status=%q} %.6f\n",
			s.cfg.ServiceName, k.method, k.path, k.status, sum)
	}
	s.mu.Unlock()

	_, _ = w.Write([]byte(b.String()))
}
