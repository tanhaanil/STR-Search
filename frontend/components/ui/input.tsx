import * as React from "react";
import { cn } from "@/lib/utils";
// Local shadcn/ui Input pattern, adapted to the STR palette.
export const Input = React.forwardRef<HTMLInputElement, React.ComponentProps<"input">>(
  ({ className, type, ...props }, ref) => <input type={type} ref={ref} className={cn("flex h-9 w-full rounded-md border border-line bg-white px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-mute focus-visible:outline focus-visible:outline-2 focus-visible:outline-moss disabled:cursor-not-allowed disabled:opacity-50", className)} {...props} />
);
Input.displayName = "Input";
