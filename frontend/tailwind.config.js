export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#0b0f14",
        panel: "#11161d",
        panelSoft: "#151b23",
        line: "#1f2a37",
        text: "#e5e7eb",
        muted: "#9aa4b2",
        accent: "#7dd3fc",
        accentSoft: "#0c2230",
        warning: "#fbbf24",
        danger: "#f87171",
        success: "#34d399"
      },
      fontFamily: {
        display: ["'Bricolage Grotesque'", "sans-serif"],
        body: ["'Manrope'", "sans-serif"]
      },
      boxShadow: {
        panel: "0 24px 60px rgba(0,0,0,0.35)",
        glow: "0 0 32px rgba(125,211,252,0.25)"
      },
      backgroundImage: {
        aurora: "radial-gradient(circle at 15% 20%, rgba(125,211,252,0.18), transparent 45%), radial-gradient(circle at 85% 10%, rgba(99,102,241,0.18), transparent 40%), radial-gradient(circle at 70% 80%, rgba(236,72,153,0.08), transparent 55%)"
      }
    }
  },
  plugins: []
};
