"use client";
import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";

interface ConfettiPiece {
  id: number;
  x: number;
  delay: number;
  duration: number;
  rotation: number;
  color: string;
  shape: "circle" | "square" | "triangle";
}

const COLORS = ["#2563EB", "#14B8A6", "#22C55E", "#F59E0B", "#EF4444", "#A855F7"];

export function Confetti({ run, pieces = 60 }: { run: boolean; pieces?: number }) {
  const [items, setItems] = useState<ConfettiPiece[]>([]);

  useEffect(() => {
    if (!run) return;
    const generated: ConfettiPiece[] = Array.from({ length: pieces }, (_, i) => ({
      id: i,
      x: Math.random() * 100,
      delay: Math.random() * 0.6,
      duration: 2.5 + Math.random() * 2.5,
      rotation: Math.random() * 720 - 360,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      shape: (["circle", "square", "triangle"] as const)[Math.floor(Math.random() * 3)],
    }));
    setItems(generated);
  }, [run, pieces]);

  if (!run) return null;

  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden z-tooltip">
      {items.map((p) => (
        <motion.div
          key={p.id}
          initial={{ y: "-10vh", x: `${p.x}vw`, rotate: 0, opacity: 0 }}
          animate={{
            y: "110vh",
            rotate: p.rotation,
            opacity: [0, 1, 1, 0],
          }}
          transition={{
            duration: p.duration,
            delay: p.delay,
            ease: [0.2, 0.6, 0.4, 1],
            opacity: { times: [0, 0.1, 0.85, 1] },
          }}
          className="absolute"
          style={{ left: 0 }}
        >
          <ConfettiShape shape={p.shape} color={p.color} />
        </motion.div>
      ))}
    </div>
  );
}

function ConfettiShape({ shape, color }: { shape: ConfettiPiece["shape"]; color: string }) {
  if (shape === "circle") {
    return <div style={{ width: 10, height: 10, borderRadius: "50%", background: color }} />;
  }
  if (shape === "square") {
    return <div style={{ width: 9, height: 9, background: color, borderRadius: 2 }} />;
  }
  return (
    <div
      style={{
        width: 0,
        height: 0,
        borderLeft: "6px solid transparent",
        borderRight: "6px solid transparent",
        borderBottom: `10px solid ${color}`,
      }}
    />
  );
}
