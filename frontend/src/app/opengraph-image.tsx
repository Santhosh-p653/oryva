import { ImageResponse } from "next/og";

// Share image for every page, built at compile time. Uses the default font of next/og (no download).
export const alt = "ORYVA: reading speed and comprehension practice, with WPM, comprehension and Effective WPM shown separately";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px",
          background: "linear-gradient(160deg, #EEF2FF 0%, #FAF9F7 70%)",
          color: "#1C1917",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "20px" }}>
          <div
            style={{
              width: "64px",
              height: "64px",
              borderRadius: "16px",
              background: "#4F46E5",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <div style={{ width: "30px", height: "30px", borderRadius: "15px", border: "6px solid #FFFFFF" }} />
          </div>
          <div style={{ fontSize: "44px", fontWeight: 700, letterSpacing: "0.04em" }}>ORYVA</div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
          <div style={{ fontSize: "68px", fontWeight: 700, lineHeight: 1.08, maxWidth: "980px" }}>
            Practise reading speed and comprehension together
          </div>
          <div style={{ fontSize: "30px", color: "#57534E" }}>
            WPM · Comprehension · Effective WPM, against your own baseline
          </div>
        </div>
      </div>
    ),
    size,
  );
}
