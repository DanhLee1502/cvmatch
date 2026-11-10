/** Thu nhỏ ảnh chụp trước khi gửi lên máy chủ.
 *  Ảnh điện thoại thường 3–8MB (12MP): trên mạng di động, tải lên mất vài phút và proxy Vercel cắt request
 *  giữa chừng (502). Cạnh dài 2000px vẫn đủ nét để AI đọc chữ trên CV khổ A4 mà chỉ còn vài trăm KB. */

const MAX_EDGE = 2000;
const QUALITY = 0.85;
const KEEP_BELOW_BYTES = 1.5 * 1024 * 1024; // ảnh nhỏ sẵn (ảnh chụp màn hình…) gửi nguyên bản, giữ độ nét
const IMAGE_EXT = /\.(jpe?g|png|webp)$/i;

function isImage(file: File) {
  return /^image\/(jpeg|png|webp)$/.test(file.type) || IMAGE_EXT.test(file.name);
}

function load(file: File): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("decode")); };
    img.src = url;
  });
}

/** Ảnh đại diện: cắt vuông ở giữa, thu về tối đa 512px, JPEG. Máy chủ còn mã hoá lại lần nữa (bỏ EXIF/GPS). */
export async function squareAvatar(file: File, edge = 512): Promise<File> {
  const img = await load(file);
  const side = Math.min(img.naturalWidth, img.naturalHeight);
  const size = Math.min(edge, side);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) return file;
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, size, size);
  ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, size, size);
  const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/jpeg", 0.9));
  canvas.width = canvas.height = 0;
  return blob ? new File([blob], "avatar.jpg", { type: "image/jpeg" }) : file;
}

/** Trả về ảnh JPEG đã thu nhỏ (đã xoay đúng chiều theo EXIF); file không phải ảnh hoặc lỗi → trả lại file gốc. */
export async function shrinkImage(file: File): Promise<File> {
  if (!isImage(file)) return file;
  try {
    const img = await load(file); // trình duyệt đã tự xoay theo EXIF khi giải mã
    const w0 = img.naturalWidth, h0 = img.naturalHeight;
    if (file.size <= KEEP_BELOW_BYTES && Math.max(w0, h0) <= MAX_EDGE) return file;
    const scale = Math.min(1, MAX_EDGE / Math.max(w0, h0));
    const w = Math.round(w0 * scale), h = Math.round(h0 * scale);
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;
    ctx.fillStyle = "#fff"; // PNG trong suốt → nền trắng thay vì đen
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(img, 0, 0, w, h);
    const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/jpeg", QUALITY));
    canvas.width = canvas.height = 0; // trả bộ nhớ sớm (Safari iOS giới hạn tổng dung lượng canvas)
    if (!blob || blob.size >= file.size) return file;
    return new File([blob], file.name.replace(IMAGE_EXT, "") + ".jpg", { type: "image/jpeg" });
  } catch {
    return file;
  }
}
