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

/** Theo dõi danh sách giọng: Edge nạp giọng online (HoaiMy, NamMinh…) chậm, có khi sau vài giây — chỉ chờ một lần
 *  lúc mở trang sẽ bỏ lỡ và báo nhầm "máy chưa có giọng". Trả về hàm huỷ theo dõi. */
export function watchVoices(onChange: (voices: SpeechSynthesisVoice[]) => void): () => void {
  if (!speechSynthesisSupported()) return () => {};
  const update = () => onChange(window.speechSynthesis.getVoices());
  window.speechSynthesis.addEventListener("voiceschanged", update);
  return () => window.speechSynthesis.removeEventListener("voiceschanged", update);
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

/** Các giọng đúng ngôn ngữ, giọng tốt nhất trước; rỗng nếu máy không có giọng tiếng đó (không đọc bằng giọng sai
 *  ngôn ngữ). Giọng online đứng trước nhưng có thể lỗi mạng → speak() thử tiếp giọng sau (thường là giọng cài trên máy). */
export function pickVoices(voices: SpeechSynthesisVoice[], language: "vi" | "en"): SpeechSynthesisVoice[] {
  const prefix = language === "en" ? "en" : "vi";
  const matching = voices.filter((v) => v.lang.toLowerCase().replace("_", "-").startsWith(prefix));
  const score = (v: SpeechSynthesisVoice) =>
    (PREFERRED_VOICE.test(v.name) ? 2 : 0) + (language === "en" && /en-us/i.test(v.lang) ? 1 : 0) + (v.localService ? 0 : 0.5);
  const sorted = [...matching].sort((a, b) => score(b) - score(a));
  // Thêm một giọng cài trên máy làm dự phòng ngay sau giọng đầu (nếu giọng đầu là giọng online)
  const local = sorted.find((v) => v.localService);
  return local && sorted[0] !== local ? [sorted[0], local, ...sorted.slice(1).filter((v) => v !== local)] : sorted;
}

export function pickVoice(voices: SpeechSynthesisVoice[], language: "vi" | "en"): SpeechSynthesisVoice | null {
  return pickVoices(voices, language)[0] ?? null;
}

export type SpeakResult = "done" | "stopped" | "failed";

let speechToken = 0; // tăng mỗi lần dừng → lời đọc đang chờ (sau khoảng nghỉ) tự huỷ
const alive = new Set<SpeechSynthesisUtterance>(); // giữ tham chiếu: Chrome có lỗi thu hồi bộ nhớ làm mất sự kiện onend

let lastCancelAt = 0;

export function cancelSpeech() {
  speechToken++;
  if (!speechSynthesisSupported()) return;
  window.speechSynthesis.cancel();
  lastCancelAt = Date.now();
}

const CANCEL_GAP_MS = 150;
const START_TIMEOUT_MS = 6000; // giọng online cần tải âm thanh; quá lâu chưa phát → coi như lỗi, thử giọng khác

function speakOnce(text: string, voice: SpeechSynthesisVoice, rate: number, volume: number, token: number): Promise<SpeakResult> {
  const synth = window.speechSynthesis;
  return new Promise((resolve) => {
    let finished = false;
    let started = false;
    let startTimer: ReturnType<typeof setTimeout> | undefined;
    let endTimer: ReturnType<typeof setTimeout> | undefined;
    const finish = (r: SpeakResult) => {
      if (finished) return;
      finished = true;
      clearTimeout(startTimer);
      clearTimeout(endTimer);
      alive.clear();
      if (r === "failed") synth.cancel();
      resolve(r);
    };
    const go = () => {
      if (token !== speechToken) return finish("stopped");
      const u = new SpeechSynthesisUtterance(text);
      u.voice = voice;
      u.lang = voice.lang;
      u.rate = rate;
      u.volume = volume; // 0–1; trình duyệt không cho đổi âm lượng của lời đang đọc
      u.onstart = () => {
        started = true;
        clearTimeout(startTimer);
        endTimer = setTimeout(() => finish("done"), Math.max(4000, (text.length * 110) / rate + 2000));
      };
      // Chrome đôi khi bỏ qua lời đọc và báo onend ngay mà không phát gì → chưa onstart thì tính là lỗi
      u.onend = () => finish(started ? "done" : "failed");
      u.onerror = (e) => finish(e.error === "interrupted" || e.error === "canceled" ? "stopped" : "failed");
      alive.add(u);
      synth.resume(); // Chrome có lúc kẹt ở trạng thái tạm dừng
      synth.speak(u);
      startTimer = setTimeout(() => finish(started ? "done" : "failed"), START_TIMEOUT_MS);
    };
    // Chrome làm rơi lời đọc nếu gọi speak() ngay sau cancel() → chỉ huỷ khi đang đọc, rồi nghỉ một chút
    if (synth.speaking || synth.pending) {
      synth.cancel();
      lastCancelAt = Date.now();
    }
    const wait = CANCEL_GAP_MS - (Date.now() - lastCancelAt);
    if (wait > 0) setTimeout(go, wait);
    else go();
  });
}

/** Đọc một đoạn bằng giọng đầu tiên phát được trong danh sách. "stopped": bị dừng (cancelSpeech / đọc câu khác);
 *  "failed": không giọng nào phát được (lỗi mạng của giọng online, trình duyệt chặn…). */
export async function speak(text: string, voices: SpeechSynthesisVoice[], rate = 1, volume = 1): Promise<SpeakResult> {
  if (!speechSynthesisSupported() || !text.trim() || !voices.length) return "failed";
  const token = ++speechToken;
  for (const voice of voices.slice(0, 3)) {
    const r = await speakOnce(text, voice, rate, volume, token);
    if (r !== "failed" || token !== speechToken) return r === "failed" ? "stopped" : r;
  }
  return "failed";
}
