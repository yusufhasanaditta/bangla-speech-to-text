export const SAMPLE_RATE = 16000;
const MAX_PIECE_SECONDS = 28; // Whisper hears at most 30 seconds at a time
const SEARCH_SECONDS = 8; // look this far back for a quiet place to cut
const WINDOW = SAMPLE_RATE / 10;
const SILENCE_LEVEL = 0.003;

export async function decode(blob) {
  const context = new OfflineAudioContext(1, 1, SAMPLE_RATE);
  const audio = await context.decodeAudioData(await blob.arrayBuffer());
  const mono = new Float32Array(audio.length);
  for (let channel = 0; channel < audio.numberOfChannels; channel++) {
    const samples = audio.getChannelData(channel);
    for (let i = 0; i < mono.length; i++) mono[i] += samples[i] / audio.numberOfChannels;
  }
  return mono;
}

export function loudness(samples, start = 0, end = samples.length) {
  let sum = 0;
  for (let i = start; i < end; i++) sum += samples[i] * samples[i];
  return Math.sqrt(sum / Math.max(1, end - start));
}

/** Cut long audio at its quietest moments and drop silent pieces. */
export function split(samples) {
  const pieces = [];
  let start = 0;
  while (start < samples.length) {
    let end = Math.min(samples.length, start + MAX_PIECE_SECONDS * SAMPLE_RATE);
    if (end < samples.length) {
      let quietest = Infinity;
      const limit = end;
      for (let at = limit - SEARCH_SECONDS * SAMPLE_RATE; at + WINDOW <= limit; at += WINDOW) {
        const level = loudness(samples, at, at + WINDOW);
        if (level < quietest) { quietest = level; end = at + WINDOW / 2; }
      }
    }
    const piece = samples.slice(start, end);
    if (loudness(piece) > SILENCE_LEVEL) pieces.push(piece);
    start = end;
  }
  return pieces;
}
