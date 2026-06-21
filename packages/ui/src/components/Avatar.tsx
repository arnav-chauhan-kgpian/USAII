import * as React from "react";
import { cn, getInitials } from "../lib/utils";

interface AvatarProps {
  name?: string;
  src?: string;
  size?: "xs" | "sm" | "md" | "lg" | "xl";
  variant?: "circle" | "rounded";
  className?: string;
}

const sizeStyles = {
  xs: "w-6 h-6 text-2xs",
  sm: "w-8 h-8 text-xs",
  md: "w-10 h-10 text-sm",
  lg: "w-12 h-12 text-base",
  xl: "w-16 h-16 text-xl",
};

const shapeStyles = {
  circle:  "rounded-full",
  rounded: "rounded-xl",
};

export function Avatar({ name, src, size = "md", variant = "circle", className }: AvatarProps) {
  if (src) {
    return (
      <img
        src={src}
        alt={name ?? "Avatar"}
        className={cn(
          "object-cover flex-shrink-0",
          sizeStyles[size],
          shapeStyles[variant],
          className
        )}
      />
    );
  }

  return (
    <div
      className={cn(
        "flex items-center justify-center flex-shrink-0",
        "bg-gradient-blue-teal text-white font-bold",
        sizeStyles[size],
        shapeStyles[variant],
        className
      )}
      aria-label={name}
    >
      {name ? getInitials(name) : "?"}
    </div>
  );
}
