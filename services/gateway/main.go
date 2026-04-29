package main

import (
    "encoding/json"
    "log"
    "net/http"
)

type HealthResponse struct {
    Service string `json:"service"`
    Status  string `json:"status"`
}

func healthHandler(w http.ResponseWriter, _ *http.Request) {
    w.Header().Set("Content-Type", "application/json")
    _ = json.NewEncoder(w).Encode(HealthResponse{Service: "gateway", Status: "ok"})
}

func main() {
    mux := http.NewServeMux()
    mux.HandleFunc("/health", healthHandler)
    log.Println("gateway listening on :8080")
    if err := http.ListenAndServe(":8080", mux); err != nil {
        log.Fatal(err)
    }
}
