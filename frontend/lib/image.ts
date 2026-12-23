/** Browser-side checks and shrinking. The server repeats every check on its own. */

const MAX_ORIGINAL_MB = 40;
const MAX_UPLOAD_BYTES = 7.5 * 1024 * 1024;
const MAX_PIXELS = 20_000_000;
const TARGET_SIDE = 2048;

export class ImageProblem extends Error {}

export interface PreparedImage {
  blob: Blob;
  previewUrl: string;
  name: string;
  width: number;
  height: number;
  shrunk: boolean;
}

async function detectType(file: Blob): Promise<string | null> {
  const bytes = new Uint8Array(await file.slice(0, 12).arrayBuffer());
  const text = String.fromCharCode(...bytes);
  if (bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return "JPEG";
  if (text.startsWith("\x89PNG")) return "PNG";
  if (text.startsWith("RIFF") && text.slice(8, 12) === "WEBP") return "WebP";
  if (/^ftyp(heic|heix|mif1|hevc)/.test(text.slice(4))) return "HEIC";
  return null;
}

export async function prepareImage(file: File): Promise<PreparedImage> {
  if (file.size === 0) throw new ImageProblem("This file is empty. Please choose another photo.");
  if (file.size > MAX_ORIGINAL_MB * 1024 * 1024) {
    throw new ImageProblem(
      `This file is larger than ${MAX_ORIGINAL_MB} MB. Please choose a smaller photo.`,
    );
  }
  const type = await detectType(file);
  if (type === "HEIC") {
    throw new ImageProblem("HEIC photos are not supported. Please export the photo as JPEG first.");
  }
  if (type === null) {
    throw new ImageProblem("This is not a JPEG, PNG or WebP photo. Please choose another file.");
  }

  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new ImageProblem("This image is damaged and could not be opened.");
  }
  try {
    const { width, height } = bitmap;
    if (Math.min(width, height) < 32) {
      throw new ImageProblem("This image is too small. Each side needs at least 32 pixels.");
    }
    if (Math.max(width, height) > 6 * Math.min(width, height)) {
      throw new ImageProblem("This image is too narrow. Please crop it closer to the leaf.");
    }
    let blob: Blob = file;
    const shrunk = file.size > MAX_UPLOAD_BYTES || width * height > MAX_PIXELS;
    if (shrunk) {
      const scale = Math.min(1, TARGET_SIDE / Math.min(width, height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
      const context = canvas.getContext("2d");
      if (!context) throw new ImageProblem("Your browser could not resize this large photo.");
      context.fillStyle = "white";
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.imageSmoothingQuality = "high";
      context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const resized = await new Promise<Blob | null>((done) =>
        canvas.toBlob(done, "image/jpeg", 0.92),
      );
      if (!resized) throw new ImageProblem("Your browser could not resize this large photo.");
      blob = resized;
    }
    return { blob, previewUrl: URL.createObjectURL(blob), name: file.name, width, height, shrunk };
  } finally {
    bitmap.close();
  }
}

/** Small centre-cropped JPEG for the on-device history list. */
export async function makeThumbnail(blob: Blob, side = 112): Promise<string | null> {
  try {
    const bitmap = await createImageBitmap(blob, { imageOrientation: "from-image" });
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = side;
    const crop = Math.min(bitmap.width, bitmap.height);
    canvas
      .getContext("2d")
      ?.drawImage(
        bitmap,
        (bitmap.width - crop) / 2,
        (bitmap.height - crop) / 2,
        crop,
        crop,
        0,
        0,
        side,
        side,
      );
    bitmap.close();
    return canvas.toDataURL("image/jpeg", 0.75);
  } catch {
    return null;
  }
}
