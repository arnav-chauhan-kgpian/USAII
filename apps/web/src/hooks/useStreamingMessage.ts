"use client";
import { useState, useCallback, useRef } from "react";

interface UseStreamingMessageOptions {
  onComplete?: (fullText: string) => void;
  onError?: (error: Error) => void;
}

export function useStreamingMessage(options: UseStreamingMessageOptions = {}) {
  const [streamedText, setStreamedText] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const startStream = useCallback(
    async (url: string, body: Record<string, unknown>) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStreamedText("");
      setIsStreaming(true);
      setError(null);

      try {
        const response = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
          signal: controller.signal,
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        if (!response.body) throw new Error("No response body");

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullText = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split("\n").filter(Boolean);

          for (const line of lines) {
            if (!line.startsWith("data: ")) continue;
            const data = line.slice(6);
            if (data === "[DONE]") continue;

            try {
              const parsed = JSON.parse(data);
              if (parsed.type === "token") {
                fullText += parsed.content;
                setStreamedText(fullText);
              } else if (parsed.type === "complete") {
                options.onComplete?.(fullText);
              }
            } catch {
              // Ignore parse errors on malformed SSE lines
            }
          }
        }
      } catch (err) {
        if (err instanceof Error && err.name !== "AbortError") {
          setError(err);
          options.onError?.(err);
        }
      } finally {
        setIsStreaming(false);
      }
    },
    [options]
  );

  const stop = useCallback(() => {
    abortRef.current?.abort();
    setIsStreaming(false);
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    setStreamedText("");
    setIsStreaming(false);
    setError(null);
  }, []);

  return { streamedText, isStreaming, error, startStream, stop, reset };
}
