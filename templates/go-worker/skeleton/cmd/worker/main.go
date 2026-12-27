package main

import (
	"context"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/${{ values.github_org }}/${{ values.service_name }}/internal/worker"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{
		Level: slog.LevelInfo,
	}))

	port := os.Getenv("PORT")
	if port == "" {
		port = "${{ values.port }}"
	}

	w := worker.New(worker.Config{
		ServiceName: "${{ values.service_name }}",
		Owner:       "${{ values.owner }}",
		CostCenter:  "${{ values.cost_center }}",
		Interval:    5 * time.Second,
	}, logger)

	ctx, cancel := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer cancel()

	go w.Run(ctx)

	adminServer := &http.Server{
		Addr:              ":" + port,
		Handler:           w.AdminHandler(),
		ReadHeaderTimeout: 5 * time.Second,
	}

	go func() {
		logger.Info("starting worker metrics & probe server",
			"service", "${{ values.service_name }}",
			"port", port,
		)
		if err := adminServer.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			logger.Error("admin server failed", "error", err)
			os.Exit(1)
		}
	}()

	<-ctx.Done()
	logger.Info("draining worker gracefully")
	w.SetReady(false)

	shutdownCtx, shutdownCancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer shutdownCancel()
	_ = adminServer.Shutdown(shutdownCtx)
	logger.Info("worker stopped cleanly")
}
