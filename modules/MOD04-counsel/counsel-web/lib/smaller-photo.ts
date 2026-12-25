// A phone photo is often 4 to 12 MB, which is slow on mobile data and more than the
// server accepts. Before sending, a photo is made at most 2000px and saved as WebP
// (JPEG where the browser cannot write WebP). This also removes its hidden GPS place.
// Anything else (PDF, GIF, a file the browser cannot open) is sent as it is.
const MAX_SIDE = 2000;

export async function smallerPhoto(file: File): Promise<File> {
  if (!/^image\/(jpeg|png|webp|heic|heif)$/.test(file.type)) return file;
  try {
    const img = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = Math.min(1, MAX_SIDE / Math.max(img.width, img.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(img.width * scale));
    canvas.height = Math.max(1, Math.round(img.height * scale));
    const g = canvas.getContext("2d");
    if (!g) return file;
    g.drawImage(img, 0, 0, canvas.width, canvas.height);
    const save = (type: string) => new Promise<Blob | null>((done) => canvas.toBlob(done, type, 0.85));
    let blob = await save("image/webp");
    if (blob?.type !== "image/webp") {
      g.globalCompositeOperation = "destination-over"; // a see-through picture gets a white ground, not black
      g.fillStyle = "#fff";
      g.fillRect(0, 0, canvas.width, canvas.height);
      blob = await save("image/jpeg");
    }
    img.close();
    if (!blob?.size) return file;
    return new File([blob], `${file.name.replace(/\.[^.]+$/, "") || "photo"}.${blob.type === "image/webp" ? "webp" : "jpg"}`, { type: blob.type });
  } catch {
    return file;
  }
}

/** The same form, with every photo in it made smaller. */
export async function withSmallerPhotos(form: FormData): Promise<FormData> {
  const out = new FormData();
  for (const [name, value] of form.entries()) out.append(name, value instanceof File ? await smallerPhoto(value) : value);
  return out;
}
