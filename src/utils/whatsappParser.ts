/**
 * Reads a WhatsApp chat export (.txt or .zip) completely inside the browser
 * before phone-number masking and upload.
 */
export async function readWhatsAppUploadFile(file: File): Promise<string> {
  const lowerName = file.name.toLowerCase();
  if (lowerName.endsWith('.txt')) {
    return file.text();
  }
  if (!lowerName.endsWith('.zip')) {
    throw new Error('Unsupported chat file. Please upload a WhatsApp .txt or .zip export.');
  }

  const buffer = await file.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);

  let offset = 0;
  while (offset + 30 <= bytes.length) {
    // Local file header signature: 0x04034b50
    const signature = view.getUint32(offset, true);
    if (signature !== 0x04034b50) {
      break;
    }

    const compressionMethod = view.getUint16(offset + 8, true);
    const compressedSize = view.getUint32(offset + 18, true);
    const fileNameLen = view.getUint16(offset + 26, true);
    const extraLen = view.getUint16(offset + 28, true);

    const nameStart = offset + 30;
    const dataStart = nameStart + fileNameLen + extraLen;
    const dataEnd = dataStart + compressedSize;

    const entryName = new TextDecoder().decode(bytes.slice(nameStart, nameStart + fileNameLen));
    if (entryName.toLowerCase().endsWith('.txt') && !entryName.startsWith('__MACOSX')) {
      const payload = bytes.slice(dataStart, dataEnd);
      if (compressionMethod === 0) {
        return new TextDecoder('utf-8').decode(payload);
      }
      if (compressionMethod === 8) {
        if (typeof DecompressionStream === 'undefined') {
          throw new Error('Browser does not support DecompressionStream for .zip exports.');
        }
        const ds = new DecompressionStream('deflate-raw');
        const writer = ds.writable.getWriter();
        await writer.write(payload);
        await writer.close();
        const decompressed = await new Response(ds.readable).text();
        return decompressed;
      }
      throw new Error('Unsupported ZIP compression method; export as uncompressed .txt.');
    }

    if (dataEnd <= offset) {
      break;
    }
    offset = dataEnd;
  }

  throw new Error('No .txt chat transcript found inside the uploaded .zip file.');
}
