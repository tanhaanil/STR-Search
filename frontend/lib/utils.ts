import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
export const cn = (...i: ClassValue[]) => twMerge(clsx(i));
export const usd = (n: number) => "$" + Math.round(n).toLocaleString("en-US");
export const pc = (n: number) => (n * 100).toFixed(1) + "%";
