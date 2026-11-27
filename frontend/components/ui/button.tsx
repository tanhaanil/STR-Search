import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const button = cva(
  "inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-moss disabled:opacity-50",
  { variants: {
      variant: { default: "bg-moss text-white hover:bg-moss/90", outline: "border border-line bg-white hover:bg-paper", ghost: "hover:bg-paper" },
      size: { default: "h-9 px-4", sm: "h-8 px-3" } },
    defaultVariants: { variant: "default", size: "default" } });

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof button> {}
export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(({ className, variant, size, ...p }, ref) =>
  <button ref={ref} className={cn(button({ variant, size }), className)} {...p} />);
Button.displayName = "Button";
