import { readFile } from "node:fs/promises";
import { join } from "node:path";

import { ImageResponse } from "next/og";

import { decodeShare, scoreHex } from "@/lib/share";

/** Ảnh xem trước khi dán link chia sẻ lên Facebook / Zalo / Messenger (1200×630). Dựng từ đường dẫn, không gọi máy chủ
 *  backend. Font Be Vietnam Pro (OFL) nằm trong assets/fonts vì font mặc định của ImageResponse không có dấu tiếng Việt. */

export const alt = "Kết quả đánh giá độ phù hợp CV — CVMatch";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const fontDir = join(process.cwd(), "assets", "fonts");

export default async function Image({ params }: { params: Promise<{ d: string }> }) {
  const { d } = await params;
  const p = decodeShare(d);
  const [bold, semi] = await Promise.all([
    readFile(join(fontDir, "BeVietnamPro-ExtraBold.ttf")),
    readFile(join(fontDir, "BeVietnamPro-SemiBold.ttf")),
  ]);
  const color = p ? scoreHex(p.s) : "#0369a1";

  return new ImageResponse(
    (
      <div style={{
        width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between",
        padding: "60px 72px", fontFamily: "BeVietnam", color: "#082f49",
        background: "linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 55%, #ffffff 100%)",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16, fontSize: 34, fontWeight: 800, color: "#0369a1" }}>
          {/* Dấu tick vẽ bằng viền (font không có ký tự ✓) */}
          <div style={{ width: 56, height: 56, borderRadius: 16, background: "#0ea5e9", display: "flex",
            alignItems: "center", justifyContent: "center" }}>
            <div style={{ width: 24, height: 13, borderLeft: "6px solid white", borderBottom: "6px solid white",
              transform: "rotate(-45deg) translate(2px, -3px)", display: "flex" }} />
          </div>
          <div style={{ display: "flex" }}>CVMatch</div>
        </div>

        {p ? (
          <div style={{ display: "flex", alignItems: "center", gap: 56 }}>
            <div style={{ width: 250, height: 250, borderRadius: 999, border: `22px solid ${color}`, background: "white",
              display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
              <div style={{ display: "flex", fontSize: 96, fontWeight: 800, color, lineHeight: 1 }}>{String(p.s)}</div>
              <div style={{ display: "flex", fontSize: 28, fontWeight: 600, color: "#64748b" }}>/100</div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 14, maxWidth: 680 }}>
              <div style={{ display: "flex", fontSize: 30, fontWeight: 600, color: "#475569" }}>CV của mình khớp với vị trí</div>
              <div style={{ display: "flex", fontSize: 52, fontWeight: 800, lineHeight: 1.15 }}>{p.t || "(chưa rõ vị trí)"}</div>
              <div style={{ display: "flex", gap: 14, alignItems: "center", fontSize: 30, fontWeight: 600 }}>
                {p.v && <div style={{ display: "flex", color }}>{p.v}</div>}
                {p.r > 0 && <div style={{ display: "flex", color: "#475569" }}>{`· Đáp ứng ${p.m}/${p.r} yêu cầu bắt buộc`}</div>}
              </div>
              {p.k.length > 0 && (
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 6 }}>
                  {p.k.map((k) => (
                    <div key={k} style={{ display: "flex", fontSize: 24, fontWeight: 600, padding: "6px 18px", borderRadius: 999,
                      background: "#ecfdf5", color: "#047857", border: "2px solid #a7f3d0" }}>{k}</div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div style={{ display: "flex", fontSize: 56, fontWeight: 800 }}>CV của bạn khớp JD tới đâu?</div>
        )}

        <div style={{ display: "flex", fontSize: 28, fontWeight: 600, color: "#0369a1" }}>
          Chấm CV theo JD miễn phí · cvmatchvn.vercel.app
        </div>
      </div>
    ),
    {
      ...size,
      fonts: [
        { name: "BeVietnam", data: bold, weight: 800, style: "normal" },
        { name: "BeVietnam", data: semi, weight: 600, style: "normal" },
      ],
    },
  );
}
