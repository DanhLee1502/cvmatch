/** Giọng nói → chữ ngay trên trình duyệt (Web Speech API: Chrome, Edge…) và ghi âm/ghi hình bằng MediaRecorder.
 *  Nhận giọng nói của trình duyệt KHÔNG tốn hạn mức của CVMatch (Chrome gửi âm thanh tới Google, Edge tới Microsoft
 *  để nhận dạng). Trình duyệt không hỗ trợ (Safari, Firefox…) → ghi âm rồi gửi máy chủ (Groq Whisper). */

// Kiểu tối thiểu — Web Speech API chưa có trong lib.dom của TypeScript
interface RecognitionResult { isFinal: boolean; 0: { transcript: string } }
interface RecognitionEvent { resultIndex: number; results: ArrayLike<RecognitionResult> }
interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: RecognitionEvent) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}
type RecognitionCtor = new () => Recognition;

function recognitionCtor(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function browserSpeechSupported(): boolean {
  return recognitionCtor() !== null;
}

export function mediaRecordingSupported(): boolean {
  return typeof window !== "undefined" && typeof MediaRecorder !== "undefined" && !!navigator.mediaDevices?.getUserMedia;
}

/** "vi" nếu chữ có dấu tiếng Việt đáng kể (giống backend/app/services/career_tools/text_checks.py). */
export function detectLanguage(text: string): "vi" | "en" {
  const letters = text.match(/\p{L}/gu)?.length ?? 0;
  if (!letters) return "vi";
  const vi = text.match(/[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/giu)?.length ?? 0;
  return vi / letters >= 0.01 ? "vi" : "en";
}

// Lỗi khiến nhận giọng nói của trình duyệt không dùng được (khác "no-speech": chỉ là im lặng, tự chạy lại)
const FATAL = new Set(["not-allowed", "service-not-allowed", "network", "audio-capture", "language-not-supported"]);

export interface LiveTranscriber {
  start(): void;
  /** Dừng và trả về toàn bộ chữ nhận được (kể cả phần đang dở). */
  stop(): Promise<string>;
  abort(): void;
}

/** Nhận giọng nói liên tục. Chrome tự dừng sau vài giây im lặng → tự khởi động lại cho tới khi gọi stop(). */
export function createLiveTranscriber(
  language: "vi" | "en",
  onText: (finalText: string, interim: string) => void,
  onFatal: (code: string) => void,
): LiveTranscriber | null {
  const Ctor = recognitionCtor();
  if (!Ctor) return null;
  const rec = new Ctor();
  rec.lang = language === "en" ? "en-US" : "vi-VN";
  rec.continuous = true;
  rec.interimResults = true;

  let finalText = "";
  let interim = "";
  let active = false;
  let ended: (() => void) | null = null;

  rec.onresult = (e) => {
    interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      const t = r[0].transcript;
      if (r.isFinal) finalText = `${finalText} ${t}`.replace(/\s+/g, " ").trim();
      else interim += t;
    }
    onText(finalText, interim.trim());
  };
  rec.onerror = (e) => {
    if (FATAL.has(e.error)) {
      active = false;
      onFatal(e.error);
    }
  };
  rec.onend = () => {
    if (active) {
      try {
        rec.start();
        return;
      } catch {
        /* đang chạy hoặc bị chặn → coi như đã dừng */
      }
    }
    ended?.();
  };

  return {
    start() {
      active = true;
      finalText = "";
      interim = "";
      try {
        rec.start();
      } catch {
        /* đã chạy */
      }
    },
    stop() {
      active = false;
      return new Promise<string>((resolve) => {
        let finished = false;
        const done = () => {
          if (finished) return;
          finished = true;
          ended = null;
          clearTimeout(timer);
          resolve(`${finalText} ${interim}`.replace(/\s+/g, " ").trim());
        };
        const timer = setTimeout(done, 1500); // một số trình duyệt không gọi onend
        ended = done;
        try {
          rec.stop();
        } catch {
          done();
        }
      });
    },
    abort() {
      active = false;
      ended = null;
      try {
        rec.abort();
      } catch {
        /* bỏ qua */
      }
    },
  };
}

function pickType(candidates: string[]): string {
  for (const t of candidates) if (MediaRecorder.isTypeSupported?.(t)) return t;
  return "";
}

export interface Recording {
  stop(): Promise<Blob | null>;
}

/** Ghi một luồng (âm thanh, hoặc âm thanh + hình) thành Blob trong bộ nhớ trình duyệt — không gửi đi đâu. */
export function startRecording(stream: MediaStream, kind: "audio" | "video"): Recording | null {
  if (!mediaRecordingSupported()) return null;
  const mimeType = kind === "audio"
    ? pickType(["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"])
    : pickType(["video/webm;codecs=vp8,opus", "video/webm", "video/mp4"]);
  let recorder: MediaRecorder;
  try {
    recorder = new MediaRecorder(stream, {
      ...(mimeType ? { mimeType } : {}),
      ...(kind === "audio" ? { audioBitsPerSecond: 32_000 } : { videoBitsPerSecond: 500_000, audioBitsPerSecond: 48_000 }),
    });
  } catch {
    return null;
  }
  const chunks: Blob[] = [];
  recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
  recorder.start(1000);
  return {
    stop() {
      return new Promise<Blob | null>((resolve) => {
        if (recorder.state === "inactive") {
          resolve(chunks.length ? new Blob(chunks, { type: recorder.mimeType || mimeType }) : null);
          return;
        }
        recorder.onstop = () => resolve(chunks.length ? new Blob(chunks, { type: recorder.mimeType || mimeType }) : null);
        recorder.stop();
      });
    },
  };
}

// ---------- Đọc câu hỏi thành tiếng (giọng có sẵn của trình duyệt/hệ điều hành — miễn phí) ----------

export function speechSynthesisSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window && typeof SpeechSynthesisUtterance !== "undefined";
}

/** Danh sách giọng đọc. Chrome nạp giọng bất đồng bộ (sự kiện voiceschanged) nên chờ tối đa ~1,5 giây. */
export function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  if (!speechSynthesisSupported()) return Promise.resolve([]);
  const now = window.speechSynthesis.getVoices();
  if (now.length) return Promise.resolve(now);
  return new Promise((resolve) => {
    const done = () => {
      window.speechSynthesis.removeEventListener("voiceschanged", done);
      clearTimeout(timer);
      resolve(window.speechSynthesis.getVoices());
    };
    const timer = setTimeout(done, 1500);
    window.speechSynthesis.addEventListener("voiceschanged", done);
  });
}

// Giọng nghe tự nhiên hơn được ưu tiên (Edge "Natural/Online", Google, macOS/iOS "Linh"…)
const PREFERRED_VOICE = /natural|online|neural|google|hoaimy|namminh|linh|premium|enhanced/i;

/** Giọng phù hợp với ngôn ngữ; null nếu máy không có giọng tiếng đó (không đọc bằng giọng sai ngôn ngữ). */
export function pickVoice(voices: SpeechSynthesisVoice[], language: "vi" | "en"): SpeechSynthesisVoice | null {
  const prefix = language === "en" ? "en" : "vi";
  const matching = voices.filter((v) => v.lang.toLowerCase().replace("_", "-").startsWith(prefix));
  if (!matching.length) return null;
  const score = (v: SpeechSynthesisVoice) =>
    (PREFERRED_VOICE.test(v.name) ? 2 : 0) + (language === "en" && /en-us/i.test(v.lang) ? 1 : 0) + (v.localService ? 0 : 0.5);
  return [...matching].sort((a, b) => score(b) - score(a))[0];
}

export function cancelSpeech() {
  if (speechSynthesisSupported()) window.speechSynthesis.cancel();
}

/** Đọc một đoạn; resolve khi đọc xong, bị dừng hoặc lỗi. Có hạn giờ dự phòng vì đôi khi trình duyệt không báo đọc xong. */
export function speak(text: string, voice: SpeechSynthesisVoice, rate = 1): Promise<void> {
  if (!speechSynthesisSupported() || !text.trim()) return Promise.resolve();
  cancelSpeech();
  return new Promise((resolve) => {
    let finished = false;
    const done = () => {
      if (finished) return;
      finished = true;
      clearTimeout(timer);
      resolve();
    };
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice;
    u.lang = voice.lang;
    u.rate = rate;
    u.onend = done;
    u.onerror = done;
    const timer = setTimeout(done, Math.max(4000, (text.length * 110) / rate + 2000));
    window.speechSynthesis.speak(u);
  });
}
