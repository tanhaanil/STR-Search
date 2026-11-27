import type { Config } from "tailwindcss";
export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: { extend: { colors: {
    ink: "#173349", paper: "#f3f6f9", moss: "#087d8b", clay: "#a5482c", line: "#dce5ed", mute: "#52677a",
  } } },
  plugins: [],
} satisfies Config;
