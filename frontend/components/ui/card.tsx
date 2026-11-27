import * as React from "react";
import { cn } from "@/lib/utils";
// Local shadcn/ui Card pattern, adapted to the STR palette.
export const Card = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className, ...props }, ref) => <div ref={ref} className={cn("rounded-xl border border-line bg-white text-ink shadow-sm", className)} {...props} />
);
Card.displayName = "Card";
