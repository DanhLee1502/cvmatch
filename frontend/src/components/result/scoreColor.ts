/** Màu theo mức điểm — dùng chung cho vòng điểm và thanh điểm (token trong globals.css).
 *  Chữ dùng tông -700 để đạt tương phản ≥ 4.5:1 trên nền trắng. */
export function scoreTone(score: number) {
  if (score >= 80) return { text: "text-success-700", bar: "bg-success-600", ring: "stroke-success-600" };
  if (score >= 65) return { text: "text-brand-700", bar: "bg-brand-600", ring: "stroke-brand-600" };
  if (score >= 50) return { text: "text-warning-700", bar: "bg-warning-300", ring: "stroke-warning-300" };
  return { text: "text-danger-700", bar: "bg-danger-600", ring: "stroke-danger-600" };
}
