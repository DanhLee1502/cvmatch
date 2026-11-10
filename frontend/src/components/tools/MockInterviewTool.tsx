"use client";

import {
  ArrowRight, Camera, CircleAlert, CircleCheckBig, Download, Mic, MicOff, PenLine, RotateCcw, SkipForward, Sparkles,
  Square, TriangleAlert, Volume2, VolumeX,
} from "lucide-react";
import { useCallback, useEffect, useId, useRef, useState } from "react";

import { ScoreRing } from "@/components/result/ScoreRing";
import { scoreTone } from "@/components/result/scoreColor";
import { Button, Card, ErrorAlert, Segmented, TextArea, focusRing, useElapsed } from "@/components/ui";
import { generateInterviewQuestions, getInterviewQuota, gradeInterviewSession, synthesizeSpeech, transcribeAudio } from "@/lib/api";
import {
  browserSpeechSupported, cancelSpeech, createLiveTranscriber, detectLanguage, loadVoices, mediaRecordingSupported,
  pickVoices, speak, speechSynthesisSupported, startRecording, watchVoices, type LiveTranscriber, type Recording,
  type SpeakResult,
} from "@/lib/speech";
import { QUESTION_CATEGORY_LABEL, type InterviewQuestion } from "@/types/career";
import type { AnswerMode, InterviewQuota, SessionAnswerResult, SessionGradeResponse } from "@/types/interview";
import { AnswerPractice } from "./AnswerPractice";

const PREP_SECONDS = 30;
type ReadMode = "off" | "slow" | "normal";
const READ_RATE: Record<Exclude<ReadMode, "off">, number> = { slow: 0.85, normal: 1 };
const VOLUME_KEY = "cvmatch-tts-volume"; // nhớ âm lượng giọng đọc trên máy này (chỉ là tiện ích, mất cũng không sao)

/** Thanh trượt âm lượng giọng đọc câu hỏi (0–100%). Chỉ giảm được so với âm lượng của máy, không làm to hơn. */
function VolumeSlider({ value, onChange, compact = false }: { value: number; onChange: (v: number) => void; compact?: boolean }) {
  const id = useId();
  const pct = Math.round(value * 100);
  const Icon = pct === 0 ? VolumeX : Volume2;
  return (
    <div className={`flex items-center gap-3 ${compact ? "min-h-11" : "min-h-11 pt-1"}`}>
      <label htmlFor={id} className={`flex shrink-0 items-center gap-1.5 text-sm ${compact ? "text-slate-600" : "font-medium text-slate-700"}`}>
        <Icon className="h-4 w-4" aria-hidden /> Âm lượng
      </label>
      <input id={id} type="range" min={0} max={100} step={5} value={pct} aria-valuetext={`${pct}%`}
        onChange={(e) => onChange(Number(e.target.value) / 100)}
        className="h-11 w-full min-w-24 max-w-56 cursor-pointer accent-brand-600" />
      <span className="w-10 shrink-0 text-right text-sm tabular-nums text-slate-600" aria-hidden>{pct}%</span>
    </div>
  );
}
type Phase = "setup" | "loading" | "prep" | "answer" | "review" | "grading" | "report";

interface Turn {
  q: InterviewQuestion;
  answer: string;
  mode: AnswerMode;
  duration: number | null;
  audioUrl: string | null;
  videoUrl: string | null;
}

const fmtTime = (s: number) => `${Math.floor(s / 60)}:${String(Math.max(0, Math.floor(s % 60))).padStart(2, "0")}`;
const errorText = (e: unknown) => (e instanceof Error ? e.message : "Có lỗi xảy ra.");

const PACE_LABEL = { slow: "hơi chậm", ok: "vừa phải", fast: "hơi nhanh", unknown: "" };

/** Phỏng vấn thử bằng giọng nói: AI hỏi lần lượt, bạn nói câu trả lời (trình duyệt chuyển thành chữ), cuối buổi AI chấm
 *  cả phiên trong một lần — tiết kiệm hạn mức miễn phí. Video chỉ ghi trên máy bạn để tự xem lại. */
export function MockInterviewTool({ cvText, jdText, onJdChange }: { cvText: string; jdText: string; onJdChange: (t: string) => void }) {
  const id = useId();
  const [count, setCount] = useState<"5" | "8" | "10">("5");
  const [limit, setLimit] = useState<"60" | "120" | "180">("120");
  const [mode, setMode] = useState<AnswerMode>("voice");
  const [camera, setCamera] = useState(false);
  const [quota, setQuota] = useState<InterviewQuota | null>(null);
  const [support, setSupport] = useState({ speech: false, record: false, tts: false });
  const [readMode, setReadMode] = useState<ReadMode>("normal");
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [speaking, setSpeaking] = useState(false);
  const [volume, setVolumeState] = useState(1);

  const [phase, setPhase] = useState<Phase>("setup");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [index, setIndex] = useState(0);
  const [timeLeft, setTimeLeft] = useState(0);
  const [live, setLive] = useState({ final: "", interim: "" });
  const [draft, setDraft] = useState("");
  const [transcribing, setTranscribing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [speechFailed, setSpeechFailed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SessionGradeResponse | null>(null);
  const elapsed = useElapsed(phase === "loading" || phase === "grading");

  const streamRef = useRef<MediaStream | null>(null);
  const transcriberRef = useRef<LiveTranscriber | null>(null);
  const browserFailed = useRef(false);
  const audioRec = useRef<Recording | null>(null);
  const videoRec = useRef<Recording | null>(null);
  const deadline = useRef(0);
  const startedAt = useRef(0);
  const finishing = useRef(false);
  const urls = useRef<string[]>([]);
  const previewRef = useRef<HTMLVideoElement>(null);
  const speakingRef = useRef(false);
  const frozenLeft = useRef(PREP_SECONDS);
  const volumeRef = useRef(1); // đọc trong hàm async (câu đầu đọc ngay sau khi tạo câu hỏi xong)
  const readToken = useRef(0); // tăng mỗi lần dừng/đọc câu khác → kết quả đọc cũ bị bỏ qua
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const serverAudio = useRef(new Map<string, Promise<string>>()); // câu hỏi → URL blob giọng đọc máy chủ
  const serverTtsRef = useRef(true); // chưa biết (máy chủ đang ngủ) thì vẫn thử
  const language = detectLanguage(jdText);
  const voiceList = pickVoices(voices, language);
  const voice = voiceList[0] ?? null;
  const serverTts = quota ? !!quota.server_tts : false;
  // Trình duyệt không có giọng đúng ngôn ngữ (vd Chrome trên Windows với tiếng Việt) → máy chủ đọc thay
  const reading = readMode !== "off" && (voice !== null || serverTts);
  const turn = turns[index];
  const lastIndex = turns.length - 1;

  useEffect(() => {
    /* eslint-disable-next-line react-hooks/set-state-in-effect -- đọc khả năng của trình duyệt sau khi hydrate */
    setSupport({ speech: browserSpeechSupported(), record: mediaRecordingSupported(), tts: speechSynthesisSupported() });
    loadVoices().then(setVoices).catch(() => {});
    try {
      const saved = Number(localStorage.getItem(VOLUME_KEY));
      if (localStorage.getItem(VOLUME_KEY) !== null && saved >= 0 && saved <= 1) { volumeRef.current = saved; setVolumeState(saved); }
    } catch { /* chế độ riêng tư / bị chặn lưu trữ → dùng 100% */ }
    const unwatch = watchVoices(setVoices); // giọng online của Edge có thể tới muộn
    getInterviewQuota().then((q) => { serverTtsRef.current = !!q.server_tts; setQuota(q); })
      .catch(() => { /* backend đang ngủ — hiện lại khi bắt đầu */ });
    return unwatch;
  }, []);

  const releaseMedia = useCallback(() => {
    transcriberRef.current?.abort();
    transcriberRef.current = null;
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
  }, []);

  const revokeUrls = useCallback(() => {
    urls.current.forEach((u) => URL.revokeObjectURL(u));
    urls.current = [];
  }, []);

  const clearServerAudio = useCallback(() => {
    audioRef.current?.pause();
    audioRef.current = null;
    const pending = [...serverAudio.current.values()];
    serverAudio.current = new Map();
    pending.forEach((p) => p.then((u) => URL.revokeObjectURL(u), () => {}));
  }, []);

  useEffect(() => () => { cancelSpeech(); releaseMedia(); revokeUrls(); clearServerAudio(); },
    [releaseMedia, revokeUrls, clearServerAudio]);

  // Hình xem trước camera trong lúc chuẩn bị / trả lời
  useEffect(() => {
    const v = previewRef.current;
    if (v && streamRef.current && camera) v.srcObject = streamRef.current;
  }, [phase, index, camera]);

  const voiceReady = support.speech || (support.record && !!quota?.server_transcribe);

  async function openMedia(): Promise<boolean> {
    if (mode !== "voice" && !camera) return true;
    if (streamRef.current) return true;
    try {
      streamRef.current = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
        video: camera ? { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" } : false,
      });
      return true;
    } catch {
      setError(camera
        ? "Không mở được micro/camera. Hãy cho phép quyền truy cập trong trình duyệt (biểu tượng ổ khoá cạnh địa chỉ web), hoặc tắt camera / chọn trả lời bằng cách gõ."
        : "Không mở được micro. Hãy cho phép quyền micro trong trình duyệt, hoặc chọn trả lời bằng cách gõ.");
      return false;
    }
  }

  /** Đổi âm lượng: giọng máy chủ đổi ngay cả khi đang đọc; giọng trình duyệt áp dụng từ lần đọc sau. */
  function setVolume(v: number) {
    volumeRef.current = v;
    setVolumeState(v);
    if (audioRef.current) audioRef.current.volume = v;
    try { localStorage.setItem(VOLUME_KEY, String(v)); } catch { /* bỏ qua */ }
  }

  function stopReading() {
    readToken.current++;
    speakingRef.current = false;
    setSpeaking(false);
    cancelSpeech();
    audioRef.current?.pause();
    audioRef.current = null;
  }

  /** URL âm thanh của câu hỏi do máy chủ đọc; nhớ lại để đọc lại / tải trước không gọi máy chủ lần nữa. */
  function serverAudioUrl(text: string): Promise<string> {
    let p = serverAudio.current.get(text);
    if (!p) {
      p = synthesizeSpeech(text, language).then((blob) => URL.createObjectURL(blob));
      const mine = p;
      p.catch(() => { if (serverAudio.current.get(text) === mine) serverAudio.current.delete(text); }); // lỗi → lần sau thử lại
      serverAudio.current.set(text, p);
    }
    return p;
  }

  /** Phát giọng đọc của máy chủ. "Chậm" do trình duyệt chỉnh tốc độ phát (giữ nguyên cao độ). */
  async function playServer(text: string, token: number, rate: number): Promise<SpeakResult | "blocked" | string> {
    let url: string;
    try {
      url = await serverAudioUrl(text);
    } catch (e) {
      return errorText(e);
    }
    if (token !== readToken.current) return "stopped";
    const audio = new Audio(url);
    audio.playbackRate = rate;
    audio.volume = volumeRef.current;
    audioRef.current = audio;
    return new Promise((resolve) => {
      audio.onended = () => resolve("done");
      audio.onerror = () => resolve("failed");
      audio.play().catch((e: unknown) => {
        // Trình duyệt chặn tự phát âm thanh (thường là Safari) → người dùng bấm "Đọc lại" là phát được
        resolve(e instanceof DOMException && e.name === "NotAllowedError" ? "blocked" : "failed");
      });
    });
  }

  /** Đọc câu hỏi; đồng hồ chuẩn bị dừng trong lúc đọc và chạy tiếp khi đọc xong. Trình duyệt có giọng đúng ngôn ngữ
   *  thì dùng giọng đó (miễn phí, không giới hạn); không có hoặc đọc lỗi → máy chủ đọc thay. */
  function readQuestion(text: string) {
    if (readMode === "off" || (!voice && !serverTtsRef.current)) return;
    const token = ++readToken.current;
    const rate = READ_RATE[readMode as Exclude<ReadMode, "off">];
    frozenLeft.current = Math.max(1, Math.ceil((deadline.current - Date.now()) / 1000));
    speakingRef.current = true;
    setSpeaking(true);
    void (async () => {
      let r: SpeakResult | "blocked" | string = voice ? await speak(text, voiceList, rate, volumeRef.current) : "failed";
      if (r === "failed" && serverTtsRef.current && token === readToken.current) r = await playServer(text, token, rate);
      if (token !== readToken.current || !speakingRef.current) return;
      speakingRef.current = false;
      setSpeaking(false);
      audioRef.current = null;
      if (r === "blocked") {
        setNotice("Trình duyệt chặn tự phát âm thanh. Bấm \"Đọc lại\" để nghe câu hỏi.");
      } else if (r === "failed") {
        setNotice("Không phát được giọng đọc nên câu hỏi chỉ hiện bằng chữ. Hãy kiểm tra loa/âm lượng của tab, "
          + "bấm \"Đọc lại\" để thử lần nữa, hoặc dùng Microsoft Edge (có sẵn giọng tiếng Việt).");
      } else if (r !== "done" && r !== "stopped") {
        setNotice(`${r} Câu hỏi vẫn hiện bằng chữ bên trên.`); // lỗi từ máy chủ (hết lượt, quá tải…)
      }
    })();
  }

  /** Tải trước giọng đọc của mọi câu hỏi khi trình duyệt không tự đọc được — đọc câu sau không phải chờ máy chủ. */
  function prefetchServerAudio(list: Turn[]) {
    if (voice || readMode === "off" || !serverTtsRef.current) return;
    list.forEach((t) => { serverAudioUrl(t.q.question).catch(() => { /* lỗi hiện khi đọc tới câu đó */ }); });
  }

  function beginTurn(i: number, list: Turn[] = turns) {
    stopReading();
    setIndex(i);
    setLive({ final: "", interim: "" });
    setDraft("");
    setNotice(null);
    deadline.current = Date.now() + PREP_SECONDS * 1000;
    setTimeLeft(PREP_SECONDS);
    setPhase("prep");
    const q = list[i]?.q.question;
    if (q) readQuestion(q);
  }

  async function start(questions?: InterviewQuestion[]) {
    setError(null);
    setResult(null);
    revokeUrls();
    clearServerAudio();
    // Xin quyền micro/camera TRƯỚC khi tạo câu hỏi: bị từ chối thì không tốn lượt AI
    if (!(await openMedia())) {
      setPhase("setup");
      return;
    }
    let qs = questions;
    if (!qs) {
      setPhase("loading");
      try {
        qs = (await generateInterviewQuestions({ jd_text: jdText, cv_text: cvText.trim() || null, count: Number(count) })).questions;
      } catch (e) {
        releaseMedia();
        setError(errorText(e));
        setPhase("setup");
        return;
      }
    }
    // Biết máy chủ có đọc được không TRƯỚC khi đọc câu đầu (lần mở trang có thể máy chủ còn đang ngủ)
    const latest = await getInterviewQuota().catch(() => null);
    if (latest) { serverTtsRef.current = !!latest.server_tts; setQuota(latest); }
    const fresh: Turn[] = qs.map((q) => ({ q, answer: "", mode, duration: null, audioUrl: null, videoUrl: null }));
    setTurns(fresh);
    prefetchServerAudio(fresh);
    beginTurn(0, fresh);
  }

  function beginAnswer() {
    stopReading(); // không để micro thu lại giọng đọc
    setNotice(null);
    finishing.current = false;
    startedAt.current = Date.now();
    deadline.current = Date.now() + Number(limit) * 1000;
    setTimeLeft(Number(limit));
    setPhase("answer");
    const stream = streamRef.current;
    if (mode === "voice" && stream) {
      browserFailed.current = false;
      setSpeechFailed(false);
      const t = createLiveTranscriber(language, (final, interim) => setLive({ final, interim }), (code) => {
        browserFailed.current = true;
        setSpeechFailed(true);
        setNotice(code === "network" || code === "service-not-allowed"
          ? "Trình duyệt không kết nối được dịch vụ nhận giọng nói — câu này sẽ được gửi lên máy chủ để chuyển thành chữ (nếu còn lượt)."
          : "Nhận giọng nói của trình duyệt bị lỗi — câu này sẽ được gửi lên máy chủ để chuyển thành chữ (nếu còn lượt).");
      });
      transcriberRef.current = t;
      t?.start();
      audioRec.current = startRecording(new MediaStream(stream.getAudioTracks()), "audio");
    }
    videoRec.current = camera && stream ? startRecording(stream, "video") : null;
  }

  const finishAnswer = useCallback(async () => {
    if (finishing.current) return;
    finishing.current = true;
    const duration = Math.round((Date.now() - startedAt.current) / 100) / 10;
    let text = mode === "text" ? draft.trim() : "";
    if (mode === "voice") {
      const t = transcriberRef.current;
      transcriberRef.current = null;
      if (t && !browserFailed.current) text = await t.stop();
      else t?.abort();
    }
    const audio = await audioRec.current?.stop() ?? null;
    const video = await videoRec.current?.stop() ?? null;
    audioRec.current = videoRec.current = null;
    const audioUrl = audio ? URL.createObjectURL(audio) : null;
    const videoUrl = video ? URL.createObjectURL(video) : null;
    for (const u of [audioUrl, videoUrl]) if (u) urls.current.push(u);

    setTurns((ts) => ts.map((x, i) => (i === index ? { ...x, answer: text, mode, duration, audioUrl, videoUrl } : x)));
    setPhase("review");

    // Trình duyệt không chuyển được → gửi đoạn ghi âm lên máy chủ (Groq Whisper)
    if (mode === "voice" && !text && audio && quota?.server_transcribe && (quota.transcribe_left ?? 0) > 0) {
      setTranscribing(true);
      try {
        const r = await transcribeAudio(audio, language);
        setTurns((ts) => ts.map((x, i) => (i === index ? { ...x, answer: r.text } : x)));
        setQuota((q) => (q ? { ...q, transcribe_left: Math.max(0, q.transcribe_left - 1) } : q));
        if (!r.text) setNotice("Không nghe rõ câu trả lời. Bạn có thể trả lời lại hoặc gõ vào ô bên dưới.");
      } catch (e) {
        setNotice(`${errorText(e)} Bạn có thể gõ câu trả lời vào ô bên dưới.`);
      } finally {
        setTranscribing(false);
      }
    } else if (mode === "voice" && !text) {
      setNotice("Không nhận được chữ từ giọng nói. Bạn có thể trả lời lại hoặc gõ câu trả lời vào ô bên dưới.");
    }
  }, [mode, draft, index, quota, language]);

  // Đồng hồ: hết giờ chuẩn bị → bắt đầu trả lời; hết giờ trả lời → tự dừng
  useEffect(() => {
    if (phase !== "prep" && phase !== "answer") return;
    const t = setInterval(() => {
      if (speakingRef.current) deadline.current = Date.now() + frozenLeft.current * 1000;
      const left = Math.max(0, Math.ceil((deadline.current - Date.now()) / 1000));
      setTimeLeft(left);
      if (left === 0) {
        clearInterval(t);
        if (phase === "prep") beginAnswer();
        else void finishAnswer();
      }
    }, 250);
    return () => clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- beginAnswer chỉ đọc ref/state hiện tại
  }, [phase, finishAnswer]);

  function next() {
    if (index < lastIndex) beginTurn(index + 1);
  }

  function skip() {
    setTurns((ts) => ts.map((x, i) => (i === index ? { ...x, answer: "", duration: null } : x)));
    if (index < lastIndex) beginTurn(index + 1);
    else setPhase("review");
  }

  function redo() {
    setTurns((ts) => ts.map((x, i) => (i === index ? { ...x, answer: "", duration: null, audioUrl: null, videoUrl: null } : x)));
    beginTurn(index);
  }

  async function submit() {
    stopReading();
    setError(null);
    setPhase("grading");
    try {
      const r = await gradeInterviewSession({
        answers: turns.map((t) => ({
          question: t.q.question, category: t.q.category, answer: t.answer.trim(), mode: t.mode,
          duration_s: t.mode === "voice" ? t.duration : null,
        })),
        jd_text: jdText.trim() || null,
        cv_text: cvText.trim() || null,
      });
      setResult(r);
      if (r.remaining_sessions !== null) setQuota((q) => (q ? { ...q, sessions_left: r.remaining_sessions! } : q));
      releaseMedia();
      setPhase("report");
    } catch (e) {
      setError(errorText(e));
      setPhase("review");
    }
  }

  function newSession() {
    stopReading();
    releaseMedia();
    revokeUrls();
    setTurns([]);
    setResult(null);
    setError(null);
    setPhase("setup");
  }

  // ---------- Giao diện ----------

  if (phase === "setup" || phase === "loading") {
    const noSessions = quota !== null && quota.sessions_left <= 0;
    return (
      <Card title="Phỏng vấn thử bằng giọng nói" icon={Mic}>
        <div className="space-y-5">
          <p className="text-sm leading-relaxed text-slate-600">
            AI hỏi lần lượt từng câu dựa trên JD (và CV nếu có). Mỗi câu có {PREP_SECONDS} giây chuẩn bị, rồi bạn nói câu trả
            lời như phỏng vấn thật. Cuối buổi, AI chấm cả phiên: điểm từng câu, cách cải thiện, tốc độ nói và từ đệm.
          </p>
          <TextArea id={`${id}-jd`} label="Mô tả công việc (JD)" rows={6} value={jdText} onChange={(e) => onJdChange(e.target.value)}
            placeholder="Dán JD của vị trí bạn muốn luyện phỏng vấn…" />
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <p className="text-sm font-medium text-slate-700">Số câu hỏi</p>
              <Segmented label="Số câu hỏi" value={count} onChange={setCount}
                options={[{ value: "5", label: "5 câu" }, { value: "8", label: "8 câu" }, { value: "10", label: "10 câu" }]} />
            </div>
            <div className="space-y-1.5">
              <p className="text-sm font-medium text-slate-700">Thời gian tối đa mỗi câu</p>
              <Segmented label="Thời gian mỗi câu" value={limit} onChange={setLimit}
                options={[{ value: "60", label: "1 phút" }, { value: "120", label: "2 phút" }, { value: "180", label: "3 phút" }]} />
            </div>
            <div className="space-y-1.5">
              <p className="text-sm font-medium text-slate-700">Cách trả lời</p>
              <Segmented label="Cách trả lời" value={mode} onChange={setMode}
                options={[{ value: "voice", label: "Nói" }, { value: "text", label: "Gõ" }]} />
            </div>
            {(support.tts || serverTts) && (
              <div className="space-y-1.5">
                <p className="text-sm font-medium text-slate-700">Đọc câu hỏi thành tiếng</p>
                <Segmented label="Đọc câu hỏi thành tiếng" value={readMode} onChange={setReadMode}
                  options={[{ value: "off", label: "Tắt" }, { value: "slow", label: "Chậm" }, { value: "normal", label: "Bình thường" }]} />
                {readMode !== "off" && <VolumeSlider value={volume} onChange={setVolume} />}
                {readMode !== "off" && (
                  <p className="text-xs text-slate-500">
                    {voice
                      ? <>Giọng: {voice.name}. Đồng hồ chuẩn bị chạy sau khi đọc xong.</>
                      : serverTts
                        ? <>Trình duyệt này chưa có giọng đọc {language === "en" ? "tiếng Anh" : "tiếng Việt"} nên máy chủ CVMatch sẽ đọc thay (cần mạng, mỗi câu chờ vài giây). Đồng hồ chuẩn bị chạy sau khi đọc xong.</>
                        : <>Máy này chưa có giọng đọc {language === "en" ? "tiếng Anh" : "tiếng Việt"} nên câu hỏi chỉ hiện chữ. Edge có sẵn giọng tiếng Việt; trên Windows có thể thêm trong Cài đặt › Thời gian &amp; ngôn ngữ › Giọng nói.</>}
                  </p>
                )}
              </div>
            )}
            <label className="flex min-h-11 cursor-pointer items-start gap-3 self-end rounded-xl p-2 text-sm text-slate-700 hover:bg-slate-50">
              <input type="checkbox" checked={camera} onChange={(e) => setCamera(e.target.checked)} disabled={!support.record}
                className="mt-0.5 h-5 w-5 rounded accent-brand-600" />
              <span>
                <span className="flex items-center gap-1.5 font-medium text-slate-800"><Camera className="h-4 w-4" aria-hidden /> Bật camera để tự xem lại</span>
                <span className="block text-xs text-slate-500">Video chỉ lưu trên máy bạn, không gửi lên máy chủ và mất khi tải lại trang.</span>
              </span>
            </label>
          </div>

          {mode === "voice" && (
            <p className={`flex items-start gap-2 rounded-xl p-3 text-sm leading-relaxed ring-1 ${
              voiceReady ? "bg-brand-50/60 text-slate-700 ring-brand-100" : "bg-warning-50 text-warning-900 ring-warning-200"}`}>
              {voiceReady ? <Mic className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden /> : <MicOff className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />}
              <span>
                {support.speech
                  ? <>Trình duyệt này tự chuyển giọng nói thành chữ (không giới hạn). Chrome gửi âm thanh tới Google, Edge tới Microsoft để nhận dạng; CVMatch không lưu âm thanh.</>
                  : voiceReady
                    ? <>Trình duyệt này không tự nhận giọng nói nên mỗi câu sẽ được gửi lên máy chủ để chuyển thành chữ (còn {quota?.transcribe_left} lượt hôm nay; không lưu âm thanh). Dùng Chrome hoặc Edge để không bị giới hạn.</>
                    : <>Trình duyệt này chưa hỗ trợ ghi âm/nhận giọng nói. Hãy dùng Chrome hoặc Edge, hoặc chọn <b>Gõ</b>.</>}
              </span>
            </p>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button icon={Mic} onClick={() => start()} loading={phase === "loading"}
              disabled={!jdText.trim() || noSessions || (mode === "voice" && !voiceReady)}>
              {phase === "loading" ? "Đang soạn câu hỏi…" : "Bắt đầu phỏng vấn"}
            </Button>
            <span className="text-sm text-slate-600" aria-live="polite">
              {phase === "loading" ? `${elapsed}s — thường mất 10–40 giây`
                : quota ? (noSessions ? "Bạn đã dùng hết lượt chấm phỏng vấn thử hôm nay." : `Hôm nay còn ${quota.sessions_left}/${quota.sessions_per_day} phiên được chấm.`)
                  : ""}
            </span>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Card>
    );
  }

  if (phase === "report" && result) {
    return <Report result={result} turns={turns} cvText={cvText} jdText={jdText} quota={quota}
      onRetry={() => start(turns.map((t) => t.q))} onNew={newSession} />;
  }

  // ---------- Đang phỏng vấn ----------
  const answering = phase === "answer";
  const isLast = index === lastIndex;
  const answeredCount = turns.filter((t) => t.answer.trim()).length;

  return (
    <Card>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm font-semibold text-brand-700">Câu {index + 1}/{turns.length}</p>
          <div className="h-2 min-w-32 flex-1 overflow-hidden rounded-full bg-slate-100 sm:max-w-xs" aria-hidden>
            <div className="bg-cta h-full rounded-full transition-[width]" style={{ width: `${((index + (phase === "review" ? 1 : 0)) / turns.length) * 100}%` }} />
          </div>
          <button type="button" onClick={newSession} className={`min-h-11 rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-slate-100 ${focusRing}`}>
            Huỷ buổi phỏng vấn
          </button>
        </div>

        {turn && (
          <div>
            <span className="mb-2 inline-block rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700 ring-1 ring-brand-200">
              {QUESTION_CATEGORY_LABEL[turn.q.category]}
            </span>
            <h2 className="text-xl font-bold leading-snug text-slate-900">{turn.q.question}</h2>
          </div>
        )}

        <div className={`grid gap-4 ${camera && phase !== "review" ? "md:grid-cols-[minmax(0,1fr)_16rem]" : ""}`}>
          <div className="space-y-4">
            {(phase === "prep" || answering) && (
              <div className={`flex items-center gap-4 rounded-2xl p-4 ring-1 ${answering ? "bg-danger-50 ring-danger-200" : "bg-brand-50 ring-brand-100"}`}>
                <span role="timer" aria-label={answering ? "Thời gian trả lời còn lại" : "Thời gian chuẩn bị còn lại"}
                  className={`font-mono text-3xl font-extrabold tabular-nums ${answering ? "text-danger-700" : "text-brand-800"}`}>
                  {fmtTime(timeLeft)}
                </span>
                <span className="min-w-0 flex-1 text-sm text-slate-700">
                  {answering
                    ? <span className="flex items-center gap-2 font-semibold text-danger-700">
                        {mode === "voice" && <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-danger-600" aria-hidden />}
                        {mode === "voice" ? "Đang ghi — hãy nói câu trả lời của bạn" : "Gõ câu trả lời của bạn"}
                      </span>
                    : speaking ? <span className="flex items-center gap-2 font-semibold text-brand-800"><Volume2 className="h-4 w-4 animate-pulse" aria-hidden />Đang đọc câu hỏi…</span>
                      : "Thời gian chuẩn bị: nghĩ ý chính (bối cảnh → việc bạn làm → kết quả)."}
                </span>
              </div>
            )}

            {phase === "prep" && (
              <div className="flex flex-wrap gap-2">
                <Button icon={mode === "voice" ? Mic : PenLine} onClick={beginAnswer}>Bắt đầu trả lời</Button>
                {reading && turn && (speaking
                  ? <Button variant="secondary" icon={VolumeX} onClick={stopReading}>Dừng đọc</Button>
                  : <Button variant="secondary" icon={Volume2} onClick={() => readQuestion(turn.q.question)}>Đọc lại</Button>)}
                <Button variant="secondary" icon={SkipForward} onClick={skip}>Bỏ qua câu này</Button>
              </div>
            )}

            {phase === "prep" && reading && <VolumeSlider value={volume} onChange={setVolume} compact />}

            {phase === "prep" && readMode !== "off" && !voice && !serverTts && (
              <p className="flex items-start gap-2 rounded-xl bg-slate-50 p-3 text-sm text-slate-700 ring-1 ring-slate-200">
                <VolumeX className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                <span>
                  Trình duyệt này chưa có giọng đọc {language === "en" ? "tiếng Anh" : "tiếng Việt"} nên câu hỏi chỉ hiện bằng chữ.
                  Mở trang bằng <b>Microsoft Edge</b> để nghe câu hỏi, hoặc thêm giọng trong Cài đặt Windows › Thời gian &amp; ngôn ngữ › Giọng nói.
                </span>
              </p>
            )}

            {answering && mode === "voice" && (
              <div className="space-y-3">
                <p aria-live="polite" className="min-h-24 rounded-2xl border border-slate-200 bg-white p-4 leading-relaxed text-slate-800">
                  {live.final || live.interim
                    ? <>{live.final} <span className="text-slate-400">{live.interim}</span></>
                    : <span className="text-slate-400">{support.speech && !speechFailed ? "Chữ sẽ hiện ở đây khi bạn nói…" : "Đang ghi âm — chữ sẽ có sau khi bạn dừng."}</span>}
                </p>
                <Button icon={Square} onClick={() => void finishAnswer()}>Xong câu này</Button>
              </div>
            )}

            {answering && mode === "text" && (
              <div className="space-y-3">
                <label htmlFor={`${id}-typed`} className="sr-only">Câu trả lời</label>
                <textarea id={`${id}-typed`} rows={7} autoFocus value={draft} onChange={(e) => setDraft(e.target.value)}
                  className="w-full resize-y rounded-2xl border border-slate-300 p-3 text-base leading-relaxed focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
                <Button icon={Square} onClick={() => void finishAnswer()}>Xong câu này</Button>
              </div>
            )}

            {notice && (
              <p role="status" className="flex items-start gap-2 rounded-xl bg-warning-50 p-3 text-sm text-warning-900 ring-1 ring-warning-200">
                <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />{notice}
              </p>
            )}

            {phase === "review" && turn && (
              <div className="space-y-3">
                <label htmlFor={`${id}-review`} className="block text-sm font-semibold text-slate-800">
                  Câu trả lời của bạn {turn.mode === "voice" && <span className="font-normal text-slate-500">— sửa lại chỗ máy nghe nhầm nếu có</span>}
                </label>
                {transcribing ? (
                  <p className="animate-pulse rounded-2xl bg-slate-100 p-4 text-sm text-slate-600">Đang chuyển giọng nói thành chữ…</p>
                ) : (
                  <textarea id={`${id}-review`} rows={6} value={turn.answer}
                    onChange={(e) => setTurns((ts) => ts.map((x, i) => (i === index ? { ...x, answer: e.target.value } : x)))}
                    placeholder="(Bỏ qua câu này)"
                    className="w-full resize-y rounded-2xl border border-slate-300 p-3 text-base leading-relaxed focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
                )}
                {turn.videoUrl ? (
                  <video src={turn.videoUrl} controls playsInline className="w-full max-w-md rounded-2xl bg-slate-900" />
                ) : turn.audioUrl ? (
                  <audio src={turn.audioUrl} controls className="w-full max-w-md" />
                ) : null}
                <div className="flex flex-wrap gap-2">
                  {isLast ? (
                    <Button icon={Sparkles} disabled={transcribing || answeredCount === 0} onClick={submit}>Nộp bài để chấm</Button>
                  ) : (
                    <Button icon={ArrowRight} disabled={transcribing} onClick={next}>Câu tiếp theo</Button>
                  )}
                  <Button variant="secondary" icon={RotateCcw} disabled={transcribing} onClick={redo}>Trả lời lại</Button>
                </div>
                {isLast && (
                  <p className="text-sm text-slate-600">
                    Đã trả lời {answeredCount}/{turns.length} câu. Chấm cả buổi dùng 1 lượt
                    {quota ? ` (còn ${quota.sessions_left} lượt hôm nay)` : ""}.
                  </p>
                )}
              </div>
            )}
          </div>

          {camera && phase !== "review" && (
            <video ref={previewRef} autoPlay muted playsInline aria-label="Hình từ camera của bạn"
              className="aspect-[4/3] w-full -scale-x-100 rounded-2xl bg-slate-900 object-cover" />
          )}
        </div>

        <ErrorAlert message={error} />
      </div>
    </Card>
  );
}

// ---------- Báo cáo cuối buổi ----------

function Metrics({ r }: { r: SessionAnswerResult }) {
  const m = r.metrics;
  if (m.length === "empty") return null;
  const unit = /[àáạảãâăèéêìíòóôơùúưđ]/i.test(r.answer) ? "âm tiết/phút" : "từ/phút";
  const chips = [
    m.duration_s ? `Thời lượng ${fmtTime(m.duration_s)}` : null,
    m.words_per_min ? `${m.words_per_min} ${unit} · ${PACE_LABEL[m.pace]}` : null,
    `${m.words} ${unit === "âm tiết/phút" ? "âm tiết" : "từ"}`,
    m.filler_count ? `Từ đệm: ${m.filler_count}` : null,
  ].filter(Boolean);
  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap gap-1.5">
        {chips.map((c) => <span key={c} className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">{c}</span>)}
      </div>
      {m.notes.length > 0 && (
        <ul className="space-y-0.5 text-sm text-warning-900">
          {m.notes.map((n) => <li key={n} className="flex items-start gap-1.5"><TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />{n}</li>)}
        </ul>
      )}
    </div>
  );
}

function Report({ result, turns, cvText, jdText, quota, onRetry, onNew }: {
  result: SessionGradeResponse; turns: Turn[]; cvText: string; jdText: string; quota: InterviewQuota | null;
  onRetry: () => void; onNew: () => void;
}) {
  const tone = scoreTone(result.overall_score);
  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-start">
          <ScoreRing score={result.overall_score} label="Điểm phỏng vấn thử" />
          <div className="min-w-0 text-center sm:text-left">
            <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">Kết quả phỏng vấn thử</p>
            <p className={`mt-1 text-2xl font-extrabold ${tone.text}`}>{result.overall_score}/100</p>
            <p className="mt-3 leading-relaxed text-slate-700">{result.summary}</p>
          </div>
        </div>
        <div className="mt-6 grid gap-5 md:grid-cols-3">
          {[
            { title: "Làm tốt", items: result.strengths, icon: CircleCheckBig, cls: "text-success-700" },
            { title: "Cần cải thiện", items: result.improvements, icon: CircleAlert, cls: "text-warning-800" },
            { title: "Cách nói", items: result.delivery.length ? result.delivery : ["Không có vấn đề lớn về độ dài và tốc độ nói."], icon: Mic, cls: "text-brand-700" },
          ].map((b) => b.items.length > 0 && (
            <div key={b.title}>
              <h3 className={`mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wide ${b.cls}`}>
                <b.icon className="h-4 w-4" aria-hidden />{b.title}
              </h3>
              <ul className="list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-700">{b.items.map((x) => <li key={x}>{x}</li>)}</ul>
            </div>
          ))}
        </div>
        <p className="mt-5 text-xs text-slate-500">
          Tốc độ nói và từ đệm được đo tự động, chỉ để tham khảo; bộ nhận giọng nói thường bỏ qua một số từ đệm như “ờ”, “à”.
        </p>
        <div className="mt-5 flex flex-wrap gap-2">
          <Button icon={RotateCcw} onClick={onRetry} disabled={quota !== null && quota.sessions_left <= 0}>Luyện lại bộ câu này</Button>
          <Button variant="secondary" icon={Mic} onClick={onNew}>Phiên mới</Button>
          {quota && <span className="self-center text-sm text-slate-600">Hôm nay còn {quota.sessions_left} lượt chấm.</span>}
        </div>
      </Card>

      <ol className="space-y-4">
        {result.answers.map((r, i) => {
          const t = turns[i];
          const st = scoreTone(r.score * 10);
          return (
            <li key={i}>
              <Card>
                <div className="space-y-3">
                  <div className="flex items-start gap-3">
                    <span className={`flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-2xl text-lg font-extrabold leading-none bg-slate-50 ring-1 ring-slate-200 ${st.text}`}>
                      {r.score}<span className="text-[0.625rem] font-semibold">/10</span>
                    </span>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Câu {i + 1}{r.category ? ` · ${QUESTION_CATEGORY_LABEL[r.category]}` : ""}</p>
                      <h3 className="font-semibold leading-snug text-slate-900">{r.question}</h3>
                    </div>
                  </div>
                  <p className="text-slate-800">{r.verdict}</p>
                  {r.tip && (
                    <p className="flex items-start gap-2 rounded-xl bg-brand-50/60 p-3 text-sm text-slate-800 ring-1 ring-brand-100">
                      <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />{r.tip}
                    </p>
                  )}
                  <Metrics r={r} />
                  {r.answer && (
                    <details className="group rounded-xl border border-slate-200">
                      <summary className={`flex min-h-11 cursor-pointer list-none items-center px-3 text-sm font-medium text-slate-700 [&::-webkit-details-marker]:hidden ${focusRing} rounded-xl`}>
                        Câu trả lời của bạn {t?.videoUrl ? "(có video)" : t?.audioUrl ? "(có ghi âm)" : ""}
                      </summary>
                      <div className="space-y-3 px-3 pb-3">
                        <p className="whitespace-pre-line text-sm leading-relaxed text-slate-700">{r.answer}</p>
                        {t?.videoUrl ? (
                          <div className="space-y-2">
                            <video src={t.videoUrl} controls playsInline className="w-full max-w-md rounded-2xl bg-slate-900" />
                            <a href={t.videoUrl} download={`phong-van-thu-cau-${i + 1}.webm`}
                              className={`inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-semibold text-brand-700 hover:bg-brand-50 ${focusRing}`}>
                              <Download className="h-4 w-4" aria-hidden /> Tải video
                            </a>
                          </div>
                        ) : t?.audioUrl ? <audio src={t.audioUrl} controls className="w-full max-w-md" /> : null}
                      </div>
                    </details>
                  )}
                  {t && (
                    <details className="group rounded-xl border border-slate-200">
                      <summary className={`flex min-h-11 cursor-pointer list-none items-center gap-2 px-3 text-sm font-medium text-brand-700 [&::-webkit-details-marker]:hidden ${focusRing} rounded-xl`}>
                        Nhận xét chi tiết và câu trả lời mẫu (dùng thêm 1 lượt AI)
                      </summary>
                      <div className="px-3 pb-3">
                        <AnswerPractice question={t.q} cvText={cvText} jdText={jdText} initialAnswer={r.answer} />
                      </div>
                    </details>
                  )}
                </div>
              </Card>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
